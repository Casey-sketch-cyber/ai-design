"""The Task 49 development decision and its conditional follow-up checks."""

from itertools import product
from math import sqrt
from pathlib import Path
from statistics import fmean, median

import numpy as np
from skimage.color import rgb2lab

from . import e02_ring_ladder_stats as ladder
from .e01b import file_hash
from .e02_ring_ladder_cap_monitor import COHORTS
from .e02_ring_ladder_report import BANDS
from .e02_unifold_v2_mechanism import SIDES, _physical_inside, _sigma
from .metrics.physical import PhysicalEvaluator


SIMPLICITY_ORDER = (
    "L1_c50_p30", "L1_r35_75_p40", "L1_r35_100_p50", "L1_r75_vonly",
    "L3_c50_e25", "L3_c50_e35", "L3_r75_e25", "L3_r75_e50",
)
REFERENCES = ("full", "c1a", ladder.MATCHED_BASELINE)
ROSTER = tuple(product(ladder.BRIEFS, ladder.SEEDS))
FACE_AXES = tuple(dict.fromkeys((face, axis) for (face, _), (_, axis) in SIDES.items()))


def _rgb_faces(evaluator, path, expected):
    if file_hash(path) != expected:
        raise ValueError(f"Task 49 preflight atlas differs from its measurement ledger: {path}")
    faces = evaluator._physical_faces(evaluator._native_atlas(path))
    return {face: faces[face].astype(np.float32) / 255.0 for face in ladder.RING_FACES}


def _regions(rgb):
    inside = {face: _physical_inside(face, image.shape[:2]) for face, image in rgb.items()}
    masks = {}
    for face, axis in FACE_AXES:
        sigma = _sigma(rgb[face], axis)
        interior = inside[face]
        target = np.median(sigma[interior])
        masks[face, axis] = interior & (sigma >= target), interior & (sigma < 0.90 * target)
    height, width = inside["B"].shape
    y = (np.arange(height)[:, None] + 0.5) / height
    x = (np.arange(width)[None, :] + 0.5) / width
    quiet = (y >= 0.10) & (y <= 0.90) & (x >= 0.20) & (x <= 0.80)
    return inside, masks, quiet


def _link_squares(image, mask, axis):
    links = mask[1:] & mask[:-1] if axis == 0 else mask[:, 1:] & mask[:, :-1]
    return np.square(np.diff(image, axis=axis)[links])


def _mean_energy(squares):
    count = sum(values.size for values in squares)
    return sum(float(values.sum(dtype=np.float64)) for values in squares) / count if count else 0.0


def _texture(rgb, regions):
    inside, masks, quiet = regions
    lab = {face: rgb2lab(image) for face, image in rgb.items()}
    high = [_link_squares(rgb[face], non_valley, axis)
            for (face, axis), (non_valley, _) in masks.items()]
    low = [_link_squares(lab[face], valley, axis)
           for (face, axis), (_, valley) in masks.items()]
    quiet_squares = [_link_squares(rgb["B"], quiet, axis) for axis in (0, 1)]
    return {
        "non_valley_rms": sqrt(_mean_energy(high)),
        "valley_l_energy": _mean_energy([values[:, :1] for values in low]),
        "valley_ab_energy": _mean_energy([values[:, 1:] for values in low]),
        "interior_l_mean": sum(float(image[..., 0][inside[face]].sum(dtype=np.float64))
                               for face, image in lab.items()) / (100 * sum(mask.sum() for mask in inside.values())),
        "back_center_energy": _mean_energy(quiet_squares),
    }


def _gain(after, before):
    if before > 0.0:
        return (after - before) / before
    return 0.0 if after == 0.0 else None


