"""DEV-only cap attribution, frozen gates, and one-shot selection."""

from collections import Counter
from decimal import Decimal
from math import isclose
from pathlib import Path
from statistics import fmean

from .e01b import file_hash, stable_hash
from .e02 import VARIANTS
from .e02_capfix_eval import cap_six
from .e02_capgeom_eval import _cohort, _value
from .e02_cap_seam_review import PROTOCOL as BLIND_PROTOCOL, ROUTE_BLIND_PROTOCOL, ROUTE_CANDIDATES
from .e02_matched_gate import BASELINES, BLEED_METRICS, COMPARATORS, FIELDS, SEAM_METRICS
from .e02_ring_k1_diagnostic import BRIEFS, SEEDS, measure_box
from .e02_uniform_ring_eval import gate_for_seed
from .metrics import _lpips_pairs
from .metrics.e02_physical import E02PhysicalEvaluator
from .metrics.physical import LPIPS_MM, PIXELS_PER_MM, PhysicalEvaluator


CANDIDATES = ("s1", "s2")
CONTROLS = ("j0", "k2")
CAP_FACES = ("T", "Btm")
METHODS = (*CONTROLS, *CANDIDATES, *BASELINES)
DIAGNOSTIC_METHODS = (*CONTROLS, "j1", "j3_g020", "k1_noj3", "k1_g030")
BLIND_METHODS = ("k2", *CANDIDATES)
PROTOCOL = "e02-cap-seam-dev-v1"
ROUTE_PROTOCOL = "e02-cap-route-dev-v1"
ROUTE_DIAGNOSTIC_METHODS = ("k2", "k2_s10", "k2_s1b")
RUBRIC = Path("docs/VISUAL_RUBRIC.md")
RUBRIC_VERSION = "step2-rubric-v1"
ARTIFACTS = ("collage", "ghosting", "mirror_repeat")
STRIPE_LIMITS = {42: 1.2528, 1234: 1.3832}
CAP_DELTA_E_LIMITS = {42: 4.3, 1234: 5.4}
BLEED_TOLERANCE_PP = 1.0
ENERGY_FRACTION = 0.9
LPIPS_TIE = 0.002
BLANK_MARGIN_BOXES = ("E01-001", "E01-003", "E01-007")
CAP_FOLDS = {"T": "F-T", "Btm": "B-Btm"}
SCORE_FIELDS = (*FIELDS, "top_seam_lpips", "bottom_seam_lpips", "cap_6_lpips", "cap_6_delta_e00")


def _protocol_candidates(protocol):
    if protocol == PROTOCOL:
        return CANDIDATES, "Task 32"
    if protocol == ROUTE_PROTOCOL:
        return ROUTE_CANDIDATES, "Task 33"
    raise ValueError(f"Unregistered cap evaluation protocol: {protocol}")


def _index(groups, seed, methods, *, task="Task 32"):
    if set(groups) != set(methods):
        raise ValueError(f"Unexpected {task} methods at seed {seed}")
    cohorts = {method: _cohort(groups[method], seed=seed) for method in methods}
    if any(job.atlas.method != method or set(scores) != set(VARIANTS)
           for method, cohort in cohorts.items() for job, scores in cohort.values()):
        raise ValueError(f"{task} source method or metric variants differ at seed {seed}")
    return cohorts


def stage0(groups):
    """Compare the four fixed historical-prompt probes and two archives at seed 1234."""
    seed = 1234
    cohorts = _index(groups, seed, DIAGNOSTIC_METHODS)
    fields = ("top_seam_lpips", "bottom_seam_lpips", "cap_6_lpips", "stripe_index")
    per_box = {
        brief: {
            method: {field: _value({**scores["preflight"], **cap_six(scores["preflight"])}, field)
                     for field in fields}
            for method, (_, scores) in ((name, cohort[brief]) for name, cohort in cohorts.items())
        }
        for brief in BRIEFS
    }
    strata = {}
    for name, briefs in (
        ("blank_margin", BLANK_MARGIN_BOXES),
        ("other", tuple(brief for brief in BRIEFS if brief not in BLANK_MARGIN_BOXES)),
    ):
        strata[name] = {
            "n_caps": 2 * len(briefs), "n_boxes": len(briefs), "briefs": list(briefs),
            "methods": {
                method: {field: fmean(per_box[brief][method][field] for brief in briefs) for field in fields}
                for method in DIAGNOSTIC_METHODS
            },
        }
    return {"seed": seed, "variant": "preflight", "strata": strata, "per_box": per_box,
            "fields": list(fields), "methods": list(DIAGNOSTIC_METHODS)}


