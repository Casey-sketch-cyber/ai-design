"""Run the single preregistered RK1 ring comparison on the ten DEV briefs."""

import argparse
import os
from pathlib import Path
import subprocess

import yaml

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import grouped
from .e02_cap_energy_sources import EnergySample, original_baselines
from .e02_captexture import DOCS
from .e02_k2_lock import Experiment as K2Experiment, SEEDS
from .e02_sources import SourceAtlas
from .e02_uniform_ring_full import _sample

CONFIG = Path("code/configs/E02_ring_k1.yaml")
RECIPES = ("rk1", "rk1j")
FAIR = "b2_regional_k1"
BRIEFS = tuple(f"E01-{i:03d}" for i in range(1, 11))
DIAGNOSTIC = "code/dielinediff/e02_ring_k1_diagnostic.py"


def diagnostic_commit():
    """Refuse generation unless the exact descriptor was in a preceding commit."""
    command = ["git", "log", "-1", "--diff-filter=A", "--format=%H", "--", DIAGNOSTIC]
    revision = subprocess.check_output(command, text=True).strip()
    if not revision or subprocess.check_output(["git", "show", f"{revision}:{DIAGNOSTIC}"]) != Path(DIAGNOSTIC).read_bytes():
        raise ValueError("Freeze the exact dual-sided descriptor in its own commit before the comparison")
    return revision


class Experiment(K2Experiment):
    def __init__(self, root):
        super().__init__(root)
        self.reference24 = self.output
        for name in ("inputs", "selection"):
            if read_json(self.reference24 / f"{name}.json") != read_json(DOCS / f"k2-lock-{name}.json"):
                raise ValueError(f"Task 24 archive changed: {name}")
        config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
        if (config["protocol"] != "e02-v3-ring-k1" or tuple(config["recipes"]) != RECIPES
                or tuple(config["seeds"]) != SEEDS or tuple(config["briefs"]) != BRIEFS
                or tuple(b["id"] for b in self.briefs) != BRIEFS or config["ring_size_px"] != [1280, 1024]
                or float(self.engine_config.get("regional_weight", 1)) != 1):
            raise ValueError("Task 29 may only use the original R0 geometry and registered DEV cohorts")
        if any(config[field] != self.options["cap_prompt"][field] for field in ("style", "negative_additions")):
            raise ValueError("The RK1 style and additional negatives must use the registered K1 wording")
        self.rk = config
        self.reference_curves = {seed: read_json(DOCS / f"k2-lock-curves/k2-{seed}.json") for seed in SEEDS}
        manifest = {"registration": config, "diagnostic_commit": diagnostic_commit(),
                    "diagnostic_sha256": file_hash(Path(DIAGNOSTIC)),
                    "k2_params": self.k2, "task24_inputs_sha256": file_hash(self.reference24 / "inputs.json"),
                    "task24_gate_sha256": file_hash(self.reference24 / "selection.json"),
                    "k2_curves": {str(seed): file_hash(DOCS / f"k2-lock-curves/k2-{seed}.json") for seed in SEEDS}}
        self.output = self.root / "outputs/e02/ring-k1/runs" / stable_hash(manifest)[:12]
        self.output.mkdir(parents=True, exist_ok=True)
        write_json(self.output / "inputs.json", manifest)
        self.samples = self.ring_k1_samples

    def ring_folder(self, method, seed):
        return self.output / "rings" / method / f"seed-{seed}"

    def ring_k1_samples(self, *, methods, seed=42):
        if seed not in SEEDS:
            raise ValueError("Only the two DEV seeds are registered for Task 29")
        for method in methods:
            if method == FAIR:
                from .e02_ring_k1_baseline import fair_baseline_atlases
                yield from (_sample(atlas, self.output) for atlas in fair_baseline_atlases(self, seed))
                continue
            if method not in ("k2", *RECIPES):
                raise ValueError(f"Unknown Task 29 recipe: {method}")
            control = method == "k2"
            if control:
                run = self.panel_output if seed == 42 else self.reference24 / "validation"
            else:
                run = self.graphics(seed)
            for brief in self.briefs:
                key = f"{brief['id']}-{seed}"
                atlas = SourceAtlas(method, brief, seed, run / method / f"{key}.png", self.geometry)
                job = _sample(atlas, run)
                sample = EnergySample(atlas, job.score, job.preflight)
                if control:
                    evidence = self.reference_curves[seed]["cases"][brief["id"]]["source"]
                    registered = (evidence["raw_sha256"], evidence["run_sha256"], evidence["score_sha256"])
                    if not sample.validate_generation() or registered != tuple(
                            file_hash(src) for src in (atlas.path, atlas.metadata, sample.score)):
                        raise ValueError(f"Locked K2 source bytes changed for {key}")
                yield sample

    def cohort(self, seed):
        return grouped([*original_baselines(self, seed),
                        *self.samples(methods=("k2", *RECIPES, FAIR), seed=seed)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all", choices=("paths", "generate", "collect", "all"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--method", choices=(*RECIPES, FAIR))
    args = parser.parse_args()
    if args.root is None:
        parser.error("--root or DIELINEDIFF_ROOT must refer to the AutoDL data disk")
    if args.method and args.action != "generate":
        parser.error("--method applies only to generate")
    exp = Experiment(args.root)
    print(f"Task 29: {exp.output}", flush=True)
    if args.action in ("all", "generate"):
        from .e02_ring_k1_generate import generate

        generate(exp, args.device, (args.method,) if args.method else (*RECIPES, FAIR))
    if args.action in ("all", "collect"):
        from .e02_ring_k1_workflow import collect

        collect(exp)


if __name__ == "__main__":
    main()
