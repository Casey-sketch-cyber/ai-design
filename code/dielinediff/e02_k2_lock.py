"""Task 24: verify K2 and test isolated SEGA guidance on the frozen E02 ring."""

import argparse
from copy import copy
import os
from pathlib import Path
import shutil

import yaml

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import grouped
from .e02_cap_energy_curves import write_candidate_curves
from .e02_cap_energy_sources import EnergySample, original_baselines
from .e02_capfix_ring import METHODS_DIR
from .e02_capgeom import trial
from .e02_captexture import DOCS
from .e02_panel_fix import Experiment as PanelFixExperiment, samples as panel_samples
from .e02_panel_fix_generate import generate_inpaint
from .e02_sources import SourceAtlas
from .e02_uniform_ring_full import _sample

CONFIG = Path("code/configs/E02_k2_lock.yaml")
K5 = ("k5_w3", "k5_w5")
SEEDS = (42, 1234)
CAP_ENGINES = (
    "v3_panel_fix_engine.py", "v3_joint_cap_engine.py", "v3_joint_cap_refine.py",
    "v3_joint_cap_prompts.py", "v3_joint_cap_blend.py", "v3_joint_cap_guidance.py",
    "v3_ring_midscale_cap.py", "v3_capgeom_init.py",
)


class Experiment(PanelFixExperiment):
    def __init__(self, root, config=CONFIG):
        super().__init__(root)
        self.panel_output = self.output
        selection = read_json(DOCS / "panel-fix-selection.json")
        manifest = read_json(DOCS / "panel-fix-inputs.json")
        if (selection != read_json(self.panel_output / "selection.json") or not selection["complete"]
                or manifest != read_json(self.panel_output / "inputs.json")
                or self.panel_output.name != stable_hash(manifest)[:12]):
            raise ValueError("Task 24 requires the unchanged reviewed Task 22 archive")
        self.lock_config = yaml.safe_load(config.read_text(encoding="utf-8"))
        if (self.lock_config["protocol"] != "e02-v3-k2-lock"
                or self.lock_config["seeds"] != list(SEEDS) or self.lock_config["ring"] != "r0"
                or self.lock_config["sega"]["candidates"] != dict(zip(K5, (3.0, 5.0), strict=True))):
            raise ValueError("Task 24 requires the registered K2 and two K5 configurations")
        self.k2 = selection["refinements"]["k2"]
        self.archive42 = read_json(DOCS / "panel-fix-curves/k2-42.json")
        self.assert_reference()
        data = {
            "registration": self.lock_config,
            "task22_inputs_sha256": file_hash(DOCS / "panel-fix-inputs.json"),
            "task22_selection_sha256": file_hash(DOCS / "panel-fix-selection.json"),
            "k2_seed42_curve_sha256": file_hash(DOCS / "panel-fix-curves/k2-42.json"),
            "k2_parameters": self.k2,
            "r0_caches": manifest["r0_caches"],
        }
        self.output = self.root / "outputs/e02/k2-lock/runs" / stable_hash(data)[:12]
        self.output.mkdir(parents=True, exist_ok=True)
        write_json(self.output / "inputs.json", data)
        self.engine_config = {**self.engine_config, "k2_lock": self.lock_config}
        self.samples = self.locate

    def assert_reference(self):
        hashes = {file: file_hash(METHODS_DIR / file) for file in CAP_ENGINES}
        plan = read_json(self.panel_output / "k2/candidate.json")
        if self.k2["guidance_gamma"] != 0.4 or not self.k2["panel_prompt"] or plan != {
            "parameters": self.k2, "seed": 42, "validation_of": None, "cap_implementation": hashes,
            "harmonic_implementation_sha256": hashes["v3_capgeom_init.py"],
        }:
            raise ValueError("The exact Task 22 K2 code or parameters changed")

    def locate(self, *, methods, seed=42):
        if seed not in SEEDS:
            raise ValueError("Seed is outside Task 24")
        for method in methods:
            if method == "j0":
                yield from panel_samples(self, methods=("j0",), seed=seed)
                continue
            if method not in ("k2", *K5):
                raise ValueError(f"Unexpected Task 24 candidate: {method}")
            archived = method == "k2" and seed == 42
            run = self.panel_output if archived else self.graphics(seed)
            for brief in self.briefs:
                key = f"{brief['id']}-{seed}"
                atlas = SourceAtlas(method, brief, seed, run / method / f"{key}.png", self.geometry)
                ordinary = _sample(atlas, run)
                sample = EnergySample(atlas, ordinary.score, ordinary.preflight)
                if archived:
                    evidence = self.archive42["cases"][brief["id"]]["source"]
                    if (not sample.validate_generation() or file_hash(atlas.path) != evidence["raw_sha256"]
                            or file_hash(atlas.metadata) != evidence["run_sha256"]
                            or file_hash(sample.score) != evidence["score_sha256"]):
                        raise ValueError(f"Task 22 K2 pixels or scores changed: {key}")
                yield sample

    def for_seed(self, seed, methods):
        return grouped([*original_baselines(self, seed), *self.samples(methods=methods, seed=seed)])


