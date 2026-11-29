"""Run the frozen regional B2 sampler with K2's encoded text on each face."""

from hashlib import sha256

import torch

from ..e01b import stable_hash
from .sdxl import NEGATIVE, STYLE, prompt_for
from .v3 import REGIONAL_FACES, DieLineDiffV3
from .v3_joint_cap_prompts import joint_cap_negative
from .v3_panel_fix_engine import panel_cap_negative, panel_cap_prompt
from .v3_step2_prompt import step2_k1_negative_settings


ENCODED_REGIONS = ("global", *REGIONAL_FACES.values())
SIDE_FACES = ("F", "B", "L", "R")
CAP_FACES = ("T", "Btm")


def matched_prompt_plan(brief, cap_settings, *, dedup=False):
    """Keep the R0 side text, and use the same cap text as the K2 inpaint stage."""
    if type(dedup) is not bool:
        raise ValueError("The matched baseline needs an explicit DEV/TEST deduplication switch")
    settings, removed = step2_k1_negative_settings(brief, cap_settings) if dedup else (cap_settings, ())
    continuity = ", wraparound artwork" if brief["continuous"] else ""
    cap_positive = panel_cap_prompt(brief, settings)
    cap_negative = panel_cap_negative(settings) if settings["negative_additions"] else joint_cap_negative()
    positive = {
        "global": f"{STYLE}{continuity}, {brief['main_color']}",
        **{face: prompt_for(brief, face) for face in SIDE_FACES},
        **dict.fromkeys(CAP_FACES, cap_positive),
    }
    negative = {**dict.fromkeys(("global", *SIDE_FACES), NEGATIVE), **dict.fromkeys(CAP_FACES, cap_negative)}
    if positive["L"] != positive["R"] or negative["L"] != negative["R"]:
        raise ValueError("The frozen flat sampler shares the left and right text embeddings")
    text_hashes = {
        face: {"positive": sha256(text.encode("utf-8")).hexdigest(),
               "negative": sha256(negative[face].encode("utf-8")).hexdigest()}
        for face, text in positive.items()
    }
    plan = {"positive": positive, "negative": negative, "text_sha256": text_hashes,
            "encoded_regions": list(ENCODED_REGIONS), "deduplicated": list(removed)}
    return {**plan, "plan_sha256": stable_hash(plan)}


def matched_token_proof(tokenizers, plan):
    """Record the complete token input of each SDXL tokenizer by region and CFG branch."""
    if len(tokenizers) != 2:
        raise ValueError("The matched regional baseline requires both pinned SDXL tokenizers")
    regions = plan["encoded_regions"]
    positive = [plan["positive"][region] for region in regions]
    negative = [plan["negative"][region] for region in regions]
    proof = {}
    for index, tokenizer in enumerate(tokenizers, 1):
        ids = tokenizer([*positive, *negative], add_special_tokens=True, truncation=False)["input_ids"]
        if len(ids) != 2 * len(regions):
            raise ValueError("An SDXL tokenizer changed the regional text batch dimension")
        capacity = int(tokenizer.model_max_length)
        counts = {
            region: {"positive": len(ids[row]), "negative": len(ids[row + len(regions)])}
            for row, region in enumerate(regions)
        }
        proof[f"tokenizer_{index}"] = {
            "capacity": capacity,
            "counts": counts,
            "over_capacity": [{"region": region, "branch": branch}
                              for region, branches in counts.items() for branch, length in branches.items()
                              if length > capacity],
            "input_ids_sha256": stable_hash(ids),
        }
    return proof


class MatchedRegionalFlat(DieLineDiffV3):
    """Use the frozen B2 flat sampler with face-specific negative cross-attention."""

    last_matched_prompt = None

    def _conditions(self, brief):
        self.last_matched_prompt = None
        weight = float(self.config.get("regional_weight", 1.0))
        if not 0 <= weight <= 1:
            raise ValueError("regional_weight must be between 0 and 1")
        plan = matched_prompt_plan(brief, self.config["matched_cap_prompt"], dedup=self.config["matched_dedup"])
        regions = plan["encoded_regions"]
        positive_text = [plan["positive"][region] for region in regions]
        negative_text = [plan["negative"][region] for region in regions]
        pipe = self.pipe
        tokens = matched_token_proof((pipe.tokenizer, pipe.tokenizer_2), plan)
        positive, negative, pooled, negative_pooled = pipe.encode_prompt(
            prompt=positive_text, negative_prompt=negative_text, device=self.device,
            do_classifier_free_guidance=True,
        )
        contexts = {0: torch.stack((negative[0], positive[0]))}
        for index, label in enumerate(REGIONAL_FACES, 1):
            contexts[label] = torch.stack((negative[index], positive[0].lerp(positive[index], weight)))
        self.last_matched_prompt = {**plan, "encoded_positive": positive_text,
                                    "encoded_negative": negative_text, "tokens": tokens}
        return contexts, torch.stack((negative_pooled[0], pooled[0]))
