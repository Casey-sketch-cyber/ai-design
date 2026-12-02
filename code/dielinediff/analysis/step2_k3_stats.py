"""Task 34 extension of the frozen box-paired Step 2 analysis."""

from itertools import product
import re

import numpy as np

from . import step2_stats as phase0


MATCHED_BASELINE = "b2_regional_m"
PRIMARY_BASELINES = (*phase0.PRIMARY_BASELINES, MATCHED_BASELINE)
STRIPE_BASELINES = (*phase0.STRIPE_BASELINES, MATCHED_BASELINE)
ABLATIONS = {
    **phase0.ABLATIONS,
    "a12": {"non_native_7_lpips": "increase", "cap_6_lpips": "increase",
            "stripe_index": None, "blind_collage_flag": None},
    "a13": {"stripe_index": "increase", "back_bottom_stripe_index": "increase",
            "front_top_stripe_index": "increase", "cap_6_lpips": None},
}
METHODS = ("full", *STRIPE_BASELINES, *ABLATIONS)
BRIEFS = phase0.BRIEFS
SEEDS = phase0.SEEDS
VARIANTS = phase0.VARIANTS
DEV = tuple(f"E01-{number:03d}" for number in range(1, 11))
STRESS = tuple(f"S2-{number:03d}" for number in range(1, 11))
STRESS_METHODS = ("full", "b2_regional", "b2_regional_m", "b2_post")
KEYWORD_CASES = ("E01-018", "E01-047")


def row_scope(row):
    """Enforce the registered seed, method and brief sets for all exported rows."""
    seed = int(str(row["seed"]))
    brief = row["brief_id"]
    method = str(row["method"]).lower()
    variant = row["variant"]
    scope = None
    if brief in BRIEFS and seed in SEEDS and method in METHODS:
        scope = "test"
    elif brief in DEV and seed in SEEDS and method == "full":
        scope = "dev"
    elif brief in STRESS and seed == 7777 and method in STRESS_METHODS:
        scope = "stress"
    supplied = row.get("cohort")
    if (scope is None or variant not in VARIANTS
            or (supplied not in (None, "") and str(supplied).lower() != scope)):
        raise ValueError(f"Unregistered Task 34 row: {brief}/{seed}/{method}/{variant}/{supplied}")
    return scope, (method, variant, brief, seed)


def _index(rows):
    test, seen = {}, set()
    for row in rows:
        scope, key = row_scope(row)
        if key in seen:
            raise ValueError(f"Duplicate Task 34 row: {key}")
        seen.add(key)
        if scope == "test":
            test[key] = row
    return test


def _stripe_guard(index):
    # Keep the original bound and paired sensitivity with the added matched baseline.
    main, missing = phase0._extract(index, "full", "stripe_index", "preflight")
    comparisons = {method: phase0._extract(index, method, "stripe_index", "preflight")
                   for method in STRIPE_BASELINES}
    means = {method: float(values.mean(axis=1).mean()) if values is not None else None
             for method, (values, _) in comparisons.items()}
    factor = phase0.STRIPE_FACTOR
    if missing is not None or any(value is None for value in means.values()):
        return {"status": "missing", "passed": None, "factor": factor, "baseline_means": means,
                "missing": {"full": missing, **{method: pair[1] for method, pair in comparisons.items()}}}
    best = min(STRIPE_BASELINES, key=means.__getitem__)
    threshold = factor * means[best]
    boxes = main.mean(axis=1)
    gap = boxes - factor * comparisons[best][0].mean(axis=1)
    interval = phase0.bca_intervals(boxes, with_hl=False)["mean"]
    mean_full, high = float(boxes.mean()), interval["high"]
    return {"status": "complete" if high is not None else "undefined_interval",
            "factor": factor, "baseline_means": means, "best_baseline": best, "threshold": threshold,
            "full_mean": mean_full, "full_mean_bca_95": interval,
            "passed": round(max(mean_full, high) - threshold, phase0.RANK_DECIMALS) <= 0 if high is not None else None,
            "paired_gap_sensitivity": {"mean": float(gap.mean()),
                                       "bca_95": phase0.bca_intervals(gap, with_hl=False)["mean"]}}