def archive_curves(experiment, recipe, seed):
    key = f"{recipe}-{seed}"
    dest = experiment.output / "cap-energy-curves"
    dest.mkdir(exist_ok=True)
    archived = experiment.panel_output / "cap-energy-curves"
    metadata = read_json(archived / f"{key}.json")
    if metadata != read_json(DOCS / "panel-fix-curves" / f"{key}.json"):
        raise ValueError(f"The archived curve data changed: {key}")
    for name, digest in metadata["artifact_sha256"].items():
        if file_hash(archived / name) != digest:
            raise ValueError(f"The archived curve data changed: {name}")
        shutil.copy2(archived / name, dest / name)
    shutil.copy2(archived / f"{key}.json", dest / f"{key}.json")


def reproduce_k2(experiment, device):
    list(experiment.samples(methods=("k2",), seed=42))
    generate_inpaint(experiment, "k2", experiment.k2, device, seed=1234)
    write_candidate_curves(experiment, "k2", seed=1234)
    archive_curves(experiment, "k2", 42)


def generate_k5(experiment, method, device, *, seed):
    from .methods.v3_capenergy_engine import capture_initial_caps
    from .methods.v3_k2_lock_engine import (
        K2LockEngine, PANEL_CONCEPT, PANEL_FEATHER_MM, PANEL_MARGIN_MM, PANEL_QUANTILE, PANEL_STEPS,
    )

    registered = experiment.lock_config["sega"]
    expected = {
        "concept": PANEL_CONCEPT, "steps": list(PANEL_STEPS), "quantile": PANEL_QUANTILE,
        "protected_mm": PANEL_MARGIN_MM, "feather_mm": PANEL_FEATHER_MM,
    }
    if any(registered[key] != value for key, value in expected.items()):
        raise ValueError("K5 stencil, concept or steps differ from the registered implementation")

    def engine(exp, hardware):
        return K2LockEngine(exp.root / "cache/models", exp.geometry, exp.engine_config,
                            device=hardware, lut_path=exp.lut)

    settings = {**experiment.k2, "w_panel": experiment.lock_config["sega"]["candidates"][method]}
    hashes = {name: file_hash(METHODS_DIR / name) for name in (*CAP_ENGINES, "v3_k2_lock_engine.py")}
    run = copy(experiment)
    run.output = experiment.graphics(seed)
    trial(run, method, settings, device, seed=seed, source=method if seed == 1234 else None,
          engine_factory=engine, implementation=hashes, capture=capture_initial_caps)
    write_candidate_curves(experiment, method, seed=seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", default="all", nargs="?", choices=("all", "paths", "k2", "trial"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    if args.root is None:
        parser.error("--root or DIELINEDIFF_ROOT must refer to the AutoDL data disk")
    experiment = Experiment(args.root)
    print(f"Task 24: {experiment.output}", flush=True)
    if args.action in ("all", "k2"):
        reproduce_k2(experiment, args.device)
    if args.action in ("all", "trial"):
        for method in K5:
            generate_k5(experiment, method, args.device, seed=42)
    if args.action == "all":
        from .e02_k2_lock_workflow import finish

        finish(experiment, args.device)


if __name__ == "__main__":
    main()
