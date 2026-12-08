"""Run the preregistered Route B2 screen and the surviving development recipes."""

import argparse
import csv
import os
from pathlib import Path

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_ring_ladder_generation import Batch, REFERENCE
from .e02_step2_k3_metrics import _csv
from .e02_step2_k3_registration import Experiment as K3Archive
from .e02_route_b2_generation import (
    MATCHED, RECIPES, SCREEN_RECIPES, ScreenBatch, generation_identity, retry_environment_timings, run_batch,
)


TASK41_RUN = "9e2973ad47de"
MAX_REPAIRS = 2
REFERENCE_METHODS = ("full", "c1a", REFERENCE)
SCREEN_DATA = ("route-b2-screen.csv", "route-b2-screen-quality.csv", "route-b2-screen-resources.csv")
DEVELOPMENT_DATA = (
    "results-route-b2.csv", "route-b2-two-sided.csv", "route-b2-multiband.csv",
    "route-b2-development-guards.csv",
)


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class Experiment:
    def __init__(self, root, device, round_index, change):
        self.root, self.device = root, device
        self.archive = K3Archive(root)
        self.task41 = root / "outputs/e02/ring-ladder/runs" / TASK41_RUN
        before = read_json(self.task41 / "decision.json")
        if not before["development_complete"] or before["c1"] != "c1a" or len(before["gates"]) != 27:
            raise ValueError("Task 49 requires the reviewed Task 41 C1a outputs")
        self.c1a = self.task41 / "atlases/c1a/test"
        self.two_sided = root / "outputs/e02/two-sided-test/two-sided-test.csv"
        self.base = root / "outputs/e02/route-b2"
        self.output = self.base / f"round-{round_index}"
        self.atlases = self.output / "atlases"
        self.round_index = round_index
        self.change = change
        self.revision_inputs, self.revision = generation_identity(round_index, change, self.archive.k3_hash)
        for previous in range(round_index):
            prior = read_json(self.base / f"round-{previous}" / "step0.json")
            if prior["decision"]["survivors"]:
                raise ValueError("A surviving Step 0 configuration fixes the implementation for development")
            if prior["revision"] == self.revision:
                raise ValueError("A repair round requires a new implementation")
        if round_index and not change.strip():
            raise ValueError("Record the implementation defect and fix before a Step 0 repeat")
        if round_index:
            previous_inputs = read_json(self.base / f"round-{round_index - 1}" / "inputs.json")
            if previous_inputs["source"] == self.revision_inputs["source"]:
                raise ValueError("A repair round must change the implementation")
        self.output.mkdir(parents=True, exist_ok=True)
        registered = self.output / "inputs.json"
        if registered.is_file() and read_json(registered) != self.revision_inputs:
            raise ValueError("Existing Task 49 generation belongs to a different implementation")
        if not registered.is_file():
            write_json(registered, self.revision_inputs)
        self.step0_path = self.output / "step0.json"
        self.step1_path = self.output / "step1.json"
        self.timing_retries = []

    def _run(self, batch):
        rows, sides, bands = run_batch(batch, self.device)
        replacements, retries = retry_environment_timings(
            batch, self.archive, self.output / "timing-reruns", self.device, self.revision,
        )
        self.timing_retries.extend(retries)
        for row in rows:
            timing = replacements.get((row["brief_id"], int(row["seed"])))
            if timing:
                row["initial_elapsed_seconds"] = row["elapsed_seconds"]
                row.update(timing)
        return rows, sides, bands

    def step0(self):
        if self.step0_path.is_file():
            return self.load_step0()
        batches, quality = {}, []
        for recipe in SCREEN_RECIPES:
            print(f"Step 0 {recipe.name}: eight registered seed-42 boxes", flush=True)
            batch = ScreenBatch(self.archive, self.atlases, recipe, self.revision)
            measured, _, _ = self._run(batch)
            quality.extend(measured)
            batches[recipe.name] = batch

        from .e02_route_b2_screen import evaluate_screen

        decision, detail = evaluate_screen(self.archive, self.c1a, batches, quality,
                                           board_directory=self.output / "visual/step0")
        resources = []
        clocks = {}
        for batch in batches.values():
            for job in batch.jobs:
                atlas = job.atlas
                clocks[atlas.method, atlas.brief["id"], atlas.seed] = read_json(atlas.metadata)["gpu_clocks"]
        for row in quality:
            method, brief_id, seed = row["method"], row["brief_id"], int(row["seed"])
            gpu_clocks = clocks[method, brief_id, seed]
            resources.append({
                "method": method, "brief_id": brief_id, "seed": seed, "gpu": row["gpu"],
                "elapsed_seconds": row["elapsed_seconds"], "peak_memory_mib": row["peak_memory_mib"],
                "initial_elapsed_seconds": row.get("initial_elapsed_seconds"),
                **{f"{phase}_{key}": value for phase, readings in gpu_clocks.items() for key, value in readings.items()},
            })
        valid_resources = all(float(row["elapsed_seconds"]) <= 60 and float(row["peak_memory_mib"]) <= 20 * 1024
                              and str(row["gpu"]).endswith("RTX 3090") for row in resources)
        archive = {}
        for name, rows in zip(SCREEN_DATA, (detail, quality, resources), strict=True):
            _csv(self.output / name, rows)
            archive[name] = file_hash(self.output / name)
        receipt = {
            "round": self.round_index, "change": self.change, "revision": self.revision,
            "screen_source_sha256": file_hash(Path(__file__).with_name("e02_route_b2_screen.py")),
            "decision": decision, "data_sha256": archive, "resources_passed": valid_resources,
            "timing_retries": self.timing_retries,
        }
        write_json(self.step0_path, receipt)
        print(f"Step 0 survivors: {decision['survivors']}; RTX 3090 limits met: {valid_resources}", flush=True)
        return receipt

    def load_step0(self):
        receipt = read_json(self.step0_path)
        screen_hash = file_hash(Path(__file__).with_name("e02_route_b2_screen.py"))
        if (receipt["revision"] != self.revision or receipt["screen_source_sha256"] != screen_hash
                or set(receipt["data_sha256"]) != set(SCREEN_DATA)
                or any(file_hash(self.output / name) != digest for name, digest in receipt["data_sha256"].items())):
            raise ValueError("Task 49 Step 0 evidence did not reproduce the registered bindings")
        selected = receipt["decision"]["survivors"]
        if selected != [recipe.name for recipe in RECIPES if recipe.name in selected]:
            raise ValueError("Unregistered, repeated or misordered Step 0 survivors")
        return receipt

    def _references(self):
        rows = _read_csv(self.archive.output / "results-step2.csv")
        sides = _read_csv(self.two_sided)
        rows.extend(row for row in _read_csv(self.task41 / "results-ring-ladder.csv") if row["method"] == "c1a")
        sides.extend(row for row in _read_csv(self.task41 / "ring-ladder-two-sided.csv") if row["method"] == "c1a")
        bands = [row for row in _read_csv(self.task41 / "ring-ladder-multiband.csv")
                 if row["method"] in REFERENCE_METHODS]
        return rows, sides, bands

    def step1(self):
        from .e02_route_b2_dev import evaluate_development, evaluate_followup

        receipt = self.load_step0()
        survivors = receipt["decision"]["survivors"]
        if not survivors or not receipt["resources_passed"]:
            raise RuntimeError("Step 1 requires a surviving configuration and valid RTX 3090 measurements")
        inputs = {
            "step0_sha256": file_hash(self.step0_path), "survivors": survivors,
            "development_source_sha256": file_hash(Path(__file__).with_name("e02_route_b2_dev.py")),
            "k3_results_sha256": file_hash(self.archive.output / "results-step2.csv"),
            "two_sided_sha256": file_hash(self.two_sided),
            "c1a_results_sha256": file_hash(self.task41 / "results-ring-ladder.csv"),
            "c1a_sides_sha256": file_hash(self.task41 / "ring-ladder-two-sided.csv"),
            "reference_bands_sha256": file_hash(self.task41 / "ring-ladder-multiband.csv"),
        }
        registration = self.output / "development-inputs.json"
        if registration.is_file() and read_json(registration) != inputs:
            raise ValueError("Existing Step 1 work belongs to different inputs")
        if not registration.is_file():
            write_json(registration, inputs)
        if self.step1_path.is_file():
            status = read_json(self.step1_path)
            if (status["revision"] != self.revision or status["step0_sha256"] != inputs["step0_sha256"]
                    or set(status["data_sha256"]) != set(DEVELOPMENT_DATA)
                    or any(file_hash(self.output / name) != digest for name, digest in status["data_sha256"].items())):
                raise ValueError("Existing Step 1 decision does not match its data")
            return status
        refs, ref_sides, ref_bands = self._references()
        rows, sides, bands, batches = [], [], [], {}
        for recipe in RECIPES:
            if recipe.name not in survivors:
                continue
            print(f"Step 1 {recipe.name}: 120 registered development cases", flush=True)
            batch = Batch(self.archive, self.atlases, "test", recipe, self.revision)
            measured, fold, multiband = self._run(batch)
            rows.extend(measured)
            sides.extend(fold)
            bands.extend(multiband)
            batches[recipe.name] = batch
        decision, guard_rows = evaluate_development(
            refs + rows, ref_sides + sides, ref_bands + bands, batches, self.c1a,
        )
        selected = decision["selected"]
        write_json(self.output / "development-decision.json", {
            **decision, "revision": self.revision, "step0_sha256": inputs["step0_sha256"],
        })
        print(f"Step 1 development decision: {selected}", flush=True)
        if selected:
            from .e02_route_b2_visual import export_review

            candidate = next(recipe for recipe in RECIPES if recipe.name == selected)
            n_development = len(rows)
            self._followup(candidate, refs, ref_sides, rows, sides)
            decision.update(evaluate_followup(refs + rows, ref_sides + sides, selected))
            decision["followup_resources_passed"] = all(
                float(row["elapsed_seconds"]) <= 60 and float(row["peak_memory_mib"]) <= 20 * 1024
                for row in rows[n_development:]
            )
            decision["visual"] = export_review(
                self.archive, self.c1a, batches[selected], self.output / "visual/k4",
            )
        for name, data in zip(DEVELOPMENT_DATA, (rows, sides, bands, guard_rows), strict=True):
            _csv(self.output / name, data)
        status = {"revision": self.revision, "step0_sha256": file_hash(self.step0_path),
                  "data_sha256": {name: file_hash(self.output / name) for name in DEVELOPMENT_DATA},
                  "timing_retries": self.timing_retries, **decision}
        write_json(self.step1_path, status)
        print(f"Step 1 selected: {selected}", flush=True)
        return status

    def _followup(self, candidate, refs, ref_sides, rows, sides):
        for scope in ("cross_phase", "original_dev", "stress"):
            measured, fold, _ = self._run(Batch(self.archive, self.atlases, scope, candidate, self.revision))
            rows.extend(measured)
            sides.extend(fold)
        # The frozen K3 archive already has the matched original DEV and stress references.
        expected = {(brief["id"], 3030) for brief in self.archive.test}
        matched = {(row["brief_id"], int(row["seed"])) for row in refs
                   if row["method"] == REFERENCE and row["variant"] == "preflight" and int(row["seed"]) == 3030}
        folds = {(row["brief_id"], int(row["seed"])) for row in ref_sides
                 if row["method"] == REFERENCE and int(row["seed"]) == 3030}
        if matched != expected or folds != expected:
            print("3030: generate the missing matched baseline archive", flush=True)
            refs[:] = [row for row in refs if not (row["method"] == REFERENCE and int(row["seed"]) == 3030)]
            ref_sides[:] = [row for row in ref_sides if not (row["method"] == REFERENCE and int(row["seed"]) == 3030)]
            measured, fold, _ = self._run(Batch(self.archive, self.atlases, "cross_phase", MATCHED, self.revision))
            rows.extend(measured)
            sides.extend(fold)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("step0", "step1", "all"), default="all", nargs="?")
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT", "/root/autodl-tmp/ai-design"))
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--round", type=int, default=0, choices=range(MAX_REPAIRS + 1))
    parser.add_argument("--change", default="")
    args = parser.parse_args()
    experiment = Experiment(args.root.resolve(), args.device, args.round, args.change)
    from .e02_route_b2_report import write_report

    if args.stage == "step1":
        experiment.step1()
    else:
        receipt = experiment.step0()
        if args.stage == "all" and receipt["decision"]["survivors"] and receipt["resources_passed"]:
            write_report(experiment.root, experiment.output)
            experiment.step1()
    write_report(experiment.root, experiment.output)


if __name__ == "__main__":
    main()