def _strata(index, subsets):
    outcomes = {**phase0.PRIMARY, "clip_score": "greater", "image_reward": "greater"}
    by_seed = {
        str(seed): {method: {field: phase0._descriptive(index, "full", method, field, BRIEFS, (seed,),
                                                       direction=direction, seed_test=True)
                             for field, direction in outcomes.items()}
                    for method in PRIMARY_BASELINES}
        for seed in SEEDS
    }
    variance = {
        method: {field: phase0._descriptive(index, "full", method, field, BRIEFS, SEEDS,
                                           direction=direction, variance=True)
                 for field, direction in outcomes.items()}
        for method in PRIMARY_BASELINES
    }
    contrasts = [("full", method) for method in (*PRIMARY_BASELINES, "b2")]
    contrasts.extend((method, "full") for method in ("a9", "a11", "a12", "a13"))
    fields = (*phase0.PHYSICAL, "stripe_index", "clip_score", "image_reward", "blind_collage_flag", *phase0.TEXTURE)
    by_subset = {
        name: {"brief_ids": list(briefs), "comparisons": {
            f"{method}/{reference}": {
                field: phase0._descriptive(index, method, reference, field, briefs, SEEDS,
                                           extreme_cases=field == "clip_score")
                for field in fields if reference != "b2" or field == "clip_score"}
            for method, reference in contrasts}}
        for name, briefs in subsets.items()
    }
    return {"descriptive_only": True, "by_seed": by_seed, "paired_seed_variance": variance, "by_subset": by_subset}


def _ablation_family(index):
    comparisons = []
    for method, fields in ABLATIONS.items():
        for field, direction in fields.items():
            variant = "raw" if field in phase0.SECONDARY["print"][1] else "preflight"
            report = phase0._contrast(index, method, "full", field, variant,
                                      preferred={"increase": "greater", "decrease": "less"}.get(direction))
            comparisons.append({**report, "expected_ablation_minus_full": direction})
    family = phase0._family(comparisons)
    for row in family["tests"]:
        sign = {"increase": 1, "decrease": -1}.get(row["expected_ablation_minus_full"])
        expected = sign * row["mean_difference"] > 0 if sign is not None and row["status"] == "complete" else None
        row["observed_in_expected_direction"] = expected
        row["holm_supports_expected_direction"] = expected and row["wilcoxon_p_holm"] < phase0.ALPHA if expected is not None else None
    return family


def _ratio_distribution(index):
    distribution = {}
    for method in METHODS:
        fields, flagged_cases = {}, set()
        for field in ("top_cap_to_ring_texture_ratio", "bottom_cap_to_ring_texture_ratio"):
            values, missing = phase0._extract(index, method, field, "preflight")
            if missing is not None:
                fields[field] = {"status": "missing", "missing": missing}
                continue
            flagged = [(BRIEFS[i], SEEDS[j]) for i, j in np.argwhere(values > 2)]
            flagged_cases.update(flagged)
            fields[field] = {
                "status": "complete", "mean": float(values.mean()),
                "quantiles": {str(q): float(np.quantile(values, q)) for q in (0, .25, .50, .75, .90, 1)},
                "n_seed_box_pairs": len(flagged), "n_distinct_briefs": len({brief for brief, _ in flagged}),
                "over_two": [{"brief_id": brief, "seed": seed} for brief, seed in flagged],
            }
        complete = all(item["status"] == "complete" for item in fields.values())
        distribution[method] = {
            "caps": fields, "complete": complete,
            "any_cap_over_two_seed_box_pairs": len(flagged_cases) if complete else None,
            "any_cap_over_two_distinct_briefs": len({brief for brief, _ in flagged_cases}) if complete else None,
        }
    return distribution


def _tier(main_success, strata):
    """Classify the preregistered reporting scenario without changing any promotion endpoint."""
    if not main_success["complete"]:
        return {"tier": None, "tier_reason": "awaiting_complete_primary", "tier_evidence": []}
    if main_success["passed"] is False:
        return {"tier": 3, "tier_reason": "main_endpoint_failed", "tier_evidence": []}

    conflict, remainder = (strata["by_subset"][label]["comparisons"] for label in ("conflict", "other"))
    evidence = []
    for baseline in PRIMARY_BASELINES:
        key = f"full/{baseline}"
        for field, direction in phase0.PHYSICAL.items():
            inner, outer = conflict[key][field], remainder[key][field]
            sign = -1 if direction == "less" else 1
            if (inner["status"] == outer["status"] == "complete"
                    and sign * inner["mean_difference"] < 0 < sign * outer["mean_difference"]):
                evidence.append({"kind": "conflict_direction_reversal", "baseline": baseline, "metric": field,
                                 "conflict_mean_difference": inner["mean_difference"],
                                 "other_mean_difference": outer["mean_difference"]})
    for baseline in phase0.GUARD_BASELINES:
        row = conflict[f"full/{baseline}"]["clip_score"]
        for brief in KEYWORD_CASES:
            delta = row.get("paired_box_differences", {}).get(brief)
            if delta is not None and round(delta - phase0.CLIP_MARGIN, phase0.RANK_DECIMALS) < 0:
                evidence.append({"kind": "keyword_case_clip_below_margin", "baseline": baseline,
                                 "brief_id": brief, "mean_difference": delta})
    return {"tier": 2 if evidence else 1,
            "tier_reason": "main_passed_local_degradation" if evidence else "main_passed",
            "tier_evidence": evidence}


