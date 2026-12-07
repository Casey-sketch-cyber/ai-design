"""Registered Task 45 Step 0 measurements and its seven implementation checks."""

import csv
from itertools import combinations, product
from math import isclose, isfinite, sqrt
from pathlib import Path
from statistics import fmean, median

import numpy as np
from scipy.ndimage import uniform_filter1d

from .e01 import read_json
from .e01b import file_hash
from .e02_ring_k1_diagnostic import FOLDS, _topology, v1_band_energies
from .metrics.physical import PIXELS_PER_MM, STRIPE_MM, PhysicalEvaluator


BRIEFS = ("E01-011", "E01-020", "E01-023", "E01-032", "E01-043")
SEED = 42
VALLEY = (0.25, 0.35, 0.50)
PEAK = (0.0, 0.20, 0.30)
GUIDE_STEPS = tuple(range(8, 25, 2))
VALLEY_MIN = 0.30
PEAK_MIN = 0.25
REWRITE_MIN = 0.80
BLUR_MAX_DROP = 0.05
ROSTER = {(brief, SEED) for brief in BRIEFS}
SIDES = {
    (face, edge): (fold, 0 if edge in ("left", "right") else 1)
    for fold, edges in FOLDS.items()
    for face, edge in edges
    if face in ("F", "L", "B", "R")
}


def _physical_inside(face, shape):
    """The full art interior, with the Task 41 B_center information area removed."""
    y, x = ((np.arange(size) + 0.5) / PIXELS_PER_MM for size in shape)
    height, width = np.asarray(shape) / PIXELS_PER_MM
    y, x = y[:, None], x[None, :]
    distance = {"left": x, "right": width - x, "top": y, "bottom": height - y}
    inside = np.ones(shape, dtype=bool)
    for side, edge in SIDES:
        if side == face:
            inside &= distance[edge] > STRIPE_MM
    if face == "B":
        inside &= ~((y >= 0.10 * height) & (y <= 0.90 * height)
                    & (x >= 0.20 * width) & (x <= 0.80 * width))
    return inside


def _sigma(rgb, axis):
    """Pixel-domain RMS across channel-local variances on a tangent-only 1D grid."""
    highpass = rgb - uniform_filter1d(rgb, 3, axis=axis, mode="nearest")
    mean = uniform_filter1d(highpass, 5, axis=axis, mode="nearest")
    square_mean = uniform_filter1d(highpass ** 2, 5, axis=axis, mode="nearest")
    return np.sqrt(np.maximum(square_mean - mean ** 2, 0).mean(axis=-1))


def _inside_rms(rgb, mask, axis):
    links = ((mask[:-1] & mask[1:]) if axis == 0 else (mask[:, :-1] & mask[:, 1:]))
    return sqrt(float(np.square(np.diff(rgb, axis=axis)[links]).mean()))


def _atlas_measurement(evaluator, atlas_path):
    physical = evaluator._physical_faces(evaluator._native_atlas(atlas_path))
    fields, sides = {}, {}
    for (face, edge), (fold, axis) in SIDES.items():
        image = physical[face]
        key = face, axis
        if key not in fields:
            rgb = image.astype(np.float32) / 255
            inside = _physical_inside(face, image.shape[:2])
            fields[key] = (_sigma(rgb, axis), inside, _inside_rms(rgb, inside, axis))
        near, reference = v1_band_energies(image, edge)
        sides[fold, face] = sqrt(near), sqrt(reference), fields[key][2]
    return fields, sides


def _fixed_valleys(fields):
    valleys = {}
    for key, (sigma, inside, _) in fields.items():
        target = float(np.median(sigma[inside]))
        active = inside & (sigma < 0.90 * target)
        count = int(active.sum())
        before = float(sigma[active].mean(dtype=np.float64)) if count else None
        valleys[key] = active, count, target, before
    return valleys


def _record_identity(record, method, case, digest):
    expected = method, *case, digest
    actual = record["method"], record["brief_id"], record["seed"], record["raw_sha256"]
    if actual != expected:
        raise ValueError(f"Step 0 atlas provenance disagrees for {method}/{case}")


