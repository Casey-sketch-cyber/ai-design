"""Early, masked SEGA panel repulsion on the frozen K2 cap sampler."""

from dataclasses import dataclass, field

import numpy as np
import torch

from .v3_inpainting import predict_inpaint
from .v3_joint_cap_prompts import joint_token_proof
from .v3_panel_fix_engine import PanelFixEngine


PANEL_CONCEPT = "rectangular inset panel, framed box, collage patch, straight vertical or horizontal border, card"
PANEL_STEPS = (4, 6, 8, 10)
PANEL_QUANTILE = 0.95
PANEL_MARGIN_MM = 3.0
PANEL_FEATHER_MM = 2.0


def panel_soft_mask(layout, box_mm):
    """Feather in physical cap coordinates and leave all known cells at zero."""
    x0, y0, x1, y1 = layout.center_rect
    h, w = y1 - y0, x1 - x0
    height, width = layout.latent_shape
    known = np.asarray(layout.known_mask, dtype=bool)
    length, depth = float(box_mm["length"]), float(box_mm["width"])
    if (not 0 <= x0 < x1 <= width or not 0 <= y0 < y1 <= height
            or known.shape != (height, width) or not np.isfinite((length, depth)).all()
            or min(length, depth) <= 2 * PANEL_MARGIN_MM or known[y0:y1, x0:x1].any()):
        raise ValueError("Panel guidance needs a physical cap core disjoint from known cells")
    x = (np.minimum(np.arange(w), np.arange(w)[::-1]) + 0.5) * (length / w)
    y = (np.minimum(np.arange(h), np.arange(h)[::-1]) + 0.5) * (depth / h)
    distance = np.minimum(y[:, None], x[None, :])
    progress = np.clip((distance - PANEL_MARGIN_MM) / PANEL_FEATHER_MM, 0, 1)
    alpha = np.zeros((height, width), dtype=np.float32)
    alpha[y0:y1, x0:x1] = progress * progress * (3 - 2 * progress)
    return alpha


def panel_repulsion(guided, reference, concept, mask, weight):
    """Apply SEGA's signed, channelwise spatial-quantile direction with a soft mask."""
    direction = concept.float() - reference.float()
    magnitude = direction.abs()
    threshold = torch.quantile(magnitude.flatten(-2), PANEL_QUANTILE, dim=-1)
    direction = torch.where(magnitude >= threshold[..., None, None], direction, 0)
    update = (weight * mask) * direction
    result = (guided.float() - update).to(guided.dtype)
    stats = torch.stack((threshold.flatten(), update.count_nonzero(dim=(-2, -1)).flatten()))
    return result, stats


@dataclass
class _Run:
    weight: float
    concept: torch.Tensor
    pooled: torch.Tensor
    tokens: dict
    contexts: dict | None = None


@dataclass
class _Cap:
    mask: torch.Tensor
    prediction_count: int = 0
    applied: list = field(default_factory=list)


