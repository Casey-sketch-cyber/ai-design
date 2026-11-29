"""Registered Step 2 K1 negative-term exclusion, invoked only after phase 0."""

import re

K1_TERMS = (
    "frame", "border", "panel", "inset picture", "card", "label",
    "collage", "patchwork", "split layout", "rectangle",
)
BRIEF_POSITIVES = ("front_prompt", "side_prompt", "top_prompt")


def step2_k1_negative_settings(brief, settings):
    """Return cap prompt settings and the removed terms in their registered order."""
    additions = ", ".join(K1_TERMS)
    if settings["negative_additions"] != additions:
        raise ValueError("The registered K1 negative list changed")
    positives = tuple(brief[field] for field in BRIEF_POSITIVES)
    removed = tuple(
        term for term in K1_TERMS
        if any(re.search(rf"\b{re.escape(term)}\b", text, flags=re.IGNORECASE) for text in positives)
    )
    if not removed:
        return settings, removed
    kept = [term for term in K1_TERMS if term not in removed]
    return {**settings, "negative_additions": ", ".join(kept)}, removed
