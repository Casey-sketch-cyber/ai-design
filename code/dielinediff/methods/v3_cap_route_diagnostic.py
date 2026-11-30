"""Run the isolated S1b target-and-ramp diagnostic with K2 isotropic guidance."""

from time import perf_counter

import numpy as np
import torch

from .v3_cap_seam_direction import (
    DISTANCE_OFFSET_MM,
    FAR_MM,
    FIRST_STEP,
    GAMMA,
    LAST_STEP,
    NEAR_MM,
    ROLL_IN_MM,
    STRIDE,
    _band_values,
    cap_edge_distances,
    raised_cosine,
)
from .v3_capfix_geometry import _span, _strip, cap_at_original_scale
from .v3_capgeom_init import harmonic_fill, sdedit_latents, sdedit_schedule
from .v3_circular import full_vae_canvas
from .v3_geometry import EDGES, LATENT_SCALE
from .v3_inpainting import prepare_inpaint_condition
from .v3_joint_cap_blend import denoise_blended
from .v3_joint_cap_guidance import (
    HIGHPASS_RADIUS_MM,
    LOCAL_STD_RADIUS_MM,
    _box_mean,
    _radii,
    cap_interior,
    uplift_clean_latent,
)
from .v3_ring_midscale_cap import inject_texture_at_scale


def _edge_targets(frozen, layout, cell_mm, highpass_radius):
    targets, evidence = [], {}
    known = torch.as_tensor(layout.known_mask, device=frozen.device, dtype=torch.bool)
    band = layout.band * layout.scale
    for edge in EDGES:
        span = _span(layout.center_rect, edge)
        rows, cols = _strip(layout.center_rect, edge, span, band, layout.bleed_cells[edge])
        yy, xx = (torch.as_tensor(arr, device=frozen.device) for arr in (rows, cols))
        if not bool(known[yy, xx].all()):
            raise ValueError(f"The S1b reference strip {edge} includes an unfrozen cell")
        strip = frozen[..., yy, xx]
        horizontal = edge in ("top", "bottom")
        if not horizontal:
            strip = strip.transpose(-2, -1)
        detail = strip - _box_mean(strip, *highpass_radius)
        normal_mm, axis = (cell_mm[0], -2) if horizontal else (cell_mm[1], -1)
        near, near_depths = _band_values(detail, normal_mm, band, NEAR_MM, axis)
        far, far_depths = _band_values(detail, normal_mm, band, FAR_MM, axis)
        target = torch.minimum(near, far)
        targets.append(target)
        evidence[edge] = {"near_std": near.flatten().tolist(), "far_std": far.flatten().tolist(),
                          "target_std": target.flatten().tolist(), "near_cells": near_depths * span,
                          "far_cells": far_depths * span}
    return torch.stack(targets), evidence


