"""Preregistered Step 2 inference over matched three-seed box means."""

import argparse
import csv
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri
from scipy.stats import rankdata


SEEDS = (42, 1234, 2026)
BRIEFS = tuple(f"E01-{i:03d}" for i in range(11, 51))
CONFLICT = tuple(f"E01-{i:03d}" for i in (11, 14, 18, 21, 33, 37, 46, 47))
PRIMARY_BASELINES = ("b2_regional", "b2_post")
STRIPE_BASELINES = ("b2", "b2_post", "b2_regional", "b3", "b4")
GUARD_BASELINES = (*PRIMARY_BASELINES, "b2")
AUX_BASELINES = ("b2", "b3", "b4")
METHODS = ("full", *STRIPE_BASELINES, *(f"a{i}" for i in range(1, 12)))
VARIANTS = ("raw", "preflight")
PHYSICAL = {
    "non_native_7_sdr": "less", "non_native_7_lpips": "less", "bleed_fill_v2_pct": "greater",
}
LEGACY = {
    "seam_sdr": "less", "seam_lpips": "less", "bleed_fill_pct": "greater",
}
PRIMARY = {**PHYSICAL, "stripe_index": "two-sided"}
SECONDARY = {
    "preference": ("preflight", ("hps_v2", "image_reward")),
    "mechanisms": ("preflight", ("cap_6_delta_e00", "cap_6_lpips", "wrap_lb_delta_e00",
                                "cross_seam_edge_cont", "m4_repeat_score")),
    "print": ("raw", ("oog_pct", "glue_ink_pct", "roundtrip_delta_e00")),
    "resources": ("preflight", ("elapsed_seconds", "peak_memory_mib")),
}
PREFER_HIGH = {"hps_v2", "image_reward", "clip_score", "cross_seam_edge_cont"}
TEXTURE = ("top_interior_texture_energy", "bottom_interior_texture_energy",
           "top_cap_to_ring_texture_ratio", "bottom_cap_to_ring_texture_ratio",
           "top_texture_retention_2x", "bottom_texture_retention_2x")
# Contrasts are Ablation minus Full. A dash in the design means no causal direction was registered.
ABLATIONS = {
    "a1": {"wrap_lb_delta_e00": "increase", "wrap_lb_sdr": "increase", "wrap_lb_lpips": "increase",
           "non_native_7_sdr": "increase", "non_native_7_lpips": "increase"},
    "a2": {"stripe_index": "increase", "non_native_7_sdr": "increase", "non_native_7_lpips": "increase",
           "elapsed_seconds": "increase"},
    "a3": {"side_clip_score": "decrease", "m4_repeat_score": "increase"},
    "a4": {"bleed_fill_pct": "decrease", "bleed_fill_v2_pct": "decrease",
           "d2_white_halo_pct": "increase", "d2_color_jump_pct": "increase"},
    "a5": {"oog_pct": "increase", "roundtrip_delta_e00": "increase", "clip_score": None, "image_reward": None},
    "a6": {"cap_6_delta_e00": None, "cap_6_lpips": None, "elapsed_seconds": "increase", "peak_memory_mib": "increase"},
    "a7": {"cap_6_delta_e00": "increase", "cap_6_lpips": "increase", "non_native_7_sdr": "increase",
           "non_native_7_lpips": "increase", "cap_bleed_fill_pct": "decrease"},
    "a8": {"top_interior_texture_energy": "decrease", "bottom_interior_texture_energy": "decrease",
           "cap_6_delta_e00": "increase", "cap_6_lpips": "increase", "stripe_index": "increase",
           "front_top_stripe_index": "increase", "back_bottom_stripe_index": "increase"},
    "a9": {"blind_collage_flag": "increase", "stripe_index": "increase", "cap_6_delta_e00": "increase",
           "cap_6_lpips": "increase"},
    "a10": {"top_native_reference_energy_9_12": "decrease", "bottom_native_reference_energy_9_12": "decrease",
            "stripe_index": "increase", "top_cap_to_ring_texture_ratio": None,
            "bottom_cap_to_ring_texture_ratio": None},
    "a11": {"blind_collage_flag": "decrease", "top_native_edge_energy_0_3": None,
            "bottom_native_edge_energy_0_3": None, "elapsed_seconds": "increase"},
}
ALPHA = 0.05
CLIP_MARGIN = -0.05
STRIPE_FACTOR = 1.20
RESAMPLES = 10000
SIGN_FLIP_SEED = 26001
BOOTSTRAP_SEED = 26002
RANK_DECIMALS = 12