def _cap_row(result):
    sides = {row["face"]: row for row in result["sides"] if row["face"] in CAP_FACES}
    if (len([row for row in result["sides"] if row["face"] in CAP_FACES]) != 2
            or set(sides) != set(CAP_FACES)
            or any(row["fold"] != CAP_FOLDS[face] for face, row in sides.items())):
        raise ValueError("Cap texture checks require exactly the F–T and B–Btm cap sides")
    observed = [row["blurred"] for row in sides.values() if row["blurred"] is not None]
    return {
        "cap_energy_0_3mm": fmean(row["near_energy"] for row in sides.values()),
        "cap_blurred_side_rate": fmean(observed) if observed else None,
        "n_cap_sides": len(sides), "n_valid_cap_sides": len(observed), "n_blurred_cap_sides": sum(observed),
        "cap_sides": sides,
    }


def cap_measures(indexed):
    """Reuse the frozen cap-side v1 extraction for the descriptive protections."""
    evaluators, output = {}, {}
    for method in indexed:
        if method in BASELINES:
            continue
        output[method] = {}
        for brief, (job, scores) in indexed[method].items():
            atlas = job.atlas
            geometry = atlas.geometry
            if geometry not in evaluators:
                evaluators[geometry] = PhysicalEvaluator(geometry)
            result = measure_box(evaluators[geometry], atlas.path)
            if any(not isclose(result["frozen_v1"], _value(scores[variant], "stripe_index"),
                               rel_tol=1e-12, abs_tol=1e-12) for variant in VARIANTS):
                raise ValueError(f"Cap texture extraction differs from frozen v1 at {atlas.identifier}")
            output[method][brief] = _cap_row(result)
    return output


def _scores(indexed, cap_data):
    per_box = {}
    for brief in BRIEFS:
        row = {}
        for method, cohort in indexed.items():
            _, scores = cohort[brief]
            values = {**scores["preflight"], **cap_six(scores["preflight"])}
            row[method] = {key: _value(values, key) for key in SCORE_FIELDS}
            if method in cap_data:
                row[method].update(cap_data[method][brief])
        per_box[brief] = row
    means = {}
    for method in indexed:
        means[method] = {key: sum(row[method][key] for row in per_box.values()) / len(per_box)
                         for key in SCORE_FIELDS}
        if method in cap_data:
            rates = [row[method]["cap_blurred_side_rate"] for row in per_box.values()
                     if row[method]["cap_blurred_side_rate"] is not None]
            means[method].update(
                cap_blurred_side_rate=fmean(rates) if rates else None,
                cap_energy_0_3mm=fmean(row[method]["cap_energy_0_3mm"] for row in per_box.values()),
                n_valid_cap_sides=sum(row[method]["n_valid_cap_sides"] for row in per_box.values()),
                n_blurred_cap_sides=sum(row[method]["n_blurred_cap_sides"] for row in per_box.values()),
            )
    return per_box, means


def _adverse(per_box, method, field, *, direction, reference=None, limit=None, scale=1.0, offset=0.0, strict=False):
    adverse = []
    for brief, values in per_box.items():
        value = values[method][field]
        comparator = values[reference][field] if reference is not None else None
        threshold = comparator * scale + offset if comparator is not None else limit
        signed_gap = direction * (value - threshold) if value is not None and threshold is not None else None
        if signed_gap is None or signed_gap < 0 or (strict and signed_gap == 0):
            adverse.append({"brief_id": brief, "value": value, "reference": comparator,
                            "limit": threshold, "signed_gap": signed_gap})
    return sorted(adverse, key=lambda row: (row["signed_gap"] is None, row["signed_gap"] or 0, row["brief_id"]))


