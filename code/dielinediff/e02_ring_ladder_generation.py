"""Generate and score only the registered Route B development and phase-check cases."""

from dataclasses import asdict, dataclass
from math import isclose
from statistics import fmean

import numpy as np
import torch

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import Sample, measure, score_input
from .e02_capfix_eval import cap_six
from .e02_capfix_ring import bytes_digest, rgb_pixels
from .e02_ring_k1_diagnostic import FOLDS, measure_faces
from .e02_sources import SourceAtlas
from .e02_step2_k3_generation import (
    _bound, _flat_batch, _models, _record, _ring, _ring_files, _timing_finish, _timing_start,
)
from .metrics import Evaluator, _oriented_strip
from .metrics.physical import PIXELS_PER_MM, PhysicalEvaluator
from .methods.sdxl import prompt_for
from .methods.v3_inpainting import verify_inpaint_model
from .methods.v3_ring_ladder_engine import LadderEngine
from .methods.v3_step2_caps import step2_cap_config, step2_cap_parameters
from .stripe_diag import _ratio


BANDS = ((0, 2, 6, 9), (0, 4, 10, 14), (0, 3, 12, 15))
REFERENCE = "b2_regional_m"


@dataclass(frozen=True)
class Recipe:
    name: str
    frontend: str
    reflect_y: bool = False
    guidance: str = "none"
    gamma_valley: float = 0.0
    gamma_peak: float = 0.0
    sensor: bool = False


def _ids(prefix, low, high):
    return tuple(f"{prefix}-{index:03d}" for index in range(low, high + 1))


SCOPES = {
    "test": (_ids("E01", 11, 50), (42, 1234, 2026)),
    "cross_phase": (_ids("E01", 11, 50), (3030,)),
    "original_dev": (_ids("E01", 1, 10), (42, 1234, 2026)),
    "stress": (_ids("S2", 1, 10), (7777,)),
}


def _cases(k3, scope, smoke):
    ids, seeds = SCOPES[scope]
    briefs = {"original_dev": k3.dev, "stress": k3.stress}.get(scope, k3.test)
    if tuple(brief["id"] for brief in briefs) != ids:
        raise ValueError(f"The registered {scope} brief list changed")
    cases = tuple((brief, seed) for seed in seeds for brief in briefs)
    if smoke and scope != "test":
        raise ValueError("Smoke cases are drawn only from the development roster")
    return cases[:1] if smoke else cases


class Batch:
    """Bind one requested recipe and its output slots on the server data disk."""

    def __init__(self, k3, directory, scope, recipe, revision, *, smoke=False):
        self.__dict__.update(vars(k3))
        self.k3_output = k3.output
        self.scope = scope
        self.recipe = recipe
        if recipe.frontend == "matched" and recipe.name != REFERENCE:
            raise ValueError("Only the registered matched flat baseline is supported")
        self.cases = _cases(k3, scope, smoke)
        self.output = directory / recipe.name
        self.amendment = {"commit": revision}
        evidence = {
            "configuration": asdict(recipe), "k3_configuration_sha256": k3.k3_hash,
            "protocol_revision": revision,
        }
        self.output.mkdir(parents=True, exist_ok=True)
        receipt = self.output / "recipe.json"
        if receipt.is_file() and read_json(receipt) != evidence:
            raise ValueError(f"Existing atlas batch has a different frozen recipe: {receipt}")
        if not receipt.is_file():
            write_json(receipt, evidence)
        folder = self.output / scope
        self.jobs = tuple(self._sample(folder, brief, seed) for brief, seed in self.cases)

    def _sample(self, folder, brief, seed):
        name = self.recipe.name
        atlas = SourceAtlas(name, brief, seed, folder / f"{brief['id']}-{seed}.png", self.geometry)
        evaluation = folder / "evaluation"
        return Sample(atlas, evaluation / f"{atlas.identifier}.metrics.json",
                      evaluation / f"{atlas.identifier}.preflight.png")

    def start(self, cohort, atlas):
        if cohort != self.scope or not any(atlas == job.atlas for job in self.jobs):
            raise ValueError("Generation outside the registered batch")

    def dedup_plan(self, briefs):
        from .methods.v3_step2_prompt import step2_k1_negative_settings

        settings = self.engine_config["panel_fix"]["cap_prompt"]
        return {brief["id"]: list(step2_k1_negative_settings(brief, settings)[1]) for brief in briefs}


