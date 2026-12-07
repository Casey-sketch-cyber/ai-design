"""Task 41 Oracle arithmetic, fixed development gates and cross-phase checks."""

from collections import defaultdict
from itertools import product
import math
from statistics import fmean, median

import numpy as np

from .analysis import step2_stats as frozen_stats
from .e02_ring_k1_diagnostic import FOLDS
from .stripe_diag import _ratio


BRIEFS = frozen_stats.BRIEFS
SEEDS = frozen_stats.SEEDS
MATCHED_BASELINE = "b2_regional_m"
RING_FACES = ("F", "L", "B", "R")
FOLD_SIDES = tuple((fold, face) for fold, pair in FOLDS.items() for face, _ in pair)
RING_SIDES = tuple(side for side in FOLD_SIDES if side[1] in RING_FACES)
STRIPE_TAIL = 2.0
PRIMARY = frozen_stats.PHYSICAL
C1B_PROTECTED = {
    "bleed_fill_pct": "less",
    "bleed_fill_v2_pct": "less",
    "cap_6_delta_e00": "greater",
    "cap_6_lpips": "greater",
}
FIELDS = (
    *PRIMARY, "bleed_fill_pct", "cap_6_delta_e00", "cap_6_lpips", "cross_seam_edge_cont",
    "clip_score", "side_clip_score", "image_reward", "hps_v2", "m4_repeat_score",
    "elapsed_seconds", "peak_memory_mib",
)
CORE_FIELDS = (
    *PRIMARY, "cross_seam_edge_cont", "clip_score", "side_clip_score",
    "image_reward", "hps_v2", "m4_repeat_score", "elapsed_seconds", "peak_memory_mib",
)


def _index(rows, briefs, seeds, *, sides=False):
    index = defaultdict(dict)
    brief_set, seed_set = set(briefs), set(seeds)
    for row in rows:
        brief, seed = row["brief_id"], int(row["seed"])
        if brief not in brief_set or seed not in seed_set or row.get("variant", "preflight") != "preflight":
            continue
        method = str(row["method"]).lower()
        key = (brief, seed, row["fold"], row["face"]) if sides else (brief, seed)
        if key in index[method]:
            raise ValueError(f"Duplicate Task 41 row: {method}/{key}")
        index[method][key] = row
    return index


def _require(index, method, briefs, seeds, *, sides=False):
    expected = set(product(briefs, seeds))
    if sides:
        expected = {(*case, *side) for case, side in product(expected, FOLD_SIDES)}
    rows = index.get(method, {})
    missing, extra = expected - rows.keys(), rows.keys() - expected
    if missing or extra:
        raise ValueError(f"Incomplete Task 41 {'fold side' if sides else 'result'} rows for {method}: "
                         f"{len(missing)} missing and {len(extra)} unexpected")
    return rows


def _number(row, field):
    number = float(row[field])
    if not math.isfinite(number):
        raise ValueError(f"Nonfinite Task 41 measurement {field}: {row['brief_id']}/{row['seed']}")
    return number


def _matrix(rows, field, briefs, seeds):
    return np.asarray([[_number(rows[brief, seed], field) for seed in seeds] for brief in briefs])


def _stripe_summary(values, briefs, seeds):
    boxes = np.mean(values, axis=1)
    extremes = [
        {"brief_id": briefs[i], "seed": seeds[j], "v1": float(values[i, j])}
        for i, j in np.argwhere(values > STRIPE_TAIL)
    ]
    return {
        "mean": float(boxes.mean()),
        "bca_95": frozen_stats.bca_intervals(boxes, with_hl=False)["mean"],
        "extreme_count": len(extremes), "extreme_cases": extremes, "box_mean_max": float(boxes.max()),
        "n_boxes": len(briefs), "n_box_seeds": len(briefs) * len(seeds),
    }


def _oracle_energies(near, reference, interior, ring_median):
    capped = max(reference, min(near, ring_median))
    valley = max(reference, min(near, interior))
    lower_bound = max(valley, interior)
    return {
        "full": (near, reference),
        "rk1j": (near, max(reference, interior)),
        "r_s1": (near, capped if reference < 0.7225 * near else reference),
        "r_s1_always": (near, capped),
        "unbounded": (near, max(reference, near)),
        "unbounded_0.85": (near, max(reference, 0.85 * near)),
        "c3v": (near, valley),
        "c3": (min(near, lower_bound), valley),
        "c3_residual_10pct": (min(near, 1.10 * lower_bound), valley),
    }


