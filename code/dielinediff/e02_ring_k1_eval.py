"""Task 29 DEV-only promotion under the unchanged E02 gates."""

from math import isfinite
from pathlib import Path
from statistics import mean

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import BENCHMARK_BASELINES, VARIANTS, score_input
from .e02_capfix_eval import cap_six
from .e02_capgeom_eval import _cohort, _write_csv, stripe_sources
from .e02_captexture_eval import ENERGIES, INTERIOR_FRACTION, _number
from .e02_k2_lock_eval import ARTIFACT_TYPES, _observations
from .e02_uniform_ring_eval import CAP_RATIO_LIMIT, gate_for_seed, textures


SEEDS = (42, 1234)
INCUMBENT = "k2"
CANDIDATES = ("rk1", "rk1j")
FAIR_BASELINE = "b2_regional_k1"
METHODS = (INCUMBENT, *CANDIDATES, *BENCHMARK_BASELINES, FAIR_BASELINE)
CAPS = ("top", "bottom")
RETENTION = tuple(f"{cap}_texture_retention_2x" for cap in CAPS)
QUALITY_MARGINS = {
    "non_native_7_sdr": ("lower", 0.0),
    "non_native_7_lpips": ("lower", 0.02),
    "bleed_fill_pct": ("higher", 3.0),
    "bleed_fill_v2_pct": ("higher", 3.0),
    "wrap_lb_delta_e00": ("lower", 1.0),
    "clip_score": ("higher", 0.02),
    "image_reward": ("higher", 0.10),
}
STRIPE_LIMITS = {42: 1.10, 1234: 1.14}
CHECKS = ("stripe_v1", "frozen_gate", "paired_quality", "lid_texture", "content")


def _configured_promotion(experiment, promotion):
    settings = experiment.rk["promotion"] if promotion is None else promotion
    expected_keys = {"stripe_v1", *QUALITY_MARGINS}
    if set(settings) != expected_keys or settings["stripe_v1"] != STRIPE_LIMITS:
        raise ValueError("Task 29 requires the registered two stripe thresholds and noninferiority fields")
    for key, (direction, margin) in QUALITY_MARGINS.items():
        if settings[key] != {"direction": direction, "margin": margin}:
            raise ValueError(f"Task 29 promotion configuration differs at {key}")
    return settings


def _index(groups_by_seed):
    if set(groups_by_seed) != set(SEEDS):
        raise ValueError("Task 29 needs both registered DEV seeds")
    indexed = {}
    for seed in SEEDS:
        groups = groups_by_seed[seed]
        if set(METHODS) - set(groups):
            raise ValueError(f"Missing Task 29 method at seed {seed}: {sorted(set(METHODS) - set(groups))}")
        indexed[seed] = {}
        for method in METHODS:
            current = _cohort(groups[method], seed=seed)
            if any(job.atlas.method != method or set(scores) != set(VARIANTS) for job, scores in current.values()):
                raise ValueError(f"Incorrect grouped atlas or variants for {method} at seed {seed}")
            indexed[seed][method] = current
    return indexed


def _source_id(indexed):
    """Reject stale score pairs before deciding or emitting any trial output."""
    evidence = {}
    for seed, methods in indexed.items():
        for method, cohort in methods.items():
            for brief, (job, variants) in cohort.items():
                record = read_json(job.score)
                identity = score_input(job)
                if record["input"] != identity or record["variants"] != variants:
                    raise ValueError(f"Stale or modified Task 29 score pair: {job.score}")
                evidence[f"{seed}/{method}/{brief}"] = {
                    **identity, "score_sha256": file_hash(job.score), "preflight_sha256": file_hash(job.preflight),
                }
    return evidence


