"""Run the Task 41 ring ladder on AutoDL using immutable Step 2 references."""

import argparse
import csv
from dataclasses import replace
import os
from pathlib import Path

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_ring_ladder_generation import Batch, REFERENCE, Recipe, SCOPES, archive_multiband, run_batch
from .e02_ring_ladder_stats import (
    compute_oracle,
    evaluate_candidates,
    evaluate_cross_phase,
    select_candidate,
    select_stage,
    summarize_method,
)
from .e02_step2_k3_metrics import _csv
from .e02_step2_k3_registration import Experiment as K3Archive


RING_STAGES = ("c3v", "c3", "c4", "c5")
VALLEY = (0.25, 0.35, 0.50)
PEAK = (0.20, 0.30)
REFERENCES = ("full", REFERENCE, "b2_post")


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _approved_revision():
    """Hash the executable ladder without including reports or intermediate data."""
    relative = (
        "code/scripts/run_E02_ring_ladder.sh",
        "code/dielinediff/e02_ring_ladder.py",
        "code/dielinediff/e02_ring_ladder_generation.py",
        "code/dielinediff/e02_ring_ladder_stats.py",
        "code/dielinediff/methods/v3_ring_ladder_engine.py",
        "code/dielinediff/methods/v3_ring_ladder_routing.py",
        "code/dielinediff/methods/v3_ring_unifold.py",
    )
    files = {name: file_hash(Path(name)) for name in relative}
    return stable_hash(files), files


def _grid(stage, recipe):
    peaks = (0.0,) if stage == "c3v" else PEAK
    for valley in VALLEY:
        for peak in peaks:
            name = f"{stage}_v{round(100 * valley):02d}" + (f"_p{round(100 * peak):02d}" if peak else "")
            yield replace(recipe, name=name, guidance="unifold", gamma_valley=valley, gamma_peak=peak,
                          sensor=stage == "c5")


