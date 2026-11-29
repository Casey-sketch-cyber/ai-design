"""Generate the DEV-only B2-regional control using the shared RK1 text."""

import os
from pathlib import Path
from time import perf_counter

import torch

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_capfix_ring import protect_ring
from .e02_captexture import DOCS
from .e02_sources import SourceAtlas
from .e02_uniform_ring_baseline import ORIGINAL, SEEDS, TASK07_RUN, _completed, _pin_models, _verify_original
from .methods.sdxl import NEGATIVE
from .methods.v3 import DieLineDiffV3
from .methods.v3_ring_k1_prompts import RingK1PromptMixin, _old_positive, prompt_token_proof, ring_k1_prompt_plan


METHOD = "b2_regional_k1"
DEV = tuple(f"E01-{index:03d}" for index in range(1, 11))


class RingK1RegionalFlat(RingK1PromptMixin, DieLineDiffV3):
    """Run the original ControlNet baseline and override its prompt inputs only."""


def fair_baseline_atlases(experiment, seed):
    """List the exact DEV seed pair without traversing any TEST paths."""
    if seed not in SEEDS or tuple(brief["id"] for brief in experiment.briefs) != DEV:
        raise ValueError("B2-regional-K1 is limited to DEV E01-001 through E01-010 at seeds 42 and 1234")
    folder = Path(experiment.output) / METHOD
    if not folder.resolve().is_relative_to(Path(experiment.output).resolve()):
        raise ValueError("The B2-regional-K1 artifact folder escaped the registered run")
    return tuple(SourceAtlas(METHOD, brief, seed, folder / f"{brief['id']}-{seed}.png", experiment.geometry)
                 for brief in experiment.briefs)


def _archived_cohort(experiment, task07, task15, reference, registration):
    selection = read_json(DOCS / "ring-m2m3-selection.json")
    pairs = {}
    for seed, parent in zip(SEEDS, (task07, task15), strict=True):
        if Path(experiment.output).resolve().is_relative_to(parent.resolve()):
            raise ValueError("The fair baseline must never write in an original regional archive")
        for target in fair_baseline_atlases(experiment, seed):
            atlas = SourceAtlas(ORIGINAL, target.brief, seed, parent / ORIGINAL / target.path.name,
                                target.geometry)
            score = parent / "evaluation" / ORIGINAL / f"{atlas.identifier}.metrics.json"
            _verify_original(atlas, parent, reference["geometry"]["topology.json"])
            if file_hash(score) != selection[f"scores_{seed}_sha256"][f"{ORIGINAL}/{atlas.identifier}"]:
                raise ValueError(f"Reviewed control score changed for {atlas.identifier}")
            record = read_json(atlas.metadata)
            details = record["details"]
            settings = reference["generation_config"]["common"]
            effective = {
                "steps": int(settings["steps"]), "regional_weight": float(settings["regional_weight"]),
                "projection_strength": float(settings["projection_strength"]),
                "projection_tail": float(settings["projection_tail"]),
                "projection_interval": int(settings["projection_interval"]), "method": ORIGINAL,
                "share_attention": False,
            }
            if any(details[key] != value for key, value in effective.items()):
                raise ValueError(f"The archived regional sampler differs for {atlas.identifier}")
            if seed == 1234:
                old = _old_positive(atlas.brief)
                plan = ring_k1_prompt_plan(atlas.brief)
                positives = [old[face] for face in plan["encoded_regions"]]
                if (record["registration_sha256"] != stable_hash(registration)
                        or details["positive_sha256"] != stable_hash(positives)
                        or details["negative_prompt"] != NEGATIVE):
                    raise ValueError(f"The registered original second-seed text changed for {atlas.identifier}")
            pairs[atlas.identifier] = {"raw_sha256": record["raw_sha256"],
                                       "run_sha256": file_hash(atlas.metadata), "score_sha256": file_hash(score),
                                       "sampling": {**effective, "atlas_size_px": details["atlas_size_px"],
                                                    "flat_size_px": details["flat_size_px"]}}
    return pairs