def compute_oracle(side_rows, step2_rows):
    """Join the Task 36 and frozen Step 2 archives and apply only the registered interventions."""
    scores = _require(_index(step2_rows, BRIEFS, SEEDS), "full", BRIEFS, SEEDS)
    sides = _require(_index(side_rows, BRIEFS, SEEDS, sides=True), "full", BRIEFS, SEEDS, sides=True)
    values = defaultdict(lambda: np.empty((len(BRIEFS), len(SEEDS))))
    for i, brief in enumerate(BRIEFS):
        for j, seed in enumerate(SEEDS):
            score = scores[brief, seed]
            interiors = {face: _number(score, f"{face}_interior_texture_energy") for face in RING_FACES}
            ring_median = median(interiors.values())
            by_fold = defaultdict(lambda: defaultdict(list))
            for fold, face in FOLD_SIDES:
                row = sides[brief, seed, fold, face]
                near, reference = _number(row, "near_energy"), _number(row, "reference_energy")
                intervention = _oracle_energies(near, reference, interiors.get(face, 0.0), ring_median)
                for name, (new_near, new_reference) in intervention.items():
                    pair = (new_near, new_reference) if face in interiors else (near, reference)
                    by_fold[name][fold].append(_ratio(*pair))
            for name, folds in by_fold.items():
                values[name][i, j] = max(fmean(side_values) for side_values in folds.values())
            if not math.isclose(values["full"][i, j], _number(score, "stripe_index"), abs_tol=1e-12, rel_tol=1e-12):
                raise ValueError(f"Task 36 archive failed frozen K3 v1 parity at {brief}/{seed}")
    return {name: _stripe_summary(data, BRIEFS, SEEDS) for name, data in values.items()}


def _percentile(values, probability):
    if not values:
        return None, "undefined"
    location = probability * (len(values) - 1)
    low, high = math.floor(location), math.ceil(location)
    if math.isinf(values[high]):
        return None, "positive_infinity"
    return values[low] + (values[high] - values[low]) * (location - low), "finite"


def _energy_ratio(row):
    near, reference = _number(row, "near_energy"), _number(row, "reference_energy")
    if reference:
        return near / reference
    return math.inf if near else None


def _distribution(cases, selected):
    combined = []
    blur_by_box = []
    undefined = infinite = 0
    for ratios_by_side in cases.values():
        box_ratios = []
        for side in selected:
            seed_ratios = [ratio for ratio in ratios_by_side[side] if ratio is not None]
            if seed_ratios:
                combined.append(fmean(seed_ratios))
                box_ratios.extend(seed_ratios)
            undefined += len(ratios_by_side[side]) - len(seed_ratios)
            infinite += sum(math.isinf(ratio) for ratio in seed_ratios)
        if box_ratios:
            blur_by_box.append(fmean(ratio < 0.5 for ratio in box_ratios))
    ordered = sorted(combined)
    output = {
        "blur_rate": fmean(blur_by_box) if blur_by_box else None,
        "n_defined_box_sides": len(ordered), "n_undefined_seed_sides": undefined,
        "n_infinite_seed_sides": infinite,
    }
    for key, probability in (("p10", 0.10), ("p50", 0.50), ("p90", 0.90)):
        output[key], output[f"{key}_state"] = _percentile(ordered, probability)
    return output


def _side_key(side):
    return f"{side[0]}({side[1]})"


def _side_summary(rows, briefs, seeds):
    cases = {
        brief: {
            side: [_energy_ratio(rows[(brief, seed, *side)]) for seed in seeds]
            for side in FOLD_SIDES
        }
        for brief in briefs
    }
    return {
        "all": _distribution(cases, FOLD_SIDES),
        "ring": _distribution(cases, RING_SIDES),
        "by_side": {_side_key(side): _distribution(cases, (side,)) for side in FOLD_SIDES},
    }


def _p(summary, field):
    if summary[f"{field}_state"] == "positive_infinity":
        return math.inf
    return summary[field]


def _within(value, lower, upper):
    return value is not None and lower <= value <= upper


