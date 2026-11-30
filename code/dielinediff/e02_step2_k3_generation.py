"""Generate immutable Step 2 cohorts and checkpoint individual slots on the data disk."""

from dataclasses import replace
import os
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np
from PIL import Image
import torch
import yaml

from .e01 import generate_native, read_json, write_json
from .e01b import file_hash
from .e02 import measure
from .e02_cap_seam import _registered_ring
from .e02_capfix_ring import bytes_digest, rgb_pixels
from .e02_capgeom import _hardware, _load, _measure_ring, _ring_values, TASK07_RING
from .e02_step2_phase0_baselines import LEGACY_CONFIG
from .metrics.e01b import b2_post_atlas, preflight_atlas
from .methods.v3 import DieLineDiffV3
from .methods.v3_inpainting import verify_inpaint_model
from .methods.v3_matched_baseline import MatchedRegionalFlat, matched_prompt_plan
from .methods.v3_step2_caps import Step2CapEngine, step2_cap_config, step2_cap_parameters
from .methods.v3_step2_ring import Step2RingMixin, make_synchronized_engine, ring_config


class RingCapEngine(Step2RingMixin, Step2CapEngine):
    """Use the registered ring implementation and the same cap engine in one MRO."""


CAP_ONLY = ("a6", "a7", "a8", "a9", "a10", "a11", "a12", "a13")
RING_EDITED = ("a1", "a3", "a4", "a5")


def _models(exp):
    return exp.root / "cache/models"


def _engine(exp, method, device):
    config = step2_cap_config(ring_config(exp.engine_config, method))
    return RingCapEngine(_models(exp), exp.geometry, config, device=device, lut_path=exp.lut)


def _png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f".{os.getpid()}.tmp.png")
    image.convert("RGB").save(temporary)
    temporary.replace(path)


def _bound(exp, job):
    atlas = job.atlas
    if not job.validate_generation():
        return False
    record = read_json(atlas.metadata)
    if record["preregistration_commit"] != exp.amendment["commit"]:
        raise ValueError(f"Output was made with another Step 2 protocol: {atlas.path}")
    return True


def _record(exp, atlas, image, device, seconds, peak, **details):
    _png(atlas.path, image)
    write_json(atlas.metadata, {
        "method": atlas.method, "brief_id": atlas.brief["id"], "seed": atlas.seed,
        "raw_sha256": file_hash(atlas.path), "gpu": torch.cuda.get_device_name(device),
        "preregistration_commit": exp.amendment["commit"], "elapsed_seconds": seconds,
        "peak_memory_mib": peak, **details,
    })
    print(f"Generated {atlas.method} {atlas.identifier}: {seconds:.2f}s, {peak:.0f} MiB", flush=True)


def _ring_files(exp, atlas, cohort):
    group = atlas.method if atlas.method in RING_EDITED else "r0"
    base = exp.output / cohort / "rings" / group / atlas.identifier
    return base.with_suffix(".npz"), base.with_suffix(".json")


def _ring(exp, engine, atlas, cohort, *, create):
    file, sidecar = _ring_files(exp, atlas, cohort)
    if file.is_file() and sidecar.is_file():
        proof = read_json(sidecar)
        if (proof["cache_sha256"] != file_hash(file) or proof["brief_id"] != atlas.brief["id"]
                or proof["seed"] != atlas.seed):
            raise ValueError(f"Ring cache and its frozen identity differ: {file}")
        prepared = _load(engine, file)
        fields, _, _, body, side = _ring_values(engine, prepared)
        if any(proof[key] != value for key, value in fields.items()):
            raise ValueError(f"Ring bytes or support changed: {file}")
        return prepared, proof, body, side
    if not create:
        raise FileNotFoundError(f"Missing registered ring cache {file}")
    exp.start(cohort, atlas)
    if cohort == "dev" and atlas.seed in (42, 1234):
        prepared, historical, _, _ = _registered_ring(exp.dev_archive, engine, atlas.brief, atlas.seed)
        proof = {key: historical[key] for key in ("ring_elapsed_seconds", "ring_peak_memory_mib",
                                                   "scheduler_alphas_device")}
        proof["reviewed_r0_sha256"] = historical["cache_sha256"]
    else:
        prepared, proof, _ = _measure_ring(engine, atlas.brief, atlas.seed)
    fields, data, _, body, side = _ring_values(engine, prepared)
    proof.update(fields, brief_id=atlas.brief["id"], seed=atlas.seed,
                 ring_ablation=getattr(engine, "last_ring_ablation", None))
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("wb") as stream:
        np.savez(stream, latent=data[0], rgb=data[1], rng_state=data[2])
    temporary.replace(file)
    proof["cache_sha256"] = file_hash(file)
    write_json(sidecar, proof)
    print(f"Ring {atlas.method} {atlas.identifier}: {proof['ring_elapsed_seconds']:.2f}s", flush=True)
    return prepared, proof, body, side


def _timing_start(device):
    torch.cuda.synchronize(device)
    torch.cuda.reset_peak_memory_stats(device)
    return perf_counter()


