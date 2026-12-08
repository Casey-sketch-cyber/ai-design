"""Measure and apply the registered Task 49 eight-box screening criteria."""

from itertools import combinations
from math import isclose, isfinite
from pathlib import Path
from statistics import fmean

import numpy as np
from scipy.ndimage import uniform_filter

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_capfix_ring import bytes_digest
from .e02_ring_k1_diagnostic import _topology
from .e02_ring_k1_visual import _atlas_rgb
from .e02_ring_ladder_visual import _board, _fold_specs
from .e02_route_b2_generation import PROBE_BRIEFS, RECIPES, SCREEN_RECIPES, ZERO as ZERO_RECIPE
from .e02_step2_k3_generation import _ring_files
from .e02_unifold_v2 import _read_csv
from .e02_unifold_v2_diag_metrics import _latent_fields
from .e02_unifold_v2_mechanism import (
    SIDES, _atlas_measurement, _complete_median, _fixed_valleys, _record_identity,
)
from .metrics.physical import PIXELS_PER_MM, PhysicalEvaluator
from .methods.v3_geometry import build_ring_layout
from .methods.v3_ring_unifold_v2 import _domains
from .methods.v3_ring_unifold_v3 import GUIDE_STEPS, PEAK_TRIGGER_ENERGY_RATIO


CASES = tuple((brief, 42) for brief in PROBE_BRIEFS)
ZERO = ZERO_RECIPE.name
DEVELOPMENT_CONFIGS = tuple(recipe.name for recipe in RECIPES)
CONFIGS = tuple(recipe.name for recipe in SCREEN_RECIPES)
QUALITY = ("m4_repeat_score", "image_reward", "hps_v2", "non_native_7_lpips")


def _quality_index(rows, methods):
    slots = {}
    expected = {(method, case) for method in methods for case in CASES}
    for row in rows:
        key = row["method"], (row["brief_id"], int(row["seed"]))
        if key not in expected or (row["cohort"], row["variant"]) != ("test", "preflight"):
            continue
        if key in slots:
            raise ValueError(f"Repeated Step 0 score: {key}")
        if not all(isfinite(float(row[metric])) for metric in QUALITY):
            raise ValueError(f"Non-finite frozen quality result: {key}")
        slots[key] = row
    if set(slots) != expected:
        raise ValueError(f"Missing Step 0 score slots: {sorted(expected - slots.keys())}")
    return slots


def _job_index(batches):
    if set(batches) != set(CONFIGS):
        raise ValueError("Step 0 requires its exact eight recipes, zero and L2-only controls")
    jobs = {}
    for recipe in SCREEN_RECIPES:
        name = recipe.name
        batch = batches[name]
        if (batch.recipe, batch.scope) != (recipe, "test"):
            raise ValueError(f"Invalid Step 0 batch identity: {name}")
        paired = {(job.atlas.brief["id"], job.atlas.seed): job.atlas for job in batch.jobs}
        if (len(batch.jobs) != len(CASES) or set(paired) != set(CASES)
                or any(atlas.method != name for atlas in paired.values())):
            raise ValueError(f"Wrong Step 0 roster: {name}")
        jobs[name] = paired
    return jobs


def _source(image, metadata, config, case, scored):
    record = read_json(metadata)
    _record_identity(record, config, case, file_hash(image))
    if scored["atlas_sha256"] != record["raw_sha256"]:
        raise ValueError(f"Frozen Step 0 score and raw atlas disagree: {config}/{case}")
    return record


def _ring_latent(cache, sidecar, record):
    proof = record["ring"]
    if read_json(sidecar) != proof or file_hash(cache) != proof["cache_sha256"]:
        raise ValueError(f"Ring archive does not match its atlas receipt: {cache}")
    with np.load(cache, allow_pickle=False) as arrays:
        latent = arrays["latent"]
    if latent.dtype != np.float16 or bytes_digest(latent) != proof["latent_sha256"]:
        raise ValueError(f"Saved ring latent differs from its FP16 receipt: {cache}")
    return latent


