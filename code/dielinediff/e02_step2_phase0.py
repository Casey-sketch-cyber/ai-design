"""Task 26 phase 0: complete only the registered baseline cohorts."""

import argparse
import csv
from datetime import datetime, timezone
import math
import os
from pathlib import Path
import subprocess

import yaml

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import BENCHMARK_BASELINES, DEFAULT_CONFIG, VARIANTS, measure, score_input
from .e02_capfix_eval import cap_six
from .e02_freeze import verify
from .e02_history import read_briefs

CONFIG = Path("code/configs/E02_step2_phase0.yaml")
SETS = Path("code/configs/E02_step2_sets.json")
STATISTICS = Path("code/dielinediff/analysis/step2_stats.py")
PREREGISTERED = (
    CONFIG, SETS, STATISTICS, Path("code/dielinediff/e02_step2_blind.py"),
    Path("code/dielinediff/methods/v3_step2_prompt.py"),
)
TEST_IDS = tuple(f"E01-{index:03d}" for index in range(11, 51))
SEEDS = (42, 1234, 2026)
CONFLICT_IDS = ("E01-011", "E01-014", "E01-018", "E01-021", "E01-033", "E01-037", "E01-046", "E01-047")
_REQUIRED = ("non_native_7_sdr", "non_native_7_lpips", "bleed_fill_v2_pct", "stripe_index",
             "seam_sdr", "seam_lpips", "bleed_fill_pct", "clip_score", "hps_v2", "image_reward",
             "cross_seam_edge_cont", "m4_repeat_score", "oog_pct", "elapsed_seconds", "peak_memory_mib")


def _registered_briefs():
    briefs = tuple(brief for brief in read_briefs() if brief["id"] in TEST_IDS)
    if tuple(brief["id"] for brief in briefs) != TEST_IDS:
        raise ValueError("Original TEST IDs or ordering changed")
    return briefs


def subset_definition(briefs):
    continuous = [brief["id"] for brief in briefs if brief["continuous"]]
    non_continuous = [brief["id"] for brief in briefs if not brief["continuous"]]
    if len(continuous) != 20 or len(non_continuous) != 20:
        raise ValueError("Expected the registered 20/20 TEST strata")
    return {"conflict": list(CONFLICT_IDS), "continuous": continuous, "non_continuous": non_continuous}


def preregistration():
    revision = subprocess.check_output(
        ["git", "log", "-1", "--diff-filter=A", "--format=%H", "--", str(STATISTICS)], text=True,
    ).strip()
    if not revision:
        raise ValueError("Commit the Phase 0 preregistration before generating any TEST baseline")
    for file in PREREGISTERED:
        committed = subprocess.check_output(["git", "show", f"{revision}:{file.as_posix()}"])
        if file.read_bytes() != committed:
            raise ValueError(f"Preregistration differs from its recorded commit: {file}")
    return {"commit": revision, "files": {file.as_posix(): file_hash(file) for file in PREREGISTERED}}


class Experiment:
    def __init__(self, root):
        self.root = Path(root).resolve()
        config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
        expected = {"protocol": "e02-step2-phase0", "stage": 0, "test_first": TEST_IDS[0], "test_last": TEST_IDS[-1],
                    "seeds": list(SEEDS), "baselines": list(BENCHMARK_BASELINES),
                    "full": {"config_sha256": None, "implementation_commit": None}}
        if config != expected:
            raise ValueError("Use the registered baseline-only Phase 0 configuration")
        self.seeds = SEEDS
        self.briefs = _registered_briefs()
        if read_json(SETS) != subset_definition(self.briefs):
            raise ValueError("The preregistered TEST strata differ from the original briefs")
        self.legacy = self.root / "outputs/geometry"
        self.geometry = self.root / "outputs/e01b/geometry"
        self.lut = self.root / "cache/icc/iso-coated-v2-lut.npy"
        self.metric_config, self.dino_model, self.freeze = verify(self.root)
        self.base_experiment_config = yaml.safe_load(DEFAULT_CONFIG.read_text(encoding="utf-8"))
        inputs = {"registration": config, "preregistration": preregistration(),
                  "metrics_commit": self.freeze["metrics_commit"], "metric_manifest": stable_hash(self.freeze),
                  "test_briefs_sha256": stable_hash(self.briefs),
                  "geometry": {label: {name: file_hash(folder / name) for name in
                                       ("topology.json", "region_map.png", "bleed_owner.png")}
                               for label, folder in (("legacy", self.legacy), ("new", self.geometry))},
                  "lut_sha256": file_hash(self.lut)}
        self.output = self.root / "outputs/e02/step2/phase0/runs" / stable_hash(inputs)[:12]
        self.output.mkdir(parents=True, exist_ok=True)
        write_json(self.output / "inputs.json", inputs)