def _archive_index(root):
    path = root.parents[2] / "results-ring-ladder.csv"
    found = {}
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            if (row["method"], row["cohort"], row["variant"]) != ("c1a", "test", "preflight"):
                continue
            case = row["brief_id"], int(row["seed"])
            if case in ROSTER:
                if case in found:
                    raise ValueError(f"Duplicate archived C1a case: {case}")
                found[case] = row["atlas_sha256"]
    if found.keys() != ROSTER:
        raise ValueError("The Task 41 C1a ledger must contain the five registered Step 0 cases")
    return found


def _candidate_index(batches):
    configs, jobs = {}, {}
    for name, batch in batches.items():
        strengths = batch.recipe.gamma_valley, batch.recipe.gamma_peak
        if strengths in configs:
            raise ValueError(f"Repeated Step 0 configuration: {strengths}")
        if name != batch.recipe.name:
            raise ValueError(f"Step 0 batch name and recipe disagree: {name}")
        configs[strengths] = name
        paired = {}
        for job in batch.jobs:
            atlas = job.atlas
            case = atlas.brief["id"], atlas.seed
            if case in paired or atlas.method != name:
                raise ValueError(f"Invalid Step 0 atlas slot: {name}/{case}")
            paired[case] = atlas
        if paired.keys() != ROSTER:
            raise ValueError(f"Step 0 recipe has the wrong paired roster: {name}")
        jobs[name] = paired
    if configs.keys() != {(0.0, 0.0), *product(VALLEY, PEAK)}:
        raise ValueError("Step 0 must include its zero control and the exact 3×3 strength grid")
    return configs, jobs


def _base_row(kind, config, case, strengths):
    return {"kind": kind, "config": config, "brief_id": case[0], "seed": case[1],
            "gamma_valley": strengths[0], "gamma_peak": strengths[1]}


def _pixel_rows(fields, sides, baseline_valleys, baseline_sides, config, case, strengths):
    rows, ratios, trims = [], [], {}
    total_gap, total_change = 0.0, 0.0
    for (face, axis), (mask, count, target, before) in baseline_valleys.items():
        after = float(fields[face, axis][0][mask].mean(dtype=np.float64)) if count else None
        if count:
            change = after - before
            gap = target - before
            total_change += count * change
            total_gap += count * gap
        rows.append({
            **_base_row("valley", config, case, strengths), "face": face,
            "axis": "vertical" if axis == 0 else "horizontal", "valley_pixels": count,
            "I0_sigma": target, "sigma_c1a": before, "sigma_candidate": after,
            "valley_realization": change / gap if count else None,
        })
    for (fold, face), (near, reference, interior) in sides.items():
        e0, r0, i0 = baseline_sides[fold, face]
        floor0 = max(r0, i0)
        triggered = e0 > 1.10 * floor0
        if triggered:
            trims[fold, face] = (e0 - near) / (e0 - floor0)
        ratio = near / interior if interior > 0.0 else None
        if ratio is not None:
            ratios.append(ratio)
        rows.append({
            **_base_row("fold", config, case, strengths), "fold": fold, "face": face,
            "E0": e0, "R0": r0, "I0_rms": i0, "floor0": floor0, "triggered0": triggered,
            "E": near, "R": reference, "I_rms": interior, "E_over_I": ratio,
            "peak_realization": trims.get((fold, face)),
        })
    valley = total_change / total_gap if total_gap > 0.0 else None
    return valley, trims, ratios, rows


