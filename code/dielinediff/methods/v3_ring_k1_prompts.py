"""Use the same layout-free regional prompts on an RK1 ring and its flat control."""

import re

from ..e01b import stable_hash
from .sdxl import NEGATIVE, STYLE, prompt_for
from .v3 import REGIONAL_FACES


RING_K1_STYLE = "flat orthographic print artwork, evenly lit, edge-to-edge illustration"
PANEL_TERMS = (
    "frame", "border", "panel", "inset picture", "card", "label",
    "collage", "patchwork", "split layout", "rectangle",
)
FACE_IDS = ("F", "B", "L", "R", "T", "Btm")
ENCODED_REGIONS = ("global", *REGIONAL_FACES.values())
_MARGIN = ", centered graphic elements with clear margins, "
_BACK_LAYOUT = ", calm background for an information panel"
_BACK_CONTINUATION = ", calm continuous background"


def _continuity(brief):
    return ", wraparound artwork" if brief["continuous"] else ""


def _old_positive(brief):
    return {"global": f"{STYLE}{_continuity(brief)}, {brief['main_color']}",
            **{face: prompt_for(brief, face) for face in FACE_IDS}}


def _rewrite_positive(brief, face, original):
    if face == "global":
        return f"{RING_K1_STYLE}{_continuity(brief)}, {brief['main_color']}"
    heading = f"{STYLE}{_continuity(brief)}{_MARGIN}"
    if not original.startswith(heading):
        raise ValueError(f"The original regional style and margin contract changed on {face}")
    body = original[len(heading):]
    if face == "B":
        ending = f"{_BACK_LAYOUT}, color accent {brief['main_color']}"
        if not body.endswith(ending):
            raise ValueError("The original back-panel suffix contract changed")
        body = f"{body[:-len(ending)]}{_BACK_CONTINUATION}, color accent {brief['main_color']}"
    return f"{RING_K1_STYLE}{_continuity(brief)}, {body}"


def panel_terms_in_positive(positive_texts):
    """Match candidate negative terms as whole words or phrases across all positives."""
    texts = tuple(positive_texts)
    return tuple(term for term in PANEL_TERMS if any(
        re.search(rf"\b{re.escape(term)}\b", prompt, flags=re.IGNORECASE) for prompt in texts
    ))


def ring_k1_prompt_plan(brief):
    """Preserve every brief-specific description while changing only the shared template."""
    original = _old_positive(brief)
    positive = {face: _rewrite_positive(brief, face, text) for face, text in original.items()}
    if positive["L"] != positive["R"]:
        raise ValueError("The inherited regional routing requires a shared L/R context")
    excluded = panel_terms_in_positive(positive.values())
    negative = ", ".join((NEGATIVE, *(term for term in PANEL_TERMS if term not in excluded)))
    return {"positive": positive, "negative": negative, "deduplicated": list(excluded),
            "encoded_regions": list(ENCODED_REGIONS)}


def prompt_token_proof(tokenizers, plan):
    """Record both complete CLIP inputs, including region order and any truncation."""
    if len(tokenizers) != 2:
        raise ValueError("RK1 requires both pinned SDXL tokenizers")
    regions = plan["encoded_regions"]
    positives = [plan["positive"][face] for face in regions]
    result = {}
    for index, tokenizer in enumerate(tokenizers, 1):
        ids = tokenizer([*positives, plan["negative"]], add_special_tokens=True,
                        truncation=False)["input_ids"]
        capacity = int(tokenizer.model_max_length)
        if len(ids) != len(regions) + 1:
            raise ValueError("An SDXL tokenizer changed the regional batch dimension")
        counts = dict(zip((*regions, "negative"), map(len, ids), strict=True))
        result[f"tokenizer_{index}"] = {
            "capacity": capacity, "counts": counts,
            "over_capacity": [name for name, count in counts.items() if count > capacity],
            "input_ids_sha256": stable_hash(ids),
        }
    return result


class RingK1PromptMixin:
    """Reuse the frozen embedding blend, overriding only its input text arguments."""

    def _conditions(self, brief):
        pipe = self.pipe
        encoder = pipe.encode_prompt
        local_override = "encode_prompt" in vars(pipe)
        plan = ring_k1_prompt_plan(brief)
        original = _old_positive(brief)
        encoded = False

        def substitute(*args, **kwargs):
            nonlocal encoded
            regions = plan["encoded_regions"]
            if encoded or kwargs.get("prompt") != [original[face] for face in regions] or (
                    kwargs.get("negative_prompt") != [NEGATIVE] * len(regions)):
                raise ValueError("Frozen E02 regional conditioning did not use the registered prompt contract")
            encoded = True
            kwargs["prompt"] = [plan["positive"][face] for face in regions]
            kwargs["negative_prompt"] = [plan["negative"]] * len(regions)
            return encoder(*args, **kwargs)

        pipe.encode_prompt = substitute
        try:
            contexts = super()._conditions(brief)
        finally:
            if local_override:
                pipe.encode_prompt = encoder
            else:
                del pipe.encode_prompt
        if not encoded:
            raise RuntimeError("Regional conditioning did not reach the original SDXL encoder")
        self.last_ring_k1_prompt = {**plan, "plan_sha256": stable_hash(plan),
                                    "tokens": prompt_token_proof((pipe.tokenizer, pipe.tokenizer_2), plan)}
        return contexts