def _ladder_caps(batch, pending, device):
    recipe = asdict(batch.recipe)
    config = step2_cap_config({**batch.engine_config, "ladder": recipe})
    engine = LadderEngine(_models(batch), batch.geometry, config, device=device, lut_path=batch.lut)
    caps = step2_cap_parameters(batch.k2, "full")
    scope = batch.scope
    for job in pending:
        _ring(batch, engine, job.atlas, scope, create=True)
    inpaint = verify_inpaint_model(_models(batch))
    engine._open_inpaint()
    for job in pending:
        atlas = job.atlas
        prepared, ring, body, side = _ring(batch, engine, atlas, scope, create=False)
        if ring["ring_ablation"]["recipe"] != recipe:
            raise ValueError(f"Saved ring has a different ladder recipe: {atlas.identifier}")
        _validate_rng(batch, atlas, ring)
        started = _timing_start(device)
        image, details = engine.generate_caps(atlas.brief, prepared, caps)
        seconds, peak = _timing_finish(device, started)
        expected = batch.dedup_plan((atlas.brief,))[atlas.brief["id"]]
        prompts = details["cap_route_prompts"]
        if set(prompts) != {"T", "Btm"} or any(row["negative_removed"] != expected for row in prompts.values()):
            raise ValueError(f"Cap prompts changed from the frozen K3 deduplication plan: {atlas.identifier}")
        rgb = rgb_pixels(image)
        if (bytes_digest(rgb[body]) != ring["body_rgb_sha256"]
                or bytes_digest(rgb[side]) != ring["ring_supported_rgb_sha256"]
                or bytes_digest(prepared.frozen_latent.detach().cpu().numpy()) != ring["latent_sha256"]
                or bytes_digest(prepared.rng_state.detach().cpu().numpy()) != ring["rng_state_sha256"]):
            raise RuntimeError(f"K3 caps modified their read-only ladder ring: {atlas.identifier}")
        _record(batch, atlas, image, device, seconds + ring["ring_elapsed_seconds"],
                max(peak, ring["ring_peak_memory_mib"]), ring=ring, candidate=caps, details=details,
                cap_elapsed_seconds=seconds, inpaint_model=inpaint)
        del prepared
    del engine
    torch.cuda.empty_cache()


def _stripe_variant(faces, near_start, near_end, reference_start, reference_end):
    cuts = tuple(round(edge * PIXELS_PER_MM) for edge in (near_start, near_end, reference_start, reference_end))
    a, b, c, d = cuts

    def energy(strip):
        return float(np.square(np.diff(strip, axis=0)).mean())

    folds = []
    for pair in FOLDS.values():
        sides = []
        for face, edge in pair:
            strip = _oriented_strip(faces[face], edge, d).astype(np.float32) / 255
            if strip.shape[0] < 2 or strip.shape[1] < d:
                raise ValueError("Incomplete physical comparison bands")
            sides.append(_ratio(energy(strip[:, a:b]), energy(strip[:, c:d])))
        folds.append(fmean(sides))
    return max(folds)


def fold_metrics(evaluator, image, key):
    faces = evaluator._physical_faces(evaluator._native_atlas(image))
    values = measure_faces(faces, evaluator.creases)
    sides = [{**key, **row} for row in values["sides"]]
    bands = [{**key, "band": f"{a}-{b}/{c}-{d}", "stripe_index": _stripe_variant(faces, a, b, c, d)}
             for a, b, c, d in BANDS]
    return values["frozen_v1"], sides, bands


