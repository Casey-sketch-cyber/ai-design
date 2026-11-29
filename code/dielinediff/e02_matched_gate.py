"""Task 30 DEV acceptance against the original and prompt-matched baselines."""

from hashlib import sha256
import json

from .e02 import BENCHMARK_BASELINES
from .e02_capgeom_eval import _cohort, _value
from .e02_captexture import DOCS
from .e02_k2_lock import SEEDS
from .e02_uniform_ring_eval import gate_for_seed


CANDIDATE = "k2"
MATCHED = "b2_regional_m"
BASELINES = (*BENCHMARK_BASELINES, MATCHED)
COMPARATORS = ("b2_regional", "b2_post", MATCHED)
DEV_METHODS = (CANDIDATE, *BASELINES)
SEAM_METRICS = ("non_native_7_sdr", "non_native_7_lpips")
BLEED_METRICS = ("bleed_fill_pct", "bleed_fill_v2_pct")
RUNTIME_METRICS = ("elapsed_seconds", "peak_memory_mib")
FIELDS = (*SEAM_METRICS, *BLEED_METRICS, "stripe_index", "clip_score", *RUNTIME_METRICS)
FOLD_REVIEW = DOCS / "k2-lock-fold-review.json"


def _scores(groups, seed):
    if set(groups) != set(DEV_METHODS):
        raise ValueError(f"Expected K2 and all six registered baselines for seed {seed}")
    indexed = {method: _cohort(groups[method], seed=seed) for method in DEV_METHODS}
    if any(job.atlas.method != method for method, cases in indexed.items() for job, _ in cases.values()):
        raise ValueError(f"Task 30 input method does not match its DEV cohort at seed {seed}")
    per_box = {
        brief: {
            method: {field: _value(cases[brief][1]["preflight"], field) for field in FIELDS}
            for method, cases in indexed.items()
        }
        for brief in indexed[CANDIDATE]
    }
    means = {
        method: {field: sum(case[method][field] for case in per_box.values()) / len(per_box) for field in FIELDS}
        for method in DEV_METHODS
    }
    sorted_groups = {method: list(cases.values()) for method, cases in indexed.items()}
    return sorted_groups, per_box, means


def _failure(per_box, means, check, metric, comparison, direction, *, factor=1.0, offset=0.0, strict=False):
    reference = means[comparison][metric]
    adverse = []
    for brief, case in per_box.items():
        actual, baseline = (case[method][metric] for method in (CANDIDATE, comparison))
        benchmark = baseline * factor + offset
        margin = direction * (actual - benchmark)
        if margin < 0 or (strict and margin == 0):
            adverse.append({"brief_id": brief, "k2": actual, "comparison": baseline,
                            "benchmark": benchmark, "margin": margin})
    adverse.sort(key=lambda row: (row["margin"], row["brief_id"]))
    return {"check": check, "metric": metric, "comparison": comparison, "k2_mean": means[CANDIDATE][metric],
            "comparison_mean": reference, "threshold": reference * factor + offset, "adverse_boxes": adverse}


def _rejudge_comparisons(checks, per_box, means):
    failures = []
    for name, fields, sign in (("seven_folded_seams", SEAM_METRICS, -1), ("bleed", BLEED_METRICS, 1)):
        choice = checks[name]
        for field in fields:
            entry = choice["metrics"][field]
            entry["baselines"][MATCHED] = means[MATCHED][field]
            lost = [method for method in COMPARATORS if sign * (entry["v3"] - entry["baselines"][method]) <= 0]
            entry["passed"] = not lost
            failures.extend(_failure(per_box, means, name, field, method, sign, strict=True) for method in lost)
        choice["passed"] = all(row["passed"] for row in choice["metrics"].values())
    return failures


