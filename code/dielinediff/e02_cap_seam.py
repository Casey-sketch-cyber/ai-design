"""Task 32 DEV-only diagnostic ladder and one registered S1/S2 comparison."""

import argparse
import csv
from copy import copy
from dataclasses import replace
import os
from pathlib import Path
import subprocess

import yaml

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import grouped, score_input
from .e02_cap_energy_sources import EnergySample, archived_e0, original_baselines
from .e02_capfix_ring import METHODS_DIR
from .e02_capgeom import ring, trial
from .e02_captexture import DOCS
from .e02_k2_lock import CAP_ENGINES, Experiment as K2Experiment, SEEDS
from .e02_sources import SourceAtlas
from .e02_uniform_ring_full import _sample
from .methods.v3_capenergy_engine import capture_initial_caps
from .methods.v3_panel_fix_engine import PanelFixEngine

CONFIG = Path("code/configs/E02_cap_seam.yaml")
DEV = tuple(f"E01-{number:03d}" for number in range(1, 11))
DIAGNOSTIC = {
    "j1": {"panel_prompt": False, "guidance_gamma": 0.0},
    "j3_g020": {"panel_prompt": False, "guidance_gamma": 0.20},
    "k1_noj3": {"panel_prompt": True, "guidance_gamma": 0.0},
    "k1_g030": {"panel_prompt": True, "guidance_gamma": 0.30},
}
CANDIDATES = ("s1", "s2")
MATCHED = "b2_regional_m"
PROMOTION_FILES = ("v3_cap_seam_engine.py", "v3_cap_seam_prompts.py", "v3_cap_seam_direction.py",
                   "v3_cap_seam_attention.py")


def registration():
    value = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    expected = {
        "protocol": "e02-cap-seam-dev-v1", "briefs": list(DEV), "seeds": list(SEEDS),
        "diagnostic": {"seed": 1234, "white_margin_briefs": ["E01-001", "E01-003", "E01-007"],
                       "recipes": DIAGNOSTIC},
        "candidates": list(CANDIDATES), "margin": {"band_mm": 5.0, "threshold": 0.15},
        "direction": {"near_mm": [0.0, 6.0], "far_mm": [9.0, 12.0], "distance_offset_mm": 3.0,
                      "ramp_mm": [3.0, 7.0], "gamma": 0.4, "first_step": 6, "last_step": 22, "stride": 2},
        "attention": {"first_step": 4, "last_step": 20, "blocks": ["up_blocks.1", "up_blocks.2"],
                      "extent_mm": 12.0, "decay_mm": 8.0, "beta": 0.4},
        "acceptance": {"stripe": {42: 1.2528, 1234: 1.3832}, "cap_delta_e": {42: 4.3, 1234: 5.4},
                       "bleed_drop_pp": 1.0, "near_energy_fraction": 0.9, "lpips_tie": 0.002},
    }
    if value != expected:
        raise ValueError("Task 32 requires its exact registered DEV recipes and protection thresholds")
    return value


