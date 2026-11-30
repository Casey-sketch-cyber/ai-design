"""Step 2 cap routes on the frozen Task 33 K3 inpainting pipeline."""

from dataclasses import replace
from time import perf_counter

import numpy as np
import torch
from diffusers.models.attention_processor import Attention

from .sdxl import STYLE
from .v3_attention import RegionRouting, ring_style_attention
from .v3_capfix import cap_region_ids
from .v3_capfix_geometry import _pixel_rect, cap_at_original_scale
from .v3_capgeom_geometry import build_capgeom_layout
from .v3_capgeom_init import harmonic_fill, sdedit_latents, sdedit_schedule
from .v3_cap_route import CapRouteEngine, _v2_panel_prompt, cap_route_plan, cap_route_ring_faces
from .v3_cap_seam_prompts import REMOVED_BACKGROUND_TERMS, margin_evidence
from .v3_circular import full_vae_canvas
from .v3_geometry import LATENT_SCALE
from .v3_inpainting import prepare_inpaint_condition
from .v3_joint_cap_blend import denoise_blended
from .v3_joint_cap_guidance import texture_guidance
from .v3_joint_cap_prompts import J1_NEGATIVE_SUFFIX, J1_POSITIVE, joint_cap_negative, joint_token_proof
from .v3_k2_lock_engine import K2LockEngine
from .v3_panel_fix_engine import PanelFixEngine
from .v3_ring_midscale_cap import inject_texture_at_scale
from .v3_step2_prompt import K1_TERMS, step2_k1_negative_settings


CAP_METHODS = ("full", "a1", "a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10", "a11", "a12", "a13")
MARGIN = {"band_mm": 5.0, "threshold": 0.15}


def step2_cap_config(config):
    """Supply the frozen K3 gate to the exact historical K2 engine configuration."""
    cap_route = config.get("cap_route", {})
    panel = config["panel_fix"]
    joint = config["joint_cap"]
    guidance = joint["guidance"]
    if cap_route.get("margin", MARGIN) != MARGIN:
        raise ValueError("Step 2 requires the Task 33 margin gate")
    if (panel["cap_prompt"]["negative_additions"] != ", ".join(K1_TERMS)
            or panel["guidance_gamma"]["k2"] != 0.40
            or joint["cap_prompt"]["positive"] != J1_POSITIVE
            or joint["cap_prompt"]["negative"] != J1_NEGATIVE_SUFFIX
            or (guidance["first_step"], guidance["last_step"], guidance["stride"]) != (6, 22, 2)
            or guidance["protected_mm"] != 3.0 or tuple(guidance["reference_mm"]) != (9.0, 12.0)):
        raise ValueError("Step 2 requires the reviewed K2 text and original J3 configuration")
    return {**config, "cap_route": {**cap_route, "margin": dict(MARGIN)}}


def step2_cap_parameters(k2, method):
    """Register the exact cap recipe used by Full and each cap-compatible ablation."""
    if method not in CAP_METHODS:
        raise ValueError(f"Method {method!r} does not use the Step 2 cap sampler")
    required = {
        "prompt_mode": "plain", "clean_prompt": True, "panel_prompt": True,
        "cap_scale": 2, "inpaint": True, "strength": 0.85, "cap_backend": "inpaint",
        "guidance_gamma": 0.4, "texture_sigma_px_at_scale_1": 14.0,
        "uniform_texture": True, "repaint": False, "aligned_attention": False,
    }
    if any(k2.get(field) != value for field, value in required.items()):
        raise ValueError("Step 2 requires the registered K2 cap recipe")
    return {**k2, "step2_method": method, "cap_route": "s3a", "tight": method != "a7",
            "disable_margin_gate": method == "a12", "w_panel": 3.0 if method == "a11" else 0.0}


