"""Replay the ten archived rings and measure the Task 46 UniFold transfer."""

import argparse
from dataclasses import asdict
import csv
import os
from pathlib import Path

import numpy as np
import torch

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_capfix_ring import bytes_digest
from .e02_capgeom import _measure_ring, _ring_values
from .e02_ring_ladder_generation import Recipe
from .e02_step2_k3_metrics import _csv
from .e02_step2_k3_registration import Experiment as K3Archive
from .e02_unifold_v2_generation import V2Engine
from .e02_unifold_v2_mechanism import BRIEFS, SEED
from .methods.v3_geometry import build_ring_layout
from .methods.v3_ring_ladder_engine import LadderEngine
from .methods.v3_step2_caps import step2_cap_config


TASK41_RUN = "9e2973ad47de"
WIDTH, HEIGHT = 1280, 1024
CONTROL = Recipe("c1a", "c1a")
V2 = Recipe("c3v_v50", "c1a", guidance="unifold-v2", gamma_valley=0.50)
RECIPES = (CONTROL, V2)
BOUND_FIELDS = ("latent_sha256", "ring_rgb_sha256", "rng_state_sha256", "body_rgb_sha256",
                "ring_supported_rgb_sha256")


class _Step24Tap:
    """Read the actual guided FP16 prediction without changing the denoising path."""

    captured = None

    def _predict(self, latent, timestep, text, condition, control):
        state = self._ladder_prediction
        prediction = super()._predict(latent, timestep, text, condition, control)
        if state is not None and state[0] == 23:
            time = int(timestep)
            alpha = self.pipe.scheduler.alphas_cumprod[time].to(device=latent.device, dtype=torch.float32)
            clean = (latent.float() - (1 - alpha).sqrt() * prediction.float()) / alpha.sqrt()
            self.captured = time, clean.detach().cpu().numpy()
        return prediction


class _TappedControl(_Step24Tap, LadderEngine):
    pass


class _TappedV2(_Step24Tap, V2Engine):
    pass


def _ledger(path, *, control):
    expected = {(brief, SEED) for brief in BRIEFS}
    hashes = {}
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            relevant = ((row["method"], row["cohort"], row["variant"]) == ("c1a", "test", "preflight")
                        if control else (row["kind"], row["config"]) == ("box", "c3v_v50"))
            if not relevant:
                continue
            case = row["brief_id"], int(row["seed"])
            if case in expected:
                if case in hashes:
                    raise ValueError(f"Duplicate archived case in {path}: {case}")
                hashes[case] = row["atlas_sha256"]
    if hashes.keys() != expected:
        raise ValueError(f"The five registered boxes are missing from {path}")
    return hashes


def _check_archive(source, recipe, identifier, expected_sha):
    atlas = source / f"{identifier}.png"
    record = read_json(source / f"{identifier}.run.json")
    ring = source / "rings/r0" / f"{identifier}.npz"
    sidecar = read_json(ring.with_suffix(".json"))
    if (record["method"] != recipe.name or record["brief_id"] + f"-{record['seed']}" != identifier
            or record["seed"] != SEED or record["raw_sha256"] != expected_sha or file_hash(atlas) != expected_sha
            or record["ring"] != sidecar or sidecar["cache_sha256"] != file_hash(ring)
            or sidecar["ring_ablation"]["recipe"] != asdict(recipe)):
        raise ValueError(f"Archived ring/atlas provenance differs: {recipe.name}/{identifier}")
    with np.load(ring, allow_pickle=False) as arrays:
        if any(bytes_digest(arrays[key]) != sidecar[proof] for key, proof in (
                ("latent", "latent_sha256"), ("rgb", "ring_rgb_sha256"), ("rng_state", "rng_state_sha256"))):
            raise ValueError(f"Archived ring contents differ: {recipe.name}/{identifier}")
    return atlas, {"atlas_sha256": expected_sha, "ring_cache_sha256": sidecar["cache_sha256"],
                   **{key: sidecar[key] for key in BOUND_FIELDS}}


def _verify_rgb_measurement(summary, mechanism):
    with mechanism.open(encoding="utf-8", newline="") as source:
        archived = {(row["brief_id"], int(row["seed"])): float(row["valley_realization"])
                    for row in csv.DictReader(source) if (row["kind"], row["config"]) == ("box", "c3v_v50")}
    discrepancies = [abs(box["c"] - archived[box["brief_id"], box["seed"]]) for box in summary["boxes"]]
    if len(discrepancies) != len(BRIEFS) or max(discrepancies) > 1e-12:
        raise ValueError("The full-resolution RGB measure must reproduce Task 45 on each of the five boxes")
    summary["task45_rgb_replay"] = {"cases": len(discrepancies), "max_abs_difference": max(discrepancies)}


def _write_capture(path, x0, z0):
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("wb") as stream:
        np.savez(stream, step24=x0, z0=z0)
    temporary.replace(path)


def _read_capture(path, evidence, ring_layout):
    proof = read_json(path.with_suffix(".json"))
    if (proof["archive"] != evidence or proof["step"] != 24
            or proof["capture_point"] != "after_guidance_before_ddim"
            or file_hash(path) != proof["capture_sha256"]):
        raise ValueError(f"Replay checkpoint differs from its archive binding: {path}")
    with np.load(path, allow_pickle=False) as values:
        x0, z0 = values["step24"], values["z0"]
    shape = (1, 4, *ring_layout.latent_shape)
    if (x0.dtype != np.float32 or z0.dtype != np.float16 or x0.shape != shape or z0.shape != shape
            or not np.isfinite(x0).all() or not np.isfinite(z0).all()
            or bytes_digest(z0) != evidence["latent_sha256"]):
        raise ValueError(f"Invalid captured clean state: {path}")
    return {"step24": x0, "z0": z0}