def _realization(fields, fixed, identity, stage):
    """Pool improvements and initial gaps by area, then divide within each box."""
    gain = gap = 0.0
    rows = []
    for (face, axis), (mask, count, target, before) in fixed.items():
        after = float(fields[face, axis][0][mask].mean(dtype=np.float64)) if count else None
        change, initial = ((after - before, target - before) if count else (0.0, 0.0))
        gain += count * change
        gap += count * initial
        rows.append({
            **identity, "kind": "valley", "stage": stage, "face": face,
            "axis": "vertical" if axis == 0 else "horizontal", "valley_pixels": count,
            "i0_sigma": target, "sigma_c1a": before, "sigma_candidate": after,
            "valley_realization": change / initial if initial > 0.0 else None,
        })
    return (gain / gap if gap > 0.0 else None), rows


def _fold_rows(sides, baseline, identity):
    rows = []
    for (fold, face), (near, reference, interior) in sides.items():
        e0, r0, i0 = baseline[fold, face]
        floor0 = max(r0, i0)
        triggered = e0 ** 2 > PEAK_TRIGGER_ENERGY_RATIO * floor0 ** 2
        rows.append({
            **identity, "kind": "fold", "fold": fold, "face": face,
            "E0_rms": e0, "R0_rms": r0, "I0_rms": i0, "floor0_rms": floor0,
            "E_rms": near, "R_rms": reference, "I_rms": interior, "triggered0": triggered,
            "peak_realization": (e0 - near) / (e0 - floor0) if triggered else None,
            "E_over_I": near / interior if interior > 0.0 else None,
        })
    return rows


def _trace_rows(record, identity, recipe):
    proof = record["ring"]["ring_ablation"]["guidance"]
    endpoint = proof["endpoint"]
    if (tuple(row["step"] for row in proof["steps"]) != GUIDE_STEPS
            or (endpoint["step"], endpoint["stage"]) != (30, "z0_after_step_30")
            or proof["peak_trigger_energy_ratio"] != PEAK_TRIGGER_ENERGY_RATIO):
        raise ValueError(f"Incomplete L1/L2 guidance trace: {identity}")
    fields = ("E_before", "E_final", "R_after", "I_rms_after", "floor", "fp16_audit_floor")
    rows = []
    for step in (*proof["steps"], endpoint):
        if step is endpoint:
            expected_valley, expected_peak = recipe.valley_end, recipe.peak_end
        else:
            weight = (step["step"] - 8) / 21
            expected_valley = recipe.gamma_valley + (recipe.valley_high - recipe.gamma_valley) * weight
            expected_peak = recipe.gamma_peak + (recipe.peak_high - recipe.gamma_peak) * weight
        if (not isclose(step["gamma_valley"], expected_valley)
                or not isclose(step["gamma_peak"], expected_peak)):
            raise ValueError(f"Strength does not follow the registered recipe: {identity}/{step['step']}")
        active = step["active_pixels"]
        rewritten = step["rewritten_pixels"]
        total = step["abs_delta_sum"]
        mean = step["mean_abs_delta"]
        if (not 0 <= rewritten <= active or not isfinite(total) or total < 0
                or not isclose(mean, total / active if active else 0.0, rel_tol=1e-6)
                or (not active and total != 0.0)
                or (identity["config"] == ZERO and (rewritten or total))):
            raise ValueError(f"Invalid Step 0 FP16 update receipt: {identity}/{step['step']}")
        sides = step["folds"].values()
        if len(sides) != len(SIDES) or {(side["face"], side["edge"]) for side in sides} != SIDES.keys():
            raise ValueError(f"Wrong Step 0 latent folds: {identity}/{step['step']}")
        triggered = violations = 0
        projection_ratios = []
        for side in sides:
            energies = tuple(side[field] for field in fields)
            if (any(len(values) != 4 or not all(isfinite(value) and value >= 0 for value in values)
                    for values in energies) or len(side["triggered"]) != 4
                    or any(audit < floor for floor, audit in zip(*energies[-2:], strict=True))):
                raise ValueError(f"Invalid fold RMS trace: {identity}/{step['step']}")
            triggered += sum(side["triggered"])
            violations += sum(flag and final < floor for flag, final, floor in zip(
                side["triggered"], side["E_final"], side["fp16_audit_floor"], strict=True,
            ))
            projection_ratios.extend(final / floor for flag, final, floor in zip(
                side["triggered"], side["E_final"], side["floor"], strict=True,
            ) if flag and floor > 0)
        if violations != step["peak_violations"]:
            raise ValueError(f"Step 0 peak violation count does not match final RMS: {identity}")
        rows.append({
            **identity, "kind": "step", "step": step["step"], "stage": "z0" if step is endpoint else "L1",
            "gamma_valley": step["gamma_valley"], "gamma_peak": step["gamma_peak"],
            "active_pixels": active, "rewritten_pixels": rewritten, "abs_delta_sum": total,
            "mean_abs_delta": mean, "fp16_rewrite_rate": rewritten / active if active else None,
            "latent_triggered_channels": triggered, "peak_violations": violations,
            "minimum_fp16_rms_over_projection_floor": min(projection_ratios, default=None),
            "peak_backoffs": step["peak_backoffs"], "peak_zeroed": step["peak_zeroed"],
        })
    rows[-1].update({field: endpoint[field] for field in (
        "valley_gap_before", "valley_gain_after", "valley_realization_before", "valley_realization_after",
    )})
    return rows


