"""Bind the Task 32 metrics, two visual review protocols and delivered artifacts."""

from pathlib import Path

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_cap_seam import CANDIDATES, SEEDS
from .e02_cap_seam_eval import evaluate, seam_lpips, stage0
from .e02_cap_seam_review import export_blind
from .e02_captexture import DOCS
from .e02_k2_lock_workflow import fold_request

NATIVE_RECEIPTS = "cap-seam-native-fold-reviews.json"
BLIND_RECEIPT = "cap-seam-blind-receipt.json"


def _optional(path):
    return read_json(path) if path.is_file() else None


def _native_reviews(experiment, groups):
    saved = _optional(DOCS / NATIVE_RECEIPTS) or {}
    reviews = {method: {} for method in CANDIDATES}
    for method in CANDIDATES:
        for seed in SEEDS:
            folder = fold_request(experiment, groups[seed], method, seed)
            record = _optional(folder / "review.json") or saved.get(method, {}).get(str(seed))
            if record is not None:
                reviews[method][str(seed)] = record
            else:
                print(f"Awaiting original-pixel five-fold review at {folder}", flush=True)
    return reviews


def _seam_rows(experiment, diagnostic, groups, device):
    cohorts = {seed: dict(items) for seed, items in groups.items()}
    cohorts[1234].update({method: jobs for method, jobs in diagnostic.items() if method not in cohorts[1234]})
    inputs = {
        f"{seed}/{method}/{job.atlas.identifier}": file_hash(job.score)
        for seed, entries in cohorts.items() for method, jobs in entries.items() for job, _ in jobs
    }
    registration = {"scope_sha256": stable_hash(inputs), "device": device,
                    "evaluator_sha256": file_hash(Path(__file__).with_name("e02_cap_seam_eval.py"))}
    cache = experiment.output / "individual-seam-lpips.json"
    prior = _optional(cache)
    if prior is not None and prior["registration"] == registration:
        return prior["rows"]
    rows = seam_lpips(cohorts, device=device)
    if len(rows) != len(inputs) * 12:
        raise ValueError("Task 32 must have twelve LPIPS seams for each bound atlas")
    write_json(cache, {"registration": registration, "rows": rows})
    return rows


def run(experiment, device, *, reviews_only=False):
    groups = {seed: experiment.cohort(seed) for seed in SEEDS}
    public, request = export_blind(experiment, groups)
    print(f"Task 32 blind request: {public} ({len(request['images'])} anonymous caps)", flush=True)
    reviews = _native_reviews(experiment, groups)
    if reviews_only:
        return
    manifest = read_json(public.parent / "private" / "manifest.json")
    local_receipt = public.parent / "receipt.json"
    receipt = _optional(local_receipt)
    if receipt is None:
        previous = _optional(DOCS / BLIND_RECEIPT)
        if previous and previous.get("manifest_sha256") == request["manifest_sha256"]:
            receipt = previous
    choice = evaluate(experiment, groups, blind_manifest=manifest, blind_receipt=receipt, native_reviews=reviews)
    if not choice["complete"]:
        write_json(experiment.output / "cap-seam-preview.json", choice)
        print(f"Task 32 requires one complete, mixed cap receipt at {local_receipt}", flush=True)
        return

    from .e02_cap_seam_report import package

    diagnostic = experiment.diagnostic_cohort()
    evidence = stage0(diagnostic)
    rows = _seam_rows(experiment, diagnostic, groups, device)
    package(experiment, evidence, choice, diagnostic, groups, rows)
    for name, value in ((NATIVE_RECEIPTS, reviews), (BLIND_RECEIPT, receipt)):
        write_json(experiment.output / name, value)
        write_json(DOCS / name, value)
    print(f"Task 32 selected {choice['selected'] or 'no candidate'}", flush=True)
