"""Task 24 acceptance: existing E02 gates, calibrated lid review, and K5 selection."""

from math import isfinite
from statistics import mean

from .e01 import read_json
from .e01b import file_hash
from .e02_cap_energy_curves import CAP_FACES, CAP_FOLDS, tangential_energy
from .e02_capgeom_eval import _cohort
from .e02_captexture_eval import PRIMARY_DIRECTIONS
from .e02_uniform_ring_eval import _hard_constraints, _method_mean, gate_for_seed, textures
from .metrics.physical import PhysicalEvaluator


SEEDS = (42, 1234)
BLIND_BASELINES = ("b2", "b2_post", "b2_regional")
ARTIFACT_TYPES = ("collage", "ghosting", "mirror_repeat")
EDGE_GUARDS = ("T_native", "Btm_native")
EDGE_RATIO_MINIMUM = 0.95
K5_SEED = 42
K5_MINIMUM_OBJECTIVES = 4


def _seed_reviews(blind, seed):
    return (blind or {}).get(str(seed), {})


def _observations(entries, seed, reviews):
    if reviews is None:
        return None
    cohort = _cohort(entries, seed=seed)
    if set(reviews) != set(cohort):
        raise ValueError(f"Blind review needs exactly ten registered lid pairs at seed {seed}")
    flags = {kind: [] for kind in ARTIFACT_TYPES}
    for brief, (job, _) in cohort.items():
        entry = reviews[brief]
        if (not isinstance(entry, dict) or entry.get("raw_sha256") != file_hash(job.atlas.path)
                or any(type(entry.get(kind)) is not bool for kind in flags)
                or not isinstance(entry.get("notes"), str) or not entry["notes"].strip()):
            raise ValueError(f"Blind review does not match the real {job.atlas.method}/{brief}-{seed} atlas")
        for kind in ARTIFACT_TYPES:
            if entry[kind]:
                flags[kind].append(brief)
    marked = sorted({name for briefs in flags.values() for name in briefs})
    return {"count": len(marked), "flagged_briefs": marked, "types": [k for k, v in flags.items() if v],
            "by_type": flags}


def blind_cap_gate(groups, method, *, seed, blind):
    """Compare candidate boxes to the archived J0 and the best calibrated baseline."""
    if seed not in SEEDS:
        raise ValueError("Blind comparisons require a registered Task 24 seed")
    methods = (*BLIND_BASELINES, "j0", method)
    reviewed = _seed_reviews(blind, seed)
    missing = [name for name in methods if name not in reviewed]
    if missing:
        return {"complete": False, "passed": False, "missing": missing}
    outcomes = {name: _observations(groups[name], seed, reviewed[name]) for name in methods}
    best_count = min(outcomes[name]["count"] for name in BLIND_BASELINES)
    ties = tuple(name for name in BLIND_BASELINES if outcomes[name]["count"] == best_count)
    best = ties[0]
    incumbent = outcomes["j0"]
    candidate = outcomes[method]
    ceiling = min(incumbent["count"], best_count)
    allowed = set(incumbent["types"]) | set(outcomes[best]["types"])
    novel = [kind for kind in candidate["types"] if kind not in allowed]
    return {
        "complete": True, "passed": candidate["count"] <= ceiling and not novel,
        "candidate": candidate, "incumbent": incumbent, "baseline_counts": {
            name: outcomes[name]["count"] for name in BLIND_BASELINES
        },
        "best_baseline": best, "best_baseline_ties": list(ties),
        "best_baseline_review": outcomes[best], "maximum_flagged_boxes": ceiling,
        "flagged_boxes_over_limit": max(0, candidate["count"] - ceiling),
        "allowed_types": [kind for kind in ARTIFACT_TYPES if kind in allowed], "new_types": novel,
    }


def _lock_guards(guards, *, seed, edge_guard):
    if seed == 42:
        required = {key: guards[key]["passed"] for key in ("hardware", "clip", "image_reward", "maximum_texture")}
        required["minimum_texture"] = all(lid["passed"] for lid in guards["minimum_texture"].values())
    elif edge_guard is not None:
        required = {key: guards[key]["passed"] for key in ("hardware", "clip", "image_reward")}
    else:
        required = {}
    if edge_guard is not None:
        required["native_cap_edge_energy"] = edge_guard["passed"]
    return required


