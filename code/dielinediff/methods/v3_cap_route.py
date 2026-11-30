"""Route each cap by the texture energy at its four frozen ring edges."""

import numpy as np
import torch

from ..metrics.physical import PhysicalEvaluator
from .v3_attention import RegionRouting
from .v3_capfix import cap_region_ids
from .v3_cap_route_diagnostic import generate_s1b_cap
from .v3_cap_seam_prompts import (
    CONTINUATION,
    REMOVED_BACKGROUND_TERMS,
    cap_local_side_wordwise,
    cap_seam_text,
    margin_evidence,
)
from .v3_joint_cap_prompts import _FALLBACK_SIDE, J1_POSITIVE, joint_token_proof
from .v3_joint_cap_refine import generate_refined_cap
from .v3_panel_fix_engine import _LAYOUT, PanelFixEngine, panel_cap_negative, panel_cap_prompt


CANDIDATE_ROUTES = ("s3a", "s3b")
DIAGNOSTIC_ROUTES = ("k2_s10", "k2_s1b")
_EDGE_FUNCTION_WORDS = frozenset(("of", "on", "over", "in", "with", "the", "a", "an", "and"))


def cap_local_side_v2(text):
    """Strip runs of registered function words at the ends of v1 motif phrases."""
    details = []
    for phrase in cap_local_side_wordwise(text).split(", "):
        words = phrase.split()
        start, stop = 0, len(words)
        while start < stop and words[start].casefold() in _EDGE_FUNCTION_WORDS:
            start += 1
        while start < stop and words[stop - 1].casefold() in _EDGE_FUNCTION_WORDS:
            stop -= 1
        if start < stop:
            details.append(" ".join(words[start:stop]))
    return ", ".join(details) or _FALLBACK_SIDE


def _v2_panel_prompt(brief, settings):
    style = str(settings["style"]).strip()
    if not style or _LAYOUT.search(style):
        raise ValueError("The cap-route style must describe illustration only")
    product = brief.get("product_name_zh")
    side = brief["side_prompt"].replace(product, "") if product else brief["side_prompt"]
    motifs = [part for part in cap_local_side_v2(side).split(", ") if not _LAYOUT.search(part)]
    return J1_POSITIVE.format(style=style, side_prompt=", ".join(motifs) or _FALLBACK_SIDE,
                              main_color=brief["main_color"]).strip()


def cap_route_text(brief, settings, *, mode, smooth_margin):
    """Return the K2 text or the active cap-only intervention."""
    if mode == "k2_s10":
        return cap_seam_text(brief, settings, smooth_margin=False)
    positive = (_v2_panel_prompt(brief, settings) if mode == "s3a" and smooth_margin
                else panel_cap_prompt(brief, settings))
    negative = panel_cap_negative(settings)
    if smooth_margin:
        positive = positive.replace("uniform detail density", CONTINUATION, 1)
        negative = ", ".join(word for word in negative.split(", ") if word not in REMOVED_BACKGROUND_TERMS)
    return positive, negative


def cap_route_plan(brief, settings, *, mode, evidence, disable_margin_gate=False):
    """Record the gate decision and the exact text and guidance selected for one cap."""
    if mode not in (*CANDIDATE_ROUTES, *DIAGNOSTIC_ROUTES):
        raise ValueError(f"Unregistered cap route: {mode!r}")
    gated = mode in CANDIDATE_ROUTES and evidence["triggered"] and not disable_margin_gate
    positive, negative = cap_route_text(brief, settings, mode=mode, smooth_margin=gated)
    guidance = "off" if gated else "isotropic_edge_local" if mode == "k2_s1b" else "isotropic"
    return {**evidence, "mode": mode, "gate_applied": gated, "positive": positive, "negative": negative,
            "gamma": 0.0 if gated else 0.40, "guidance_mode": guidance}


def cap_route_ring_faces(engine, prepared, physical):
    """Extract R0 on the same 4 px/mm grid as the Task 32 gate."""
    atlas = engine.geometry.compose_atlas(
        engine.topology, engine.region_map, engine.bleed_owner, prepared.layout, prepared.image, {},
    )
    faces = physical._physical_faces(np.asarray(atlas))
    return {face: faces[face] for face in ("F", "B", "L", "R")}


class CapRouteEngine(PanelFixEngine):
    """Keep the K2 sampler and choose its text and guidance separately for each cap."""

    def __init__(self, models_dir, geometry_dir, config, device="cuda", lut_path=None):
        super().__init__(models_dir, geometry_dir, config, device=device, lut_path=lut_path)
        self._cap_route_physical = PhysicalEvaluator(geometry_dir)

    def generate_caps(self, brief, prepared, candidate):
        if (candidate["cap_route"] not in (*CANDIDATE_ROUTES, *DIAGNOSTIC_ROUTES)
                or not candidate["panel_prompt"] or not candidate["inpaint"] or not candidate["tight"]
                or candidate["repaint"] or candidate["aligned_attention"] or prepared.style_bank
                or candidate["prompt_mode"] != "plain" or candidate["guidance_gamma"] != 0.40
                or candidate["cap_scale"] != 2 or candidate.get("cap_backend", "inpaint") != "inpaint"):
            raise ValueError("Cap routing requires the registered two-cap K2 inpainting pipeline")
        self._cap_route_ring = cap_route_ring_faces(self, prepared, self._cap_route_physical)
        self._cap_route_prompts = {}
        try:
            image, details = super().generate_caps(brief, prepared, candidate)
            if set(self._cap_route_prompts) != {"T", "Btm"}:
                raise ValueError("Both caps require their own margin and text evidence")
            return image, {**details, "cap_route_prompts": self._cap_route_prompts}
        finally:
            self._cap_route_ring = None
            self._cap_route_prompts = None

    def _cap_conditions(self, brief, layout, prompt_mode):
        candidate = self._joint_candidate
        evidence = margin_evidence(self._cap_route_ring, layout.original.edge_sources,
                                   self.config["cap_route"]["margin"])
        plan = cap_route_plan(
            brief, self.config["panel_fix"]["cap_prompt"], mode=candidate["cap_route"], evidence=evidence,
            disable_margin_gate=candidate.get("disable_margin_gate", False),
        )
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
        plan = self._cap_route_prompts[layout.face]
        if plan["guidance_mode"] == "isotropic_edge_local":
            return generate_s1b_cap(self, layout, prepared, generator, network, text, pooled, routing, candidate)
        # Preserve the K2 DDIM loop when gamma is zero as well as when J3 is active.
        return generate_refined_cap(self, layout, prepared, generator, network, text, pooled, routing,
                                    {**candidate, "guidance_gamma": plan["gamma"]})