def _vector(values):
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 1 or not array.size or not np.isfinite(array).all():
        raise ValueError("A paired statistic requires a non-empty finite vector")
    return array


def _alternative(alternative):
    if alternative not in ("less", "greater", "two-sided"):
        raise ValueError(f"Unknown alternative: {alternative}")


def wilcoxon_signed_rank(differences, alternative="two-sided"):
    """Exact conditional distribution of integer-doubled midrank sums, including ties."""
    _alternative(alternative)
    ranked = np.around(_vector(differences), RANK_DECIMALS)
    nonzero = ranked[ranked != 0]
    if not len(nonzero):
        return {"p": 1.0, "w_plus": 0.0, "w_minus": 0.0, "r_rb": None,
                "n_nonzero": 0, "n_zero": int(ranked.size), "tied_absolute_ranks": False,
                "status": "all_zero"}
    weights = (2 * rankdata(abs(nonzero), method="average")).astype(int)
    observed, total = int(weights[nonzero > 0].sum()), int(weights.sum())
    counts = np.zeros(total + 1, dtype=np.int64 if len(weights) < 63 else object)
    counts[0] = 1
    for weight in weights:
        counts[weight:] += counts[:-weight].copy()
    denominator = 1 << len(weights)
    lower = int(counts[:observed + 1].sum()) / denominator
    upper = int(counts[observed:].sum()) / denominator
    p = lower if alternative == "less" else upper if alternative == "greater" else min(1.0, 2 * min(lower, upper))
    return {"p": p, "w_plus": observed / 2, "w_minus": (total - observed) / 2,
            "r_rb": (2 * observed - total) / total, "n_nonzero": len(weights),
            "n_zero": int(ranked.size - len(weights)), "tied_absolute_ranks": len(set(weights)) < len(weights),
            "status": "exact_conditional"}


@lru_cache(maxsize=None)
def _signs(n):
    rng = np.random.Generator(np.random.PCG64(SIGN_FLIP_SEED))
    return 2 * rng.integers(0, 2, (RESAMPLES, n), dtype=np.int8) - 1


def sign_flip(differences, alternative="two-sided"):
    """Monte Carlo test using the arithmetic mean and an inclusive +1 tail count."""
    _alternative(alternative)
    vector = _vector(differences)
    values = (_signs(len(vector)) * vector).sum(axis=1)
    observed = float(vector.sum())
    tolerance = 8 * abs(float(np.spacing(np.abs(vector).sum())))
    if alternative == "less":
        b = int(np.count_nonzero(values <= observed + tolerance))
    elif alternative == "greater":
        b = int(np.count_nonzero(values >= observed - tolerance))
    else:
        b = int(np.count_nonzero(np.abs(values) >= abs(observed) - tolerance))
    return {"p": (b + 1) / (RESAMPLES + 1), "as_or_more_extreme": b,
            "resamples": RESAMPLES, "seed": SIGN_FLIP_SEED}


@lru_cache(maxsize=None)
def _walsh_indices(n):
    return np.triu_indices(n)


def hodges_lehmann(differences):
    vector = _vector(differences)
    first, second = _walsh_indices(len(vector))
    return float(np.median((vector[first] + vector[second]) / 2))


@lru_cache(maxsize=None)
def _resamples(n):
    rng = np.random.Generator(np.random.PCG64(BOOTSTRAP_SEED))
    return rng.integers(0, n, (RESAMPLES, n), dtype=np.int16)


def _estimates(samples, with_hl):
    estimates = [np.mean(samples, axis=1)]
    if with_hl:
        i, j = _walsh_indices(samples.shape[1])
        estimates.append(np.median((samples[:, i] + samples[:, j]) / 2, axis=1))
    return estimates


