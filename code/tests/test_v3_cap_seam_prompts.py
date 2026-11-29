import numpy as np
import pytest

from dielinediff.methods.v3_cap_seam_prompts import (
    CONTINUATION, REMOVED_BACKGROUND_TERMS, cap_local_side_wordwise, cap_seam_text, margin_evidence,
)
from dielinediff.methods.v3_joint_cap_prompts import cap_local_side
from dielinediff.methods.v3_panel_fix_engine import panel_cap_negative


@pytest.mark.parametrize(("source", "expected"), (
    ("wildflower hillsides", "wildflower"),
    ("mountain pepperbush branches", "pepperbush branches"),
    ("autumn chestnut grove", "autumn chestnut"),
    ("continue a single panoramic composition of hillsides and mountains around the package",
     "local motifs from the adjacent artwork"),
))
def test_far_scene_removes_words_without_dropping_motifs(source, expected):
    assert cap_local_side_wordwise(source) == expected
    assert cap_local_side(source) == "local motifs from the adjacent artwork"


def test_margin_gate_only_replaces_registered_wording_and_background_clauses():
    brief = {"side_prompt": "mountain pepperbush branches", "main_color": "#42382b"}
    settings = {"style": "flat orthographic print artwork", "negative_additions": "frame, border, rectangle"}
    plain, negative = cap_seam_text(brief, settings, smooth_margin=False)
    gated, gated_negative = cap_seam_text(brief, settings, smooth_margin=True)
    assert "pepperbush branches" in plain
    assert gated == plain.replace("uniform detail density", CONTINUATION)
    assert negative == panel_cap_negative(settings)
    assert gated_negative == ", ".join(x for x in negative.split(", ") if x not in REMOVED_BACKGROUND_TERMS)
    assert gated_negative.endswith("blurry, frame, border, rectangle")


def test_tangential_margin_compares_equal_weight_edges_to_same_ring_interior():
    striped = np.tile((np.arange(80) % 2 * 255).astype(np.uint8)[None, :, None], (100, 1, 3))
    edges = {edge: (side, "top") for edge, side in zip(("top", "right", "bottom", "left"), "FBLR", strict=True)}
    faces = {side: striped.copy() for side in "FBLR"}
    settings = {"band_mm": 5.0, "threshold": 0.15}
    assert not margin_evidence(faces, edges, settings)["triggered"]
    for rgba in faces.values():
        rgba[:20] = 0
    proof = margin_evidence(faces, edges, settings)
    assert proof["rho_margin"] == 0 and proof["triggered"] and len(proof["edges"]) == 4
