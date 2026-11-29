"""Task 24 results and archived R1/M2 provenance, without generating or rescoring."""

from math import isfinite
from pathlib import Path
from statistics import mean

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import BENCHMARK_BASELINES, VARIANTS, grouped
from .e02_capgeom_eval import _cohort, long_tail, stripe_sources
from .e02_captexture import DOCS
from .e02_captexture_eval import _write_csv
from .e02_k2_lock_eval import SEEDS, _observations, _seed_reviews, edge_texture
from .e02_ring_m2m3_ring_eval import fold_normal_profile
from .e02_sources import SourceAtlas
from .e02_uniform_ring_full import _sample
from .metrics.e02_physical import E02PhysicalEvaluator


ARCHIVED_SUPPLEMENTS = {
    "b2_regional_r1": ("uniform-ring", "baseline-inputs.json"),
    "b2_regional_m2": ("ring-m2m3", "m2-baseline-inputs.json"),
}
TABLE_METRICS = (
    "cap_6_delta_e00", "cap_6_lpips", "non_native_7_delta_e00", "non_native_7_sdr", "non_native_7_lpips",
    "bleed_fill_pct", "bleed_fill_v2_pct", "stripe_index", "clip_score",
    "hps_v2", "image_reward", "elapsed_seconds", "peak_memory_mib",
)


def supplemental_baselines(experiment):
    """Return both supplemental cohorts with review-ledger and raw/score/run hashes checked."""
    archive = Path(experiment.root) / "outputs/e02"
    provenance, jobs_by_seed = {}, {seed: [] for seed in SEEDS}
    for method, (protocol, registration_name) in ARCHIVED_SUPPLEMENTS.items():
        manifest = read_json(DOCS / f"{protocol}-inputs.json")
        run = archive / protocol / "runs" / stable_hash(manifest)[:12]
        ledger = read_json(DOCS / f"{protocol}-selection.json")
        registration = read_json(DOCS / f"{protocol}-baseline-inputs.json")
        for filename, expected in (
            ("inputs.json", manifest), ("selection.json", ledger), (registration_name, registration),
        ):
            if read_json(run / filename) != expected:
                raise ValueError(f"The reviewed {method} archive changed: {filename}")
        registered = stable_hash(registration)
        info = {"run_id": run.name, "provenance": protocol,
                "selection_sha256": file_hash(run / "selection.json"),
                "input_manifest_sha256": file_hash(run / "inputs.json"),
                "registration_sha256": registered, "seeds": {}}
        for seed in SEEDS:
            scores = ledger[f"scores_{seed}_sha256"]
            cases = {}
            for brief in experiment.briefs:
                ident = f"{brief['id']}-{seed}"
                atlas = SourceAtlas(method, brief, seed, run / method / f"{ident}.png", experiment.geometry)
                job = _sample(atlas, run)
                record = read_json(atlas.metadata)
                score = file_hash(job.score)
                if (not job.validate_generation() or scores[f"{method}/{ident}"] != score
                        or record["registration_sha256"] != registered):
                    raise ValueError(f"The reviewed supplemental atlas or score changed: {method}/{ident}")
                jobs_by_seed[seed].append(job)
                cases[brief["id"]] = {"raw_sha256": record["raw_sha256"], "run_sha256": file_hash(atlas.metadata),
                                      "score_sha256": score, "gpu": record.get("gpu")}
            info["seeds"][str(seed)] = cases
        provenance[method] = info
    return {seed: grouped(jobs) for seed, jobs in jobs_by_seed.items()}, provenance


def _metric(value):
    return float(value) if isinstance(value, (float, int)) and not isinstance(value, bool) and isfinite(value) else None