def content_request(groups, method, *, seed):
    """Request box-level Task 24 review over the native lids and four ring faces."""
    if seed not in SEEDS or method not in (INCUMBENT, *CANDIDATES):
        raise ValueError("Content requests are limited to K2 and the two RK1 recipes on DEV")
    cohort = _cohort(groups[method], seed=seed)
    if any(job.atlas.method != method for job, _ in cohort.values()):
        raise ValueError(f"Content request cohort is not {method}/{seed}")
    samples = {brief: {"raw_sha256": file_hash(job.atlas.path)} for brief, (job, _) in cohort.items()}
    payload = {"protocol": "e02-ring-k1-native-content-v1", "method": method, "seed": seed,
               "panels": ["T", "Btm", "F", "L", "B", "R"], "standard": "Task 24",
               "artifact_types": list(ARTIFACT_TYPES), "samples": samples}
    return {**payload, "fingerprint": stable_hash(payload)}


def _review(reviews, method, seed):
    return (reviews or {}).get(method, {}).get(str(seed))


def _content(groups, method, seed, review):
    request = content_request(groups, method, seed=seed)
    if review is None:
        return None, request
    if not isinstance(review, dict) or review.get("fingerprint") != request["fingerprint"]:
        raise ValueError(f"Stale content review for {method}/{seed}")
    if not isinstance(review.get("samples"), dict):
        raise ValueError(f"Content review must provide ten sample records for {method}/{seed}")
    observations = _observations(groups[method], seed, review["samples"])
    return {**observations, "fingerprint": review["fingerprint"], "samples": review["samples"]}, request


def _content_comparison(actual, reference):
    if actual is None or reference is None:
        return {"complete": False, "passed": None, "candidate": actual, "k2": reference}
    new_types = [kind for kind in actual["types"] if kind not in reference["types"]]
    return {"complete": True, "passed": actual["count"] <= reference["count"] and not new_types,
            "candidate": actual, "k2": reference, "new_types": new_types,
            "count_difference": actual["count"] - reference["count"]}


def _mean_score(cohort, key, variant="preflight"):
    return mean(_number(scores[variant].get(key), key) for _, scores in cohort.values())


def _quality(cohort, incumbent, config):
    metrics = {}
    for key in QUALITY_MARGINS:
        direction, margin = config[key]["direction"], config[key]["margin"]
        value, reference = (_mean_score(group, key) for group in (cohort, incumbent))
        limit = reference + margin if direction == "lower" else reference - margin
        passed = value <= limit if direction == "lower" else value >= limit
        metrics[key] = {"value": value, "k2": reference, "difference": value - reference,
                        "direction": direction, "margin": margin, "limit": limit, "passed": passed}
    return {"passed": all(row["passed"] for row in metrics.values()), "metrics": metrics}


def _texture_mean(rows, key):
    return mean(_number(info.get(key), key) for info in rows.values())


def _over_limit(rows):
    flagged = []
    for brief, info in rows.items():
        ring = _number(info.get("ring_interior_texture_energy"), "ring_interior_texture_energy")
        maximum = CAP_RATIO_LIMIT * ring
        for label, key in zip(CAPS, ENERGIES, strict=True):
            lid = _number(info.get(key), key)
            if lid > maximum:
                flagged.append({"brief_id": brief, "cap": label, "value": lid, "limit": maximum,
                                "cap_to_ring_ratio": lid / ring if ring > 0 else None})
    return flagged


def _lid_guards(actual, incumbent, original_baseline):
    if actual.keys() != incumbent.keys() or actual.keys() != original_baseline.keys():
        raise ValueError("Task 29 needs paired texture inputs for all ten registered briefs")
    minimum, retention = {}, {}
    for label, energy, scale in zip(CAPS, ENERGIES, RETENTION, strict=True):
        current = _texture_mean(actual, energy)
        floor = INTERIOR_FRACTION * _texture_mean(original_baseline, energy)
        minimum[label] = {"value": current, "limit": floor, "passed": current >= floor}
        value, reference = (_texture_mean(group, scale) for group in (actual, incumbent))
        retention[label] = {"value": value, "k2": reference, "difference": value - reference,
                            "passed": value >= reference}
    over, before = map(_over_limit, (actual, incumbent))
    maximum = {"passed": len(over) <= len(before), "ratio_limit": CAP_RATIO_LIMIT,
               "candidate_count": len(over), "k2_count": len(before), "candidate": over, "k2": before}
    return {"passed": maximum["passed"] and all(r["passed"] for r in (*minimum.values(), *retention.values())),
            "minimum_texture": minimum, "maximum_texture": maximum, "retention_2x": retention}