def _protected(method, seed, means, per_box):
    specs = (
        ("cap_6_delta_e00", -1, None, CAP_DELTA_E_LIMITS[seed], 1.0, 0.0),
        *((field, 1, "k2", None, 1.0, -BLEED_TOLERANCE_PP) for field in BLEED_METRICS),
        ("cap_blurred_side_rate", -1, "k2", None, 1.0, 0.0),
        ("cap_energy_0_3mm", 1, "j0", None, ENERGY_FRACTION, 0.0),
    )
    checks = {}
    for field, direction, reference, absolute, fraction, offset in specs:
        measured = means[method][field]
        reference_value = means[reference][field] if reference else None
        limit = absolute if reference is None else (
            reference_value * fraction + offset if reference_value is not None else None
        )
        passed = measured is not None and limit is not None and direction * (measured - limit) >= 0
        checks[field] = {"passed": passed, "value": measured, "comparison": reference, "limit": limit,
                         "reference_value": reference_value, "direction": "minimum" if direction > 0 else "maximum",
                         "adverse_boxes": _adverse(per_box, method, field, direction=direction, reference=reference,
                                                    limit=absolute, scale=fraction, offset=offset)}
    return checks


def _fold_review(native_reviews, method, seed):
    return (native_reviews or {}).get(method, {}).get(str(seed))


def _gate(experiment, groups, method, seed, review, means, per_box):
    gate = gate_for_seed(experiment, groups, method, seed=seed, visual=review)
    if review is not None and gate["visual_review"] is None:
        raise ValueError(f"Stale or incomplete native-fold review for {method}/{seed}")
    checks = gate["checks"]
    failures = []
    for check, fields, direction in (("seven_folded_seams", SEAM_METRICS, -1), ("bleed", BLEED_METRICS, 1)):
        for field in fields:
            row = checks[check]["metrics"][field]
            row["baselines"] = {baseline: means[baseline][field] for baseline in COMPARATORS}
            lost = [baseline for baseline, reference in row["baselines"].items()
                    if direction * (row["v3"] - reference) <= 0]
            row["passed"] = not lost
            failures.extend({
                "check": check, "metric": field, "comparison": baseline, "value": row["v3"],
                "limit": row["baselines"][baseline],
                "adverse_boxes": _adverse(per_box, method, field, direction=direction, reference=baseline, strict=True),
            } for baseline in lost)
        checks[check]["passed"] = all(row["passed"] for row in checks[check]["metrics"].values())
    stripe = checks["fold_stripe"]
    limit = STRIPE_LIMITS[seed]
    objective = means[method]["stripe_index"] <= limit
    native_ok = stripe["visual_passed"] if review is not None else None
    stripe.update(threshold=limit, threshold_source="task32_fixed_seed_limit",
                  means={name: means[name]["stripe_index"] for name in (method, *BASELINES)},
                  objective_passed=objective, visual_passed=native_ok,
                  passed=native_ok if objective else False)
    if not objective:
        failures.append({"check": "fold_stripe", "metric": "stripe_index", "comparison": "registered_limit",
                         "value": means[method]["stripe_index"], "limit": limit,
                         "adverse_boxes": _adverse(per_box, method, "stripe_index", direction=-1, limit=limit)})
    if native_ok is False:
        failures.append({"check": "fold_stripe", "metric": "visible_artifact", "comparison": "native_fold_review",
                         "adverse_boxes": [{"brief_id": brief, "notes": row["notes"]}
                                           for brief, row in sorted(review["samples"].items())
                                           if row["visible_artifact"]]})
    if not checks["clip"]["passed"]:
        failures.append({"check": "clip", "metric": "clip_score", "comparison": "b2",
                         "value": means[method]["clip_score"], "limit": checks["clip"]["minimum"],
                         "adverse_boxes": _adverse(per_box, method, "clip_score", direction=1, reference="b2",
                                                   offset=-experiment.config["gate"]["clip_margin"])})
    if not checks["runtime"]["passed"]:
        failures.append({"check": "runtime", "metric": "seconds_or_peak_mib",
                         "adverse_boxes": checks["runtime"]["over_limit"]})
    gate["passed"] = all(check["passed"] is True for check in checks.values())
    return gate, failures