def evaluate_seed(experiment, groups, method, *, seed, blind=None, fold_review=None, texture=None, edges=None):
    """Keep the Task 07/15 five-check gate and the two independent visual reviews."""
    gate = gate_for_seed(experiment, groups, method, seed=seed, visual=fold_review)
    if fold_review is not None and gate["visual_review"] is None:
        raise ValueError(f"Original-pixel fold review does not bind {method} at seed {seed}")
    caps = blind_cap_gate(groups, method, seed=seed, blind=blind)
    names = (method, "b2_regional")
    if texture is None:
        texture = textures({name: groups[name] for name in names}, seed=seed)
    measured, reference = (_method_mean(groups[name], texture[name], seed=seed) for name in names)
    guards = _hard_constraints(groups[method], measured, texture[method], reference,
                               experiment.config["gate"], seed=seed)
    edge_guard = None
    if method.startswith("k5"):
        if edges is None:
            edges = {name: edge_texture(groups[name], seed=seed)[0] for name in ("k2", method)}
        comparison = _edge_comparison(edges[method], edges["k2"])
        edge_guard = {"passed": all(comparison[key]["within_5_percent"] for key in EDGE_GUARDS),
                      "compared_to": "k2", "comparisons": comparison}
    required_guards = _lock_guards(guards, seed=seed, edge_guard=edge_guard)
    meets_guards = all(required_guards.values())
    complete = gate["visual_review"] is not None and caps["complete"]
    return {
        **gate, "five_gates_passed": gate["passed"], "blind_cap_gate": caps,
        "hard_constraints": guards, "texture_means": measured, "edge_guard": edge_guard,
        "guards_used_for_lock": list(required_guards), "qualifying_guards_passed": meets_guards,
        "complete": complete, "passed": complete and gate["passed"] and caps["passed"] and meets_guards,
    }


def edge_texture(entries, *, seed):
    """Measure each cap's own texture from its native fold and three non-native folds."""
    evaluators, curves, values = {}, [], {}
    for brief, (job, _) in _cohort(entries, seed=seed).items():
        geometry = job.atlas.geometry
        if geometry not in evaluators:
            evaluators[geometry] = PhysicalEvaluator(geometry, device="cpu")
        evaluator = evaluators[geometry]
        faces = evaluator._physical_faces(evaluator._native_atlas(job.atlas.path))
        groups = {f"{face}_{kind}": [] for face in CAP_FACES for kind in ("native", "non_native")}
        for seam in evaluator.seams:
            fold = f"{seam['a']['face']}-{seam['b']['face']}"
            native = fold in CAP_FOLDS
            for side in (seam["a"], seam["b"]):
                face, edge = side["face"], side["edge"]
                if face not in CAP_FACES:
                    continue
                values_per_mm = tangential_energy(faces[face], edge)
                groups[f"{face}_{'native' if native else 'non_native'}"].append(float(values_per_mm[:3].mean()))
                curves.extend({"brief_id": brief, "fold": fold, "cap": face, "edge": edge,
                               "native": native, "start_mm": mm, "end_mm": mm + 1,
                               "energy": float(value)} for mm, value in enumerate(values_per_mm))
        for face in CAP_FACES:
            if len(groups[f"{face}_native"]) != 1 or len(groups[f"{face}_non_native"]) != 3:
                raise ValueError(f"Incomplete physical cap adjacency for {face}")
        values[brief] = {label: mean(values) for label, values in groups.items()}
    return values, curves


def _edge_comparison(candidate, control):
    if candidate.keys() != control.keys():
        raise ValueError("K5 near-fold energy must be paired on the same ten briefs")
    results = {}
    for key in next(iter(control.values())):
        reference = mean(row[key] for row in control.values())
        actual = mean(row[key] for row in candidate.values())
        limit = reference * EDGE_RATIO_MINIMUM
        cases = {brief: {"value": row[key], "reference": control[brief][key],
                         "ratio": row[key] / control[brief][key] if control[brief][key] > 0 else None}
                 for brief, row in candidate.items()}
        results[key] = {"value": actual, "reference": reference, "minimum": limit,
                        "ratio": actual / reference if reference > 0 else None,
                        "applies_to_gate": key in EDGE_GUARDS, "within_5_percent": actual >= limit,
                        "per_box": cases}
    return results