def _frozen_gate(experiment, groups, method, seed, folds):
    review = _review(folds, method, seed)
    gate = gate_for_seed(experiment, groups, method, seed=seed, visual=review)
    if review is not None and gate["visual_review"] is None:
        raise ValueError(f"Stale or incomplete native fold review for {method}/{seed}")
    return gate


def _seed_decision(method, seed, indexed, physical, promotion, gate, observation, control, request):
    stripe = _mean_score(indexed[method], "stripe_index")
    k2_stripe = _mean_score(indexed[INCUMBENT], "stripe_index")
    own_limit = promotion["stripe_v1"][seed]
    quality = _quality(indexed[method], indexed[INCUMBENT], promotion)
    lids = _lid_guards(physical[method], physical[INCUMBENT], physical["b2_regional"])
    content = _content_comparison(observation, control)
    gate_ready = gate["visual_review"] is not None
    objective = all(entry["objective_passed"] if tag == "fold_stripe" else entry["passed"]
                    for tag, entry in gate["checks"].items())
    frozen_pass = gate["passed"] if gate_ready else (None if objective else False)
    checks = {"stripe_v1": stripe <= own_limit, "frozen_gate": frozen_pass,
              "paired_quality": quality["passed"], "lid_texture": lids["passed"], "content": content["passed"]}
    complete = gate_ready and content["complete"]
    return {"checks": checks, "complete": complete, "passed": complete and all(checks.values()),
            "failed_checks": [key for key, passed in checks.items() if passed is False],
            "pending_checks": [key for key, passed in checks.items() if passed is None],
            "stripe": {"value": stripe, "limit": own_limit, "k2": k2_stripe, "no_worse_than_k2": stripe <= k2_stripe},
            "frozen_gate": gate, "paired_quality": quality, "lid_texture": lids, "content": content,
            "content_request": request}


def _candidate_decision(method, seeds):
    complete = all(report["complete"] for report in seeds.values())
    failed = [check for check in CHECKS if any(row["checks"][check] is False for row in seeds.values())]
    passed = complete and not failed
    exception = (method == "rk1" and complete and failed == ["stripe_v1"]
                 and all(row["stripe"]["no_worse_than_k2"] for row in seeds.values()))
    return {"complete": complete, "passed": passed, "only_stripe_exception": exception,
            "failed_checks": failed, "mean_stripe_v1": mean(row["stripe"]["value"] for row in seeds.values()),
            "seeds": seeds}


def _select(methods):
    complete = all(methods[method]["complete"] for method in CANDIDATES)
    passing = [method for method in CANDIDATES if methods[method]["passed"]]
    promoted = min(passing, key=lambda name: (methods[name]["mean_stripe_v1"], CANDIDATES.index(name)),
                   default=None) if complete else None
    exception = complete and promoted is None and methods["rk1"]["only_stripe_exception"]
    reason = "awaiting_reviews"
    if complete:
        reason = "passed_both_seeds" if promoted else ("rk1_only_absolute_stripe_failed" if exception else "no_candidate_passed")
    return {"complete": complete, "selected": promoted, "passed": promoted is not None,
            "rk1_only_stripe_exception": exception, "reason": reason}


def _score_summary(indexed):
    table = {}
    for method, cohort in indexed.items():
        table[method] = {}
        for variant in VARIANTS:
            rows = [{**pair[variant], **cap_six(pair[variant])} for _, pair in cohort.values()]
            keys = sorted(set().union(*(row.keys() for row in rows)))
            means = {}
            for key in keys:
                values = [row.get(key) for row in rows]
                if all(type(value) in (int, float) and isfinite(value) for value in values):
                    means[key] = mean(values)
            for label, field in (("maximum_elapsed_seconds", "elapsed_seconds"),
                                 ("maximum_peak_memory_mib", "peak_memory_mib")):
                if field in means:
                    means[label] = max(row[field] for row in rows)
            table[method][variant] = {"n": len(rows), **means}
    return table


