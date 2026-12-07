"""Run the registered Step 0 gate and Task 45's one-time development comparison."""

import argparse
import csv
from dataclasses import asdict
from pathlib import Path
from statistics import median
import os

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_ring_ladder_cap_monitor import cap_monitor
from .e02_ring_ladder_generation import Batch, REFERENCE, Recipe, SCOPES
from .e02_ring_ladder_stats import compute_oracle, evaluate_candidates, evaluate_cross_phase, select_candidate, summarize_method
from .e02_ring_ladder_visual import export_boards
from .e02_step2_k3_metrics import _csv
from .e02_step2_k3_registration import Experiment as K3Archive
from .e02_unifold_v2_generation import ProbeBatch, retry_environment_timings, run_batch_v2
from .e02_unifold_v2_mechanism import evaluate_mechanism
from .e02_unifold_v2_report import write_report
from .methods.v3_ring_unifold_v2 import PEAK_GAMMAS, VALLEY_GAMMAS


TASK41_RUN = "9e2973ad47de"
MAX_REPAIRS = 2
REFERENCES = ("c1a", "full", REFERENCE)


def _recipes():
    for valley in VALLEY_GAMMAS:
        yield Recipe(f"c3v_v{round(100 * valley):02d}", "c1a", guidance="unifold-v2", gamma_valley=valley)
    for valley in VALLEY_GAMMAS:
        for peak in PEAK_GAMMAS[1:]:
            yield Recipe(f"c3_v{round(100 * valley):02d}_p{round(100 * peak):02d}", "c1a",
                         guidance="unifold-v2", gamma_valley=valley, gamma_peak=peak)


RECIPES = tuple(_recipes())
ZERO = Recipe("zero", "c1a", guidance="unifold-v2")
FILES = ("results-unifold-v2.csv", "unifold-v2-two-sided.csv", "unifold-v2-multiband.csv")


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _revision():
    files = ("code/dielinediff/methods/v3_ring_unifold_v2.py",
             "code/dielinediff/e02_unifold_v2_generation.py",
             "code/dielinediff/e02_unifold_v2_mechanism.py",
             "code/dielinediff/e02_unifold_v2.py")
    return {file: file_hash(Path(file)) for file in files}