def compare_k5(experiment, groups42, methods, *, blind=None, texture=None, edges=None):
    """Apply the registered seed-42 promotion rules under the original E02 protocol."""
    methods = tuple(methods)
    if len(methods) != 2 or len(set(methods)) != 2 or {"k2", "b2_regional"} & set(methods):
        raise ValueError("K5 needs the two distinct preregistered methods")
    names = ("k2", "b2_regional", *methods)
    config = experiment.config["gate"]
    if texture is None:
        texture = textures({name: groups42[name] for name in names}, seed=K5_SEED)
    measured = {name: _method_mean(groups42[name], texture[name], seed=K5_SEED) for name in names}
    if edges is None:
        edges = {name: edge_texture(groups42[name], seed=K5_SEED)[0] for name in ("k2", *methods)}
    baseline_gate = gate_for_seed(experiment, groups42, "k2", seed=K5_SEED)["checks"]["fold_stripe"]
    ceiling = baseline_gate["threshold"]
    reviews = _seed_reviews(blind, K5_SEED)
    results = {}
    for method in methods:
        actual = measured[method]
        guards = _hard_constraints(groups42[method], actual, texture[method], measured["b2_regional"],
                                   config, seed=K5_SEED)
        comparisons = {key: {"value": actual[key], "k2": measured["k2"][key],
                             "difference": actual[key] - measured["k2"][key]}
                       for key in PRIMARY_DIRECTIONS}
        for key, result in comparisons.items():
            result["no_worse"] = PRIMARY_DIRECTIONS[key] * result["difference"] >= 0
        count = sum(result["no_worse"] for result in comparisons.values())
        edge = _edge_comparison(edges[method], edges["k2"])
        edge_passed = all(edge[key]["within_5_percent"] for key in EDGE_GUARDS)
        visual = _observations(groups42[method], K5_SEED, reviews.get(method))
        zero = visual is not None and visual["count"] == 0
        criteria = {"default_guards": guards["passed"], "edge_guard": edge_passed,
                    "zero_flagged_boxes": zero, "at_least_four_noninferior": count >= K5_MINIMUM_OBJECTIVES,
                    "stripe_at_or_below_limit": actual["stripe_index"] <= ceiling}
        results[method] = {
            "checks": criteria, "eligible": all(criteria.values()), "no_worse_count": count,
            "objectives_vs_k2": comparisons, "means": actual,
            "stripe": {"value": actual["stripe_index"], "threshold": ceiling, "baseline": baseline_gate["baseline"],
                       "over_limit": max(0.0, actual["stripe_index"] - ceiling)},
            "edge_comparisons": edge, "blind_review": visual, "hard_constraints": guards,
        }
    complete = all(row["blind_review"] is not None for row in results.values())
    eligible = [name for name in methods if results[name]["eligible"]]
    selected = min(eligible, key=lambda name: (-results[name]["no_worse_count"],
                                              results[name]["means"]["stripe_index"], methods.index(name)),
                   default=None) if complete else None
    return {"seed": K5_SEED, "complete": complete, "selected": selected, "methods": results,
            "k2_means": measured["k2"], "k2_edge_energy": edges["k2"],
            "edge_guard_definition": "Mean of ten cap-side frozen tangential energies on each original native fold, 0–3 mm; the other three sides are diagnostic."}


def _paired_gate(reviews, method):
    reviews = reviews or {}
    reindexed = {int(seed): report for seed, report in reviews.items()}
    if set(reindexed) - set(SEEDS):
        raise ValueError("Only registered seed gates may contribute to lock")
    for seed, row in reindexed.items():
        if row["selected"] != method or int(row["seed"]) != seed:
            raise ValueError(f"Cannot reuse a different recipe's acceptance evidence to lock {method}")
    complete = set(reindexed) == set(SEEDS) and all(r["complete"] for r in reindexed.values())
    return {"complete": complete, "passed": complete and all(r["passed"] for r in reindexed.values()),
            "seeds": {str(seed): report for seed, report in sorted(reindexed.items())}}


def lock_recipe(k2_by_seed, *, k5_trial=None, k5_by_seed=None):
    """Give a promoted K5 replication priority, falling back to fully verified K2."""
    control = _paired_gate(k2_by_seed, "k2")
    if k5_trial is None or not k5_trial["complete"]:
        return {"selected": None, "complete": False, "passed": False,
                "reason": "awaiting_k5_trial", "k2": control, "k5": None}
    promoted = k5_trial["selected"]
    challenger = _paired_gate(k5_by_seed, promoted) if promoted else None
    if promoted and not challenger["complete"]:
        return {"selected": None, "complete": False, "passed": False, "reason": "awaiting_k5_replication",
                "k2": control, "k5": challenger}
    if promoted and challenger["passed"]:
        return {"selected": promoted, "complete": True, "passed": True,
                "reason": "k5_passed_both_seeds", "k2": control, "k5": challenger}
    selected = "k2" if control["passed"] else None
    return {"selected": selected, "complete": control["complete"], "passed": bool(selected),
            "reason": "k2_passed_both_seeds" if selected else ("neither_passed" if control["complete"]
                                                              else "awaiting_k2_replication"),
            "k2": control, "k5": challenger}


def verify_recipe_identity(groups_by_seed, method):
    """Bind the ten source records, two R0 registries and one unchanged recipe across seeds."""
    records = {}
    for seed in SEEDS:
        group = _cohort(groups_by_seed[seed][method], seed=seed)
        for brief, (job, _) in group.items():
            record = read_json(job.atlas.metadata)
            if (record["brief_id"], record["seed"], record["method"]) != (brief, seed, method):
                raise ValueError(f"Incorrect recipe or seed in {job.atlas.metadata}")
            if record.get("raw_sha256") != file_hash(job.atlas.path) or not record["ring"]["matches_seed_ring"]:
                raise ValueError(f"Changed output or missing frozen R0 provenance at {method}/{brief}-{seed}")
            records[(seed, brief)] = record
    candidates = [row["candidate"] for row in records.values()]
    if any(candidate != candidates[0] for candidate in candidates[1:]):
        raise ValueError(f"{method} was reconfigured across its registered seed pair")
    return candidates[0]