class Ladder:
    def __init__(self, root, two_sided, device):
        self.archive = K3Archive(root)
        self.root, self.device = root, device
        ledger = self.archive.output / "results-step2.csv"
        self.reference_results = _read_csv(ledger)
        self.reference_sides = _read_csv(two_sided)
        self.revision, files = _approved_revision()
        provenance = {
            "source_code": files, "code_sha256": self.revision,
            "step2_results_sha256": file_hash(ledger), "two_sided_sha256": file_hash(two_sided),
            "k3_configuration_sha256": self.archive.k3_hash, "scopes": SCOPES,
            "valley": VALLEY, "peak": PEAK,
        }
        self.directory = root / "outputs/e02/ring-ladder/runs" / stable_hash(provenance)[:12]
        self.directory.mkdir(parents=True, exist_ok=True)
        write_json(self.directory / "inputs.json", provenance)
        self.oracle = compute_oracle(self.reference_sides, self.reference_results)
        write_json(self.directory / "oracle.json", self.oracle)
        self.references = {method: summarize_method(self.reference_results, self.reference_sides, method)
                           for method in REFERENCES}
        self.results, self.sides, self.bands = [], [], []
        self.gates, self.recipes = {}, {}
        self.c1, self.c2 = None, None
        print(f"Run directory: {self.directory}", flush=True)
        for name, row in self.oracle.items():
            print(f"Oracle {name}: {row['mean']:.6f}, BCa high {row['bca_95']['high']:.6f}", flush=True)

    def report(self, *, selected=None, cross=None, supplemental=None, visual=None, complete=False):
        from .e02_ring_ladder_report import write_report

        if self.results:
            for name, rows in (("results-ring-ladder.csv", self.results),
                               ("ring-ladder-two-sided.csv", self.sides),
                               ("ring-ladder-multiband.csv", self.bands)):
                _csv(self.directory / name, rows)
        decision = {
            "development_complete": complete, "c1": self.c1, "c2": self.c2, "selected": selected,
            "cross_phase": cross, "supplemental": supplemental, "visual": visual,
            "gates": self.gates, "run_id": self.directory.name,
        }
        write_json(self.directory / "decision.json", decision)
        write_report(self.directory / "RING-LADDER.md", oracle=self.oracle, references=self.references,
                     gates=self.gates, selected=selected, c1=self.c1, c2=self.c2, multiband_rows=self.bands,
                     cross=cross, supplemental=supplemental, visual=visual, complete=complete)

    def _run(self, recipe, scope):
        batch = Batch(self.archive, self.directory / "atlases", scope, recipe, self.revision)
        results, sides, bands = run_batch(batch, self.device)
        self.results.extend(results)
        self.sides.extend(sides)
        if scope == "test":
            self.bands.extend(bands)

    def _evaluate(self, recipes):
        for recipe in recipes:
            name = recipe.name
            if name in self.recipes:
                raise ValueError(f"Duplicate ladder recipe {name}")
            print(f"Start development recipe {name}", flush=True)
            self._run(recipe, "test")
            self.recipes[name] = recipe
            self.gates.update(evaluate_candidates(
                [*self.reference_results, *self.results],
                [*self.reference_sides, *self.sides], (name,),
            ))
            stripe = self.gates[name]["stripe"]
            print(f"Complete {name}: v1={stripe['mean']:.4f}, BCa high={stripe['bca_95']['high']}, "
                  f"groups={self.gates[name]['groups']}", flush=True)
            self.report()

    def _archive_bands(self):
        cache = self.directory / "archive-multiband.json"
        if not cache.is_file():
            write_json(cache, archive_multiband(self.archive))
        return read_json(cache)

    def develop(self):
        self.bands.extend(self._archive_bands())
        first = (Recipe("c1a-textb", "c1a-textb"), Recipe("c1a", "c1a"), Recipe("c1b", "c1b", reflect_y=True))
        self._evaluate(first)
        self.c1 = select_stage(self.gates, ("c1a", "c1b"))
        base = self.recipes[self.c1]
        routing = (replace(base, name="c2", frontend="c2"), replace(base, name="c2-narrow", frontend="c2-narrow"))
        self._evaluate(routing)
        self.c2 = select_stage(self.gates, ("c2", "c2-narrow"))
        self._evaluate((replace(base, name="rk1j-on-c1", guidance="rk1j"),))
        for stage in RING_STAGES:
            parent = base if stage in ("c3v", "c3") else self.recipes[self.c2]
            self._evaluate(_grid(stage, parent))
        return tuple(name for name in self.recipes if name not in ("c1a-textb", "rk1j-on-c1"))

    def _board_sources(self, c1, candidate):
        def key(item):
            return item["method"], item["brief_id"], item["seed"]

        inventory = read_json(self.archive.output / "atlas-inventory.json")
        paths = {key(item): {field: item[field] for field in ("raw_path", "atlas_sha256")} for item in inventory
                 if item["cohort"] == "test" and item["method"] in ("full", REFERENCE)}
        for method in {c1, candidate}:
            batch = Batch(self.archive, self.directory / "atlases", "test", self.recipes[method], self.revision)
            for job in batch.jobs:
                atlas = job.atlas
                paths[(method, atlas.brief["id"], atlas.seed)] = atlas.path
        return paths

    def _visual(self, candidate, receipts):
        from .e02_ring_ladder_visual import CHECKS, REVIEW_SCHEMA, export_boards

        folder = self.directory / "visual" / candidate
        source_rows = [row for row in self.results if row["cohort"] == "test" and row["method"] == candidate]
        exported = export_boards(folder, self._board_sources(self.c1, candidate),
                                 self.archive.geometry, source_rows, self.c1, candidate)
        for case in exported["cases"]:
            case["files"] = {name: f"visual/{candidate}/{file}" for name, file in case["files"].items()}
        receipt = receipts / f"{candidate}.json" if receipts is not None else folder / "review.json"
        if receipt.is_file():
            data = read_json(receipt)
            decisions = data.get("cases", {})
            if (data.get("schema") != REVIEW_SCHEMA or data.get("reviewer") != "claude"
                    or data.get("evidence_sha256") != exported["evidence_sha256"]
                    or set(decisions) != {case["case"] for case in exported["cases"]}
                    or any(set(row) != {*CHECKS, "notes"} or type(row["notes"]) is not str
                           or any(type(row[check]) is not bool for check in CHECKS) for row in decisions.values())):
                raise ValueError(f"Claude visual receipt does not match this board request: {receipt}")
            passed = all(row[check] for row in decisions.values() for check in CHECKS)
            exported["status"] = "passed" if passed else "failed"
            exported["receipt_sha256"] = file_hash(receipt)
            exported["decisions"] = decisions
        return exported

    def finalize(self, candidates, receipts):
        rejected = {}
        remaining = tuple(candidates)
        while (candidate := select_candidate(self.gates, remaining)) is not None:
            visual = self._visual(candidate, receipts)
            visual["previously_rejected"] = rejected
            if visual["status"] == "pending_claude":
                self.report(selected=candidate, visual=visual, complete=True)
                print(f"Await Claude's visual receipt for {candidate}: {self.directory / 'visual' / candidate}", flush=True)
                return
            if visual["status"] == "passed":
                self._cross_phase(candidate, visual)
                return
            rejected[candidate] = visual["receipt_sha256"]
            remaining = tuple(name for name in remaining if name != candidate)
        self.report(visual={"status": "no_qualified_candidate", "previously_rejected": rejected}, complete=True)
        print("Task 41 stop: no candidate passes all development gates", flush=True)

    def _cross_phase(self, candidate, visual):
        finalist = self.recipes[candidate]
        matched = Recipe(REFERENCE, "matched")
        for recipe in (finalist, matched):
            self._run(recipe, "cross_phase")
        cross = evaluate_cross_phase([*self.reference_results, *self.results],
                                     [*self.reference_sides, *self.sides], candidate)
        self.report(selected=candidate, cross=cross, visual=visual, complete=True)
        supplemental = {}
        for scope in ("original_dev", "stress"):
            for recipe in (finalist, matched):
                if not (scope == "stress" and recipe == matched):
                    self._run(recipe, scope)
            briefs, seeds = SCOPES[scope]
            supplemental[scope] = {
                method: summarize_method([*self.reference_results, *self.results],
                                         [*self.reference_sides, *self.sides], method, briefs=briefs, seeds=seeds)
                for method in (candidate, REFERENCE)
            }
        self.report(selected=candidate, cross=cross, supplemental=supplemental, visual=visual, complete=True)
        print(f"One-time 3030 verification for {candidate}: passed={cross['passed']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT", "/root/autodl-tmp/ai-design"))
    parser.add_argument("--two-sided", type=Path)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--oracle-only", action="store_true")
    parser.add_argument("--visual-receipts", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    two_sided = args.two_sided or root / "outputs/e02/two-sided-test/two-sided-test.csv"
    if not two_sided.is_file() and args.two_sided is None:
        two_sided = Path("docs/experiments/E02/two-sided-test.csv")
    run = Ladder(root, two_sided, args.device)
    if args.oracle_only:
        if not (run.directory / "RING-LADDER.md").is_file():
            run.report()
    else:
        run.finalize(run.develop(), args.visual_receipts)


if __name__ == "__main__":
    main()