def _hex_sha256(value):
    return isinstance(value, str) and len(value) == 64 and not set(value) - set("0123456789abcdef")


def _blind_review(indexed, manifest, receipt, *, methods=BLIND_METHODS, protocol=BLIND_PROTOCOL, task="Task 32"):
    if manifest is None and receipt is None:
        return {"complete": False}
    if not isinstance(manifest, dict) or manifest.get("protocol") != protocol:
        raise ValueError(f"{task} needs the private single-lot cap-review map")
    rubric_sha256 = file_hash(RUBRIC)
    samples = manifest.get("samples")
    expected = {(method, seed, brief, face): file_hash(indexed[seed][method][brief][0].atlas.path)
                for seed in SEEDS for method in methods for brief in BRIEFS for face in CAP_FACES}
    if manifest.get("rubric_sha256") != rubric_sha256 or not isinstance(samples, dict):
        raise ValueError(f"{task} blind review uses the frozen visual rubric")
    mapped = {}
    for alias, row in samples.items():
        if (not isinstance(alias, str) or not alias.startswith("blind_") or not alias[6:].isdigit()
                or not isinstance(row, dict) or not _hex_sha256(row.get("png_sha256"))):
            raise ValueError(f"A {task} blind image needs an opaque id and exact crop hash")
        key = (row.get("method"), row.get("seed"), row.get("brief_id"), row.get("face"))
        if key not in expected or key in mapped or row.get("raw_sha256") != expected[key]:
            raise ValueError(f"{task} blind map differs from a frozen DEV cap source")
        mapped[key] = alias
    if set(mapped) != set(expected):
        raise ValueError(f"{task} blind lot must include all 120 individual caps")
    fingerprint = stable_hash(manifest)
    if receipt is None:
        return {"complete": False, "manifest_sha256": fingerprint, "rubric_sha256": rubric_sha256}
    if (not isinstance(receipt, dict) or receipt.get("manifest_sha256") != fingerprint
            or receipt.get("rubric_version") != RUBRIC_VERSION
            or not isinstance(receipt.get("reviewer"), str) or not receipt["reviewer"].strip()
            or not isinstance(receipt.get("records"), list)):
        raise ValueError(f"{task} cap receipt must bind the complete frozen blind lot")
    records = {}
    for row in receipt["records"]:
        if (not isinstance(row, dict) or set(row) != {"id", "reason", *ARTIFACTS}
                or not isinstance(row["id"], str) or row["id"] not in samples or row["id"] in records
                or any(type(row[name]) is not bool for name in ARTIFACTS)
                or not isinstance(row["reason"], str) or not row["reason"].strip()):
            raise ValueError(f"{task} needs one valid rubric record per blind cap")
        records[row["id"]] = row
    if set(records) != set(samples):
        raise ValueError(f"{task} blind review is missing a cap")
    by_method = {}
    for method in methods:
        kinds = Counter()
        flags = []
        for (name, seed, brief, face), alias in mapped.items():
            if name == method:
                record = records[alias]
                types = [kind for kind in ARTIFACTS if record[kind]]
                if types:
                    kinds.update(types)
                    flags.append({"seed": seed, "brief_id": brief, "face": face, "id": alias,
                                  "types": types, "reason": record["reason"]})
        flags.sort(key=lambda row: (row["seed"], row["brief_id"], row["face"]))
        boxes = sorted({(row["seed"], row["brief_id"]) for row in flags})
        by_method[method] = {
            "n_boxes": 20, "n_caps": 40, "marked_boxes": len(boxes), "marked_caps": len(flags),
            "flagged_boxes": [{"seed": seed, "brief_id": brief} for seed, brief in boxes], "flagged_caps": flags,
            "types": [kind for kind in ARTIFACTS if kinds[kind]], "count_by_type": {kind: kinds[kind] for kind in ARTIFACTS},
        }
    return {"complete": True, "manifest_sha256": fingerprint, "rubric_sha256": rubric_sha256,
            "receipt_sha256": stable_hash(receipt), "reviewer": receipt["reviewer"], "methods": by_method}