class Experiment(K2Experiment):
    def __init__(self, root):
        super().__init__(root)
        self.seam = registration()
        if tuple(brief["id"] for brief in self.briefs) != DEV:
            raise ValueError("Task 32 does not generate outside the ten DEV briefs")
        self.lock = self.output
        for name in ("inputs", "selection"):
            if read_json(self.lock / f"{name}.json") != read_json(DOCS / f"k2-lock-{name}.json"):
                raise ValueError(f"Task 24 archive {name} changed")
        self.reference = {seed: read_json(DOCS / f"k2-lock-curves/k2-{seed}.json") for seed in SEEDS}
        self.matched_proof = read_json(DOCS / "matched-baseline-prompts.json")
        with (DOCS / "matched-baseline-dual/boxes.csv").open(encoding="utf-8", newline="") as stream:
            scores = [row for row in csv.DictReader(stream) if row["method"] == MATCHED]
        self.matched_scores = {(int(row["seed"]), row["brief_id"]): row["score_sha256"] for row in scores}
        if len(scores) != 20 or set(self.matched_scores) != {(seed, brief) for seed in SEEDS for brief in DEV}:
            raise ValueError("Reviewed Task 30 score evidence must cover exactly twenty DEV cases")
        self.matched_run = (self.root / "outputs/e02/matched-baseline/runs"
                            / self.matched_proof["input_registration_sha256"][:12])
        manifest = {
            "registration": self.seam, "configuration_sha256": file_hash(CONFIG), "k2_parameters": self.k2,
            "k2_lock": {name: file_hash(DOCS / f"k2-lock-{name}.json") for name in ("inputs", "selection")},
            "k2_curves": {str(seed): file_hash(DOCS / f"k2-lock-curves/k2-{seed}.json") for seed in SEEDS},
            "j0_registration_sha256": file_hash(DOCS / "ring-m2m3-selection.json"),
            "matched_proof_sha256": file_hash(DOCS / "matched-baseline-prompts.json"),
        }
        self.output = self.root / "outputs/e02/cap-seam/runs" / stable_hash(manifest)[:12]
        self.output.mkdir(parents=True, exist_ok=True)
        path = self.output / "inputs.json"
        if path.is_file():
            # JSON serializes the integer seed keys of the acceptance table as strings.
            if stable_hash(read_json(path)) != stable_hash(manifest):
                stored = read_json(path)
                for values in stored["registration"]["acceptance"].values():
                    if isinstance(values, dict):
                        for key in tuple(values):
                            values[int(key)] = values.pop(key)
                if stored != manifest:
                    raise ValueError("Task 32 run inputs changed")
        else:
            write_json(path, manifest)
        self.samples = self.cap_seam_samples

    def _k2_job(self, brief, seed):
        directory = self.panel_output if seed == 42 else self.lock / "validation"
        atlas = SourceAtlas("k2", brief, seed, directory / "k2" / f"{brief['id']}-{seed}.png", self.geometry)
        job = _sample(atlas, directory)
        measured = EnergySample(atlas, job.score, job.preflight)
        receipt = self.reference[seed]["cases"][brief["id"]]["source"]
        if not measured.validate_generation() or any(file_hash(path) != receipt[name] for name, path in (
                ("raw_sha256", atlas.path), ("run_sha256", atlas.metadata), ("score_sha256", job.score))):
            raise ValueError(f"Task 24 K2 archive changed for {atlas.identifier}")
        return measured

    def _matched_job(self, brief, seed):
        atlas = SourceAtlas(MATCHED, brief, seed, self.matched_run / MATCHED / f"{brief['id']}-{seed}.png", self.geometry)
        job = _sample(atlas, self.matched_run)
        receipt = self.matched_proof["pairs"][f"{seed}/{brief['id']}"]
        if (file_hash(atlas.path) != receipt["matched_raw_sha256"]
                or file_hash(atlas.metadata) != receipt["matched_run_sha256"]
                or file_hash(job.score) != self.matched_scores[seed, brief["id"]]
                or read_json(job.score)["input"] != score_input(job)):
            raise ValueError(f"Task 30 matched baseline changed for {atlas.identifier}")
        return job

    def cap_seam_samples(self, *, methods, seed=42):
        if seed not in SEEDS:
            raise ValueError("Task 32 is restricted to its two DEV seeds")
        for method in methods:
            if method == "j0":
                for job in archived_e0(self, seed):
                    yield replace(job, atlas=replace(job.atlas, method="j0"))
                continue
            for brief in self.briefs:
                if method == "k2":
                    yield self._k2_job(brief, seed)
                elif method == MATCHED:
                    yield self._matched_job(brief, seed)
                elif method in CANDIDATES or method in DIAGNOSTIC and seed == 1234:
                    run = self.graphics(seed)
                    atlas = SourceAtlas(method, brief, seed, run / method / f"{brief['id']}-{seed}.png", self.geometry)
                    job = _sample(atlas, run)
                    yield EnergySample(atlas, job.score, job.preflight)
                else:
                    raise ValueError(f"Unregistered Task 32 recipe {method!r} at seed {seed}")

    def diagnostic_cohort(self):
        return grouped(list(self.samples(methods=("j0", "k2", *DIAGNOSTIC), seed=1234)))

    def cohort(self, seed):
        return grouped([*original_baselines(self, seed),
                        *self.samples(methods=("j0", "k2", MATCHED, *CANDIDATES), seed=seed)])


