"""Preregistered Task 29 descriptive measurements on frozen v1 texture bands."""

import csv
import json
import math
from pathlib import Path
from statistics import fmean

import numpy as np

from .metrics import FACES, _oriented_strip
from .metrics.physical import (
    PIXELS_PER_MM,
    STRIPE_MM,
    STRIPE_REFERENCE_OFFSET_MM,
    PhysicalEvaluator,
    _stripe_side,
)
from .stripe_diag import _ratio as frozen_v1_ratio


METHODS = ("k2", "rk1", "rk1j", "b2", "b2_post", "b2_regional", "b3", "b4")
SEEDS = (42, 1234)
BRIEFS = tuple(f"E01-{index:03d}" for index in range(1, 11))
FOLDS = {
    "F-L": (("F", "left"), ("L", "right")),
    "F-R": (("F", "right"), ("R", "left")),
    "B-R": (("B", "left"), ("R", "right")),
    "F-T": (("F", "top"), ("T", "bottom")),
    "B-Btm": (("B", "bottom"), ("Btm", "top")),
}
FINITE = "finite"
INFINITE = "positive_infinity"
UNDEFINED = "undefined"


def v1_band_energies(face, edge):
    """Expose the literal float32 band reductions of frozen v1 on a physical face."""
    if face.ndim != 3 or face.shape[2] != 3 or face.dtype != np.uint8:
        raise ValueError("Stripe bands require a physical uint8 RGB face")
    width = round(STRIPE_MM * PIXELS_PER_MM)
    offset = round(STRIPE_REFERENCE_OFFSET_MM * PIXELS_PER_MM)
    strip = _oriented_strip(face, edge, offset + width).astype(np.float32) / 255
    if strip.shape[0] < 2 or strip.shape[1] < offset + width:
        raise ValueError("A crease face is too small for the frozen physical bands")
    near = float(np.square(np.diff(strip[:, :width], axis=0)).mean())
    reference = float(np.square(np.diff(strip[:, offset:offset + width], axis=0)).mean())
    # Keep the extraction separate from the frozen implementation and check parity.
    if frozen_v1_ratio(near, reference) != _stripe_side(face, edge):
        raise ValueError("Exported stripe energies do not reproduce the frozen v1 side")
    return near, reference


def describe_energies(near, reference):
    """Use natural log distance and strict underdensity without a denominator floor."""
    if not all(math.isfinite(v) and 0 <= v <= 1 for v in (near, reference)):
        raise ValueError("Frozen RGB band energies must be finite and lie in [0, 1]")
    if reference == 0:
        state = UNDEFINED if near == 0 else INFINITE
        return {"energy_ratio": None, "energy_ratio_state": state,
                "d": None, "d_state": state, "blurred": None if near == 0 else False}
    if near == 0:
        return {"energy_ratio": 0.0, "energy_ratio_state": FINITE,
                "d": None, "d_state": INFINITE, "blurred": True}
    ratio = near / reference
    return {"energy_ratio": ratio if math.isfinite(ratio) else None,
            "energy_ratio_state": FINITE if math.isfinite(ratio) else INFINITE,
            "d": abs(math.log(near) - math.log(reference)), "d_state": FINITE,
            "blurred": ratio < 0.5}


def _mean_distance(rows, value, state):
    observed = [row for row in rows if row[state] != UNDEFINED]
    if not observed:
        return None, UNDEFINED
    if any(row[state] == INFINITE for row in observed):
        return None, INFINITE
    return fmean(row[value] for row in observed), FINITE


def _topology(creases):
    actual = [frozenset((side["face"], side["edge"]) for side in (seam["a"], seam["b"]))
              for seam in creases]
    expected = {frozenset(sides) for sides in FOLDS.values()}
    if len(actual) != len(FOLDS) or set(actual) != expected:
        raise ValueError("Task 29 requires the five registered native folds exactly once")


def measure_faces(faces, creases):
    """Measure both sides of every registered native fold on the frozen physical grid."""
    _topology(creases)
    if set(faces) != set(FACES):
        raise ValueError("Both caps and all four side faces are required")
    sides = []
    for fold, pair in FOLDS.items():
        for flank, (face, edge) in zip(("a", "b"), pair, strict=True):
            near, reference = v1_band_energies(faces[face], edge)
            sides.append({"fold": fold, "flank": flank, "face": face, "edge": edge,
                          "near_energy": near, "reference_energy": reference,
                          "frozen_v1_side": frozen_v1_ratio(near, reference),
                          **describe_energies(near, reference)})
    valid = [row for row in sides if row["blurred"] is not None]
    mean_d, state = _mean_distance(sides, "d", "d_state")
    blurred = sum(row["blurred"] for row in valid)
    v1 = max(fmean(row["frozen_v1_side"] for row in sides if row["fold"] == fold) for fold in FOLDS)
    return {
        "mean_d": mean_d, "mean_d_state": state,
        "blurred_side_rate": blurred / len(valid) if valid else None,
        "n_sides": len(sides), "n_valid_sides": len(valid),
        "n_undefined_sides": len(sides) - len(valid),
        "n_infinite_sides": sum(row["d_state"] == INFINITE for row in sides),
        "n_blurred_sides": blurred, "frozen_v1": v1, "sides": sides,
    }