def step2_cap_plan(brief, config, method, evidence, *, deduplicate=True):
    """Apply K3's route and record the actual positive and negative text to encode."""
    if method not in CAP_METHODS:
        raise ValueError(f"Unknown Step 2 cap method: {method!r}")
    settings = config["panel_fix"]["cap_prompt"]
    plan = cap_route_plan(brief, settings, mode="s3a", evidence=evidence,
                          disable_margin_gate=method == "a12")
    adjusted, removed = (step2_k1_negative_settings(brief, settings)
                         if deduplicate and method != "a9" else (settings, ()))
    positive, negative = plan["positive"], plan["negative"]
    motif_mode = "v2" if plan["gate_applied"] else "legacy_phrase"
    if method == "a13" and not plan["gate_applied"]:
        positive = _v2_panel_prompt(brief, settings)
        motif_mode = "v2"
    if method == "a9":
        original_style = str(settings["style"]).strip()
        if not positive.startswith(original_style + ", "):
            raise ValueError("The A9 template did not use the registered K1 style prefix")
        positive = STYLE + positive[len(original_style):]
    # Preserve Task 33's text byte-for-byte on the no-op path. Constructing the
    # suffix separately also covers a brief that matches every K1 addition.
    if method == "a9" or removed:
        negative = joint_cap_negative(config["joint_cap"]["cap_prompt"]["negative"])
        if method != "a9" and adjusted["negative_additions"]:
            negative = f"{negative}, {adjusted['negative_additions']}"
        if plan["gate_applied"]:
            negative = ", ".join(part for part in negative.split(", ") if part not in REMOVED_BACKGROUND_TERMS)
    if method == "a10":
        plan.update(gamma=0.0, guidance_mode="off")
    return {**plan, "step2_method": method, "positive": positive, "negative": negative,
            "negative_removed": list(removed), "motif_mode": motif_mode,
            "layout_prompt_style": "j1" if method == "a9" else "k1"}


def _halo_u1_prior(harmonic, layout, ring_image, sigma):
    """Inject the same U1 source strips into the physical core of the halo layout."""
    attached = build_capgeom_layout(layout.original, layout.ring, layout.band, layout.scale)
    if layout.center_rect != attached.center_rect or layout.latent_shape != attached.latent_shape:
        raise ValueError("A7 must preserve the physical core and scaled canvas of G1")
    mask = attached.known_mask.repeat(LATENT_SCALE, 0).repeat(LATENT_SCALE, 1)
    frozen = np.asarray(attached.read_frozen_ring_rgb(ring_image))
    temporary = harmonic.copy()
    temporary[mask] = frozen[mask].astype(np.float32) / 255
    injected, diagnostics = inject_texture_at_scale(
        temporary, frozen, attached, sigma_px_at_scale_1=sigma,
    )
    x0, y0, x1, y1 = _pixel_rect(layout.center_rect)
    prior = harmonic.copy()
    prior[y0:y1, x0:x1] = injected[y0:y1, x0:x1]
    return prior, {**diagnostics, "boundary_adapter": "attached_r0_strip_common_core",
                   "halo_latents": dict(layout.bleed_cells)}


def _generate_initialization_ablation(engine, layout, prepared, generator, network, text, pooled,
                                      routing, candidate, gamma):
    """Use the frozen SDEdit loop with the registered A7 or A8 prior."""
    rgb = np.asarray(layout.read_frozen_ring_rgb(prepared.image)).copy()
    known = layout.known_mask.repeat(LATENT_SCALE, 0).repeat(LATENT_SCALE, 1)
    scheduler = engine.pipe.scheduler
    try:
        with full_vae_canvas(engine.pipe.vae), routing:
            pixels = torch.as_tensor(rgb, dtype=engine.dtype, device=engine.device).permute(2, 0, 1)[None] / 255
            paint, masked = prepare_inpaint_condition(pixels, layout.known_mask, engine.encode)
            engine._active_inpaint = network, paint, masked
            started = perf_counter()
            initial, proof = harmonic_fill(rgb, known)
            proof["harmonic_seconds"] = perf_counter() - started
            started = perf_counter()
            diagnostics = {"enabled": False, "prior": "pure_harmonic_rgb"}
            if candidate["step2_method"] == "a7":
                initial, diagnostics = _halo_u1_prior(
                    initial, layout, prepared.image, candidate["texture_sigma_px_at_scale_1"],
                )
            proof["texture_initialization_seconds"] = perf_counter() - started
            engine.initial_caps[layout.face] = initial
            pixels = torch.as_tensor(initial, device=engine.device).permute(2, 0, 1)[None]
            start, timesteps = sdedit_schedule(scheduler, int(engine.config["steps"]),
                                               candidate["strength"], engine.device)
            latent, _ = sdedit_latents(scheduler, engine.encode(pixels), timesteps[0], generator)
            guidance = (texture_guidance(engine, layout, prepared.frozen_latent, gamma,
                                         engine.config["joint_cap"]["guidance"]) if gamma else None)
            latent, steps = denoise_blended(engine, latent, timesteps, text, pooled,
                                            size=(layout.width_px, layout.height_px), start_index=start,
                                            epsilon_transform=guidance)
            final = cap_at_original_scale(layout, engine._rgb(latent))
            return final, {**proof, **steps, "strength": candidate["strength"],
                           "texture_injection": diagnostics, "mode": "inpaint_sdedit",
                           "known_latents": int(layout.known_mask.sum()), "noise_draws": 1,
                           "closing_feather_latents": 0,
                           "guidance": guidance.evidence() if guidance is not None else None}
    finally:
        engine._active_inpaint = None