def _bca(estimate, bootstrap, jackknife):
    estimate = float(estimate)
    if len(jackknife) <= 1 or np.ptp(bootstrap) <= 8 * abs(np.spacing(estimate)):
        return {"low": estimate, "high": estimate, "status": "point_mass"}
    tolerance = 8 * abs(np.spacing(estimate))
    below = int(np.count_nonzero(bootstrap < estimate - tolerance))
    equal = int(np.count_nonzero(np.abs(bootstrap - estimate) <= tolerance))
    bias_fraction = (below + equal / 2) / len(bootstrap)
    bound = 0.5 / len(bootstrap)
    z0 = ndtri(np.clip(bias_fraction, bound, 1 - bound))
    residual = jackknife.mean() - jackknife
    scale = np.max(np.abs(residual))
    if scale <= 8 * abs(np.spacing(estimate)):
        acceleration = 0.0
        status = "bca_zero_acceleration"
    else:
        residual = residual / scale
        acceleration = float(np.sum(residual ** 3) / (6 * np.sum(residual ** 2) ** 1.5))
        status = "bca"
    normal = z0 + ndtri([ALPHA / 2, 1 - ALPHA / 2])
    denominator = 1 - acceleration * normal
    if np.any(denominator <= 0):
        return {"low": None, "high": None, "status": "bca_pole"}
    quantiles = ndtr(z0 + normal / denominator)
    lo, hi = np.quantile(bootstrap, quantiles, method="linear")
    return {"low": float(lo), "high": float(hi), "status": status}


def bca_intervals(differences, *, with_hl=True):
    """Resample independent boxes, keeping all three matched seeds through box means."""
    vector = _vector(differences)
    labels = ("mean", "hodges_lehmann") if with_hl else ("mean",)
    point = [float(vector.mean())]
    if with_hl:
        point.append(hodges_lehmann(vector))
    if len(vector) <= 2 or np.ptp(vector) == 0:
        intervals = {label: {"low": val, "high": val, "status": "point_mass"}
                     if len(vector) == 1 or np.ptp(vector) == 0
                     else {"low": None, "high": None, "status": "insufficient_jackknife"}
                     for label, val in zip(labels, point, strict=True)}
        return intervals
    draws = vector[_resamples(len(vector))]
    box_count = len(vector)
    each_box_omitted = ~np.eye(box_count, dtype=bool)
    jackknife = np.broadcast_to(vector, (box_count, box_count))[each_box_omitted].reshape(box_count, -1)
    draw_est = [[] for _ in labels]
    for i in range(0, RESAMPLES, 256):
        for pieces, values in zip(draw_est, _estimates(draws[i:i + 256], with_hl), strict=True):
            pieces.append(values)
    return {label: _bca(est, np.concatenate(parts), jack)
            for label, est, parts, jack in zip(labels, point, draw_est, _estimates(jackknife, with_hl), strict=True)}


def holm(p_values):
    """Keep all prespecified tests in m; unavailable ones don't get a p-value."""
    if any(p is not None and not 0 <= p <= 1 for p in p_values):
        raise ValueError("P-values must be between zero and one")
    items = sorted((p, i) for i, p in enumerate(p_values) if p is not None)
    adjusted, current = [None] * len(p_values), 0.0
    for rank, (p, i) in enumerate(items):
        current = max(current, min(1.0, (len(p_values) - rank) * p))
        adjusted[i] = current
    return adjusted


def _counts(differences, preferred):
    ranked = np.around(differences, RANK_DECIMALS)
    greater = int(np.count_nonzero(ranked > 0))
    less = int(np.count_nonzero(ranked < 0))
    return {"greater": greater, "less": less, "tie": int(len(ranked) - greater - less),
            "win": {"less": less, "greater": greater}.get(preferred),
            "loss": {"less": greater, "greater": less}.get(preferred)}


def _paired(first, second, alternative, preferred, null):
    first_means, second_means = first.mean(axis=1), second.mean(axis=1)
    differences = first_means - second_means
    null_test = wilcoxon_signed_rank(differences - null, alternative)
    return {
        "status": "complete", "n": len(differences), "alternative": alternative, "null_difference": null,
        "method_mean": float(first_means.mean()), "reference_mean": float(second_means.mean()),
        "mean_difference": float(differences.mean()), "median_difference": float(np.median(differences)),
        "hodges_lehmann": hodges_lehmann(differences), "win_tie_loss": _counts(differences, preferred),
        "wilcoxon": null_test,
        "rank_biserial_at_zero": null_test["r_rb"] if null == 0 else wilcoxon_signed_rank(differences)["r_rb"],
        "sign_flip": sign_flip(differences - null, alternative), "bca_95": bca_intervals(differences),
    }