def _step_rows(record, config, case, strengths):
    proof = record["ring"]["ring_ablation"]["guidance"]
    if (proof["gamma_valley"], proof["gamma_peak"]) != strengths:
        raise ValueError(f"Step 0 guidance strengths disagree for {config}/{case}")
    steps = proof["steps"]
    if tuple(row["step"] for row in steps) != GUIDE_STEPS:
        raise ValueError(f"Incomplete Step 0 guidance trace: {config}/{case}")
    rows = []
    for step in steps:
        active, rewritten = step["active_pixels"], step["rewritten_pixels"]
        abs_sum, abs_mean = step["abs_delta_sum"], step["mean_abs_delta"]
        if not (0 <= rewritten <= active and isfinite(abs_sum) and isfinite(abs_mean)
                and abs_sum >= 0.0 and abs_mean >= 0.0
                and isclose(abs_mean, abs_sum / active if active else 0.0, rel_tol=1e-6)
                and (active > 0 or (abs_sum == 0.0 and abs_mean == 0.0))):
            raise ValueError(f"Invalid Step 0 update trace: {config}/{case}/{step['step']}")
        folds = tuple(step["folds"].values())
        if len(folds) != 8 or {(side["face"], side["edge"]) for side in folds} != SIDES.keys():
            raise ValueError(f"Incomplete Step 0 latent folds: {config}/{case}/{step['step']}")
        triggered = violations = 0
        for side in folds:
            energies = tuple(side[field] for field in
                             ("E_before", "E_final", "R_after", "I_rms_after", "floor", "fp16_audit_floor"))
            if any(len(values) != 4 or not all(isfinite(value) and value >= 0.0 for value in values)
                   for values in energies) or len(side["triggered"]) != 4 or any(
                       audited < floor for audited, floor in zip(energies[-1], energies[-2], strict=True)):
                raise ValueError(f"Invalid Step 0 latent fold record: {config}/{case}/{step['step']}")
            triggered += sum(side["triggered"])
            violations += sum(flag and final < floor for flag, final, floor in
                              zip(side["triggered"], side["E_final"], side["fp16_audit_floor"], strict=True))
        if violations != step["peak_violations"]:
            raise ValueError(f"Inconsistent Step 0 violation count: {config}/{case}/{step['step']}")
        if strengths == (0.0, 0.0) and (rewritten != 0 or abs_sum != 0.0 or abs_mean != 0.0):
            raise ValueError(f"Zero-strength hook actually rewrote epsilon for {case}/{step['step']}")
        rows.append({
            **_base_row("step", config, case, strengths), "step": step["step"],
            "active_pixels": active, "rewritten_pixels": rewritten, "abs_delta_sum": abs_sum,
            "mean_abs_delta": abs_mean, "fp16_rewrite_rate": rewritten / active if active else 0.0,
            "peak_backoffs": step["peak_backoffs"], "peak_zeroed": step["peak_zeroed"],
            "peak_violations": violations, "latent_triggered_channels": triggered,
        })
    return rows


def _complete_median(values):
    values = tuple(values)
    return median(values) if values and all(value is not None for value in values) else None


def _complete_mean(values):
    values = tuple(values)
    return fmean(values) if values and all(value is not None for value in values) else None


def _strictly_increases(values):
    values = tuple(values)
    return all(value is not None for value in values) and all(left < right for left, right in zip(values, values[1:]))


def _p10(values):
    return float(np.quantile(values, 0.10)) if len(values) == len(ROSTER) * len(SIDES) else None


def _by_gamma(values):
    return {f"{gamma:.2f}": value for gamma, value in values.items()}


def _number(value):
    return "无有效值" if value is None else f"{value:.4f}"


def _check(check_id, passed, summary, values):
    return {"id": check_id, "passed": bool(passed), "summary": summary, "values": values}


def evaluate_mechanism(k3, c1a_root, batches):
    """Score the immutable Task 45 pilot and return its decision and auditable CSV rows."""
    c1a_root = Path(c1a_root)
    configs, jobs = _candidate_index(batches)
    reference = _archive_index(c1a_root)
    evaluator = PhysicalEvaluator(k3.geometry, learned=False)
    _topology(evaluator.creases)
    rows = []
    archive, observed = {}, {}
    for case, digest in sorted(reference.items()):
        filename = f"{case[0]}-{case[1]}"
        image = c1a_root / f"{filename}.png"
        meta = read_json(c1a_root / f"{filename}.run.json")
        if file_hash(image) != digest:
            raise ValueError(f"Archived C1a PNG differs from its frozen ledger: {case}")
        _record_identity(meta, "c1a", case, digest)
        fields, sides = _atlas_measurement(evaluator, image)
        fixed = _fixed_valleys(fields)
        _, _, ratios, raw = _pixel_rows(fields, sides, fixed, sides, "c1a", case, (None, None))
        rows.extend(raw)
        rows.append({**_base_row("box", "c1a", case, (None, None)), "atlas_sha256": digest})
        archive[case] = fixed, sides, ratios
    for strengths, config in configs.items():
        for case, atlas in sorted(jobs[config].items()):
            record = read_json(atlas.metadata)
            digest = file_hash(atlas.path)
            _record_identity(record, config, case, digest)
            steps = _step_rows(record, config, case, strengths)
            fixed, baseline_sides, _ = archive[case]
            fields, sides = _atlas_measurement(evaluator, atlas.path)
            valley, trims, ratios, raw = _pixel_rows(fields, sides, fixed, baseline_sides, config, case, strengths)
            observed[strengths, case] = digest, valley, trims, ratios, steps
            rows.extend(raw)
            rows.extend(steps)
            rows.append({
                **_base_row("box", config, case, strengths), "atlas_sha256": digest,
                "atlas_matches_c1a": digest == reference[case], "valley_realization": valley,
                "initial_triggered_sides": len(trims), "peak_realization": _complete_median(trims.values()),
                "elapsed_seconds": record["elapsed_seconds"], "peak_memory_mib": record["peak_memory_mib"],
                "fp16_rewrite_rate": fmean(step["fp16_rewrite_rate"] for step in steps),
                "mean_abs_delta": fmean(step["mean_abs_delta"] for step in steps),
                **{key: sum(step[key] for step in steps) for key in ("peak_backoffs", "peak_zeroed", "peak_violations")},
            })
    return _decision(configs, reference, archive, observed, rows), rows