def _p10(folds):
    ratios = [fold["E_over_I"] for fold in folds if fold["E_over_I"] is not None]
    return float(np.quantile(ratios, 0.10)) if len(ratios) == len(CASES) * len(SIDES) else None


def _divide(numerator, denominator):
    return numerator / denominator if numerator is not None and denominator else None


def _mean_defined(values):
    defined = [value for value in values if value is not None]
    return fmean(defined) if defined else None


def _comparison(boxes, folds, steps, baseline_p10, zero_ok, duplicate_count, initial_triggers):
    valley = _complete_median(box["valley_realization"] for box in boxes)
    peak = _complete_median(fold["peak_realization"] for fold in folds if fold["triggered0"])
    update = _mean_defined(step["fp16_rewrite_rate"] for step in steps)
    p10 = _p10(folds)
    drop = baseline_p10 - p10 if baseline_p10 is not None and p10 is not None else None
    violations = sum(step["peak_violations"] for step in steps)
    drift = {field: fmean(box[f"{field}_drift"] for box in boxes) for field in QUALITY}
    latent = _complete_median(box["z0_realization"] for box in boxes)
    fp16_ratios = (step["minimum_fp16_rms_over_projection_floor"] for step in steps)
    checks = {
        "0": zero_ok,
        "1": duplicate_count == 0,
        "2": valley is not None and valley >= 0.30,
        "3": None if initial_triggers < 6 else peak is not None and peak >= 0.25,
        "4": update is not None and update >= 0.80,
        "5": violations == 0,
        "6": drop is not None and drop <= 0.05,
        "8": drift["m4_repeat_score"] <= 0.01,
    }
    return {
        "checks": checks, "pruned_by": [key for key, value in checks.items() if value is False],
        "duplicate_pairs": duplicate_count, "valley_median": valley, "peak_median": peak,
        "initial_triggered_sides": initial_triggers, "fp16_rewrite_rate": update,
        "mean_abs_delta": _mean_defined(step["mean_abs_delta"] for step in steps if step["active_pixels"]),
        "peak_violations": violations, "endpoint_peak_violations": sum(box["endpoint_peak_violations"] for box in boxes),
        "minimum_fp16_rms_over_projection_floor": min((ratio for ratio in fp16_ratios if ratio is not None),
                                                       default=None),
        "peak_backoffs": sum(step["peak_backoffs"] for step in steps),
        "peak_zeroed": sum(step["peak_zeroed"] for step in steps),
        "p10_e_over_i": p10, "p10_drop": drop, "z0_median": latent,
        "rgb_over_z0": _divide(valley, latent),
        "endpoint_valley_median": _complete_median(box["endpoint_valley_realization"] for box in boxes),
        "quality_drift": drift, "elapsed_seconds_max": max(box["elapsed_seconds"] for box in boxes),
        "peak_memory_mib_max": max(box["peak_memory_mib"] for box in boxes),
    }