class K2LockEngine(PanelFixEngine):
    """Reuse K2 through the existing cap path and add one concept branch at four steps."""

    _k5_run = None
    _k5_cap = None
    _k5_concept_cache = None

    def _concept(self):
        if self._k5_concept_cache is None:
            tokenizers = self.pipe.tokenizer, self.pipe.tokenizer_2
            tokens = joint_token_proof(tokenizers, PANEL_CONCEPT, "")
            positive, _, pooled, _ = self.pipe.encode_prompt(
                prompt=[PANEL_CONCEPT], device=self.device, do_classifier_free_guidance=False,
            )
            self._k5_concept_cache = positive, pooled, tokens
        return self._k5_concept_cache

    @torch.inference_mode()
    def generate_caps(self, brief, prepared, candidate):
        weight = float(candidate.get("w_panel", 0))
        if weight == 0:
            return super().generate_caps(brief, prepared, candidate)
        if (weight not in (3, 5) or candidate.get("guidance_gamma") != 0.40
                or not candidate.get("panel_prompt") or candidate.get("prompt_mode") != "plain"
                or not candidate.get("tight") or not candidate.get("inpaint")
                or candidate.get("cap_backend", "inpaint") != "inpaint"
                or candidate.get("strength") != 0.85):
            raise ValueError("K5 requires the registered K2 configuration and a panel weight of 3 or 5")
        if self._k5_run is not None:
            raise RuntimeError("Panel repulsion is already active")
        positive, pooled, tokens = self._concept()
        self._k5_run = _Run(weight, positive, pooled, tokens)
        try:
            atlas, details = super().generate_caps(brief, prepared, candidate)
            details["sega"] = {
                "w_panel": weight, "concept_prompt": PANEL_CONCEPT, "concept_tokens": tokens,
                "executed_steps_one_based": list(PANEL_STEPS), "quantile": PANEL_QUANTILE,
                "margin_mm": PANEL_MARGIN_MM, "feather_mm": PANEL_FEATHER_MM,
                "reference": "existing_k2_cfg_negative_branch",
                "order": "cfg_and_sega_then_k2_j3_then_lut_and_ddim",
                "extra_concept_predictions_per_box": sum(
                    len(cap["sdedit"]["sega"]["steps"]) for cap in details["caps"].values()
                ),
            }
            return atlas, details
        finally:
            self._k5_run = None

    def _cap_conditions(self, brief, layout, prompt_mode):
        result = super()._cap_conditions(brief, layout, prompt_mode)
        if self._k5_run is not None:
            contexts, _, router, _ = result
            if set(contexts) != {0} or np.any(router.labels != 0):
                raise ValueError("Panel repulsion requires K2's single cross-attention region")
            self._k5_run.contexts = contexts
        return result

    def _candidate_cap(self, layout, prepared, generator, network, text, pooled, routing, candidate):
        run = self._k5_run
        if run is None:
            return super()._candidate_cap(layout, prepared, generator, network, text, pooled, routing, candidate)
        if run.contexts is None or run.contexts[0] is not text or self._k5_cap is not None:
            raise RuntimeError("Panel repulsion lost its K2 cross-attention route")
        alpha = panel_soft_mask(layout, self.topology["box_mm"])
        state = _Cap(torch.as_tensor(alpha, device=self.device))
        self._k5_cap = state
        try:
            final, evidence = super()._candidate_cap(
                layout, prepared, generator, network, text, pooled, routing, candidate,
            )
            steps = [step for step, _ in state.applied]
            if steps != list(PANEL_STEPS) or state.prediction_count != evidence["executed_steps"]:
                raise RuntimeError("Panel repulsion did not follow the registered executed DDIM steps")
            records = torch.stack([stat for _, stat in state.applied]).cpu().tolist()
            evidence["sega"] = {
                "steps": steps,
                "executed_predictions": state.prediction_count,
                "fused_batch_size_on_selected_steps": 3,
                "soft_mask_cells": int(np.count_nonzero(alpha)),
                "steps_by_channel": [
                    {"step_one_based": step, "abs_residual_threshold": threshold,
                     "nonzero_delta_cells": [int(n) for n in count]}
                    for step, (threshold, count) in zip(steps, records, strict=True)
                ],
            }
            return final, evidence
        finally:
            self._k5_cap = None
            run.contexts = None

    def _predict(self, latent, timestep, text, condition, control):
        state = self._k5_cap
        if state is None:
            return super()._predict(latent, timestep, text, condition, control)
        state.prediction_count += 1
        step = state.prediction_count
        if step not in PANEL_STEPS:
            return super()._predict(latent, timestep, text, condition, control)
        run = self._k5_run
        if self._active_inpaint is None or control is not None or run.contexts[0] is not text:
            raise RuntimeError("Panel repulsion needs the same K2 nine-channel inpainting step")

        network, paint_mask, masked = self._active_inpaint
        scheduler = self.pipe.scheduler
        scaled = scheduler.scale_model_input(latent.expand(3, -1, -1, -1), timestep)
        models_text = torch.cat((text, run.concept))
        models_condition = {
            "text_embeds": torch.cat((condition["text_embeds"], run.pooled)),
            "time_ids": torch.cat((condition["time_ids"], condition["time_ids"][:1])),
        }
        # The installed regional processor holds this same dictionary. Expand
        # its one region only for the fused CFG/SEGA call, then restore it.
        run.contexts[0] = models_text
        try:
            predicted = predict_inpaint(network, scaled, timestep, models_text, models_condition, paint_mask, masked)
        finally:
            run.contexts[0] = text
        reference, positive, concept = predicted.chunk(3)
        guided = reference + self.config["guidance"] * (positive - reference)
        epsilon, stats = panel_repulsion(guided, reference, concept, state.mask, run.weight)
        state.applied.append((step, stats))
        return epsilon