def _numeric(value, field):
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if field == "blind_collage_flag" and isinstance(value, str) and value.lower() in ("true", "false"):
        return float(value.lower() == "true")
    if isinstance(value, bool):
        if field == "blind_collage_flag":
            return float(value)
        raise ValueError(f"Boolean value in numeric score field {field}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"Non-finite score replayed as {field}: {value}")
    return number


def _score(row, field):
    number = _numeric(row.get(field), field)
    if number is not None or field not in ("cap_6_delta_e00", "cap_6_lpips"):
        return number
    suffix = field.removeprefix("cap_6_")
    seven = _numeric(row.get(f"non_native_7_{suffix}"), f"non_native_7_{suffix}")
    wrap = _numeric(row.get(f"wrap_lb_{suffix}"), f"wrap_lb_{suffix}")
    return (7 * seven - wrap) / 6 if seven is not None and wrap is not None else None


def _index(rows):
    result = {}
    for row in rows:
        seed = int(str(row["seed"]))
        brief = row["brief_id"]
        method = str(row["method"]).lower()
        variant = row["variant"]
        if seed not in SEEDS or brief not in BRIEFS or method not in METHODS or variant not in VARIANTS:
            raise ValueError(f"Unregistered Step 2 row: {brief}/{seed}/{method}/{variant}")
        key = (method, variant, brief, seed)
        if key in result:
            raise ValueError(f"Duplicate Step 2 row: {key}")
        result[key] = row
    return result


def _sets(sets):
    if any(name not in sets for name in ("conflict", "continuous", "non_continuous")):
        raise ValueError("Subsets must define conflict, continuous and non_continuous")
    conflict, yes, no = (tuple(sets[name]) for name in ("conflict", "continuous", "non_continuous"))
    if sorted(conflict) != list(CONFLICT):
        raise ValueError("The eight preregistered conflict briefs must be provided exactly")
    if len(yes) != 20 or len(no) != 20 or set(yes) & set(no) or set(yes) | set(no) != set(BRIEFS):
        raise ValueError("Continuous and non_continuous must exactly partition the 40 briefs into 20/20")
    return {"conflict": CONFLICT, "other": tuple(b for b in BRIEFS if b not in CONFLICT),
            "continuous": tuple(sorted(yes)), "non_continuous": tuple(sorted(no))}


def _extract(index, method, field, variant, briefs=BRIEFS, seeds=SEEDS):
    values, missing = [], []
    for brief in briefs:
        for seed in seeds:
            row = index.get((method, variant, brief, seed))
            value = _score(row, field) if row is not None else None
            values.append(value)
            if value is None:
                missing.append({"brief_id": brief, "seed": seed, "reason": "no_row" if row is None else "no_score"})
    if missing:
        return None, {"expected": len(briefs) * len(seeds), "missing": len(missing), "first_missing": missing[:3]}
    return np.array(values).reshape(len(briefs), len(seeds)), None



def _contrast(index, method, reference, field, variant="preflight", alternative="two-sided", *,
              null=0.0, preferred=None):
    first, missing_first = _extract(index, method, field, variant)
    second, missing_second = _extract(index, reference, field, variant)
    identity = {"method": method, "reference": reference, "metric": field, "variant": variant}
    if missing_first is not None or missing_second is not None:
        return {**identity, "status": "missing", "n": None, "alternative": alternative,
                "null_difference": null, "missing": {method: missing_first, reference: missing_second}}
    return {**identity, **_paired(first, second, alternative, preferred, null)}


def _family(comparisons):
    rows = list(comparisons)
    for field in ("wilcoxon", "sign_flip"):
        p_values = [row[field]["p"] if row["status"] == "complete" else None for row in rows]
        adjusted = holm(p_values)
        for row, value in zip(rows, adjusted, strict=True):
            row[f"{field}_p_holm"] = value
    return {"size": len(rows), "n_complete": sum(row["status"] == "complete" for row in rows), "tests": rows}


def _physical_family(index, fields, references):
    return _family(
        _contrast(index, "full", method, field, alternative=direction,
                  preferred="less" if field == "stripe_index" else direction)
        for field, direction in fields.items() for method in references
    )


def _frozen_stripe_guard(index):
    main, missing = _extract(index, "full", "stripe_index", "preflight")
    comparisons = {method: _extract(index, method, "stripe_index", "preflight") for method in STRIPE_BASELINES}
    means = {method: float(values.mean(axis=1).mean()) if values is not None else None
             for method, (values, _) in comparisons.items()}
    if missing is not None or any(value is None for value in means.values()):
        return {"status": "missing", "passed": None, "factor": STRIPE_FACTOR, "baseline_means": means,
                "missing": {"full": missing, **{key: value[1] for key, value in comparisons.items()}}}
    best = min(STRIPE_BASELINES, key=means.__getitem__)
    threshold = STRIPE_FACTOR * means[best]
    boxes = main.mean(axis=1)
    gap = boxes - STRIPE_FACTOR * comparisons[best][0].mean(axis=1)
    interval = bca_intervals(boxes, with_hl=False)["mean"]
    mean_full = float(boxes.mean())
    high = interval["high"]
    status = "complete" if high is not None else "undefined_interval"
    passed = round(max(mean_full, high) - threshold, RANK_DECIMALS) <= 0 if high is not None else None
    return {"status": status, "factor": STRIPE_FACTOR, "baseline_means": means,
            "best_baseline": best, "threshold": threshold, "full_mean": mean_full, "full_mean_bca_95": interval,
            "passed": passed,
            "paired_gap_sensitivity": {"mean": float(gap.mean()), "bca_95": bca_intervals(gap, with_hl=False)["mean"]}}


def _directional_success(family, fields):
    output = {}
    for row in family["tests"]:
        if row["metric"] not in fields:
            continue
        orientation = -1 if fields[row["metric"]] == "less" else 1
        key = f"{row['metric']}/{row['reference']}"
        output[key] = (row["wilcoxon_p_holm"] < ALPHA and orientation * row["mean_difference"] > 0
                       if row["status"] == "complete" else None)
    return output


def _main_success(primary, legacy, stripe, guard):
    superiority = _directional_success(primary, PHYSICAL)
    corroboration = _directional_success(legacy, LEGACY)
    clip = {}
    for comparison in guard["tests"]:
        limit = comparison["bca_95"]["mean"]["low"] if comparison["status"] == "complete" else None
        clip[comparison["reference"]] = round(limit - CLIP_MARGIN, RANK_DECIMALS) > 0 if limit is not None else None
    conditions = [*superiority.values(), *corroboration.values(), stripe["passed"], *clip.values()]
    known_failure = any(result is False for result in conditions)
    complete = all(result is not None for result in conditions)
    return {"passed": False if known_failure else (True if complete else None), "complete": complete,
            "primary_superiority": superiority, "legacy_corroboration": corroboration,
            "stripe_noninferiority": stripe["passed"], "clip_noninferiority": clip,
            "s2_status": ("stop" if known_failure else ("primary_passed" if complete else "awaiting_data"))}


def _variance_partition(differences):
    mean_within = float(np.mean(np.var(differences, axis=1, ddof=1)))
    apparent_between = float(np.var(differences.mean(axis=1), ddof=1))
    between = max(0.0, apparent_between - mean_within / len(SEEDS))
    total = between + mean_within
    return {"between_box_variance": between, "within_box_seed_variance": mean_within,
            "observed_box_mean_variance": apparent_between,
            "within_box_seed_fraction": mean_within / total if total > 0 else None}


def _descriptive(index, method, reference, field, briefs, seeds, *, variant="preflight",
                 direction="two-sided", seed_test=False, variance=False, extreme_cases=False):
    first, missing_first = _extract(index, method, field, variant, briefs, seeds)
    second, missing_second = _extract(index, reference, field, variant, briefs, seeds)
    if missing_first or missing_second:
        return {"status": "missing", "missing": {method: missing_first, reference: missing_second}}
    differences = first - second
    box_deltas = first.mean(axis=1) - second.mean(axis=1)
    result = {"status": "complete", "n": len(briefs), "method_mean": float(first.mean()),
              "reference_mean": float(second.mean()), "mean_difference": float(box_deltas.mean()),
              "median_difference": float(np.median(box_deltas)), "method_median": float(np.median(first.mean(axis=1))),
              "reference_median": float(np.median(second.mean(axis=1))),
              "paired_counts": _counts(box_deltas, direction)}
    if seed_test:
        result["descriptive_wilcoxon"] = wilcoxon_signed_rank(box_deltas, direction)
    if variance:
        result["paired_difference_variance_partition"] = _variance_partition(differences)
    if extreme_cases:
        result["paired_box_differences"] = {key: float(value) for key, value in zip(briefs, box_deltas, strict=True)}
    return result


def _strata(index, subsets):
    outcomes = {**PRIMARY, "clip_score": "greater", "image_reward": "greater"}
    by_seed = {
        str(seed): {method: {field: _descriptive(index, "full", method, field, BRIEFS, (seed,),
                                                 direction=direction, seed_test=True)
                              for field, direction in outcomes.items()}
                    for method in PRIMARY_BASELINES}
        for seed in SEEDS
    }
    variance = {
        method: {field: _descriptive(index, "full", method, field, BRIEFS, SEEDS,
                                     direction=direction, variance=True)
                 for field, direction in outcomes.items()}
        for method in PRIMARY_BASELINES
    }
    comparisons = [("full", method) for method in PRIMARY_BASELINES] + [("a9", "full"), ("a11", "full")]
    subgroup_fields = (*PHYSICAL, "stripe_index", "clip_score", "image_reward", "blind_collage_flag", *TEXTURE)
    by_subset = {
        label: {"brief_ids": list(briefs), "comparisons": {
            f"{method}/{reference}": {
                field: _descriptive(index, method, reference, field, briefs, SEEDS, extreme_cases=field == "clip_score")
                for field in subgroup_fields
            }
            for method, reference in comparisons}}
        for label, briefs in subsets.items()
    }
    return {"descriptive_only": True, "by_seed": by_seed, "paired_seed_variance": variance, "by_subset": by_subset}


def _ratio_distribution(index):
    distribution = {}
    for method in METHODS:
        records = {}
        flagged_cases = set()
        for field in ("top_cap_to_ring_texture_ratio", "bottom_cap_to_ring_texture_ratio"):
            values, missing = _extract(index, method, field, "preflight")
            if missing is not None:
                records[field] = {"status": "missing", "missing": missing}
                continue
            flagged = [(brief, seed) for i, brief in enumerate(BRIEFS) for j, seed in enumerate(SEEDS)
                       if values[i, j] > 2]
            flagged_cases.update(flagged)
            records[field] = {"status": "complete", "mean": float(values.mean()),
                              "quantiles": {str(q): float(np.quantile(values, q)) for q in (0, .25, .50, .75, .90, 1)},
                              "n_seed_box_pairs": len(flagged),
                              "n_distinct_briefs": len({brief for brief, _ in flagged}),
                              "over_two": [{"brief_id": brief, "seed": seed} for brief, seed in flagged]}
        complete = all(row["status"] == "complete" for row in records.values())
        distribution[method] = {"caps": records, "complete": complete,
                                "any_cap_over_two_seed_box_pairs": len(flagged_cases) if complete else None,
                                "any_cap_over_two_distinct_briefs": len({brief for brief, _ in flagged_cases})
                                if complete else None}
    return distribution


def _ablation_family(index):
    tests = []
    for method, fields in ABLATIONS.items():
        for field, direction in fields.items():
            variant = "raw" if field in SECONDARY["print"][1] else "preflight"
            comparison = _contrast(index, method, "full", field, variant,
                                   preferred={"increase": "greater", "decrease": "less"}.get(direction))
            comparison["expected_ablation_minus_full"] = direction
            tests.append(comparison)
    family = _family(tests)
    for row in family["tests"]:
        sign = {"increase": 1, "decrease": -1}.get(row["expected_ablation_minus_full"])
        row["observed_in_expected_direction"] = (sign * row["mean_difference"] > 0
                                                 if sign is not None and row["status"] == "complete" else None)
        weaker = row["observed_in_expected_direction"]
        row["holm_supports_expected_direction"] = weaker and row["wilcoxon_p_holm"] < ALPHA if weaker is not None else None
    return family


def _input_scope(index):
    coverage = {method: {variant: 0 for variant in VARIANTS} for method in METHODS}
    for method, variant, _, _ in index:
        coverage[method][variant] += 1
    present = [method for method, variants in coverage.items() if any(variants.values())]
    baseline_only = bool(present) and set(present) <= set(STRIPE_BASELINES)
    return {"state": "phase0_baselines_only" if baseline_only else "holdout_input",
            "included_methods": present, "score_rows_by_method_and_variant": coverage,
            "expected_rows_per_method_and_variant": len(BRIEFS) * len(SEEDS),
            "full_present": "full" in present,
            "message": ("Only baseline scores are present. Full inference awaits data."
                        if baseline_only else None)}


def analyze(rows, sets):
    """Run strictly paired registered analyses. Missing data never produce a reduced-N gate."""
    subsets = _sets(sets)
    index = _index(rows)
    primary = _physical_family(index, PRIMARY, PRIMARY_BASELINES)
    legacy = _physical_family(index, LEGACY, PRIMARY_BASELINES)
    guard = _family(_contrast(index, "full", method, "clip_score", alternative="greater",
                              null=CLIP_MARGIN, preferred="greater") for method in GUARD_BASELINES)
    stripe = _frozen_stripe_guard(index)
    secondary = {
        name: _family(_contrast(index, "full", method, field, variant,
                                preferred="greater" if field in PREFER_HIGH else "less")
                      for field in fields for method in PRIMARY_BASELINES)
        for name, (variant, fields) in SECONDARY.items()
    }
    auxiliary = _family([
        *(_contrast(index, "full", method, field, alternative=direction,
                    preferred="less" if field == "stripe_index" else direction)
          for field, direction in PRIMARY.items() for method in AUX_BASELINES),
        *(_contrast(index, "full", method, field, variant,
                    preferred="greater" if field in PREFER_HIGH else "less")
          for variant, fields in SECONDARY.values() for field in fields for method in AUX_BASELINES),
        *(_contrast(index, "full", method, "clip_score", preferred="greater") for method in AUX_BASELINES),
    ])
    return {
        "protocol": "e02-step2-box-paired-v1", "full_configuration_sha256": None,
        "input_scope": _input_scope(index),
        "statistical_unit": "brief_box", "n_registered_boxes": len(BRIEFS), "seeds": list(SEEDS),
        "bootstrap_seed": BOOTSTRAP_SEED, "sign_flip_seed": SIGN_FLIP_SEED, "resamples": RESAMPLES,
        "primary_variant": "preflight", "rank_decimals": RANK_DECIMALS, "alpha": ALPHA, "clip_margin": CLIP_MARGIN,
        "methods": {"wilcoxon": "exact conditional distribution using doubled midranks; Wilcox zeros",
                    "bca": "boxes sampled with replacement; all matched seeds retained; tied bias ranks at midpoint",
                    "secondary_noninferiority": "no HPS or ImageReward margin is specified for Step 2",
                    "holm_missing": "retain the preregistered size; adjust observed p-values conservatively",
                    "seed_strata": "descriptive, without promotion authority or pooled pseudoreplication",
                    "seed_variance": "mean box sample variance across seeds; between-box variance corrects "
                                     "the variance of box means by subtracting one third of that amount",
                    "boundary_rounding": "12 decimals for differences from inclusive v1 and exclusive CLIP thresholds"},
        "success": _main_success(primary, legacy, stripe, guard), "primary": primary,
        "legacy_corroboration": legacy, "clip_guard": guard, "stripe_guard": stripe,
        "secondary": secondary, "auxiliary": auxiliary, "ablations": _ablation_family(index),
        "strata": _strata(index, subsets), "cap_ring_texture_ratios": _ratio_distribution(index),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--sets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.scores.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        required = {"seed", "brief_id", "method", "variant"}
        fields = reader.fieldnames or []
        if not required <= set(fields) or len(fields) != len(set(fields)):
            raise ValueError("Scores need distinct CSV columns including seed, brief_id, method and variant")
        report = analyze(reader, json.loads(args.sets.read_text(encoding="utf-8-sig")))
    text = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(args.output)


if __name__ == "__main__":
    main()