def measure_box(evaluator, atlas):
    """Use the original atlas shape and the exact physical face resampling in v1."""
    rgb = evaluator._native_atlas(atlas)
    return measure_faces(evaluator._physical_faces(rgb), evaluator.creases)


def summarize_boxes(boxes):
    """Average box means equally, with explicit extended-real/undefined states."""
    if not boxes:
        raise ValueError("No boxes to summarize")
    mean_d, state = _mean_distance(boxes, "mean_d", "mean_d_state")
    blur = [box["blurred_side_rate"] for box in boxes if box["blurred_side_rate"] is not None]
    return {
        "mean_d": mean_d, "mean_d_state": state,
        "mean_blurred_side_rate": fmean(blur) if blur else None,
        "n_boxes": len(boxes), "n_valid_boxes": len(blur),
        "n_undefined_boxes": len(boxes) - len(blur),
        "n_infinite_boxes": sum(box["mean_d_state"] == INFINITE for box in boxes),
        **{key: sum(row[key] for row in boxes) for key in (
            "n_sides", "n_valid_sides", "n_undefined_sides", "n_infinite_sides", "n_blurred_sides",
        )},
    }


def _selected_cases(groups_by_seed):
    if set(groups_by_seed) != set(SEEDS):
        raise ValueError("Task 29 descriptive evaluation needs exactly seeds 42 and 1234")
    for seed in SEEDS:
        groups = groups_by_seed[seed]
        if not set(METHODS) <= groups.keys():
            raise ValueError(f"Task 29 cohort methods missing at seed {seed}")
        for method in METHODS:
            entries = groups[method]
            ids = [job.atlas.brief["id"] for job, _ in entries]
            if sorted(ids) != list(BRIEFS):
                raise ValueError(f"{method}/{seed} needs exactly the ten DEV briefs")
            for job, variants in entries:
                if job.atlas.method != method or job.atlas.seed != seed:
                    raise ValueError("Diagnostic source disagrees with its method or seed")
                yield seed, method, job, variants


def _write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_diagnostics(groups_by_seed, output):
    """Export the independent DEV-only tables. Call only after definition freeze."""
    from .e01 import read_json
    from .e01b import file_hash
    from .e02 import score_input

    selected = tuple(_selected_cases(groups_by_seed))
    evaluators = {}
    boxes, sides = [], []
    for seed, method, job, variants in selected:
        identity = score_input(job)
        saved = read_json(job.score)
        if saved["input"] != identity or saved["variants"] != variants:
            raise ValueError(f"Diagnostic input is not the archived frozen score: {job.score}")
        atlas = job.atlas
        geometry = atlas.geometry
        if geometry not in evaluators:
            evaluators[geometry] = PhysicalEvaluator(geometry)
        result = measure_box(evaluators[geometry], atlas.path)
        for variant in ("raw", "preflight"):
            expected = variants[variant]["stripe_index"]
            if not math.isclose(result["frozen_v1"], expected, rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError(f"Recalculated frozen v1 differs for {atlas.identifier}/{variant}")
        if file_hash(atlas.path) != identity["atlas_sha256"]:
            raise ValueError("Diagnostic atlas changed during measurement")
        context = {"seed": seed, "method": method, "brief_id": atlas.brief["id"],
                   "raw_sha256": identity["atlas_sha256"], "score_sha256": file_hash(job.score),
                   "geometry_sha256": identity["geometry_sha256"]}
        sides.extend({**context, **row} for row in result.pop("sides"))
        boxes.append({**context, **result})
    summary = {
        str(seed): {method: summarize_boxes([box for box in boxes if box["seed"] == seed and box["method"] == method])
                    for method in METHODS}
        for seed in SEEDS
    }
    report = {
        "descriptive_only": True, "defined_after_baseline_observation": True,
        "definition_sha256": file_hash(Path(__file__)),
        "pixels_per_mm": PIXELS_PER_MM, "near_mm": [0, STRIPE_MM],
        "reference_mm": [STRIPE_REFERENCE_OFFSET_MM, STRIPE_REFERENCE_OFFSET_MM + STRIPE_MM],
        "denominator_floor": None, "blur_ratio_threshold": 0.5,
        "summary": summary, "boxes": boxes, "sides": sides,
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "two-sided-boxes.csv", boxes)
    _write_csv(output / "two-sided-sides.csv", sides)
    (output / "two-sided-diagnostics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    return report