def _texture_rows(batches, indexed, c1a_root):
    jobs = {}
    for name, batch in batches.items():
        slots = {(job.atlas.brief["id"], job.atlas.seed): job for job in batch.jobs}
        if (batch.scope != "test" or batch.recipe.name != name
                or len(batch.jobs) != len(ROSTER) or slots.keys() != set(ROSTER)):
            raise ValueError(f"Expected the complete registered development atlas batch for {name}")
        jobs[name] = slots
    evaluator = PhysicalEvaluator(next(iter(batches.values())).geometry)
    reference = indexed["c1a"]
    for brief, seed in ROSTER:
        case = brief, seed
        path = c1a_root / "evaluation" / f"{brief}-{seed}.preflight.png"
        source = _rgb_faces(evaluator, path, reference[case]["preflight_sha256"])
        regions = _regions(source)
        baseline = _texture(source, regions)
        for name, slots in jobs.items():
            path = slots[case].preflight
            rgb = _rgb_faces(evaluator, path, indexed[name.lower()][case]["preflight_sha256"])
            candidate = _texture(rgb, regions)
            yield {
                "cohort": "test", "method": name, "brief_id": brief, "seed": seed,
                **{f"c1a_{key}": value for key, value in baseline.items()},
                **candidate,
                "non_valley_rms_gain": _gain(candidate["non_valley_rms"], baseline["non_valley_rms"]),
                "back_center_energy_gain": _gain(candidate["back_center_energy"], baseline["back_center_energy"]),
                "interior_l_abs_drift": abs(candidate["interior_l_mean"] - baseline["interior_l_mean"]),
            }


def _band_means(rows, methods):
    means = {}
    for band in BANDS:
        index = ladder._index((row for row in rows if row["band"] == band), ladder.BRIEFS, ladder.SEEDS)
        for method in methods:
            scores = ladder._require(index, method.lower(), ladder.BRIEFS, ladder.SEEDS)
            values = ladder._matrix(scores, "stripe_index", ladder.BRIEFS, ladder.SEEDS)
            means.setdefault(method, {})[band] = float(values.mean(axis=1).mean())
    return means


def _median_gain(rows, field):
    values = [row[field] for row in rows]
    return median(values) if all(value is not None for value in values) else None


def _texture_summary(rows):
    def energy_gain(field):
        return _gain(fmean(row[field] for row in rows), fmean(row[f"c1a_{field}"] for row in rows))

    l_gain = energy_gain("valley_l_energy")
    ab_gain = energy_gain("valley_ab_energy")
    ratio = None
    if l_gain is not None and ab_gain is not None:
        # Only positive increases can indicate chromatic over-amplification.
        if ab_gain <= 0.0:
            ratio = 0.0
        elif l_gain > 0.0:
            ratio = ab_gain / l_gain
    return {
        "non_valley_rms_median_gain": _median_gain(rows, "non_valley_rms_gain"),
        "valley_l_energy_gain": l_gain,
        "valley_ab_energy_gain": ab_gain,
        "valley_color_light_gain_ratio": ratio,
        "interior_l_mean_abs_drift": fmean(row["interior_l_abs_drift"] for row in rows),
        "back_center_energy_median_gain": _median_gain(rows, "back_center_energy_gain"),
    }


def _ring_floor(ring):
    p50 = ladder._p(ring, "p50")
    return p50 is not None and p50 >= 0.90


