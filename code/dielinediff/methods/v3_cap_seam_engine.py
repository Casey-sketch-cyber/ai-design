"""Run the same K2 cap sampler with the two one-shot Task 32 interventions."""

from contextlib import nullcontext
from time import perf_counter

import numpy as np
import torch

from ..metrics.physical import PhysicalEvaluator
from .v3_attention import RegionRouting
from .v3_capfix import cap_region_ids
from .v3_capfix_geometry import cap_at_original_scale
from .v3_capgeom_init import harmonic_fill, sdedit_latents, sdedit_schedule
from .v3_cap_seam_attention import cap_seam_attention
from .v3_cap_seam_direction import directional_texture_guidance
from .v3_cap_seam_prompts import cap_seam_text, margin_evidence
from .v3_circular import full_vae_canvas
from .v3_inpainting import prepare_inpaint_condition
from .v3_joint_cap_blend import denoise_blended
from .v3_joint_cap_prompts import joint_token_proof
from .v3_panel_fix_engine import PanelFixEngine
from .v3_ring_midscale_cap import inject_texture_at_scale


class CapSeamEngine(PanelFixEngine):
    """Preserve registered U1, G1 and K2 scheduling with new cap text and in-loop hooks."""

    def __init__(self, models_dir, geometry_dir, config, device="cuda", lut_path=None):
        super().__init__(models_dir, geometry_dir, config, device=device, lut_path=lut_path)
        self._physical = PhysicalEvaluator(geometry_dir)

    def generate_caps(self, brief, prepared, candidate):
        if (candidate["cap_seam"] not in ("s1", "s2") or not candidate["panel_prompt"]
                or not candidate["inpaint"] or not candidate["tight"] or candidate["repaint"]
                or candidate["aligned_attention"] or prepared.style_bank
                or candidate["guidance_gamma"] != 0.4 or candidate["cap_scale"] != 2):
            raise ValueError("Task 32 replaces only the registered K2 cap text and guidance hooks")
        atlas = self.geometry.compose_atlas(
            self.topology, self.region_map, self.bleed_owner, prepared.layout, prepared.image, {},
        )
        faces = self._physical._physical_faces(np.asarray(atlas))
        self._seam_ring_faces = {face: faces[face] for face in ("F", "B", "L", "R")}
        self._seam_prompts = {}
        try:
            image, details = super().generate_caps(brief, prepared, candidate)
            if set(self._seam_prompts) != {"T", "Btm"}:
                raise ValueError("Both physical caps require their own margin and text evidence")
            return image, {**details, "cap_seam_prompts": self._seam_prompts}
        finally:
            self._seam_ring_faces = None
            self._seam_prompts = None

    def _cap_conditions(self, brief, layout, prompt_mode):
        if prompt_mode != "plain":
            raise ValueError("Use the original K2 single-region cap encoding")
        evidence = margin_evidence(self._seam_ring_faces, layout.original.edge_sources,
                                   self.config["cap_seam"]["margin"])
        settings = self.config["panel_fix"]["cap_prompt"]
        positive, negative = cap_seam_text(brief, settings, smooth_margin=evidence["triggered"])
        tokens = joint_token_proof((self.pipe.tokenizer, self.pipe.tokenizer_2), positive, negative)
        p, n, pooled, neg_pooled = self.pipe.encode_prompt(
            prompt=[positive], negative_prompt=[negative], device=self.device, do_classifier_free_guidance=True,
        )
        self._seam_prompts[layout.face] = {**evidence, "positive": positive, "negative": negative, "tokens": tokens}
        outer = float(self.config["capfix_prompts"].get("outer_fraction", 0.25))
        routing = RegionRouting(cap_region_ids(layout, prompt_mode, outer))
        return {0: torch.stack((n[0], p[0]))}, torch.stack((neg_pooled[0], pooled[0])), routing, [positive]

    def _candidate_cap(self, layout, prepared, generator, network, text, pooled, routing, candidate):
        rgb = np.asarray(layout.read_frozen_ring_rgb(prepared.image)).copy()
        pixel_mask = layout.known_mask.repeat(8, 0).repeat(8, 1)
        schedule = self.pipe.scheduler
        try:
            with full_vae_canvas(self.pipe.vae), routing:
                pixels = torch.as_tensor(rgb, dtype=self.dtype, device=self.device).permute(2, 0, 1)[None] / 255
                paint, masked = prepare_inpaint_condition(pixels, layout.known_mask, self.encode)
                self._active_inpaint = network, paint, masked
                started = perf_counter()
                harmonic, proof = harmonic_fill(rgb, pixel_mask)
                proof["harmonic_seconds"] = perf_counter() - started
                started = perf_counter()
                initial, initial_proof = inject_texture_at_scale(
                    harmonic, rgb, layout, sigma_px_at_scale_1=candidate["texture_sigma_px_at_scale_1"],
                )
                proof["texture_initialization_seconds"] = perf_counter() - started
                self.initial_caps[layout.face] = initial
                pixels = torch.as_tensor(initial, device=self.device).permute(2, 0, 1)[None]
                start, timesteps = sdedit_schedule(schedule, int(self.config["steps"]),
                                                   candidate["strength"], self.device)
                latent, _ = sdedit_latents(schedule, self.encode(pixels), timesteps[0], generator)
                guidance = directional_texture_guidance(
                    self, layout, prepared.frozen_latent, candidate["guidance_gamma"],
                    self.config["joint_cap"]["guidance"],
                )
                use_attention = candidate["cap_seam"] == "s2"
                context = cap_seam_attention(network, layout, self.topology["box_mm"]) if use_attention else nullcontext()

                def before_step(index, timestep, current):
                    attention.step = index - start + 1
                    return current

                with context as attention:
                    latent, steps = denoise_blended(
                        self, latent, timesteps, text, pooled, size=(layout.width_px, layout.height_px),
                        start_index=start, before_step=before_step if use_attention else None,
                        epsilon_transform=guidance,
                    )
                final = cap_at_original_scale(layout, self._rgb(latent))
                return final, {
                    **proof, **steps, "strength": candidate["strength"], "texture_injection": initial_proof,
                    "mode": "inpaint_sdedit", "known_latents": int(layout.known_mask.sum()), "noise_draws": 1,
                    "closing_feather_latents": 0, "guidance": guidance.evidence(),
                    "boundary_attention": attention.evidence() if use_attention else None,
                }
        finally:
            self._active_inpaint = None
