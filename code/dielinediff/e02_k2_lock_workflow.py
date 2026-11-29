"""Coordinate the immutable visual reviews and the registered Task 24 lock."""

from collections import defaultdict

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_captexture import DOCS
from .e02_k2_lock import K5, SEEDS, generate_k5
from .e02_k2_lock_blind import prepare_batch, reveal_batch, seal_batch
from .e02_k2_lock_eval import (
    BLIND_BASELINES, EDGE_RATIO_MINIMUM, compare_k5, evaluate_seed, lock_recipe, verify_recipe_identity,
)
from .e02_k2_lock_tables import export_diagnostics, export_evaluation, supplemental_baselines
from .e02_uniform_ring_eval import gate_for_seed
from .e02_uniform_ring_full import _native


BLINDED_MAIN = (*BLIND_BASELINES, "j0", "k2")


def _members(groups, methods):
    return [job for method in methods for job, _ in groups[method]]


def _read_optional(path):
    return read_json(path) if path.is_file() else None


def blind_batch(experiment, label, members, shuffle):
    folder = experiment.output / "blind" / label
    if not folder.exists():
        prepare_batch(members, folder, shuffle_seed=shuffle, excluded_reviewers=("preparer", "generator"))
    manifest = read_json(folder / "public/request.json")
    replies = folder / "reviews"
    replies.mkdir(exist_ok=True)
    required = [replies / f"{name}.json" for name in manifest["sections"]]
    archive = _read_optional(DOCS / "blind-cap-review.json")
    published = (archive or {}).get("batches", {}).get(label)
    sealed = folder / "sealed-review.json"
    if not sealed.is_file() and published:
        for name, reply in published["seal"]["record"]["reviews"].items():
            item = replies / f"{name}.json"
            if not item.exists():
                write_json(item, reply)
        seal_batch(folder, required, archived=published["seal"])
    if not sealed.is_file():
        if not all(path.is_file() for path in required):
            print(f"Task 24 needs anonymous cap reviews in {folder / 'public'}", flush=True)
            return None
        seal_batch(folder, required)
    outcome = reveal_batch(folder)
    if published and outcome != published["reveal"]:
        raise ValueError(f"Replayed blind review differs from the published archive for {label}")
    return {"seal": read_json(sealed), "reveal": outcome}


def _join(*batches):
    merged = defaultdict(dict)
    for batch in batches:
        for seed, methods in batch["reveal"]["by_seed"].items():
            if set(merged[seed]) & set(methods):
                raise ValueError(f"An unsealed or duplicate cap cohort was supplied at seed {seed}")
            merged[seed].update(methods)
    return dict(merged)


def fold_request(experiment, groups, method, seed):
    folder = experiment.output / "fold-requests" / method / f"seed-{seed}"
    request = folder / "request.json"
    fingerprint = gate_for_seed(experiment, groups, method, seed=seed)["fingerprint"]
    if request.is_file():
        record = read_json(request)
        if record["fingerprint"] == fingerprint and all(
                (folder / row["file"]).is_file() and file_hash(folder / row["file"]) == row["sha256"]
                for row in record["images"].values()):
            return folder
    _native(experiment, groups[method], method, folder)
    cases = {}
    for job, _ in groups[method]:
        name = job.atlas.brief["id"]
        file = f"native-folds/{name}-folds.png"
        cases[name] = {"file": file, "sha256": file_hash(folder / file)}
    write_json(request, {"fingerprint": fingerprint, "seed": seed, "method": method, "images": cases})
    return folder


def _fold_inputs(experiment, cohorts, method, blind):
    reports = {}
    published = _read_optional(DOCS / "k2-lock-fold-review.json") or {}
    for seed in SEEDS:
        folder = fold_request(experiment, cohorts[seed], method, seed)
        review = _read_optional(folder / "review.json") or published.get(method, {}).get(str(seed))
        reports[seed] = evaluate_seed(
            experiment, cohorts[seed], method, seed=seed, blind=blind, fold_review=review,
        )
        if review is None:
            print(f"Task 24 needs original-pixel fold review in {folder}", flush=True)
    return reports