def _visual(method, blind):
    if not blind["complete"]:
        return {"complete": False, "passed": None}
    reference = blind["methods"]["k2"]
    actual = blind["methods"][method]
    added_types = [name for name in actual["types"] if name not in reference["types"]]
    return {"complete": True, "passed": actual["marked_boxes"] <= reference["marked_boxes"] and not added_types,
            "value": actual["marked_boxes"], "maximum": reference["marked_boxes"], "new_types": added_types,
            "flagged_boxes": actual["flagged_boxes"], "flagged_caps": actual["flagged_caps"]}


def _select(candidates, complete, *, protocol=PROTOCOL):
    if not complete:
        return None, "awaiting_reviews"
    methods, _ = _protocol_candidates(protocol)
    eligible = [method for method in methods if candidates[method]["eligible"]]
    if not eligible:
        return None, "no_candidate_passed"
    if len(eligible) == 1:
        return eligible[0], "only_candidate_passed"
    if protocol == ROUTE_PROTOCOL:
        return "s3a", "preferred_s3a_passed"
    first, second = (Decimal(str(candidates[method]["mean_lpips"])) for method in CANDIDATES)
    if abs(first - second) < Decimal(str(LPIPS_TIE)):
        return "s1", "lpips_difference_below_0.002"
    return min(eligible, key=lambda method: candidates[method]["mean_lpips"]), "lower_two_seed_mean_lpips"


def evaluate(experiment, groups_by_seed, *, blind_manifest=None, blind_receipt=None, native_reviews=None,
             protocol=PROTOCOL):
    """Evaluate both exact DEV cohorts before interpreting a single blinded cap lot."""
    methods, task = _protocol_candidates(protocol)
    route = protocol == ROUTE_PROTOCOL
    if set(groups_by_seed) != set(SEEDS):
        raise ValueError(f"{task} uses only DEV seeds 42 and 1234")
    config = experiment.config["gate"]
    if config["seconds"] != 60 or config["peak_memory_mib"] != 20 * 1024 or config["clip_margin"] != 0.05:
        raise ValueError(f"{task} requires the original CLIP and per-box hardware limits")
    roster = (*CONTROLS, *methods, *BASELINES)
    indexed = {seed: _index(groups_by_seed[seed], seed, roster, task=task) for seed in SEEDS}
    blind = _blind_review(indexed, blind_manifest, blind_receipt, methods=("k2", *methods),
                          protocol=ROUTE_BLIND_PROTOCOL if route else BLIND_PROTOCOL, task=task)
    candidates = {method: {"seeds": {}} for method in methods}
    for seed in SEEDS:
        per_box, means = _scores(indexed[seed], cap_measures(indexed[seed]))
        for method in methods:
            review = _fold_review(native_reviews, method, seed)
            gate, failures = _gate(experiment, groups_by_seed[seed], method, seed, review, means, per_box)
            protection = _protected(method, seed, means, per_box)
            failures.extend({"check": "protection", "metric": field, **item}
                            for field, item in protection.items() if not item["passed"])
            candidates[method]["seeds"][str(seed)] = {
                **gate, "complete": gate["visual_review"] is not None, "means": means,
                "per_box": per_box, "protection": protection, "failures": failures,
                "failed_checks": [key for key, item in gate["checks"].items() if item["passed"] is False],
                "protected_passed": all(item["passed"] for item in protection.values()),
            }
    for method, record in candidates.items():
        seeds = record["seeds"].values()
        visual = _visual(method, blind)
        record.update(complete=all(row["complete"] for row in seeds) and visual["complete"], visual=visual,
                      mean_lpips=fmean(row["means"][method]["non_native_7_lpips"] for row in seeds))
        record["eligible"] = record["complete"] and visual["passed"] and all(
            row["passed"] and row["protected_passed"] for row in seeds
        )
    complete = all(row["complete"] for row in candidates.values())
    selected, reason = _select(candidates, complete, protocol=protocol)
    preference = {"preferred_if_both_pass": "s3a"} if route else {"lpips_tiebreak_s1_below": LPIPS_TIE}
    return {"protocol": protocol, "complete": complete, "selected": selected, "reason": reason,
            "passed": selected is not None, "variant": "preflight", "candidates": candidates, "blind": blind,
            "baseline_methods": list(BASELINES), "primary_comparators": list(COMPARATORS),
            "thresholds": {"stripe_v1": {str(seed): value for seed, value in STRIPE_LIMITS.items()},
                           "cap_6_delta_e00": {str(seed): value for seed, value in CAP_DELTA_E_LIMITS.items()},
                           "bleed_tolerance_pp": BLEED_TOLERANCE_PP, "cap_near_energy_j0_fraction": ENERGY_FRACTION,
                           **preference},
            "cap_texture_scope": {
                "folds": list(CAP_FOLDS.values()), "sides": list(CAP_FACES), "near_mm": [0, 3],
                "aggregation": "Equal valid cap sides within a box; equal valid boxes within a seed.",
            }}