class Experiment:
    def __init__(self, root, device, repair, change):
        self.archive = K3Archive(root)
        self.device = device
        self.repair = repair
        self.change = change if repair else "首轮。按共识实现逐像素补低谷、逐折带削峰和 FP16 回执。"
        self.task41 = root / "outputs/e02/ring-ladder/runs" / TASK41_RUN
        before = read_json(self.task41 / "decision.json")
        if not before["development_complete"] or before["c1"] != "c1a" or len(before["gates"]) != 27:
            raise ValueError("Task 45 requires the reviewed Task 41 C1a archive")
        self.c1a = self.task41 / "atlases/c1a/test"
        self.two_sided = root / "outputs/e02/two-sided-test/two-sided-test.csv"
        if not self.two_sided.is_file():
            self.two_sided = Path("docs/experiments/E02/two-sided-test.csv")
        self.base = root / "outputs/e02/unifold-v2"
        self.output = self.base / f"round-{repair}"
        self.rounds = []
        for index in range(repair):
            prior = self.base / f"round-{index}" / "step0.json"
            status = read_json(prior)
            if status["decision"]["passed"]:
                raise ValueError("A passing Step 0 fixes the source revision for the one-time development comparison")
            self.rounds.append(status)
        if repair and not self.change:
            raise ValueError("Record the implementation fix for this repeat of Step 0")
        inputs = {
            "source": _revision(), "round": repair, "change": self.change,
            "k3_config": self.archive.k3_hash,
            "k3_results_sha256": file_hash(self.archive.output / "results-step2.csv"),
            "two_sided_sha256": file_hash(self.two_sided),
            "task41_c1a_results_sha256": file_hash(self.task41 / "results-ring-ladder.csv"),
            "recipes": [asdict(item) for item in (ZERO, *RECIPES)],
        }
        self.revision = stable_hash(inputs)
        self.output.mkdir(parents=True, exist_ok=True)
        registration = self.output / "inputs.json"
        if registration.is_file() and read_json(registration) != inputs:
            raise ValueError("Step 0 checkpoints already belong to a different implementation for this round")
        write_json(registration, inputs)
        self.step0_receipt = self.output / "step0.json"
        self.reference_results, self.reference_sides = [], []
        self.results, self.sides, self.bands = [], [], []
        self.summaries, self.gates = {}, {}
        self.timing_retries = []

    def _step0_report(self, *, terminal=False):
        write_report(self.output / "UNIFOLD-V2.md", rounds=self.rounds,
                     step0_terminal=terminal, timing_retries=self.timing_retries)

    def step0(self):
        if self.step0_receipt.is_file():
            return self._load_step0()
        batches = {}
        for recipe in (ZERO, *RECIPES):
            print(f"Step 0 {recipe.name}: five matched cases", flush=True)
            batch = ProbeBatch(self.archive, self.output / "atlases", recipe, self.revision)
            run_batch_v2(batch, self.device, score=False)
            batches[recipe.name] = batch
        decision, rows = evaluate_mechanism(self.archive, self.c1a, batches)
        for batch in batches.values():
            _, repeats = retry_environment_timings(batch, self.archive, self.output / "timing-reruns",
                                                   self.device, self.revision)
            self.timing_retries.extend(repeats)
        scores = self.output / "unifold-v2-mechanism.csv"
        _csv(scores, rows)
        receipt = {"round": self.repair, "change": self.change, "decision": decision,
                   "revision": self.revision, "mechanism_csv_sha256": file_hash(scores),
                   "timing_retries": self.timing_retries}
        write_json(self.step0_receipt, receipt)
        self.rounds.append(receipt)
        self._step0_report(terminal=not decision["passed"] and self.repair == MAX_REPAIRS)
        print(f"Step 0 round {self.repair}: passed={decision['passed']}", flush=True)
        for check in decision["checks"]:
            print(check, flush=True)
        return decision["passed"]

    def _load_step0(self):
        checked = read_json(self.step0_receipt)
        if (checked["revision"] != self.revision or checked["mechanism_csv_sha256"] !=
                file_hash(self.output / "unifold-v2-mechanism.csv")):
            raise ValueError("Step 0 results do not match this implementation")
        if len(self.rounds) == self.repair:
            self.rounds.append(checked)
            self.timing_retries.extend(checked.get("timing_retries", ()))
        return checked["decision"]["passed"]

    def _load_references(self):
        self.reference_results = _read_csv(self.archive.output / "results-step2.csv")
        self.reference_sides = _read_csv(self.two_sided)
        self.reference_results.extend(row for row in _read_csv(self.task41 / "results-ring-ladder.csv")
                                      if row["method"] == "c1a")
        self.reference_sides.extend(row for row in _read_csv(self.task41 / "ring-ladder-two-sided.csv")
                                    if row["method"] == "c1a")
        self.bands.extend(row for row in _read_csv(self.task41 / "ring-ladder-multiband.csv")
                          if row["method"] in REFERENCES)
        self.summaries = {method: summarize_method(self.reference_results, self.reference_sides, method)
                          for method in REFERENCES}
        self.oracle = compute_oracle(self.reference_sides, self.reference_results)

    def _run(self, recipe, scope):
        batch = Batch(self.archive, self.output / "atlases", scope, recipe, self.revision)
        rows, sides, bands = run_batch_v2(batch, self.device, score=True)
        replacements, repeats = retry_environment_timings(
            batch, self.archive, self.output / "timing-reruns", self.device, self.revision,
        )
        # A documented environment retiming changes only timing evidence, not
        # any score or the immutable image generated in the one-time comparison.
        for row in rows:
            replacement = replacements.get((row["brief_id"], row["seed"]))
            if replacement:
                row["initial_elapsed_seconds"] = row["elapsed_seconds"]
                row.update(replacement)
        self.timing_retries.extend(repeats)
        self.results.extend(rows)
        self.sides.extend(sides)
        if scope == "test":
            self.bands.extend(bands)

    def _stage1_report(self, *, selected=None, cross=None, supplemental=None, visual=None, finished=False):
        for name, rows in zip(FILES, (self.results, self.sides, self.bands), strict=True):
            _csv(self.output / name, rows)
        write_json(self.output / "step1.json", {
            "revision": self.revision, "complete": finished, "gates": self.gates, "selected": selected,
            "cross_phase": cross, "supplemental": supplemental, "visual": visual, "timing_retries": self.timing_retries,
        })
        monitoring = cap_monitor(self.archive.output, self.two_sided, self.output / FILES[1], selected)
        write_report(self.output / "UNIFOLD-V2.md", rounds=self.rounds, references=self.summaries, gates=self.gates,
                     multiband_rows=self.bands, selected=selected, cross=cross, supplemental=supplemental,
                     cap_monitoring=monitoring, oracle=self.oracle, visual=visual, step1_complete=finished,
                     timing_retries=self.timing_retries)

    def step1(self):
        if not self.step0_receipt.is_file() or not self._load_step0():
            raise RuntimeError("All seven Step 0 checks must pass before a Step 1 job can start")
        self._load_references()
        for recipe in RECIPES:
            print(f"Step 1 {recipe.name}: all 120 paired development cases", flush=True)
            self._run(recipe, "test")
            self.gates.update(evaluate_candidates([*self.reference_results, *self.results],
                                                  [*self.reference_sides, *self.sides], (recipe.name,)))
            self._stage1_report()
        selected = select_candidate(self.gates, tuple(recipe.name for recipe in RECIPES))
        if selected is None:
            print("Stop after Task 45's one-time development comparison: no qualified candidate", flush=True)
            self._stage1_report(finished=True)
            return
        candidate = next(recipe for recipe in RECIPES if recipe.name == selected)
        matched = Recipe(REFERENCE, "matched")
        for recipe in (candidate, matched):
            self._run(recipe, "cross_phase")
        cross = evaluate_cross_phase([*self.reference_results, *self.results],
                                     [*self.reference_sides, *self.sides], selected)
        supplemental = {}
        for scope in ("original_dev", "stress"):
            for recipe in (candidate, matched):
                if recipe is not matched or scope != "stress":
                    self._run(recipe, scope)
            briefs, seeds = SCOPES[scope]
            supplemental[scope] = {method: summarize_method(
                [*self.reference_results, *self.results], [*self.reference_sides, *self.sides],
                method, briefs=briefs, seeds=seeds,
            ) for method in (selected, REFERENCE)}
        self._stage1_report(selected=selected, cross=cross, supplemental=supplemental,
                            visual=self._boards(candidate), finished=True)

    def _boards(self, recipe):
        def key(row):
            return row["method"], row["brief_id"], int(row["seed"])
        inventory = read_json(self.archive.output / "atlas-inventory.json")
        paths = {key(row): {"raw_path": row["raw_path"], "atlas_sha256": row["atlas_sha256"]}
                 for row in inventory if row["cohort"] == "test" and row["method"] in ("full", REFERENCE)}
        c1a = [row for row in self.reference_results if row["method"] == "c1a"]
        scores = [row for row in self.results if row["cohort"] == "test" and row["method"] == recipe.name]
        for rows, directory in ((c1a, self.c1a), (scores, self.output / "atlases" / recipe.name / "test")):
            for row in rows:
                paths[key(row)] = {"raw_path": str(directory / f'{row["brief_id"]}-{row["seed"]}.png'),
                                   "atlas_sha256": row["atlas_sha256"]}
        package = self.output / "visual" / recipe.name
        review = export_boards(package, paths, self.archive.geometry, scores, "c1a", recipe.name)
        for case in review["cases"]:
            case["files"] = {kind: f"visual/{recipe.name}/{filename}" for kind, filename in case["files"].items()}
        return review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("step0", "step1", "all"), default="all", nargs="?")
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT", "/root/autodl-tmp/ai-design"))
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--round", type=int, default=0, choices=range(MAX_REPAIRS + 1))
    parser.add_argument("--change", default="")
    args = parser.parse_args()
    run = Experiment(args.root.resolve(), args.device, args.round, args.change)
    if args.stage == "step1" or (run.step0() and args.stage == "all"):
        run.step1()


if __name__ == "__main__":
    main()