class S1bTextureGuidance:
    """Change the reference and taper while keeping K2's isotropic residual update."""

    def __init__(self, engine, layout, frozen_ring, gamma, settings):
        schedule = settings["first_step"], settings["last_step"], settings["stride"]
        if (gamma != GAMMA or schedule != (FIRST_STEP, LAST_STEP, STRIDE)
                or settings["protected_mm"] != ROLL_IN_MM[0] or tuple(settings["reference_mm"]) != FAR_MM):
            raise ValueError("The S1b diagnostic requires the registered strength, schedule and physical bands")
        scheduler = engine.pipe.scheduler
        if scheduler.config.prediction_type != "epsilon":
            raise ValueError("S1b texture guidance expects epsilon prediction")

        box = engine.topology["box_mm"]
        distances, cell_mm = cap_edge_distances(layout, box, engine.device)
        support, _ = cap_interior(layout, box, ROLL_IN_MM[0])
        self.editable = torch.as_tensor(support, device=engine.device)[None, None]
        self.highpass = _radii(HIGHPASS_RADIUS_MM, cell_mm, "isotropic")
        self.local = _radii(LOCAL_STD_RADIUS_MM, cell_mm, "isotropic")
        self.alphas = scheduler.alphas_cumprod.to(device=engine.device, dtype=torch.float32)
        frozen = layout.read_frozen_ring(frozen_ring.detach().to(device=engine.device, dtype=torch.float32))
        if frozen.ndim != 4 or tuple(frozen.shape[-2:]) != tuple(layout.latent_shape):
            raise ValueError("S1b references require aligned frozen cap latents")

        x0, y0, x1, y1 = layout.center_rect
        core = (..., slice(y0, y1), slice(x0, x1))
        self.ramp = torch.zeros_like(self.editable, dtype=torch.float32)
        self.ramp[core] = raised_cosine(distances.amin(dim=0))
        targets, self.edge_evidence = _edge_targets(frozen, layout, cell_mm, self.highpass)
        weights = (distances + DISTANCE_OFFSET_MM).square().reciprocal()
        weights /= weights.sum(dim=0, keepdim=True)
        self.target = torch.zeros_like(frozen)
        self.target[core] = torch.einsum("enc,ehw->nchw", targets, weights)
        self.trace = []

    def __call__(self, index, timestep, latent, epsilon):
        if not (FIRST_STEP <= index <= LAST_STEP and (index - FIRST_STEP) % STRIDE == 0):
            return epsilon
        alpha = self.alphas.index_select(0, timestep.to(device=latent.device).reshape(1))[0]
        a, sigma = alpha.sqrt(), (1 - alpha).sqrt()
        clean = (latent.float() - sigma * epsilon.float()) / a
        delta, active = uplift_clean_latent(clean, self.target, self.editable, gamma=GAMMA,
                                            highpass_radius=self.highpass, local_radius=self.local,
                                            direction="isotropic")
        # The distance taper requires weighted centering to preserve K2's channel means.
        weights = torch.where(active, self.ramp, 0.0)
        delta = weights * delta
        delta -= weights * delta.sum(dim=(-2, -1), keepdim=True) / weights.sum(
            dim=(-2, -1), keepdim=True,
        ).clamp_min(1e-12)
        self.trace.append((index, active.sum(), delta.mean(dim=(-2, -1)).abs().max()))
        guided = (epsilon.float() - (a / sigma.clamp_min(1e-6)) * delta).to(dtype=epsilon.dtype)
        return torch.where(active, guided, epsilon)

    def evidence(self):
        return {
            "mode": "isotropic_edge_local", "gamma": GAMMA, "protected_mm": ROLL_IN_MM[0],
            "ramp_mm": list(ROLL_IN_MM), "near_mm": list(NEAR_MM), "reference_mm": list(FAR_MM),
            "distance_offset_mm": DISTANCE_OFFSET_MM, "distance_power": -2,
            "highpass_radius_mm": HIGHPASS_RADIUS_MM, "local_std_radius_mm": LOCAL_STD_RADIUS_MM,
            "highpass_radius_latents": list(self.highpass), "local_std_radius_latents": list(self.local),
            "eligible_latent_cells": int(self.editable.sum()), "edge_latent_std": self.edge_evidence,
            "executed_steps": [index for index, _, _ in self.trace],
            "updated_channels_or_cells": [int(count) for _, count, _ in self.trace],
            "max_abs_guarded_mean_change_float32": max((float(drift) for _, _, drift in self.trace), default=0.0),
            "mean_preservation": "per_channel",
        }


def generate_s1b_cap(engine, layout, prepared, generator, network, text, pooled, routing, candidate):
    """Keep the K2 inpainting sampler and substitute only the S1b epsilon hook."""
    rgb = np.asarray(layout.read_frozen_ring_rgb(prepared.image)).copy()
    mask = layout.known_mask.repeat(LATENT_SCALE, 0).repeat(LATENT_SCALE, 1)
    scheduler = engine.pipe.scheduler
    try:
        with full_vae_canvas(engine.pipe.vae), routing:
            pixels = torch.as_tensor(rgb, dtype=engine.dtype, device=engine.device).permute(2, 0, 1)[None] / 255
            paint, masked = prepare_inpaint_condition(pixels, layout.known_mask, engine.encode)
            engine._active_inpaint = network, paint, masked
            start = perf_counter()
            harmonic, proof = harmonic_fill(rgb, mask)
            proof["harmonic_seconds"] = perf_counter() - start
            start = perf_counter()
            initial, prior = inject_texture_at_scale(
                harmonic, rgb, layout, sigma_px_at_scale_1=candidate["texture_sigma_px_at_scale_1"],
            )
            proof["texture_initialization_seconds"] = perf_counter() - start
            engine.initial_caps[layout.face] = initial
            pixels = torch.as_tensor(initial, device=engine.device).permute(2, 0, 1)[None]
            index, timesteps = sdedit_schedule(scheduler, int(engine.config["steps"]),
                                               candidate["strength"], engine.device)
            latent, _ = sdedit_latents(scheduler, engine.encode(pixels), timesteps[0], generator)
            guide = S1bTextureGuidance(engine, layout, prepared.frozen_latent, candidate["guidance_gamma"],
                                       engine.config["joint_cap"]["guidance"])
            latent, steps = denoise_blended(engine, latent, timesteps, text, pooled,
                                            size=(layout.width_px, layout.height_px), start_index=index,
                                            epsilon_transform=guide)
            final = cap_at_original_scale(layout, engine._rgb(latent))
            return final, {**proof, **steps, "strength": candidate["strength"], "texture_injection": prior,
                           "mode": "inpaint_sdedit", "known_latents": int(layout.known_mask.sum()),
                           "noise_draws": 1, "closing_feather_latents": 0, "guidance": guide.evidence()}
    finally:
        engine._active_inpaint = None