def _low_valley_spec(topology, mask):
    """Choose an F patch from C1a alone so corresponding native crops share coordinates."""
    width = round(8 * PIXELS_PER_MM)
    occupancy = uniform_filter(mask.astype(np.float32), size=width, mode="constant")
    margin = round(1.5 * width)
    interior = occupancy[margin:-margin, margin:-margin]
    y, x = np.unravel_index(interior.argmax(), interior.shape)
    left, top, right, bottom = topology["faces"]["F"]["rect"]
    cx = left + round((x + margin + 0.5) * (right - left) / mask.shape[1])
    cy = top + round((y + margin + 0.5) * (bottom - top) / mask.shape[0])
    radius = round(4 * topology["image"]["pixels_per_mm"])
    return {"atlas_rect": [cx - radius, cy - radius, cx + radius, cy + radius], "rotate_ccw_90": False}


def _export_board(directory, evaluator, case, sources, mask):
    topology = evaluator.native_topology
    chart = topology["image"]
    size = (chart["width"], chart["height"])
    images = {name: _atlas_rgb(path, digest, size) for name, (path, digest) in sources.items()}
    specs = {**_fold_specs(topology), "F interior valley": _low_valley_spec(topology, mask)}
    roles = {name: {"label": name} for name in sources}
    path = directory / f"{case[0]}-{case[1]}.png"
    evidence = _board(path, f"{case[0]} / {case[1]}   Native atlas pixels", images, roles, specs)
    return {
        "file": path.name, **evidence, "crops": specs,
        "source_sha256": {name: digest for name, (_, digest) in sources.items()},
    }