def seam_lpips(groups_by_seed, *, device="cpu", protocol=PROTOCOL):
    """Recompute individual seams using the frozen LPIPS inputs and confirm all aggregates."""
    methods, task = _protocol_candidates(protocol)
    if not groups_by_seed or set(groups_by_seed) - set(SEEDS):
        raise ValueError(f"Per-seam {task} diagnostics require only the registered DEV seeds")
    evaluators, rows = {}, []
    common = {*CONTROLS, *methods, *BASELINES}
    diagnostics_at_seed = {42: ROUTE_DIAGNOSTIC_METHODS} if protocol == ROUTE_PROTOCOL else {
        seed: DIAGNOSTIC_METHODS for seed in SEEDS
    }
    width = round(LPIPS_MM * PIXELS_PER_MM)
    try:
        for seed, groups in groups_by_seed.items():
            valid_methods = common.union(diagnostics_at_seed.get(seed, ()))
            if not groups or set(groups) - valid_methods:
                raise ValueError(f"Unexpected {task} per-seam methods at seed {seed}")
            for method, cohort in _index(groups, seed, tuple(groups), task=task).items():
                for brief, (job, scores) in cohort.items():
                    atlas = job.atlas
                    if atlas.geometry not in evaluators:
                        evaluators[atlas.geometry] = E02PhysicalEvaluator(atlas.geometry, device=device)
                    evaluator = evaluators[atlas.geometry]
                    faces = evaluator._physical_faces(evaluator._native_atlas(atlas.path))
                    lpips = evaluator.learned.seam_lpips(_lpips_pairs(faces, evaluator.seams, width), per_seam=True)
                    checks = {"seam_lpips": float(lpips.mean()),
                              "top_seam_lpips": float(lpips[evaluator.caps["T"]].mean()),
                              "bottom_seam_lpips": float(lpips[evaluator.caps["Btm"]].mean()),
                              **{f"{group}_lpips": float(lpips[mask].mean())
                                 for group, mask in evaluator.groups.items()}}
                    if any(not isclose(value, _value(scores[variant], field), rel_tol=1e-5, abs_tol=2e-6)
                           for variant in VARIANTS for field, value in checks.items()):
                        raise ValueError(f"Per-seam LPIPS does not reproduce a frozen aggregate at {method}/{atlas.identifier}")
                    native = evaluator.groups["native_5"]
                    for index, (seam, value) in enumerate(zip(evaluator.seams, lpips, strict=True)):
                        first, second = (seam[end]["face"] for end in ("a", "b"))
                        rows.append({"seed": seed, "method": method, "brief_id": brief, "seam": f"{first}-{second}",
                                     "face_a": first, "face_b": second, "native_fold": bool(native[index]),
                                     "lpips": float(value)})
    finally:
        for evaluator in evaluators.values():
            evaluator.learned.close()
    return rows