def _engine(k3, recipe, device):
    if torch.cuda.get_device_name(device) != "NVIDIA GeForce RTX 3090":
        raise ValueError("Replay the archived rings on the original AutoDL RTX 3090")
    cls = _TappedControl if recipe == CONTROL else _TappedV2
    config = step2_cap_config({**k3.engine_config, "ladder": asdict(recipe)})
    return cls(k3.root / "cache/models", k3.geometry, config, device=device, lut_path=k3.lut)


def _replay(engine, brief, path, archive):
    engine.captured = None
    prepared, timing, _ = _measure_ring(engine, brief, SEED)
    values, (z0, _, _), _, _, _ = _ring_values(engine, prepared)
    if engine.captured is None or any(archive[name] != values[name] for name in BOUND_FIELDS):
        raise ValueError(f"The observed run did not replay the archived ring exactly: {path}")
    time, x0 = engine.captured
    _write_capture(path, x0, z0)
    write_json(path.with_suffix(".json"), {"step": 24, "ddim_timestep": time,
                                          "capture_point": "after_guidance_before_ddim",
                                          "archive": archive, "capture_sha256": file_hash(path), **timing})


def _run(root, device, *, capture_only, measure_only):
    k3 = K3Archive(root)
    output = root / "outputs/e02/unifold-v2-diag"
    task41 = root / "outputs/e02/ring-ladder/runs" / TASK41_RUN
    task45 = root / "outputs/e02/unifold-v2/round-0"
    status = read_json(task45 / "step0.json")
    mechanism = task45 / "unifold-v2-mechanism.csv"
    if status["mechanism_csv_sha256"] != file_hash(mechanism):
        raise ValueError("The frozen Task 45 mechanism ledger changed")
    prior = read_json(task41 / "decision.json")
    if not prior["development_complete"] or prior["c1"] != "c1a":
        raise ValueError("The original Task 41 C1a archive is required")
    config = status["decision"]["configurations"][V2.name]
    if (config["gamma_valley"], config["gamma_peak"]) != (0.50, 0.0):
        raise ValueError("The Step 0 C3v_v50 configuration changed")
    ledgers = {
        CONTROL.name: _ledger(task41 / "results-ring-ladder.csv", control=True),
        V2.name: _ledger(mechanism, control=False),
    }
    source = read_json(task45 / "inputs.json")["source"]
    for filename in ("code/dielinediff/methods/v3_ring_unifold_v2.py", "code/dielinediff/e02_unifold_v2_generation.py"):
        if file_hash(Path(filename)) != source[filename]:
            raise ValueError(f"Archived Task 45 implementation changed: {filename}")
    layout = build_ring_layout(read_json(k3.geometry / "topology.json"), WIDTH, HEIGHT)
    briefs = {brief["id"]: brief for brief in k3.test if brief["id"] in BRIEFS}
    if briefs.keys() != set(BRIEFS):
        raise ValueError("The registered five development cases are required")
    pairs = {brief: {"brief_id": brief, "seed": SEED, "ring_layout": layout} for brief in BRIEFS}
    registrations = {}
    output.mkdir(parents=True, exist_ok=True)
    for recipe, archive in zip(RECIPES, (task41, task45), strict=True):
        method = recipe.name
        target = output / "captures" / method
        target.mkdir(parents=True, exist_ok=True)
        engine = None
        for brief in BRIEFS:
            identifier = f"{brief}-{SEED}"
            atlas, evidence = _check_archive(archive / "atlases" / method / "test",
                                             recipe, identifier, ledgers[method][brief, SEED])
            capture = target / f"{identifier}.npz"
            if not (capture.is_file() and capture.with_suffix(".json").is_file()):
                if measure_only:
                    raise FileNotFoundError(f"Missing capture for {method}/{identifier}")
                if engine is None:
                    engine = _engine(k3, recipe, device)
                _replay(engine, briefs[brief], capture, evidence)
            values = _read_capture(capture, evidence, layout)
            pairs[brief][method] = {**values, "atlas": atlas}
            registrations[f"{method}/{identifier}"] = file_hash(capture.with_suffix(".json"))
            print(f"Verified replay {method}/{identifier}", flush=True)
        if engine is not None:
            del engine
            torch.cuda.empty_cache()
    write_json(output / "capture-manifest.json", {"verified_cases": len(registrations),
               "checkpoints": registrations, "checkpoints_sha256": stable_hash(registrations)})
    if capture_only:
        return
    from .e02_unifold_v2_diag_metrics import measure_pairs
    from .e02_unifold_v2_diag_report import write_report

    rows, summary = measure_pairs(k3.geometry, pairs.values())
    _verify_rgb_measurement(summary, mechanism)
    _csv(output / "unifold-v2-diag.csv", rows)
    write_json(output / "summary.json", summary)
    write_report(output / "UNIFOLD-V2-DIAG.md", summary, replay_verified=len(registrations))
    print(f"Task 46 diagnostic report: {output / 'UNIFOLD-V2-DIAG.md'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT", "/root/autodl-tmp/ai-design"))
    parser.add_argument("--device", default="cuda")
    stages = parser.add_mutually_exclusive_group()
    stages.add_argument("--capture-only", action="store_true")
    stages.add_argument("--measure-only", action="store_true")
    args = parser.parse_args()
    _run(args.root.resolve(), args.device, capture_only=args.capture_only, measure_only=args.measure_only)


if __name__ == "__main__":
    main()