def _style_bank(network, prepared, device, dtype):
    expected = {(name, role) for name, layer in network.named_modules()
                if isinstance(layer, Attention) and not layer.is_cross_attention
                for role in ("key", "value")}
    bank = prepared.style_bank
    if not bank or set(bank) != expected:
        raise ValueError("A6 requires the last-step R0 K/V reference for every shared self-attention layer")
    return {slot: value.to(device=device, dtype=dtype) for slot, value in bank.items()}


class _Step2RoutedCaps(CapRouteEngine):
    """Extend the frozen per-cap route while leaving K5's SEGA overrides outermost."""

    def generate_caps(self, brief, prepared, candidate):
        method = candidate["step2_method"]
        if method not in ("a6", "a7"):
            return super().generate_caps(brief, prepared, candidate)
        # The Task 33 guard forbids these two scheduled ablations. Its parent
        # still assembles caps with the proper shared-ring or halo geometry.
        self._cap_route_ring = cap_route_ring_faces(self, prepared, self._cap_route_physical)
        self._cap_route_prompts = {}
        try:
            atlas, details = PanelFixEngine.generate_caps(self, brief, prepared, candidate)
            if set(self._cap_route_prompts) != {"T", "Btm"}:
                raise RuntimeError("The Step 2 sampler must record both cap routes")
            return atlas, {**details, "cap_route_prompts": self._cap_route_prompts}
        finally:
            self._cap_route_ring = None
            self._cap_route_prompts = None

    def _cap_conditions(self, brief, layout, prompt_mode):
        evidence = margin_evidence(
            self._cap_route_ring, layout.original.edge_sources, self.config["cap_route"]["margin"],
        )
        plan = step2_cap_plan(brief, self.config, self._joint_candidate["step2_method"], evidence)
        positive, negative = plan["positive"], plan["negative"]
        tokens = joint_token_proof((self.pipe.tokenizer, self.pipe.tokenizer_2), positive, negative)
        p, n, pooled, neg_pooled = self.pipe.encode_prompt(
            prompt=[positive], negative_prompt=[negative], device=self.device, do_classifier_free_guidance=True,
        )
        self._cap_route_prompts[layout.face] = {**plan, "tokens": tokens}
        outer = float(self.config["capfix_prompts"].get("outer_fraction", 0.25))
        routing = RegionRouting(cap_region_ids(layout, prompt_mode, outer))
        return {0: torch.stack((n[0], p[0]))}, torch.stack((neg_pooled[0], pooled[0])), routing, [positive]

    def _candidate_cap(self, layout, prepared, generator, network, text, pooled, routing, candidate):
        method = candidate["step2_method"]
        if method in ("a7", "a8"):
            return _generate_initialization_ablation(
                self, layout, prepared, generator, network, text, pooled, routing, candidate,
                self._cap_route_prompts[layout.face]["gamma"],
            )
        if method == "a6":
            bank = _style_bank(network, prepared, self.device, self.dtype)
            original = replace(prepared, style_bank=None)
            with ring_style_attention(network, bank, capture=False):
                cap, proof = super()._candidate_cap(layout, original, generator, network, text, pooled,
                                                    routing, candidate)
            return cap, {**proof, "style_aligned": {"reference": "r0_last_ddim_step",
                                                    "shared_layers": len(bank) // 2}}
        return super()._candidate_cap(layout, prepared, generator, network, text, pooled, routing, candidate)


class Step2CapEngine(K2LockEngine, _Step2RoutedCaps):
    """Run K3 or a registered cap ablation on a read-only prepared ring."""

    def __init__(self, models_dir, geometry_dir, config, device="cuda", lut_path=None):
        super().__init__(models_dir, geometry_dir, step2_cap_config(config), device=device, lut_path=lut_path)

    @torch.inference_mode()
    def generate_caps(self, brief, prepared, candidate):
        method = candidate["step2_method"]
        if bool(prepared.style_bank) != (method == "a6"):
            raise ValueError("Only A6 consumes the frozen R0 attention reference")
        recipe = step2_cap_parameters(candidate, method)
        return super().generate_caps(brief, prepared, recipe)