def _slot(job):
    return job.atlas.method, job.atlas.brief["id"], job.atlas.seed


def finish_scores(experiment, jobs):
    expected = {(method, brief, seed) for method in BENCHMARK_BASELINES for brief in TEST_IDS for seed in SEEDS}
    if len(jobs) != len(expected) or {_slot(job) for job in jobs} != expected:
        raise ValueError("Phase 0 scoring requires exactly 600 original baseline slots")
    proof, sources, rows = {}, [], []
    for job in sorted(jobs, key=_slot):
        atlas = job.atlas
        method, brief, seed = _slot(job)
        data = read_json(job.score)
        identity = score_input(job)
        if data["input"] != identity or set(data["variants"]) != set(VARIANTS):
            raise ValueError(f"Unbound raw/preflight score for {method}/{atlas.identifier}")
        for variant in VARIANTS:
            raw_scores = data["variants"][variant]
            for field in _REQUIRED:
                value = raw_scores.get(field)
                if field == "cross_seam_edge_cont" and field in raw_scores:
                    count = raw_scores.get("m2_salient_seam_count")
                    if type(count) is not int or count not in range(8) or (value is None) != (count == 0):
                        raise ValueError(f"Invalid M2 evidence for {method}/{atlas.identifier}/{variant}")
                    if count == 0:
                        continue
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                    raise ValueError(f"Missing or invalid frozen field {field} for {method}/{atlas.identifier}/{variant}")
            rows.append({"method": method, "seed": seed, "brief_id": brief, "variant": variant,
                         **raw_scores, **cap_six(raw_scores)})
        key = f"{method}/{atlas.identifier}"
        proof[key] = {**identity, "score_sha256": file_hash(job.score), "preflight_sha256": file_hash(job.preflight)}
        sources.append({"method": method, "seed": seed, "brief_id": brief, "raw_path": str(atlas.path),
                        "geometry": str(atlas.geometry), **proof[key]})
    fieldnames = tuple(dict.fromkeys(key for row in rows for key in row))
    path = experiment.output / "results-step2-phase0.csv"
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)
    write_json(experiment.output / "baseline-files.json", proof)
    write_json(experiment.output / "baseline-sources.json", sources)
    return len(rows)


def run(experiment, action, device):
    from .e02_step2_phase0_baselines import audit_baselines, prepare_baselines

    audited = audit_baselines(experiment)
    if audited["expected"] != 600:
        raise ValueError("Unexpected number of registered baseline slots")
    before = experiment.output / "baseline-audit-before.json"
    if not before.is_file():
        write_json(before, audited)
    print(f"Phase 0 audit counts: {audited['counts']}", flush=True)
    if action == "audit":
        return
    generation_start = experiment.output / "phase0-generation-start.json"

    def mark_generation(event):
        if event["event"] != "generate_started" or generation_start.is_file():
            return
        inputs = experiment.output / "inputs.json"
        first_slot = event["key"]
        if first_slot not in read_json(before)["missing"]:
            raise ValueError(f"The first generation slot was absent from the preregistered audit: {first_slot}")
        write_json(generation_start, {
            "preregistration_commit": read_json(inputs)["preregistration"]["commit"],
            "inputs_sha256": file_hash(inputs), "audit_before_sha256": file_hash(before),
            "first_slot": first_slot, "started_at": datetime.now(timezone.utc).isoformat(),
        })

    jobs = prepare_baselines(experiment, device, progress=mark_generation)
    measure(experiment, jobs, device)
    count = finish_scores(experiment, jobs)
    final = audit_baselines(experiment)
    if final["missing"] or final["conflicts"] or count != 1200:
        raise ValueError("Holdout baseline coverage is incomplete")
    write_json(experiment.output / "baseline-audit-final.json", final)
    write_json(experiment.output / "phase0-summary.json", {
        "status": "complete", "baselines": 600, "raw_preflight_rows": count,
        "full": {"config_sha256": None, "implementation_commit": None},
        "inputs_sha256": file_hash(experiment.output / "inputs.json"),
        "initial_counts": read_json(before)["counts"], "final_counts": final["counts"],
        "results_sha256": file_hash(experiment.output / "results-step2-phase0.csv"),
    })
    print(f"Phase 0 verified {len(jobs)} baseline atlases and {count} score rows", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all", choices=("all", "audit", "paths", "register-sets"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    if args.action == "register-sets":
        if SETS.exists():
            raise FileExistsError("Keep the original set membership unchanged")
        write_json(SETS, subset_definition(_registered_briefs()))
        return
    if args.root is None:
        parser.error("--root or DIELINEDIFF_ROOT must point to the experiment data disk")
    experiment = Experiment(args.root)
    print(f"Task 26 Phase 0: {experiment.output}", flush=True)
    if args.action != "paths":
        run(experiment, args.action, args.device)


if __name__ == "__main__":
    main()
