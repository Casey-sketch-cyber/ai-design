"""Run the Task 34 K3 amendment in registered, independently resumable stages."""

import argparse
import os
from pathlib import Path
import shutil

from .analysis.step2_k3_stats import analyze
from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_step2_k3_generation import dev_proof, generate
from .e02_step2_k3_metrics import assemble, blind_sources, hardware_evidence
from .e02_step2_k3_registration import (
    ABLATIONS, DOCS, METRICS_COMMIT, PHASE0_COMMIT, SETS, STRESS_METHODS, Experiment,
)
from .e02_step2_k3_report import export_failure_examples, write_report


BLIND_ABLATIONS = ("a9", "a12")
RESULTS = "results-step2.csv"
STATS = "step2-stats.json"
BLIND = "step2-blind-review.json"
REPORT = "STEP2.md"
PROOF = "step2-k3-proof.json"


def development(exp, device):
    jobs = generate(exp, "full", "dev", device)
    proof = dev_proof(exp, jobs)
    print(f"K3 DEV byte identity checked: {len(proof['cases'])}/20, "
          f"Full development scope: {len(jobs)}/30", flush=True)


def _require_development(exp):
    proof = read_json(exp.output / "dedup-dev.json")
    if (proof["preregistration_commit"] != exp.amendment["commit"] or len(proof["cases"]) != 20
            or not proof["complete"] or any(proof["dedup_plan"].values())
            or any(not record["equal"] for record in proof["cases"].values())):
        raise ValueError("Validate all twenty archived K3 DEV outputs before generating TEST")
    for job in exp.slots("full", "dev"):
        if job.atlas.seed in (42, 1234) and (
                file_hash(job.atlas.path) != proof["cases"][job.atlas.identifier]["step34_raw_sha256"]):
            raise ValueError(f"DEV byte proof became stale: {job.atlas.identifier}")
    return proof


def blind(exp, device):
    from .e02_step2_k3_blind import export

    _require_development(exp)
    for method in ("b2_regional_m", "full", *BLIND_ABLATIONS):
        generate(exp, method, "test", device)
    for method in STRESS_METHODS:
        generate(exp, method, "stress", device)
    packets = export(exp, blind_sources(exp), preregistration_commit=exp.amendment["commit"],
                     full_config_sha256=exp.k3_hash)
    print(f"Step 2 private-custody blind packet commitment: {exp.output / 'blind/public/step2-blind-commitment.json'}",
          flush=True)
    return packets


def ablations(exp, device):
    _require_development(exp)
    for method in ABLATIONS:
        if method not in BLIND_ABLATIONS:
            generate(exp, method, "test", device)


def _blind_status(exp, reviews):
    from .e02_step2_k3_blind import aggregate, blind_flags

    folder = exp.output / "blind"
    link = folder / "release.json"
    public = read_json(link) if link.is_file() else {}
    reviewed = {}
    for name in ("claude", "gemini", "qwen"):
        storage = folder / "reviews" if name == "qwen" or reviews is None else reviews
        docs = {domain: storage / f"{name}-{domain}.json" for domain in ("caps", "folds")}
        reviewed[name] = {domain: path for domain, path in docs.items() if path.is_file()}
    result = aggregate(exp, reviewed, release_url=public.get("url"))
    flags = {}
    if result["status"] == "complete":
        flags = {("test", method, brief, seed): flag
                 for (method, seed, brief), flag in blind_flags(result).items()}
    return result, flags


def _assert_dedup(exp):
    plans = {"test": exp.dedup_plan(exp.test), "stress": exp.dedup_plan(exp.stress)}
    for cohort, expected in plans.items():
        for job in exp.slots("full", cohort):
            atlas = job.atlas
            used = read_json(atlas.metadata)["details"]["cap_route_prompts"]
            if set(used) != {"T", "Btm"} or any(
                    row["negative_removed"] != expected[atlas.brief["id"]] for row in used.values()):
                raise ValueError(f"Actual K3 cap negative routing differs from the preregistered plan for {atlas.identifier}")
        for job in exp.slots("b2_regional_m", cohort):
            atlas = job.atlas
            if read_json(atlas.metadata)["matched_prompt"]["deduplicated"] != expected[atlas.brief["id"]]:
                raise ValueError(f"Matched control negative routing differs for {atlas.identifier}")
    return {cohort: {brief: removed for brief, removed in expected.items() if removed}
            for cohort, expected in plans.items()}


