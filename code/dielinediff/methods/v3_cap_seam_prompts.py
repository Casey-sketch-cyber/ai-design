"""Preserve local motifs and adapt cap text to a physically smooth R0 border."""

import re

import numpy as np

from ..metrics import _oriented_strip
from ..metrics.physical import PIXELS_PER_MM
from .v3_joint_cap_prompts import (
    _FALLBACK_SIDE, _FAR_SCENE, _SIDE_PREFIX, _SIDE_SUFFIX, J1_POSITIVE,
)
from .v3_panel_fix_engine import _LAYOUT, panel_cap_negative


CONTINUATION = "continue the adjacent border tone and subtle local texture seamlessly across the surface"
REMOVED_BACKGROUND_TERMS = ("plain background", "empty area", "blank space")


def cap_local_side_wordwise(text):
    """Remove the matched scenery words and preserve the rest of each phrase."""
    unwrapped = _SIDE_SUFFIX.sub("", _SIDE_PREFIX.sub("", text.strip()))
    phrases = re.split(r",\s*|\s+and\s+", unwrapped)
    details = [" ".join(_FAR_SCENE.sub(" ", phrase).split()) for phrase in phrases]
    return ", ".join(detail for detail in details if detail) or _FALLBACK_SIDE


def cap_seam_text(brief, settings, *, smooth_margin):
    """Change the registered K2 text only at the motif filter and margin gate."""
    style = settings["style"].strip()
    if not style or _LAYOUT.search(style):
        raise ValueError("Task 32 requires the registered illustration-only K1 style")
    product = brief.get("product_name_zh")
    side = brief["side_prompt"].replace(product, "") if product else brief["side_prompt"]
    local = cap_local_side_wordwise(side)
    motifs = [phrase for phrase in local.split(", ") if not _LAYOUT.search(phrase)]
    positive = J1_POSITIVE.format(style=style, side_prompt=", ".join(motifs) or _FALLBACK_SIDE,
                                  main_color=brief["main_color"]).strip()
    negative = panel_cap_negative(settings)
    if smooth_margin:
        positive = positive.replace("uniform detail density", CONTINUATION, 1)
        negative = ", ".join(word for word in negative.split(", ") if word not in REMOVED_BACKGROUND_TERMS)
    return positive, negative


def _tangent_squares(values, *, axis):
    return np.square(np.diff(values.astype(np.float32) / 255, axis=axis))


def margin_evidence(ring_faces, edge_sources, options):
    """Compare four cap-adjacent near-edge bands to the interior of the same frozen ring."""
    width = round(options["band_mm"] * PIXELS_PER_MM)
    threshold = options["threshold"]
    if width != 20 or threshold != 0.15:
        raise ValueError("Task 32 uses only the registered 0–5 mm bands and 0.15 ratio")
    pixels = []
    for face in ring_faces.values():
        interior = face[width:-width, width:-width]
        if min(interior.shape[:2]) < 2:
            raise ValueError("The physical side interior must extend beyond the border band")
        pixels.append(_tangent_squares(interior, axis=1))
    ring_energy = float(sum(squares.sum(dtype=np.float64) for squares in pixels) / sum(x.size for x in pixels))
    edges = {}
    for cap_edge, (side, side_edge, *_) in edge_sources.items():
        strip = _oriented_strip(ring_faces[side], side_edge, width)
        squared = _tangent_squares(strip, axis=0)
        edges[cap_edge] = {"ring_face": side, "ring_edge": side_edge, "energy": float(squared.mean())}
    if len(edges) != 4:
        raise ValueError("Task 32 requires all four frozen ring edges of the cap")
    edge_energy = sum(record["energy"] for record in edges.values()) / len(edges)
    ratio = edge_energy / ring_energy if ring_energy else (None if edge_energy else 0.0)
    return {
        "rho_margin": ratio, "zero_ring_energy": ring_energy == 0, "triggered": ratio is not None and ratio < threshold,
        "threshold": threshold, "band_mm": [0.0, 5.0], "pixels_per_mm": PIXELS_PER_MM,
        "edge_energy": edge_energy, "ring_interior_energy": ring_energy, "edges": edges,
        "ring_interior_exclusion_mm": 5.0,
    }