def finish(experiment, device):
    cohorts = {42: experiment.for_seed(42, ("j0", "k2", *K5)),
               1234: experiment.for_seed(1234, ("j0", "k2"))}
    for seed in SEEDS:
        fold_request(experiment, cohorts[seed], "k2", seed)
    config = experiment.lock_config["blind"]
    if (tuple(config["baseline_order"]) != BLIND_BASELINES
            or experiment.lock_config["sega"]["near_energy_minimum_fraction"] != EDGE_RATIO_MINIMUM):
        raise ValueError("The registered visual selection order or texture minimum changed")
    main = blind_batch(experiment, "main",
                       [*_members(cohorts[42], (*BLINDED_MAIN, *K5)), *_members(cohorts[1234], BLINDED_MAIN)],
                       config["shuffle_seed"])
    if main is None:
        return
    batches = {"main": main}
    adjudicated = _join(main)
    comparison = compare_k5(experiment, cohorts[42], K5, blind=adjudicated)
    write_json(experiment.output / "k5-trial.json", comparison)
    control_identity = verify_recipe_identity(cohorts, "k2")
    if control_identity != experiment.k2:
        raise ValueError("K2 validation must use the reviewed configuration")

    promoted = comparison["selected"]
    replication = None
    if promoted:
        generate_k5(experiment, promoted, device, seed=1234)
        cohorts[1234] = experiment.for_seed(1234, ("j0", "k2", promoted))
        for seed in SEEDS:
            fold_request(experiment, cohorts[seed], promoted, seed)
        proof = blind_batch(experiment, "replication", _members(cohorts[1234], (promoted,)),
                            config["validation_shuffle_seed"])
        if proof is None:
            return
        batches["replication"] = proof
        adjudicated = _join(*batches.values())
        if verify_recipe_identity(cohorts, promoted) != {
            **experiment.k2, "w_panel": experiment.lock_config["sega"]["candidates"][promoted],
        }:
            raise ValueError("K5 validation must use its registered seed 42 configuration")
        replication = _fold_inputs(experiment, cohorts, promoted, adjudicated)

    k2 = _fold_inputs(experiment, cohorts, "k2", adjudicated)
    decision = lock_recipe(k2, k5_trial=comparison, k5_by_seed=replication)
    write_json(experiment.output / "decision-preview.json", decision)
    if not decision["complete"]:
        return
    if decision["selected"]:
        extra, _ = supplemental_baselines(experiment)
        augment = []
        for seed in SEEDS:
            augment.extend(_members(cohorts[seed], ("b3", "b4")))
            augment.extend(_members(extra[seed], tuple(extra[seed])))
        proof = blind_batch(experiment, "paper-baselines", augment, 52424)
        if proof is None:
            return
        batches["paper-baselines"] = proof
        adjudicated = _join(*batches.values())

    methods = {42: ("j0", "k2", *K5), 1234: ("j0", "k2") + ((promoted,) if promoted else ())}
    export_diagnostics(experiment, cohorts, methods)
    export_evaluation(experiment, cohorts, decision, blind=adjudicated, comparison=comparison)
    write_json(experiment.output / "blind-cap-review.json", {"batches": batches, "by_seed": adjudicated})
    fold_reviews = {"k2": {str(seed): row["visual_review"] for seed, row in k2.items()}}
    if promoted:
        fold_reviews[promoted] = {str(seed): row["visual_review"] for seed, row in replication.items()}
    write_json(experiment.output / "fold-reviews.json", fold_reviews)
    from .e02_k2_lock_examples import compare_focus_edge, publish_examples

    publish_examples(experiment, cohorts)
    compare_focus_edge(experiment, cohorts[42], main["reveal"])
    write_json(experiment.output / "selection.json", decision)
    print(f"Task 24 locked {decision['selected'] or 'no recipe'}; Step 1 passed: {decision['passed']}", flush=True)