def _registered_ring(exp, engine, brief, seed):
    receipt = exp.reference[seed]["cases"][brief["id"]]["source"]
    cache = exp.r0[seed] / f"{brief['id']}-{seed}.npz"
    if (file_hash(cache) != receipt["ring_sha256"]
            or file_hash(cache.with_suffix(".json")) != receipt["ring_proof_sha256"]):
        raise ValueError(f"K2 R0 cache or sidecar changed for {cache.name}")
    return ring(exp, engine, brief, seed)


def _original_engine(exp, device):
    return PanelFixEngine(exp.root / "cache/models", exp.geometry, exp.engine_config, device=device, lut_path=exp.lut)


def _variant(exp, method, recipe, device, *, seed, engine_factory, files=()):
    run = copy(exp)
    run.output = exp.graphics(seed)
    implementation = {name: file_hash(METHODS_DIR / name) for name in (*CAP_ENGINES, *files)}
    trial(run, method, recipe, device, seed=seed, source=method if seed == 1234 else None,
          engine_factory=engine_factory, implementation=implementation, ring_loader=_registered_ring,
          capture=capture_initial_caps)


def diagnose(exp, device):
    for method, change in DIAGNOSTIC.items():
        recipe = {**exp.k2, "clean_prompt": True, **change}
        _variant(exp, method, recipe, device, seed=1234, engine_factory=_original_engine)
    exp.diagnostic_cohort()
    print("Task 32 stage 0 scored: 40 diagnostic cases", flush=True)


def _freeze_implementation():
    paths = (CONFIG, *(METHODS_DIR / path for path in PROMOTION_FILES))
    revision = subprocess.check_output(["git", "log", "-1", "--diff-filter=A", "--format=%H",
                                        "--", str(paths[1])], text=True).strip()
    if not revision:
        raise ValueError("Commit the registered S1/S2 implementation before running either candidate")
    for path in paths:
        committed = subprocess.check_output(["git", "show", f"{revision}:{path}"])
        if committed != path.read_bytes():
            raise ValueError(f"Candidate input changed since its registration: {path}")
    return revision


def candidates(exp, device):
    from .e02_cap_seam_eval import stage0
    from .e02_k2_lock_workflow import fold_request
    from .methods.v3_cap_seam_engine import CapSeamEngine

    commit = _freeze_implementation()
    write_json(exp.output / "stage0-diagnosis.json", stage0(exp.diagnostic_cohort()))
    marker = exp.output / "candidate-registration.json"
    frozen = {"commit": commit, "config_sha256": file_hash(CONFIG), "recipes": list(CANDIDATES)}
    if marker.is_file() and read_json(marker) != frozen:
        raise ValueError("Do not revise the one-shot candidate registration")
    if not marker.is_file():
        write_json(marker, frozen)

    def engine(run, hardware):
        return CapSeamEngine(run.root / "cache/models", run.geometry, {**run.engine_config, "cap_seam": run.seam},
                             device=hardware, lut_path=run.lut)

    for method in CANDIDATES:
        recipe = {**exp.k2, "cap_seam": method}
        for seed in SEEDS:
            _variant(exp, method, recipe, device, seed=seed, engine_factory=engine, files=PROMOTION_FILES)
            group = grouped([*original_baselines(exp, seed), *exp.samples(methods=(method,), seed=seed)])
            request = fold_request(exp, group, method, seed)
            print(f"Task 32 native-fold request: {request}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all",
                        choices=("paths", "diagnose", "candidates", "reviews", "collect", "all"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    if args.root is None:
        parser.error("--root must refer to the AutoDL data disk")
    experiment = Experiment(args.root)
    print(f"Task 32 DEV: {experiment.output}", flush=True)
    if args.action in ("diagnose", "all"):
        diagnose(experiment, args.device)
    if args.action in ("candidates", "all"):
        candidates(experiment, args.device)
    if args.action in ("reviews", "collect", "all"):
        from .e02_cap_seam_workflow import run

        run(experiment, args.device, reviews_only=args.action == "reviews")


if __name__ == "__main__":
    main()