def _clip_rows(batch, device):
    clip = None
    evaluator = PhysicalEvaluator(batch.geometry)
    ordered = ("F", "B", "L", "R")
    results, sides, bands = [], [], []
    try:
        for job in batch.jobs:
            atlas = job.atlas
            cache = job.score.with_suffix(".ladder.json")
            source = {"score_sha256": file_hash(job.score), "preflight_sha256": file_hash(job.preflight),
                      "protocol_revision": batch.amendment["commit"]}
            if cache.is_file() and read_json(cache).get("source") == source:
                data = read_json(cache)
            else:
                if clip is None:
                    clip = Evaluator(batch.geometry, batch.lut, device=device, learned=("clip",))
                key = {"cohort": batch.scope, "method": atlas.method, "brief_id": atlas.brief["id"], "seed": atlas.seed}
                stored = read_json(job.score)
                if stored["input"] != score_input(job):
                    raise ValueError(f"Stale frozen score for {atlas.identifier}")
                official = stored["variants"]["preflight"]
                v1, fold, multiband = fold_metrics(evaluator, job.preflight, key)
                if not isclose(official["stripe_index"], v1, rel_tol=1e-12, abs_tol=1e-12):
                    raise ValueError(f"Multi-band work did not preserve frozen stripe v1: {atlas.identifier}")
                image = evaluator._native_atlas(job.preflight)
                crops = clip._upright_images(clip._crop_faces(image))[:4]
                prompts = [prompt_for(atlas.brief, face) for face in ordered]
                side_clip = clip.learned.clip_scores(crops, prompts)[1]
                meta = read_json(atlas.metadata)
                row = {**key, "variant": "preflight", **official, **cap_six(official),
                       "side_clip_score": side_clip, "gpu": meta["gpu"],
                       "atlas_sha256": stored["input"]["atlas_sha256"], **source}
                data = {"source": source, "result": row, "sides": fold, "bands": multiband}
                write_json(cache, data)
            results.append(data["result"])
            sides.extend(data["sides"])
            bands.extend(data["bands"])
    finally:
        if clip is not None:
            clip.close()
    return results, sides, bands


def run_batch(batch, device):
    if torch.cuda.get_device_name(device) != "NVIDIA GeForce RTX 3090":
        raise ValueError("Task 41 development and timing require the AutoDL RTX 3090")
    pending = tuple(job for job in batch.jobs if not _completed(batch, job))
    if pending:
        if batch.recipe.frontend == "matched":
            _flat_batch(batch, pending, REFERENCE, batch.scope, device)
        else:
            _ladder_caps(batch, pending, device)
    if not all(_completed(batch, job) for job in pending):
        raise ValueError(f"Missing generated cases for {batch.scope}/{batch.recipe.name}")
    measure(batch, batch.jobs, device)
    return _clip_rows(batch, device)


def _completed(batch, job):
    if not _bound(batch, job):
        return False
    if batch.recipe.frontend != "matched":
        ring, sidecar = _ring_files(batch, job.atlas, batch.scope)
        proof = read_json(job.atlas.metadata)["ring"]
        if (proof["ring_ablation"]["recipe"] != asdict(batch.recipe)
                or read_json(sidecar) != proof or file_hash(ring) != proof["cache_sha256"]):
            raise ValueError(f"Atlas is not tied to its registered ring and recipe: {job.atlas.identifier}")
        _validate_rng(batch, job.atlas, proof)
    return True


def _validate_rng(batch, atlas, ring):
    if batch.scope == "test":
        archived = read_json(batch.k3_output / "test" / "full" / atlas.metadata.name)["ring"]
        if ring["rng_state_sha256"] != archived["rng_state_sha256"]:
            raise ValueError(f"Ring RNG state differs from paired K3: {atlas.identifier}")


def archive_multiband(k3):
    """Compute alternate bands on the two immutable preflight comparison sets."""
    evaluator = PhysicalEvaluator(k3.geometry)
    roster = read_json(k3.output / "atlas-inventory.json")
    briefs, seeds = SCOPES["test"]
    remaining = {(method, brief, seed) for method in ("full", REFERENCE) for brief in briefs for seed in seeds}
    rows = []
    for item in roster:
        method = item["method"]
        if item["cohort"] != "test" or method not in ("full", REFERENCE):
            continue
        slot = method, item["brief_id"], item["seed"]
        if slot not in remaining:
            raise ValueError(f"Duplicate or unexpected comparison atlas: {slot}")
        remaining.remove(slot)
        stem = f"{item['brief_id']}-{item['seed']}"
        path = k3.output / "test" / "evaluation" / method / f"{stem}.preflight.png"
        if file_hash(path) != item["preflight_sha256"]:
            raise ValueError(f"Comparison atlas changed: {path}")
        key = {name: item[name] for name in ("cohort", "method", "brief_id", "seed")}
        _, _, bands = fold_metrics(evaluator, path, key)
        rows.extend(bands)
    if remaining:
        raise ValueError("The alternate-band archive requires 120 cases from each reference method")
    return rows