def fair_registration(experiment):
    """Verify matching geometry, models, DDIM configuration and regional control artifacts."""
    from transformers import CLIPTokenizer

    root = Path(experiment.root)
    task07 = root / "outputs/e02/step1" / TASK07_RUN
    reference = read_json(task07 / "inputs.json")
    old_run = read_json(DOCS / "uniform-ring-inputs.json")
    task15 = root / "outputs/e02/uniform-ring/runs" / stable_hash(old_run)[:12]
    registration = read_json(DOCS / "uniform-ring-baseline-inputs.json")
    if (stable_hash(reference)[:12] != TASK07_RUN or old_run != read_json(task15 / "inputs.json")
            or registration != read_json(task15 / "baseline-inputs.json")
            or old_run["task07_inputs_sha256"] != file_hash(task07 / "inputs.json")
            or stable_hash(list(experiment.briefs)) != reference["briefs"]):
        raise ValueError("B2-regional-K1 must use the Task 07/15 control provenance")
    settings = reference["generation_config"]["common"]
    registered_settings = experiment.base_experiment_config.get("common", experiment.base_experiment_config)
    geometry = {name: file_hash(experiment.geometry / name) for name in reference["geometry"]}
    lut = file_hash(experiment.lut)
    models = _pin_models(root / "cache/models")
    if (settings != registered_settings or settings != registration["settings"] or models != registration["models"]
            or geometry != reference["geometry"] or geometry != registration["geometry"]
            or lut != reference["lut_sha256"] or lut != registration["lut_sha256"]):
        raise ValueError("Only regional prompt text may change in B2-regional-K1")
    paired = _archived_cohort(experiment, task07, task15, reference, registration)
    tokenizer_dirs = ("tokenizer", "tokenizer_2")
    tokenizers = tuple(CLIPTokenizer.from_pretrained(root / "cache/models/sdxl" / name, local_files_only=True)
                       for name in tokenizer_dirs)
    plans = {}
    for brief in experiment.briefs:
        plan = ring_k1_prompt_plan(brief)
        proof = prompt_token_proof(tokenizers, plan)
        if any(item["over_capacity"] for item in proof.values()):
            raise ValueError(f"The registered RK1 prompt is truncated for {brief['id']}: {proof}")
        plans[brief["id"]] = {**plan, "plan_sha256": stable_hash(plan), "tokens": proof}
    return {
        "method": METHOD, "generation_entry": "DieLineDiffV3.generate(method=b2_regional)",
        "comparison_inputs": {"task07": file_hash(task07 / "inputs.json"),
                              "task15": file_hash(task15 / "baseline-inputs.json")},
        "settings": settings, "geometry": geometry, "lut_sha256": lut, "models": models,
        "generation_source": protect_ring(reference), "paired_sources": paired, "prompts": plans,
        "implementation": {path.name: file_hash(path) for path in
                           (Path(__file__), Path(__file__).parent / "methods/v3_ring_k1_prompts.py")},
    }


def generate_fair_baseline(experiment, device, seed):
    """Measure the original flat generation entry with the same prompts as RK1/RK1J."""
    atlases = fair_baseline_atlases(experiment, seed)
    evidence = fair_registration(experiment)
    identity = stable_hash(evidence)
    registration = experiment.output / "b2-regional-k1-inputs.json"
    if registration.is_file() and read_json(registration) != evidence:
        raise ValueError("Cannot resume the fair baseline with changed input registration")
    if not registration.is_file():
        write_json(registration, evidence)
    pending = [atlas for atlas in atlases if not _completed(atlas, identity)]
    if not pending:
        return atlases

    hardware = torch.device(device)
    if hardware.type != "cuda" or not torch.cuda.is_available():
        raise ValueError("B2-regional-K1 generation requires the registered NVIDIA GPU")
    torch.cuda.set_device(hardware.index or 0)
    engine = RingK1RegionalFlat(Path(experiment.root) / "cache/models", experiment.geometry, evidence["settings"],
                                 device=hardware, lut_path=experiment.lut)
    for atlas in pending:
        torch.cuda.synchronize(hardware)
        torch.cuda.reset_peak_memory_stats(hardware)
        start = perf_counter()
        image = engine.generate(atlas.brief, atlas.seed, method=ORIGINAL).convert("RGB")
        torch.cuda.synchronize(hardware)
        elapsed = perf_counter() - start
        peak = torch.cuda.max_memory_allocated(hardware) / 2**20
        proof = engine.last_ring_k1_prompt
        registered = evidence["prompts"][atlas.brief["id"]]
        before = evidence["paired_sources"][atlas.identifier]["sampling"]
        if (proof != registered or before != engine.last_run or image.size != tuple(before["atlas_size_px"])):
            raise ValueError(f"Fair control changed a registered sampler setting at {atlas.identifier}")
        atlas.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = atlas.path.with_suffix(f".{os.getpid()}.tmp.png")
        image.save(temporary)
        temporary.replace(atlas.path)
        write_json(atlas.metadata, {
            "method": METHOD, "brief_id": atlas.brief["id"], "seed": atlas.seed,
            "elapsed_seconds": elapsed, "peak_memory_mib": peak, "gpu": torch.cuda.get_device_name(hardware),
            "raw_sha256": file_hash(atlas.path), "registration_sha256": identity,
            "details": {**engine.last_run, "ring_k1_prompt": proof,
                        "paired_source": evidence["paired_sources"][atlas.identifier]},
        })
        print(f"{METHOD} {atlas.identifier}: {elapsed:.2f}s {peak:.0f} MiB", flush=True)
    return atlases