def collect(exp, device, reviews=None, *, publish=False):
    development = _require_development(exp)
    blind_result, flags = _blind_status(exp, reviews)
    rows, inventory = assemble(exp, device, blind_flags=flags)
    sources = exp.output / "results-identity.json"
    stats = analyze(rows, read_json(SETS), full_configuration_sha256=exp.k3_hash,
                    implementation_commit=exp.config["full"]["implementation_commit"],
                    preregistration_commit=exp.amendment["commit"])
    first_full_test = read_json(exp.output / "first-full-test.json")
    dedup = _assert_dedup(exp)
    provenance = {
        "phase0_commit": PHASE0_COMMIT, "preregistration_commit": exp.amendment["commit"], "preregistration_artifacts": exp.amendment["files"],
        "preregistration_timestamp": exp.amendment["committed_at"],
        "implementation_commit": exp.config["full"]["implementation_commit"],
        "full_configuration_sha256": exp.k3_hash, "metrics_commit": METRICS_COMMIT,
        "first_full_test": first_full_test, "dedup_dev": development, "dedup_test": dedup["test"], "dedup_stress": dedup["stress"],
        "hardware": hardware_evidence(rows), **read_json(sources),
    }
    write_json(exp.output / STATS, stats)
    write_json(exp.output / BLIND, blind_result)
    write_json(exp.output / PROOF, provenance)

    examples = export_failure_examples(exp.output / "step2-failure-examples", stats, rows, inventory)
    summary = {**provenance, "dedup_dev": {"byte_identical": len(development["cases"]),
                "seeds": development["reference_seeds"], "proof_sha256": file_hash(exp.output / "dedup-dev.json")}}
    write_report(exp.output / REPORT, stats, rows, provenance=summary, blind=blind_result, examples=examples)
    if publish:
        for name in (RESULTS, STATS, BLIND, REPORT, PROOF):
            shutil.copyfile(exp.output / name, DOCS / name)
        if blind_result["status"] == "complete":
            destination = DOCS / "step2-failure-examples"
            destination.mkdir(exist_ok=True)
            for file in (exp.output / "step2-failure-examples").iterdir():
                if file.is_file():
                    shutil.copyfile(file, destination / file.name)
    print(f"Step 2 complete outcome tier {stats['success']['tier']}; blind {blind_result['status']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all",
                        choices=("all", "paths", "dev", "blind", "ablations", "qwen", "collect"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--retry-qwen-failures", action="store_true")
    args = parser.parse_args()
    if args.root is None:
        parser.error("--root must point at the registered AutoDL data directory")
    if args.reviews is not None and not args.reviews.resolve().is_relative_to(args.root.resolve()):
        parser.error("Place review inputs on the same server data disk")
    experiment = Experiment(args.root)
    print(f"Task 34 Step 2 K3: {experiment.output}", flush=True)
    if args.action in ("all", "dev"):
        development(experiment, args.device)
    if args.action in ("all", "blind"):
        blind(experiment, args.device)
    if args.action in ("all", "ablations"):
        ablations(experiment, args.device)
    if args.action in ("all", "collect"):
        collect(experiment, args.device, args.reviews, publish=args.publish)
    if args.action in ("all", "qwen"):
        from .e02_step2_k3_qwen import run

        run(experiment, args.device, retry_failures=args.retry_qwen_failures)
        if args.action == "all":
            collect(experiment, args.device, args.reviews, publish=args.publish)


if __name__ == "__main__":
    main()
