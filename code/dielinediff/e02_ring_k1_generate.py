"""Run both one-shot ring recipes with the unchanged K2 cap procedure."""

from copy import copy
from functools import partial
import os
from pathlib import Path

import numpy as np

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import measure
from .e02_cap_energy_curves import write_candidate_curves
from .e02_capfix_ring import METHODS_DIR
from .e02_capgeom import _hardware, _load, _measure_ring, _ring_values, trial
from .e02_k2_lock import CAP_ENGINES, SEEDS
from .e02_ring_k1 import FAIR
from .e02_uniform_ring_full import _sample
from .methods.v3_capenergy_engine import capture_initial_caps
from .methods.v3_panel_fix_engine import PanelFixEngine
from .methods.v3_ring_k1_engine import RingK1Engine
from .methods.v3_ring_k1_prompts import PANEL_TERMS, RING_K1_STYLE, ring_k1_prompt_plan


def _ring_plan(exp, method):
    files = ("v3.py", "v3_capfix.py", "v3_geometry.py", "v3_circular.py", "v3_attention.py",
             "v3_ring_k1_prompts.py", "v3_ring_k1_engine.py")
    if method == "rk1j":
        files += ("v3_ring_k1_guidance.py",)
    return {"method": method, "run_sha256": file_hash(exp.output / "inputs.json"),
            "code": {name: file_hash(METHODS_DIR / name) for name in files}}


def _ring_path(exp, method, brief, seed):
    return exp.ring_folder(method, seed) / f"{brief['id']}-{seed}.npz"


def _source_ring(exp, brief, seed):
    name = f"{brief['id']}-{seed}"
    return read_json(exp.r0[seed] / f"{name}.json")


def _load_new_ring(exp, engine, brief, seed, *, registered_run, method, registration):
    path = _ring_path(registered_run, method, brief, seed)
    proof = read_json(path.with_suffix(".json"))
    r0 = _source_ring(exp, brief, seed)
    if (proof["cache_sha256"] != file_hash(path) or (proof["brief_id"], proof["seed"]) != (brief["id"], seed)
            or proof["registration_sha256"] != registration or proof["r0_cache_sha256"] != r0["cache_sha256"]):
        raise ValueError(f"Changed RK1 ring inputs for {path}")
    prepared = _load(engine, path)
    actual, _, _, body, support = _ring_values(engine, prepared)
    if (any(actual[name] != proof[name] for name in actual)
            or actual["rng_state_sha256"] != r0["rng_state_sha256"]):
        raise ValueError(f"Changed RK1 ring content or shared seeded random stream for {path}")
    return prepared, {**proof, "matches_seed_ring": True}, body, support


def _ring_candidates(exp, method, device, plan):
    import torch

    settings = {**exp.engine_config, "ring_k1_texture": method == "rk1j", "ring_k1": exp.rk}
    registration = stable_hash(plan)
    all_cases = [(seed, brief, _ring_path(exp, method, brief, seed)) for seed in SEEDS for brief in exp.briefs]
    pending = [(seed, b, p) for seed, b, p in all_cases if not (p.is_file() and p.with_suffix(".json").is_file())]
    if not pending:
        return
    hardware = _hardware(device)
    engine = RingK1Engine(exp.root / "cache/models", exp.geometry, settings, device=hardware, lut_path=exp.lut)
    for seed, brief, path in pending:
        path.parent.mkdir(parents=True, exist_ok=True)
        prepared, cost, _ = _measure_ring(engine, brief, seed)
        fields, tensors, _, _, _ = _ring_values(engine, prepared)
        r0 = _source_ring(exp, brief, seed)
        if fields["rng_state_sha256"] != r0["rng_state_sha256"]:
            raise ValueError(f"{path.stem} changed the original draw sequence")
        cache = path.with_suffix(f".{os.getpid()}.tmp")
        with cache.open("wb") as stream:
            np.savez(stream, **dict(zip(("latent", "rgb", "rng_state"), tensors, strict=True)))
        cache.replace(path)
        write_json(path.with_suffix(".json"), {
            **fields, **cost, "brief_id": brief["id"], "seed": seed, "method": method,
            "cache_sha256": file_hash(path), "r0_cache_sha256": r0["cache_sha256"],
            "registration_sha256": registration, "prompt": engine.last_ring_k1_prompt,
            "guidance": engine.last_ring_guidance,
        })
        print(f"{method} ring {path.stem}: {cost['ring_elapsed_seconds']:.2f}s", flush=True)
    del engine
    torch.cuda.empty_cache()


def _caps_on_ring(exp, method, device, plan):
    def engine(run, hardware):
        return PanelFixEngine(run.root / "cache/models", run.geometry, run.engine_config,
                              device=hardware, lut_path=run.lut)

    implementation = {"cap_source_sha256": {name: file_hash(METHODS_DIR / name) for name in CAP_ENGINES},
                      "ring": plan}
    loader = partial(_load_new_ring, registered_run=exp, method=method, registration=stable_hash(plan))
    for seed in SEEDS:
        run = copy(exp)
        run.output = exp.graphics(seed)
        run.original_rings = exp.ring_folder(method, 42)
        run.validation_ring_dir = exp.ring_folder(method, 1234)
        trial(run, method, exp.k2, device, seed=seed, source=method if seed == 1234 else None,
              engine_factory=engine, implementation=implementation, ring_loader=loader, capture=capture_initial_caps)
        write_candidate_curves(run, method, seed=seed, output=exp.output / "cap-energy-curves")


def generate(exp, device, methods):
    if exp.rk["style"] != RING_K1_STYLE or exp.rk["negative_additions"] != ", ".join(PANEL_TERMS):
        raise ValueError("Prompt constants differ from the registered recipe")
    prompts = {b["id"]: ring_k1_prompt_plan(b) for b in exp.briefs}
    write_json(exp.output / "prompt-plans.json", prompts)
    for method in methods:
        if method == FAIR:
            from .e02_ring_k1_baseline import generate_fair_baseline

            for seed in SEEDS:
                measure(exp, [_sample(atlas, exp.output) for atlas in generate_fair_baseline(exp, device, seed)], device)
            continue
        plan = _ring_plan(exp, method)
        registration = exp.output / f"{method}-registration.json"
        if registration.is_file() and read_json(registration) != plan:
            raise ValueError(f"Registered one-shot implementation changed for {method}")
        write_json(registration, plan)
        _ring_candidates(exp, method, device, plan)
        _caps_on_ring(exp, method, device, plan)