def _decision(configs, reference, archive, observed, rows):
    cases = tuple(sorted(ROSTER))
    strengths = tuple(product(VALLEY, PEAK))
    control = (0.0, 0.0)
    zero_matches = sum(observed[control, case][0] == reference[case] for case in cases)
    checks = [_check(0, zero_matches == len(cases), f"{zero_matches}/{len(cases)} 张与 C1a 逐字节相同",
                     {"identical": zero_matches, "total": len(cases), "trace_steps": len(cases) * len(GUIDE_STEPS)})]
    pairs = []
    for peak, (low, high) in product(PEAK, combinations(VALLEY, 2)):
        first, second = configs[low, peak], configs[high, peak]
        count = 0
        for case in cases:
            one, two = observed[(low, peak), case][0], observed[(high, peak), case][0]
            identical = one == two
            count += identical
            rows.append({
                **_base_row("pair", first, case, (low, peak)), "other_config": second,
                "other_gamma_valley": high, "atlas_sha256": one, "other_atlas_sha256": two,
                "identical": identical,
            })
        pairs.append({"first": first, "second": second, "identical": count, "total": len(cases)})
    duplicate_pairs = sum(pair["identical"] for pair in pairs)
    checks.append(_check(1, duplicate_pairs == 0, f"{duplicate_pairs}/{len(pairs) * len(cases)} 对图像相同",
                         {"identical_pairs": duplicate_pairs, "pairs": pairs}))
    valley_effects = {
        valley: _complete_median(_complete_mean(observed[(valley, peak), case][1] for peak in PEAK) for case in cases)
        for valley in VALLEY
    }
    valley_details = {
        peak: _by_gamma({valley: _complete_median(observed[(valley, peak), case][1] for case in cases)
                         for valley in VALLEY}) for peak in PEAK
    }
    checks.append(_check(
        2, valley_effects[0.50] is not None and valley_effects[0.50] >= VALLEY_MIN
        and _strictly_increases(valley_effects.values()),
        "补低谷兑现率中位数 " + " / ".join(_number(value) for value in valley_effects.values()),
        {"medians_by_gamma": _by_gamma(valley_effects), "medians_by_peak": _by_gamma(valley_details),
         "strictly_increases": _strictly_increases(valley_effects.values()), "threshold": VALLEY_MIN},
    ))
    triggered_sides = [(case, side) for case in cases for side in observed[control, case][2]]
    peak_effects = {
        peak: _complete_median(fmean(observed[(valley, peak), case][2][side] for valley in VALLEY)
                               for case, side in triggered_sides) for peak in PEAK[1:]
    }
    peak_details = {valley: _by_gamma({
        peak: _complete_median(observed[(valley, peak), case][2][side] for case, side in triggered_sides)
        for peak in PEAK[1:]
    }) for valley in VALLEY}
    checks.append(_check(
        3, peak_effects[0.30] is not None and peak_effects[0.30] >= PEAK_MIN
        and _strictly_increases(peak_effects.values()),
        "削峰兑现率中位数 " + " / ".join(_number(value) for value in peak_effects.values()),
        {"medians_by_gamma": _by_gamma(peak_effects), "medians_by_valley": _by_gamma(peak_details),
         "initial_triggered_sides": len(triggered_sides), "threshold": PEAK_MIN},
    ))
    baseline = _p10([value for case in cases for value in archive[case][2]])
    summaries = {}
    for pair, config in configs.items():
        box = [observed[pair, case] for case in cases]
        steps = [item for *_, trace in box for item in trace]
        p10 = _p10([ratio for item in box for ratio in item[3]])
        summaries[config] = {
            "gamma_valley": pair[0], "gamma_peak": pair[1],
            "valley_median": _complete_median(item[1] for item in box),
            "peak_median": _complete_median(item[2][side] for item in box for side in item[2]),
            "fp16_rewrite_rate": fmean(item["fp16_rewrite_rate"] for item in steps),
            "mean_abs_delta": fmean(item["mean_abs_delta"] for item in steps),
            "p10_e_over_i": p10, "p10_drop": baseline - p10 if baseline is not None and p10 is not None else None,
            **{key: sum(item[key] for item in steps)
               for key in ("peak_backoffs", "peak_zeroed", "peak_violations", "latent_triggered_channels")},
        }
    grid = [summaries[configs[pair]] for pair in strengths]
    mean_rewrite = fmean(values["fp16_rewrite_rate"] for values in grid)
    delta_effects = {valley: fmean(summaries[configs[valley, peak]]["mean_abs_delta"] for peak in PEAK)
                     for valley in VALLEY}
    checks.append(_check(
        4, mean_rewrite >= REWRITE_MIN and _strictly_increases(delta_effects.values()),
        f"有效改写率 {mean_rewrite:.2%}，平均 |Δx̂₀| "
        + " / ".join(f"{value:.6g}" for value in delta_effects.values()),
        {"mean_rewrite_rate": mean_rewrite, "min_configuration_rate": min(item["fp16_rewrite_rate"] for item in grid),
         "mean_abs_delta_by_gamma": _by_gamma(delta_effects), "threshold": REWRITE_MIN,
         "strictly_increases": _strictly_increases(delta_effects.values()),
         "mean_abs_delta_by_peak": _by_gamma({
             peak: _by_gamma({valley: summaries[configs[valley, peak]]["mean_abs_delta"] for valley in VALLEY})
             for peak in PEAK
         })},
    ))
    counts = {key: sum(item[key] for item in summaries.values())
              for key in ("peak_backoffs", "peak_zeroed", "peak_violations", "latent_triggered_channels")}
    checks.append(_check(
        5, counts["peak_violations"] == 0,
        f"{counts['peak_violations']} 次违例，{counts['peak_backoffs']} 次回退，{counts['peak_zeroed']} 次置零",
        counts,
    ))
    drops = [item["p10_drop"] for item in grid]
    max_drop = max(drops) if all(value is not None for value in drops) else None
    checks.append(_check(
        6, max_drop is not None and min(item["p10_e_over_i"] for item in grid) >= baseline - BLUR_MAX_DROP,
        f"C1a P10 {_number(baseline)}，最大下降 {_number(max_drop)}",
        {"baseline_p10": baseline, "max_drop": max_drop, "limit": BLUR_MAX_DROP},
    ))
    return {
        "passed": all(check["passed"] for check in checks), "checks": checks, "configurations": summaries,
        "aggregation": {
            "pixel_grid": "整版环带侧配准到 4 px/mm RGB 网格。切向核半径为 1、2 像素，RGB 方差先通道平均再开方。",
            "valley": "每盒按初始固定低谷掩码累计σ改善量和缺口，再以比值计算兑现率。每补低谷档先在盒内对削峰档等权平均，再取5盒中位数。",
            "peak": "折侧初始触发由C1a的 E > 1.10·max(R₀,I₀) 决定。每削峰档在同一盒折侧对补低谷档等权平均，再取全部初始触发盒折侧中位数。",
            "trace": "每步实际FP16改写元素数除以活跃元素数，对9步、5盒、9个非零配置等权平均。|Δx̂₀|按同一聚合比较三档补低谷强度。",
            "blur": "各配置用40条环带折侧的E/I计算P10，取相对C1a的最大降幅。",
        },
    }