def _rejudge_stripe(checks, per_box, means, review, factor):
    stripe = checks["fold_stripe"]
    values = {method: means[method]["stripe_index"] for method in DEV_METHODS}
    best = min(BASELINES, key=values.__getitem__)
    limit = factor * values[best]
    objective = values[CANDIDATE] <= limit
    original_pixel = stripe["visual_passed"]
    stripe.update(passed=objective and original_pixel, objective_passed=objective, baseline=best,
                  threshold=limit, means=values)
    failures = []
    if not objective:
        failures.append(_failure(per_box, means, "fold_stripe", "stripe_index", best, -1, factor=factor))
    if not original_pixel:
        marked = [{"brief_id": brief, "k2": 1, "comparison": 0, "benchmark": 0, "margin": -1,
                   "notes": row["notes"]} for brief, row in sorted(review["samples"].items())
                  if row["visible_artifact"]]
        failures.append({"check": "fold_stripe", "metric": "visible_artifact",
                         "comparison": "task24_native_fold_review", "k2_mean": len(marked),
                         "comparison_mean": 0, "threshold": 0, "adverse_boxes": marked})
    return failures


def _runtime_failures(check, means):
    failures = []
    for metric, name in zip(RUNTIME_METRICS, ("seconds_limit", "peak_mib_limit"), strict=True):
        limit = check[name]
        adverse = [{"brief_id": row["brief_id"], "k2": row[metric], "comparison": limit,
                    "benchmark": limit, "margin": limit - row[metric]}
                   for row in check["over_limit"] if row[metric] > limit]
        if adverse:
            failures.append({"check": "runtime", "metric": metric, "comparison": "absolute_limit",
                             "k2_mean": means[CANDIDATE][metric], "comparison_mean": None, "threshold": limit,
                             "adverse_boxes": sorted(adverse, key=lambda row: (row["margin"], row["brief_id"]))})
    return failures


def _evaluate_seed(experiment, groups, seed, review):
    groups, per_box, means = _scores(groups, seed)
    gate = gate_for_seed(experiment, groups, CANDIDATE, seed=seed, visual=review)
    if gate["visual_review"] is None:
        raise ValueError(f"Task 24 original-pixel verification does not bind the K2 archive at seed {seed}")
    config = experiment.config["gate"]
    checks = gate["checks"]
    failures = _rejudge_comparisons(checks, per_box, means)
    failures.extend(_rejudge_stripe(checks, per_box, means, review, config["stripe_factor"]))
    if not checks["clip"]["passed"]:
        failures.append(_failure(per_box, means, "clip", "clip_score", "b2", 1, offset=-config["clip_margin"]))
    failures.extend(_runtime_failures(checks["runtime"], means))
    failed_checks = [name for name, check in checks.items() if not check["passed"]]
    return {
        **gate, "passed": not failed_checks,
        "means": means, "per_box": per_box,
        "matched_vs_original": {field: means[MATCHED][field] - means["b2_regional"][field] for field in FIELDS},
        "failed_checks": failed_checks, "failures": failures,
    }


def evaluate_matched(experiment, groups_by_seed):
    """Recheck K2 on the two frozen DEV cohorts, preserving reviewed evidence and limits."""
    if set(groups_by_seed) != set(SEEDS):
        raise ValueError("Task 30 requires exactly the two registered DEV seeds")
    if experiment.config["gate"]["stripe_factor"] != 1.2:
        raise ValueError("Task 30 requires the frozen stripe factor of 1.2")
    payload = FOLD_REVIEW.read_bytes()
    reviews = json.loads(payload)["k2"]
    seeds = {str(seed): _evaluate_seed(experiment, groups_by_seed[seed], seed, reviews[str(seed)]) for seed in SEEDS}
    passed = all(result["passed"] for result in seeds.values())
    return {
        "protocol": "e02-matched-baseline-dev-v1", "complete": True,
        "branch": "A" if passed else "B", "passed": passed, "candidate": CANDIDATE,
        "baseline_methods": list(BASELINES), "primary_comparators": list(COMPARATORS),
        "seeds": seeds, "original_pixel_review_sha256": sha256(payload).hexdigest(),
    }