def _side_checks(sides, reference):
    """Treat each frozen cap as noninferior when its median E/R is at least K3's."""
    ring = sides["ring"]
    checks = {
        "ring_p10": _within(_p(ring, "p10"), 0.60, math.inf),
        "ring_p50": _within(_p(ring, "p50"), 0.85, 1.20),
        "ring_p90": _within(_p(ring, "p90"), 0.0, 1.60),
    }
    for side in FOLD_SIDES:
        fold, face = side
        key = _side_key(side)
        actual, k3 = sides["by_side"][key], reference["by_side"][key]
        actual_p50, k3_p50 = _p(actual, "p50"), _p(k3, "p50")
        if side not in RING_SIDES:
            checks[f"{key}_p50_vs_k3"] = (actual_p50 is not None and k3_p50 is not None and actual_p50 >= k3_p50)
            continue
        horizontal = fold in ("F-T", "B-Btm")
        lower = min(0.85, k3_p50 - 0.05) if horizontal and k3_p50 is not None else 0.85
        checks[f"{key}_p50"] = _within(actual_p50, lower, 1.20)
        checks[f"{key}_p90"] = _within(_p(actual, "p90"), 0.0, 1.60)
    for key in ("all", "ring"):
        actual, k3 = sides[key]["blur_rate"], reference[key]["blur_rate"]
        checks[f"{key}_blur_rate_vs_k3"] = actual is not None and k3 is not None and actual <= k3
    return checks


def _descriptive(rows, side_rows, briefs, seeds):
    metrics = {field: _matrix(rows, field, briefs, seeds) for field in FIELDS
               if all(row.get(field) not in ("", None) for row in rows.values())}
    return {
        "stripe": _stripe_summary(_matrix(rows, "stripe_index", briefs, seeds), briefs, seeds),
        "means": {field: float(values.mean(axis=1).mean()) for field, values in metrics.items()},
        "elapsed_seconds_max": float(metrics["elapsed_seconds"].max()) if "elapsed_seconds" in metrics else None,
        "peak_memory_mib_max": float(metrics["peak_memory_mib"].max()) if "peak_memory_mib" in metrics else None,
        "sides": _side_summary(side_rows, briefs, seeds),
    }


def summarize_method(result_rows, side_rows, method, *, briefs=BRIEFS, seeds=SEEDS):
    """Describe a complete method cohort, including an archived baseline or DEV/stress."""
    method = method.lower()
    results = _require(_index(result_rows, briefs, seeds), method, briefs, seeds)
    sides = _require(_index(side_rows, briefs, seeds, sides=True), method, briefs, seeds, sides=True)
    return _descriptive(results, sides, briefs, seeds)


def _paired_p(first, second, field, alternative):
    first_boxes = _matrix(first, field, BRIEFS, SEEDS).mean(axis=1)
    second_boxes = _matrix(second, field, BRIEFS, SEEDS).mean(axis=1)
    return frozen_stats.wilcoxon_signed_rank(first_boxes - second_boxes, alternative)["p"]