def _update_development_gate(gate, values, bands, reference_bands, v1_p):
    stripe = gate["stripe"]
    high = stripe["bca_95"]["high"]
    # Task 49 preregisters these two numeric bounds explicitly.
    stripe_checks = gate["checks"]["stripe"]
    stripe_checks.pop("mean_at_most_1.10_matched")
    stripe_checks.pop("bca_high_at_most_1.20_matched")
    stripe_checks.update({
        "mean_at_most_1.2308": stripe["mean"] <= 1.2308,
        "bca_high_at_most_1.3427": high is not None and high <= 1.3427,
    })
    ring = gate["sides"]["ring"]
    values["ring_p50"] = ring["p50"]
    new_checks = {
        **{f"band_{band}_strictly_below_c1a": bands[band] < reference_bands[band] for band in BANDS},
        "non_valley_rms_median_gain_at_most_10pct":
            ladder._within(values["non_valley_rms_median_gain"], -1.0, 0.10),
        "valley_color_light_gain_ratio_at_most_1.50":
            ladder._within(values["valley_color_light_gain_ratio"], 0.0, 1.50),
        "interior_l_mean_abs_drift_at_most_2_over_255": values["interior_l_mean_abs_drift"] <= 2 / 255,
        "back_center_energy_median_gain_within_5pct":
            ladder._within(values["back_center_energy_median_gain"], -0.05, 0.05),
        "ring_p50_at_least_0.90": _ring_floor(ring),
    }
    gate["checks"]["route_b2"] = new_checks
    gate["groups"] = {group: all(checks.values()) for group, checks in gate["checks"].items()}
    gate["passed"] = all(gate["groups"].values())
    gate["guard_failures"] += tuple(key for key, passed in new_checks.items() if not passed)
    gate["bands"] = bands
    gate["guard_values"] = values
    gate["secondary"] = {"p": v1_p, "passed": stripe["mean"] < 1.1189 and v1_p < 0.05}


def evaluate_development(result_rows, side_rows, band_rows, batches, c1a_root):
    """Evaluate the complete Step 0 survivors and nominate at most one K4."""
    if not batches or not batches.keys() <= set(SIMPLICITY_ORDER):
        raise ValueError("Task 49 Step 1 requires one or more registered Step 0 survivors")
    names = tuple(name for name in SIMPLICITY_ORDER if name in batches)
    results, sides, bands = tuple(result_rows), tuple(side_rows), tuple(band_rows)
    gates = ladder.evaluate_candidates(results, sides, names)
    references = {name: ladder.summarize_method(results, sides, name) for name in REFERENCES}
    band_means = _band_means(bands, (*REFERENCES, *names))
    indexed = ladder._index(results, ladder.BRIEFS, ladder.SEEDS)
    texture_rows = list(_texture_rows(batches, indexed, Path(c1a_root)))
    for name, gate in gates.items():
        p = ladder._paired_p(indexed[name.lower()], indexed[ladder.MATCHED_BASELINE], "stripe_index", "less")
        values = _texture_summary([row for row in texture_rows if row["method"] == name])
        _update_development_gate(gate, values, band_means[name], band_means["c1a"], p)
    secondary = [name for name in names if gates[name]["passed"] and gates[name]["secondary"]["passed"]]
    selected = ladder.select_candidate(gates, secondary or names)
    decision = {
        "gates": gates, "references": references, "band_means": band_means, "selected": selected,
        "secondary_goal_met": bool(secondary),
    }
    return decision, texture_rows


def evaluate_followup(result_rows, side_rows, selected):
    """Check seed 3030 and describe the registered DEV and stress cohorts."""
    if selected not in SIMPLICITY_ORDER:
        raise ValueError("Task 49 follow-up requires a registered development nominee")
    result_rows, side_rows = tuple(result_rows), tuple(side_rows)
    cross = ladder.evaluate_cross_phase(result_rows, side_rows, selected)
    cross["checks"]["ring_p50_at_least_0.90"] = _ring_floor(cross["candidate"]["sides"]["ring"])
    cross["passed"] = all(cross["checks"].values())
    supplemental = {}
    for cohort in ("original_dev", "stress"):
        briefs = tuple(sorted({brief for brief, _ in COHORTS[cohort]}))
        seeds = tuple(sorted({seed for _, seed in COHORTS[cohort]}))
        available = ladder._index(side_rows, briefs, seeds, sides=True)
        methods = (selected, ladder.MATCHED_BASELINE) if ladder.MATCHED_BASELINE in available else (selected,)
        supplemental[cohort] = {name: ladder.summarize_method(
            result_rows, side_rows, name, briefs=briefs, seeds=seeds,
        ) for name in methods}
    return {"cross_phase": cross, "supplemental": supplemental}