def _scope(index):
    counts = {method: {variant: 0 for variant in VARIANTS} for method in METHODS}
    for method, variant, _, _ in index:
        counts[method][variant] += 1
    expected = len(BRIEFS) * len(SEEDS)
    return {"state": "holdout_input", "included_methods": [method for method in METHODS if any(counts[method].values())],
            "score_rows_by_method_and_variant": counts, "expected_rows_per_method_and_variant": expected,
            "full_present": bool(sum(counts["full"].values())),
            "all_registered_test_slots_present": len(index) == len(METHODS) * len(VARIANTS) * expected}


def _hex_exact(name, value, width):
    if not isinstance(value, str) or not re.fullmatch(rf"[0-9a-f]{{{width}}}", value):
        raise ValueError(f"Require the frozen {name} ({width} lowercase hexadecimal digits)")
    return value


def analyze(rows, sets, *, full_configuration_sha256, implementation_commit, preregistration_commit):
    """Analyze matched three-seed box means and keep the registered sizes even when values are missing."""
    full_hash = _hex_exact("K3 configuration SHA-256", full_configuration_sha256, 64)
    impl = _hex_exact("K3 implementation commit", implementation_commit, 40)
    prereg = _hex_exact("Task 34 preregistration commit", preregistration_commit, 40)
    index = _index(rows)
    subsets = phase0._sets(sets)
    primary = phase0._physical_family(index, phase0.PRIMARY, PRIMARY_BASELINES)
    legacy = phase0._physical_family(index, phase0.LEGACY, PRIMARY_BASELINES)
    clip = phase0._family(phase0._contrast(index, "full", method, "clip_score", alternative="greater",
                                          null=phase0.CLIP_MARGIN, preferred="greater")
                         for method in phase0.GUARD_BASELINES)
    stripe = _stripe_guard(index)
    secondary = {
        name: phase0._family(phase0._contrast(index, "full", method, field, variant,
                                              preferred="greater" if field in phase0.PREFER_HIGH else "less")
                            for field, method in product(fields, phase0.PRIMARY_BASELINES))
        for name, (variant, fields) in phase0.SECONDARY.items()
    }
    matched_descriptive = {
        name: {field: phase0._descriptive(index, "full", MATCHED_BASELINE, field, BRIEFS, SEEDS,
                                        variant=variant)
               for field in fields}
        for name, (variant, fields) in phase0.SECONDARY.items()
    }
    aux = phase0._family([
        *(phase0._contrast(index, "full", method, field, alternative=direction,
                           preferred="less" if field == "stripe_index" else direction)
          for (field, direction), method in product(phase0.PRIMARY.items(), phase0.AUX_BASELINES)),
        *(phase0._contrast(index, "full", method, field, variant,
                           preferred="greater" if field in phase0.PREFER_HIGH else "less")
          for variant, fields in phase0.SECONDARY.values()
          for field, method in product(fields, phase0.AUX_BASELINES)),
        *(phase0._contrast(index, "full", method, "clip_score", preferred="greater")
          for method in phase0.AUX_BASELINES),
    ])
    strata = _strata(index, subsets)
    success = phase0._main_success(primary, legacy, stripe, clip)
    return {
        "protocol": "e02-step2-k3-box-paired-v1",
        "full_configuration_sha256": full_hash, "implementation_commit": impl, "preregistration_commit": prereg,
        "input_scope": _scope(index), "statistical_unit": "brief_box", "n_registered_boxes": len(BRIEFS),
        "seeds": list(SEEDS), "bootstrap_seed": phase0.BOOTSTRAP_SEED, "sign_flip_seed": phase0.SIGN_FLIP_SEED,
        "resamples": phase0.RESAMPLES, "primary_variant": "preflight", "rank_decimals": phase0.RANK_DECIMALS,
        "alpha": phase0.ALPHA, "clip_margin": phase0.CLIP_MARGIN,
        "success": {**success, **_tier(success, strata)},
        "primary": primary, "legacy_corroboration": legacy, "clip_guard": clip, "stripe_guard": stripe,
        "secondary": secondary, "matched_baseline_descriptive": matched_descriptive, "auxiliary": aux,
        "expected_ablation_directions": ABLATIONS, "ablations": _ablation_family(index),
        "strata": strata, "cap_ring_texture_ratios": _ratio_distribution(index),
        "analysis_notes": {
            "original_score_variant": "preflight; corresponding original-window seam and bleed metrics",
            "unchanged_task26_inference": "Wilcoxon conditional midranks, paired sign flips, BCa box resampling",
            "secondary": "Task 26 inferential families unchanged; B2-regional-M secondary values descriptive",
            "crop_review": "Registered secondary endpoint; incomplete blind labels have no place in primary success",
            "ablation_contrasts": "Two sided, consistent with Task 26; direction assessed on Ablation minus Full",
            "stress_and_dev": "Separate descriptive cohorts",
        },
    }