def evaluate_promotion(experiment, groups_by_seed, *, content=None, folds=None, texture=None, promotion=None):
    """Evaluate both candidates independently on both exact DEV cohorts."""
    settings = _configured_promotion(experiment, promotion)
    indexed = _index(groups_by_seed)
    evidence = _source_id(indexed)
    candidates = {method: {} for method in CANDIDATES}
    reports = {}
    for seed in SEEDS:
        groups = groups_by_seed[seed]
        names = (INCUMBENT, *CANDIDATES, "b2_regional")
        physical = textures({name: groups[name] for name in names}, seed=seed) if texture is None else texture[seed]
        observation, requests = {}, {}
        for method in (INCUMBENT, *CANDIDATES):
            observation[method], requests[method] = _content(groups, method, seed, _review(content, method, seed))
        controls = {"frozen_gate": _frozen_gate(experiment, groups, INCUMBENT, seed, folds),
                    "content": observation[INCUMBENT], "content_request": requests[INCUMBENT],
                    "lid_texture": _lid_guards(physical[INCUMBENT], physical[INCUMBENT], physical["b2_regional"])}
        for method in CANDIDATES:
            gate = _frozen_gate(experiment, groups, method, seed, folds)
            candidates[method][str(seed)] = _seed_decision(
                method, seed, indexed[seed], physical, settings, gate, observation[method],
                observation[INCUMBENT], requests[method],
            )
        reports[str(seed)] = {"k2": controls, "mean_scores": _score_summary(indexed[seed]), "lid_texture": physical}
    methods = {method: _candidate_decision(method, seeds) for method, seeds in candidates.items()}
    return {**_select(methods), "methods": methods, "seeds": reports, "variant_for_gates": "preflight",
            "criteria": settings, "source_evidence": evidence, "original_baselines": list(BENCHMARK_BASELINES),
            "supplemental_baseline": FAIR_BASELINE,
            "ranking": ["lower_two_seed_mean_frozen_v1", "registered_recipe_order"]}


def write_results(experiment, groups_by_seed, decision):
    """Publish per-atlas raw/preflight scores and each native-fold stripe contribution."""
    indexed = _index(groups_by_seed)
    evidence = _source_id(indexed)
    if evidence != decision["source_evidence"]:
        raise ValueError("Task 29 sources changed after the promotion evaluation")
    rows, fold_rows, breakdown = [], [], {}
    for seed in SEEDS:
        seed_table = decision["seeds"][str(seed)]
        selected = {method: groups_by_seed[seed][method] for method in METHODS}
        folds, summary = stripe_sources(selected, seed=seed)
        breakdown[str(seed)] = summary
        fold_rows.extend(folds)
        stripe_by_case = {(row["method"], row["brief_id"]): row for row in folds if row["controls_whole_stripe"]}
        for method, cohort in indexed[seed].items():
            if method == INCUMBENT:
                review = seed_table["k2"]["content"]
            elif method in CANDIDATES:
                review = decision["methods"][method]["seeds"][str(seed)]["content"]["candidate"]
            else:
                review = None
            for brief, (job, pair) in cohort.items():
                identity = evidence[f"{seed}/{method}/{brief}"]
                annotations = review["samples"][brief] if review is not None else {}
                base = {"method": method, "seed": seed, "brief_id": brief,
                        "continuous": job.atlas.brief.get("continuous"),
                        "controlling_fold": stripe_by_case[method, brief]["fold"],
                        "raw_sha256": identity["atlas_sha256"], "score_sha256": identity["score_sha256"],
                        **{f"content_{kind}": annotations.get(kind) for kind in ARTIFACT_TYPES}}
                physical = seed_table["lid_texture"].get(method, {}).get(brief, {})
                for variant in VARIANTS:
                    scores = pair[variant]
                    rows.append({**base, "variant": variant, **scores, **cap_six(scores), **physical})
    output = Path(experiment.output)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "results-ring-k1.csv", rows)
    _write_csv(output / "ring-k1-folds.csv", fold_rows)
    evaluation = {**decision, "stripe_breakdown": breakdown}
    write_json(output / "ring-k1-decision.json", evaluation)
    return evaluation
