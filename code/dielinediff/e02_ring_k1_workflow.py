"""Verify the one-shot samples and publish the registered comparison with review evidence."""

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_captexture import DOCS
from .e02_ring_k1 import BRIEFS, FAIR, RECIPES, SEEDS


def _audit(experiment, groups):
    proof = {}
    for seed, cohort in groups.items():
        controls = {job.atlas.brief["id"]: job for job, _ in cohort[FAIR]}
        for method in RECIPES:
            folder = experiment.ring_folder(method, seed)
            for job, _ in cohort[method]:
                atlas = job.atlas
                brief = atlas.brief["id"]
                cache = folder / f"{atlas.identifier}.npz"
                run = read_json(atlas.metadata)
                sidecar = read_json(cache.with_suffix(".json"))
                old = read_json(experiment.r0[seed] / f"{atlas.identifier}.json")
                flat = read_json(controls[brief].atlas.metadata)
                if (run["candidate"] != experiment.k2 or not run["ring"]["matches_seed_ring"]
                        or run["ring"]["cache_sha256"] != sidecar["cache_sha256"]
                        or file_hash(cache) != sidecar["cache_sha256"]
                        or old["rng_state_sha256"] != sidecar["rng_state_sha256"]
                        or old["cache_sha256"] != sidecar["r0_cache_sha256"]
                        or sidecar["prompt"] != flat["details"]["ring_k1_prompt"]
                        or run["gpu"] != "NVIDIA GeForce RTX 3090"
                        or flat["gpu"] != "NVIDIA GeForce RTX 3090"):
                    raise ValueError(f"Task 29 generation or matched prompt changed for {method}/{atlas.identifier}")
                if (sidecar["guidance"] is not None) != (method == "rk1j"):
                    raise ValueError("R0 and the prompt-only recipe may not run texture guidance")
                proof[f"{method}/{atlas.identifier}"] = {
                    "raw_sha256": file_hash(atlas.path), "ring_sha256": sidecar["cache_sha256"],
                    "r0_ring_sha256": sidecar["r0_cache_sha256"], "rng_state_sha256": sidecar["rng_state_sha256"],
                    "prompt_sha256": sidecar["prompt"]["plan_sha256"],
                    "fair_raw_sha256": flat["raw_sha256"], "fair_score_sha256": file_hash(controls[brief].score),
                    "guidance": sidecar["guidance"],
                }
    if len(proof) != len(RECIPES) * len(SEEDS) * len(BRIEFS):
        raise ValueError("Expected twenty complete cases per ring recipe")
    write_json(experiment.output / "source-audit.json", proof)


def _maybe(path):
    return read_json(path) if path.is_file() else None


def collect(experiment):
    from .e02_ring_k1_diagnostic import write_diagnostics
    from .e02_ring_k1_eval import evaluate_promotion, write_results
    from .e02_ring_k1_visual import export_examples, export_review_request, fold_request

    cohorts = {seed: experiment.cohort(seed) for seed in SEEDS}
    _audit(experiment, cohorts)
    published = _maybe(DOCS / "ring-k1-reviews.json") or {}
    k2_folds = read_json(DOCS / "k2-lock-fold-review.json")["k2"]
    content, folds = {}, {"k2": k2_folds}
    pending = []
    for method in ("k2", *RECIPES):
        content[method] = {}
        if method != "k2":
            folds[method] = {}
        for seed, group in cohorts.items():
            key = str(seed)
            export_review_request(experiment, method, seed=seed, groups=group)
            folder = experiment.output / "visual-requests" / method / f"seed-{seed}"
            reply = _maybe(folder / "review.json") or published.get("content", {}).get(method, {}).get(key)
            if reply is not None:
                content[method][key] = reply
            else:
                pending.append(folder)
            if method == "k2":
                continue
            fold_folder = fold_request(experiment, group, method, seed=seed)
            reply = (_maybe(fold_folder / "review.json")
                     or published.get("folds", {}).get(method, {}).get(key))
            if reply is not None:
                folds[method][key] = reply
            else:
                pending.append(fold_folder)
    decision = evaluate_promotion(experiment, cohorts, content=content, folds=folds)
    if pending or not decision["complete"]:
        print(f"Task 29 needs {len(pending)} original-pixel review receipts", flush=True)
        for path in pending:
            print(path, flush=True)
        write_json(experiment.output / "promotion-preview.json", decision)
        return
    write_diagnostics(cohorts, experiment.output / "dual-diagnostic")
    export_examples(experiment, cohorts)
    write_json(experiment.output / "reviews.json", {"content": content, "folds": folds})
    write_results(experiment, cohorts, decision)
    print(f"Task 29 promoted {decision['selected'] or 'no recipe'}", flush=True)