def _timing_finish(device, started):
    torch.cuda.synchronize(device)
    return perf_counter() - started, torch.cuda.max_memory_allocated(device) / 2**20


def _cap_batch(exp, jobs, method, cohort, device):
    engine = _engine(exp, method, device)
    config = step2_cap_parameters(exp.k2, method)
    if method not in CAP_ONLY:
        for job in jobs:
            _ring(exp, engine, job.atlas, cohort, create=True)
    model = verify_inpaint_model(_models(exp))
    engine._open_inpaint()
    for job in jobs:
        atlas = job.atlas
        prepared, ring, body, side = _ring(exp, engine, atlas, cohort, create=False)
        style_recapture = None
        if method == "a6":
            engine.config["share_attention"] = True
            try:
                reference, style_recapture, _ = _measure_ring(engine, atlas.brief, atlas.seed)
            finally:
                engine.config["share_attention"] = False
            fields, _, _, _, _ = _ring_values(engine, reference)
            if not reference.style_bank or any(ring[key] != value for key, value in fields.items()):
                raise RuntimeError(f"A6 StyleAligned recapture differs from the Full ring: {atlas.identifier}")
            prepared = replace(prepared, style_bank=reference.style_bank)
            style_recapture["ring_rgb_sha256"] = fields["ring_rgb_sha256"]
            style_recapture["keys"] = sorted(reference.style_bank)
            engine._open_inpaint()
        exp.start(cohort, atlas)
        before = _timing_start(device)
        image, details = engine.generate_caps(atlas.brief, prepared, config)
        seconds, peak = _timing_finish(device, before)
        if method == "full":
            expected = exp.dedup_plan((atlas.brief,))[atlas.brief["id"]]
            proof = details["cap_route_prompts"]
            if set(proof) != {"T", "Btm"} or any(row["negative_removed"] != expected for row in proof.values()):
                raise ValueError(f"Full used a different negative deduplication plan: {atlas.identifier}")
        rgb = rgb_pixels(image)
        if (bytes_digest(rgb[body]) != ring["body_rgb_sha256"]
                or bytes_digest(rgb[side]) != ring["ring_supported_rgb_sha256"]
                or bytes_digest(prepared.frozen_latent.detach().cpu().numpy()) != ring["latent_sha256"]
                or bytes_digest(prepared.rng_state.detach().cpu().numpy()) != ring["rng_state_sha256"]):
            raise RuntimeError(f"Caps changed a frozen ring pixel, latent, or RNG: {atlas.identifier}")
        runtime = style_recapture if style_recapture is not None else ring
        _record(exp, atlas, image, device, seconds + runtime["ring_elapsed_seconds"],
                max(peak, runtime["ring_peak_memory_mib"]), ring=ring, candidate=config, details=details,
                cap_elapsed_seconds=seconds, inpaint_model=model, style_ring_recapture=style_recapture)
        if style_recapture is not None:
            del reference, prepared
    del engine
    torch.cuda.empty_cache()


def _flat_batch(exp, jobs, method, cohort, device):
    common = exp.original.base_experiment_config["common"]
    matched = method == "b2_regional_m"
    cls = MatchedRegionalFlat if matched else DieLineDiffV3
    settings = {**common, "matched_cap_prompt": exp.engine_config["panel_fix"]["cap_prompt"], "matched_dedup": True}
    engine = cls(_models(exp), exp.geometry, settings, device=device, lut_path=exp.lut)
    for job in jobs:
        atlas = job.atlas
        exp.start(cohort, atlas)
        started = _timing_start(device)
        image = engine.generate(atlas.brief, atlas.seed, method="b2_regional")
        seconds, peak = _timing_finish(device, started)
        if (engine.last_run["steps"] != common["steps"] or engine.last_run["regional_weight"] != common["regional_weight"]
                or image.size != tuple(engine.last_run["atlas_size_px"])):
            raise ValueError(f"Regional baseline geometry or sampler changed: {atlas.identifier}")
        if matched:
            plan = matched_prompt_plan(atlas.brief, settings["matched_cap_prompt"], dedup=True)
            trace = engine.last_matched_prompt
            for key in ("positive", "negative"):
                if trace[f"encoded_{key}"] != [plan[key][face] for face in plan["encoded_regions"]]:
                    raise ValueError(f"Encoded matched prompts disagree at {atlas.identifier}")
            if trace["plan_sha256"] != plan["plan_sha256"]:
                raise ValueError(f"Matched baseline is not the registered K2 text control: {atlas.identifier}")
        _record(exp, atlas, image, device, seconds, peak, details=engine.last_run,
                matched_prompt=engine.last_matched_prompt if matched else None)
    del engine
    torch.cuda.empty_cache()


def _a2_batch(exp, jobs, device):
    engine = make_synchronized_engine(_models(exp), exp.geometry, exp.engine_config, device=device, lut_path=exp.lut)
    for job in jobs:
        atlas = job.atlas
        exp.start("test", atlas)
        started = _timing_start(device)
        image = engine.generate(atlas.brief, atlas.seed)
        seconds, peak = _timing_finish(device, started)
        _record(exp, atlas, image, device, seconds, peak, details=engine.last_run)
    del engine
    torch.cuda.empty_cache()