def evaluate_candidates(result_rows, side_rows, candidates):
    """Gate complete development cohorts with the Task 41 paired box analysis.

    C1b protected outcomes use one-sided adverse Wilcoxon tests against C1a.
    """
    index = _index(result_rows, BRIEFS, SEEDS)
    side_index = _index(side_rows, BRIEFS, SEEDS, sides=True)
    references = {
        method: _require(index, method, BRIEFS, SEEDS) for method in ("full", "b2", "b2_post", MATCHED_BASELINE)
    }
    k3_sides = _require(side_index, "full", BRIEFS, SEEDS, sides=True)
    k3 = _descriptive(references["full"], k3_sides, BRIEFS, SEEDS)
    k3_means, k3_sides = k3["means"], k3["sides"]
    matched_v1 = float(_matrix(references[MATCHED_BASELINE], "stripe_index", BRIEFS, SEEDS).mean())
    b2_clip = float(_matrix(references["b2"], "clip_score", BRIEFS, SEEDS).mean())

    output = {}
    for name in candidates:
        method = name.lower()
        results = _require(index, method, BRIEFS, SEEDS)
        sides = _require(side_index, method, BRIEFS, SEEDS, sides=True)
        summary = _descriptive(results, sides, BRIEFS, SEEDS)
        stripe, means = summary["stripe"], summary["means"]
        missing = set(CORE_FIELDS) - means.keys()
        if missing:
            raise ValueError(f"Candidate {name} is missing Task 41 metrics: {sorted(missing)}")

        high = stripe["bca_95"]["high"]
        stripe_checks = {
            "mean_at_most_1.10_matched": stripe["mean"] <= 1.10 * matched_v1,
            "bca_high_at_most_1.20_matched": high is not None and high <= 1.20 * matched_v1,
            "extreme_count_at_most_1": stripe["extreme_count"] <= 1,
            "box_mean_max_at_most_1.60": stripe["box_mean_max"] <= 1.60,
        }
        tests = {f"{field}_vs_{reference}": _paired_p(results, references[reference], field, direction)
                 for reference in (MATCHED_BASELINE, "b2_post") for field, direction in PRIMARY.items()}
        seams = {
            **{key: p < 0.05 for key, p in tests.items()},
            "sdr_at_most_k3_plus_0.20": means["non_native_7_sdr"] <= k3_means["non_native_7_sdr"] + 0.20,
            "lpips_at_most_k3_plus_0.010": means["non_native_7_lpips"] <= k3_means["non_native_7_lpips"] + 0.010,
            "m3_at_least_k3_minus_2pp": means["bleed_fill_v2_pct"] >= k3_means["bleed_fill_v2_pct"] - 2.0,
        }
        if method == "c1b":
            c1a = _require(index, "c1a", BRIEFS, SEEDS)
            protected = {f"{field}_regression_vs_c1a": _paired_p(results, c1a, field, alternative)
                         for field, alternative in C1B_PROTECTED.items()}
            tests.update(protected)
            seams.update({key: p >= 0.05 for key, p in protected.items()})

        anti_blur = _side_checks(summary["sides"], k3_sides)
        anti_blur["m2_at_least_0.90_k3"] = means["cross_seam_edge_cont"] >= 0.90 * k3_means["cross_seam_edge_cont"]
        quality = {
            "clip": means["clip_score"] >= max(b2_clip - 0.05, k3_means["clip_score"] - 0.02),
            "side_clip": means["side_clip_score"] >= k3_means["side_clip_score"] - 0.02,
            "image_reward": means["image_reward"] >= k3_means["image_reward"] - 0.10,
            "hps_v2": means["hps_v2"] >= k3_means["hps_v2"] - 0.005,
            "m4": means["m4_repeat_score"] <= k3_means["m4_repeat_score"] + 0.03,
            "elapsed_seconds_max": summary["elapsed_seconds_max"] <= 60.0,
            "peak_memory_mib_max": summary["peak_memory_mib_max"] <= 20 * 1024,
            "rtx_3090": all(str(row.get("gpu", "")).strip().endswith("RTX 3090") for row in results.values()),
        }
        checks = {"stripe": stripe_checks, "seams": seams, "anti_blur": anti_blur, "quality": quality}
        groups = {group: all(items.values()) for group, items in checks.items()}
        guard_failures = tuple(key for group in ("seams", "anti_blur", "quality")
                               for key, passed in checks[group].items() if not passed)
        output[name] = {
            **summary, "matched_v1_mean": matched_v1, "checks": checks, "groups": groups,
            "paired_p": tests, "guard_failures": guard_failures, "passed": all(groups.values()),
        }
    return output


def _choose(gates, ordered_candidates):
    scored = [(name, gates[name]["stripe"]["bca_95"]["high"]) for name in ordered_candidates]
    available = [(name, high) for name, high in scored if high is not None]
    if not available:
        return None
    best = min(high for _, high in available)
    return next(name for name, high in available if high - best < 0.01)


def select_stage(gates, ordered_candidates):
    """Select a stage base using guards 2–4, then CI, then supplied simplicity order."""
    minimum_failures = min(len(gates[name]["guard_failures"]) for name in ordered_candidates)
    eligible = [name for name in ordered_candidates if len(gates[name]["guard_failures"]) == minimum_failures]
    return _choose(gates, eligible)


def select_candidate(gates, ordered_candidates):
    """Nominate the numeric finalist for independent original-pixel review."""
    return _choose(gates, [name for name in ordered_candidates if gates[name]["passed"]])


def evaluate_cross_phase(result_rows, side_rows, candidate):
    """Test the nominee at 3030, where any v1 above 2.0 is a new extreme."""
    result_rows, side_rows = tuple(result_rows), tuple(side_rows)
    k3 = summarize_method(result_rows, side_rows, "full")
    phase = (3030,)
    finalist = summarize_method(result_rows, side_rows, candidate, seeds=phase)
    reference = summarize_method(result_rows, side_rows, MATCHED_BASELINE, seeds=phase)
    checks = {
        "mean_at_most_1.15_matched": finalist["stripe"]["mean"] <= 1.15 * reference["stripe"]["mean"],
        "no_v1_above_2.0": finalist["stripe"]["extreme_count"] == 0,
        **_side_checks(finalist["sides"], k3["sides"]),
        "m2_at_least_0.90_k3": finalist["means"]["cross_seam_edge_cont"] >= 0.90 * k3["means"]["cross_seam_edge_cont"],
    }
    return {"candidate": finalist, "matched": reference, "checks": checks, "passed": all(checks.values())}