def export_evaluation(experiment, groups_by_seed, verdict, *, blind=None, comparison=None):
    """Write same-seed paper tables and report incomplete measurements explicitly."""
    supplements, provenance = supplemental_baselines(experiment)
    rows, summaries, missing = [], [], []
    for seed in SEEDS:
        groups = {**groups_by_seed[seed], **supplements[seed]}
        if set(BENCHMARK_BASELINES) - set(groups):
            raise ValueError(f"All five frozen baselines are needed for the results at seed {seed}")
        reviews = _seed_reviews(blind, seed)
        for method, group in groups.items():
            cohort = _cohort(group, seed=seed)
            checked = _observations(group, seed, reviews.get(method))
            for variant in VARIANTS:
                sample_rows = []
                for brief, (job, scores) in cohort.items():
                    metrics = {key: _metric(scores[variant].get(key)) for key in TABLE_METRICS}
                    record = read_json(job.atlas.metadata)
                    flagged = (brief in checked["flagged_briefs"]) if checked is not None else None
                    sample_rows.append({"seed": seed, "brief_id": brief, "method": method, "variant": variant,
                                        **metrics, "cap_flagged": flagged, "hardware": record.get("gpu"),
                                        "raw_sha256": file_hash(job.atlas.path), "score_sha256": file_hash(job.score)})
                rows.extend(sample_rows)
                summary = {"seed": seed, "method": method, "variant": variant, "boxes": len(sample_rows),
                           "cap_flagged_boxes": checked["count"] if checked is not None else None,
                           "cap_review_boxes": len(sample_rows) if checked is not None else 0,
                           "hardware": " | ".join(sorted({r["hardware"] for r in sample_rows if r["hardware"]}))}
                for key in TABLE_METRICS:
                    values = [row[key] for row in sample_rows if row[key] is not None]
                    complete = len(values) == len(sample_rows)
                    summary[key], summary[f"{key}_n"] = (mean(values) if complete else None), len(values)
                    if not complete:
                        missing.append({"seed": seed, "method": method, "variant": variant,
                                        "field": key, "available": len(values), "expected": len(sample_rows)})
                summary["max_elapsed_seconds"] = max((r["elapsed_seconds"] for r in sample_rows
                                                      if r["elapsed_seconds"] is not None), default=None)
                summary["max_peak_memory_mib"] = max((r["peak_memory_mib"] for r in sample_rows
                                                     if r["peak_memory_mib"] is not None), default=None)
                if checked is None:
                    missing.append({"seed": seed, "method": method, "variant": variant,
                                    "field": "cap_flagged_boxes", "available": 0, "expected": len(sample_rows)})
                summaries.append(summary)
    destination = experiment.output
    _write_csv(destination / "results-k2-lock.csv", rows)
    _write_csv(destination / "baseline-table.csv", summaries)
    write_json(destination / "baseline-table-proof.json", {
        "selected": verdict["selected"], "verdict": verdict, "k5": comparison, "summary": summaries,
        "incomplete_measurements": missing, "supplemental_sources": provenance,
    })
    return summaries


def export_diagnostics(experiment, groups_by_seed, methods_by_seed):
    """Write exact frozen stripe decomposition, physical profiles and per-mm cap energy."""
    fold_rows, normals, energy, summary = [], [], [], {}
    evaluators = {}
    for seed, methods in methods_by_seed.items():
        selected = {name: groups_by_seed[seed][name] for name in methods}
        rows, folds = stripe_sources(selected, seed=seed)
        fold_rows.extend(rows)
        summary[str(seed)] = {"stripes": folds, "worst_cases": long_tail(selected, seed=seed),
                              "cap_edge_energy_0_3mm": {}}
        for method, group in selected.items():
            near, curves = edge_texture(group, seed=seed)
            energy.extend({"seed": seed, "method": method, **curve} for curve in curves)
            summary[str(seed)]["cap_edge_energy_0_3mm"][method] = near
            for brief, (job, _) in _cohort(group, seed=seed).items():
                geometry = job.atlas.geometry
                if geometry not in evaluators:
                    evaluators[geometry] = E02PhysicalEvaluator(geometry, device="cpu")
                evaluator = evaluators[geometry]
                physical = evaluator._physical_faces(evaluator._native_atlas(job.atlas.path))
                normals.extend({"seed": seed, "method": method, "brief_id": brief, **row}
                               for row in fold_normal_profile(evaluator, physical))
    destination = experiment.output
    _write_csv(destination / "stripe-sources.csv", fold_rows)
    _write_csv(destination / "normal-profile.csv", normals)
    _write_csv(destination / "cap-edge-energy.csv", energy)
    write_json(destination / "physical-summary.json", summary)
    return summary