def _post_batch(exp, jobs, device):
    geometry = {"directory": exp.legacy, "topology": read_json(exp.legacy / "topology.json")}
    config = yaml.safe_load(LEGACY_CONFIG.read_text(encoding="utf-8"))
    args = SimpleNamespace(root=exp.root, device=device, lut=exp.lut)
    base = exp.output / "stress" / "b2_post_source"
    plans = [(job.atlas, base / job.atlas.path.name) for job in jobs]
    pending = []
    for atlas, output in plans:
        exp.start("stress", atlas)
        parent = output.with_suffix(".run.json")
        prior = read_json(parent) if parent.is_file() else {}
        if not output.is_file() or "raw_sha256" not in prior:
            pending.append(("b2", atlas.brief, atlas.seed, output))
        elif prior["raw_sha256"] != file_hash(output) or prior["brief_id"] != atlas.brief["id"] or prior["seed"] != atlas.seed:
            raise ValueError(f"Stress B2-post source changed: {output}")
    if pending:
        generate_native("b2", pending, config, geometry, args)
        for _, brief, seed, output in pending:
            parent = output.with_suffix(".run.json")
            write_json(parent, {**read_json(parent), "raw_sha256": file_hash(output),
                                "brief_id": brief["id"], "seed": seed,
                                "preregistration_commit": exp.amendment["commit"]})
        torch.cuda.empty_cache()
    with Image.open(exp.legacy / "region_map.png") as image:
        labels = np.asarray(image).copy()
    for atlas, output in plans:
        source = read_json(output.with_suffix(".run.json"))
        started = perf_counter()
        rgb = b2_post_atlas(output, exp.lut)
        lut_finished = perf_counter()
        preflight_atlas(rgb, labels, atlas.brief["main_color"])
        ended = perf_counter()
        _record(exp, atlas, Image.fromarray(rgb), device, source["elapsed_seconds"] + ended - started,
                source["peak_memory_mib"], b2_atlas_sha256=file_hash(output),
                b2_run_sha256=file_hash(output.with_suffix(".run.json")),
                post_lut_seconds=lut_finished - started, post_preflight_seconds=ended - lut_finished)


def generate(exp, method, cohort, device, *, evaluate=True):
    jobs = exp.slots(method, cohort)
    pending = tuple(job for job in jobs if not _bound(exp, job))
    if pending:
        hardware = _hardware(device)
        if torch.cuda.get_device_name(hardware) != "NVIDIA GeForce RTX 3090":
            raise ValueError("Run the preregistered Step 2 workload on the AutoDL RTX 3090")
        if method in ("b2_regional", "b2_regional_m"):
            _flat_batch(exp, pending, method, cohort, hardware)
        elif method == "a2":
            _a2_batch(exp, pending, hardware)
        elif method == "b2_post":
            if cohort != "stress":
                raise ValueError("Original B2-post TEST scores come from the Phase 0 archive")
            _post_batch(exp, pending, hardware)
        else:
            _cap_batch(exp, pending, method, cohort, hardware)
    if not all(_bound(exp, job) for job in jobs):
        raise ValueError(f"Missing generation slots for {cohort}/{method}")
    if evaluate:
        measure(exp, jobs, device)
    print(f"Complete {cohort}/{method}: {len(jobs)} atlases", flush=True)
    return jobs


def dev_proof(exp, jobs):
    archive = exp.dev_archive
    bound = {(job.atlas.brief["id"], job.atlas.seed): job for job in jobs if job.atlas.seed in (42, 1234)}
    if len(bound) != 20 or any(exp.dedup_plan(exp.dev).values()):
        raise ValueError("K3 negative deduplication must be an empty operation on both DEV seeds")
    cases = {}
    for seed in (42, 1234):
        for prior in archive.samples(methods=("s3a",), seed=seed):
            original = prior.atlas
            current = bound[original.brief["id"], seed].atlas
            if not prior.validate_generation() or file_hash(original.path) != file_hash(current.path):
                raise ValueError(f"Full K3 does not reproduce S3a byte-for-byte on {original.identifier}")
            old, new = (read_json(atlas.metadata) for atlas in (original, current))
            for face in ("T", "Btm"):
                a, b = (row["details"]["cap_route_prompts"][face] for row in (old, new))
                if any(a[key] != b[key] for key in ("positive", "negative", "tokens", "gamma", "rho_margin")):
                    raise ValueError(f"DEV deduplication changed encoded cap text at {original.identifier}/{face}")
            cases[original.identifier] = {"step33_raw_sha256": file_hash(original.path),
                                          "step34_raw_sha256": file_hash(current.path), "equal": True}
    result = {"complete": True, "briefs": len(exp.dev), "reference_seeds": [42, 1234], "cases": cases,
              "dedup_plan": exp.dedup_plan(exp.dev), "source": "reviewed S3a archive",
              "preregistration_commit": exp.amendment["commit"]}
    write_json(exp.output / "dedup-dev.json", result)
    return result