def evaluate_screen(k3, c1a_root, batches, quality_rows, board_directory=None):
    """Return the Step 0 decision and paired CSV rows from the archived PNGs and FP16 latents."""
    root = Path(c1a_root)
    jobs = _job_index(batches)
    archive_scores = _quality_index(_read_csv(root.parents[2] / "results-ring-ladder.csv"), ("c1a",))
    scores = _quality_index(quality_rows, CONFIGS)
    evaluator = PhysicalEvaluator(k3.geometry, learned=False)
    _topology(evaluator.creases)
    layout = build_ring_layout(evaluator.native_topology, 1280, 1024)
    supports = {
        (face, direction.support.axis + 2): direction.support.cells[0, 0].numpy()
        for face, domain in _domains(evaluator.native_topology, layout, "cpu").items()
        for direction in domain.directions
    }
    rows, baseline_folds, boards = [], [], {}
    observations = {config: {"boxes": [], "folds": [], "steps": []} for config in CONFIGS}
    if board_directory is not None:
        board_directory = Path(board_directory)
        board_directory.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        identity = {"brief_id": case[0], "seed": case[1]}
        key = f"{case[0]}-{case[1]}"
        image = root / f"{key}.png"
        baseline = archive_scores["c1a", case]
        record = _source(image, image.with_suffix(".run.json"), "c1a", case, baseline)
        reference_latent_sha = record["ring"]["latent_sha256"]
        ring = root / "rings" / "r0" / f"{key}.npz"
        reference_latent = _ring_latent(ring, ring.with_suffix(".json"), record)
        latent_fixed = _fixed_valleys(_latent_fields(reference_latent, layout, supports))
        fields, sides = _atlas_measurement(evaluator, image)
        rgb_fixed = _fixed_valleys(fields)
        source = {"c1a": (image, record["raw_sha256"])}
        baseline_rows = _fold_rows(sides, sides, {**identity, "config": "c1a"})
        baseline_folds.extend(baseline_rows)
        rows.extend(baseline_rows)
        rows.append({**identity, "kind": "box", "config": "c1a", "atlas_sha256": record["raw_sha256"],
                     "latent_sha256": reference_latent_sha,
                     **{field: float(baseline[field]) for field in QUALITY}})
        for config in CONFIGS:
            atlas = jobs[config][case]
            scored = scores[config, case]
            tagged = {**identity, "config": config}
            record = _source(atlas.path, atlas.metadata, config, case, scored)
            latent = _ring_latent(*_ring_files(batches[config], atlas, "test"), record)
            b, latent_rows = _realization(_latent_fields(latent, layout, supports), latent_fixed, tagged, "z0")
            fields, candidate_sides = _atlas_measurement(evaluator, atlas.path)
            c, rgb_rows = _realization(fields, rgb_fixed, tagged, "rgb")
            folds = _fold_rows(candidate_sides, sides, tagged)
            steps = _trace_rows(record, tagged, batches[config].recipe)
            digest = record["raw_sha256"]
            source[config] = (atlas.path, digest)
            box = {
                **tagged, "kind": "box", "atlas_sha256": digest,
                "atlas_matches_c1a": digest == source["c1a"][1],
                "latent_sha256": record["ring"]["latent_sha256"],
                "latent_matches_c1a": record["ring"]["latent_sha256"] == reference_latent_sha,
                "z0_realization": b, "valley_realization": c, "rgb_over_z0": _divide(c, b),
                "peak_realization": _complete_median(fold["peak_realization"] for fold in folds if fold["triggered0"]),
                "initial_triggered_sides": sum(fold["triggered0"] for fold in folds),
                "fp16_rewrite_rate": _mean_defined(step["fp16_rewrite_rate"] for step in steps),
                "peak_violations": sum(step["peak_violations"] for step in steps),
                "endpoint_peak_violations": steps[-1]["peak_violations"],
                "endpoint_valley_realization": steps[-1]["valley_realization_after"],
                "elapsed_seconds": float(scored["elapsed_seconds"]),
                "peak_memory_mib": float(scored["peak_memory_mib"]),
                **{field: float(scored[field]) for field in QUALITY},
                **{f"{field}_drift": float(scored[field]) - float(baseline[field]) for field in QUALITY},
            }
            observations[config]["boxes"].append(box)
            observations[config]["folds"].extend(folds)
            observations[config]["steps"].extend(steps)
            rows.extend((box, *latent_rows, *rgb_rows, *folds, *steps))
        if board_directory is not None:
            boards[key] = _export_board(board_directory, evaluator, case, source, rgb_fixed["F", 0][0])
    pairwise = []
    duplicates = dict.fromkeys(CONFIGS, 0)
    for first, second in combinations(CONFIGS, 2):
        identical = []
        for a, b in zip(observations[first]["boxes"], observations[second]["boxes"], strict=True):
            same = a["atlas_sha256"] == b["atlas_sha256"]
            if same:
                identical.append(a["brief_id"])
            rows.append({
                "kind": "pair", "config": first, "other_config": second, "brief_id": a["brief_id"], "seed": a["seed"],
                "atlas_sha256": a["atlas_sha256"], "other_atlas_sha256": b["atlas_sha256"], "identical": same,
            })
        duplicates[first] += len(identical)
        duplicates[second] += len(identical)
        pairwise.append({"first": first, "second": second, "identical": len(identical), "briefs": identical,
                         "total": len(CASES)})
    zero = observations[ZERO]["boxes"]
    matches = sum(box["atlas_matches_c1a"] for box in zero)
    zero_ok = matches == len(CASES)
    baseline_p10 = _p10(baseline_folds)
    initial_triggers = sum(fold["triggered0"] for fold in baseline_folds)
    configurations = {
        name: _comparison(**observations[name], baseline_p10=baseline_p10, zero_ok=zero_ok,
                          duplicate_count=duplicates[name], initial_triggers=initial_triggers)
        for name in CONFIGS
    }
    survivors = [name for name in DEVELOPMENT_CONFIGS if not configurations[name]["pruned_by"]]
    if board_directory is not None:
        write_json(board_directory / "manifest.json", boards)
    return {
        "passed": bool(survivors), "survivors": survivors,
        "zero": {"passed": zero_ok, "identical": matches, "total": len(CASES),
                 "latent_identical": sum(box["latent_matches_c1a"] for box in zero)},
        "pairwise": pairwise, "baseline_p10_e_over_i": baseline_p10,
        "initial_triggered_sides": initial_triggers, "peak_descriptive": initial_triggers < 6,
        "configurations": configurations, "boards": boards,
    }, rows
