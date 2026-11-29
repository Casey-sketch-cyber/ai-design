"""Audit and fill only the five frozen Step 2 Phase 0 baselines against signed history."""

from collections import Counter
import csv
from hashlib import sha256
from math import isfinite
from pathlib import Path

import numpy as np
from PIL import Image
import yaml

from . import color
from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import BENCHMARK_BASELINES, Sample, score_input
from .e02_capfix_ring import protect_ring
from .e02_captexture import DOCS
from .e02_sources import LEGACY_TAG, POST_TAG, SourceAtlas
from .e02_uniform_ring_baseline import TASK07_RUN
from .methods.sdxl import NEGATIVE
from .metrics import e01b as post


REGIONAL = "b2_regional"
LEGACY = ("b2", "b2_post", "b3", "b4")
SEEDS = (42, 1234, 2026)
TEST = tuple(f"E01-{n:03d}" for n in range(11, 51))
LEGACY_CONFIG = Path("code/configs/E01.frozen.yaml")
BRIEFS = Path("data/briefs/E01_briefs.jsonl")
DIR = Path("code/dielinediff/methods")
NEEDED_METRICS = frozenset((
    "seam_sdr", "seam_lpips", "non_native_7_delta_e00", "non_native_7_sdr", "non_native_7_lpips",
    "bleed_fill_pct", "bleed_fill_v2_pct", "stripe_index", "clip_score", "hps_v2", "image_reward",
    "oog_pct", "elapsed_seconds", "peak_memory_mib", "cross_seam_edge_cont", "m4_repeat_score",
))
STATUSES = ("reuse_archive", "reuse_phase0", "missing", "conflict")


def _paths(exp):
    root = Path(exp.root)
    return {
        "e01": root / "outputs/e01" / LEGACY_TAG,
        "post": root / "outputs/e01b/bottom-frame/baselines" / POST_TAG,
        "e02": root / "outputs/e02/step1" / TASK07_RUN,
        "step0": root / "outputs/e02/step0/history",
    }


def _check_scope(exp, paths):
    if tuple(row["id"] for row in exp.briefs) != TEST or tuple(exp.seeds) != SEEDS:
        raise ValueError("Phase 0 baselines require exactly the 40 TEST briefs and the three registered seeds")
    output = Path(exp.output).resolve()
    data_disk = Path(exp.root).resolve()
    if output == data_disk or not output.is_relative_to(data_disk) or any(
            output.is_relative_to(path.resolve()) or path.resolve().is_relative_to(output)
            for path in paths.values()):
        raise ValueError("Write baseline backfill in a separate run on the project data disk")
    for name in (*BENCHMARK_BASELINES, "evaluation", ".baseline-work",
                 *(f"evaluation/{method}" for method in BENCHMARK_BASELINES)):
        if not (output / name).resolve().is_relative_to(output):
            raise ValueError(f"Phase 0 path escaped its run: {name}")


def _frozen_hashes(exp, directory):
    evidence = exp.freeze["history_evidence"]["history_result_csv_sha256"]
    result = {"physical": {}, "m4": {}}
    for relative, digest in evidence.items():
        path = Path(exp.root) / relative
        pipeline = path.parent.name.split("-", 1)[0]
        if (pipeline not in result or path.name != "results.csv"
                or not path.resolve().is_relative_to(directory.resolve()) or file_hash(path) != digest):
            raise ValueError(f"Frozen E02 historical ledger changed: {relative}")
        with path.open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                method, brief, seed = row["method"], row["brief_id"], int(row["seed"])
                if method not in LEGACY or brief not in TEST or seed not in SEEDS:
                    continue
                key = method, brief, seed
                if key in result[pipeline]:
                    raise ValueError(f"Duplicate {pipeline} input in the frozen ledger: {key}")
                result[pipeline][key] = row["atlas_sha256"]
    expected = {(name, brief, seed) for name in LEGACY for brief in TEST for seed in SEEDS}
    if result["physical"].keys() != expected or result["physical"] != result["m4"]:
        raise ValueError("Frozen M1–M3 and M4 ledgers need identical legacy TEST keys and raw SHA256 values")
    return result["physical"]


def _cohort(exp):
    paths = _paths(exp)
    _check_scope(exp, paths)
    historical = _frozen_hashes(exp, paths["step0"])

    legacy_config = yaml.safe_load(LEGACY_CONFIG.read_bytes())
    e01_root = paths["e01"] / "inputs.json"
    old = read_json(e01_root)
    legacy_geom = {name: file_hash(exp.legacy / name)
                   for name in ("topology.json", "region_map.png", "bleed_owner.png", "box.obj")}
    previous = sha256()
    for item in (LEGACY_CONFIG, BRIEFS, exp.lut, *(exp.legacy / name for name in legacy_geom)):
        previous.update(Path(item).read_bytes())
    if (old["config"] != legacy_config or tuple(legacy_config["seeds"]) != SEEDS or not legacy_config["frozen"]
            or old["briefs_sha256"] != file_hash(BRIEFS) or previous.hexdigest()[:12] != LEGACY_TAG.removeprefix("full-")):
        raise ValueError("Legacy baseline geometry, LUT, briefs or frozen E01 settings changed")

    e02_root = paths["e02"] / "inputs.json"
    reference = read_json(e02_root)
    task15 = read_json(DOCS / "uniform-ring-inputs.json")
    original = Path(exp.root) / "outputs/e02/uniform-ring/runs" / stable_hash(task15)[:12]
    original_registration = original / "baseline-inputs.json"
    baseline = read_json(original_registration)
    settings = reference["generation_config"]["common"]
    geometry = {name: file_hash(exp.geometry / name) for name in reference["geometry"]}
    lut_hash = file_hash(exp.lut)
    if (stable_hash(reference)[:12] != TASK07_RUN or reference["metrics"] != stable_hash(exp.freeze)
            or read_json(original / "inputs.json") != task15
            or baseline != read_json(DOCS / "uniform-ring-baseline-inputs.json")
            or settings != exp.base_experiment_config.get("common", exp.base_experiment_config)
            or settings != baseline["settings"] or baseline["negative_prompts"][REGIONAL] != NEGATIVE
            or geometry != reference["geometry"] or geometry != baseline["geometry"]
            or lut_hash != reference["lut_sha256"] or lut_hash != baseline["lut_sha256"]):
        raise ValueError("Phase 0 B2-regional must retain the exact Task 07/15 sampler and weights registration")
    # The Task 08 ring extraction changed v3.py's bytes but not its original
    # flat sampler. The established AST check verifies inherited flat methods.
    sources = protect_ring(reference)
    if sources != baseline["generation_source"]:
        raise ValueError("Original B2-regional method and frozen dependencies changed")

    post_contract = {"lut_sha256": lut_hash, "region_map_sha256": legacy_geom["region_map.png"],
                     "transform_sha256": file_hash(Path(post.__file__)),
                     "color_implementation_sha256": file_hash(Path(color.__file__))}
    registration = {
        "seeds": list(SEEDS), "briefs_sha256": stable_hash(list(exp.briefs)),
        "metrics_freeze_sha256": stable_hash(exp.freeze), "lut_sha256": lut_hash,
        "legacy_settings": legacy_config, "legacy_inputs_sha256": file_hash(e01_root),
        "legacy_geometry": legacy_geom, "e02_geometry": geometry, "regional_settings": settings,
        "legacy_implementation": {str(name): file_hash(name) for name in
                                  (Path("code/dielinediff/e01.py"), DIR / "b2_controlnet.py",
                                   DIR / "b3_syncmvd.py", DIR / "b4_paint3d.py",
                                   Path("code/scripts/setup_3d_baselines.sh"))},
        "regional_source": sources, "regional_weights": baseline["models"],
        "current_v3_sha256": file_hash(DIR / "v3.py"),
        "task07_v3_sha256": reference["generation_implementation"]["v3.py"],
        "regional_inputs_sha256": file_hash(e02_root),
        "regional_reproduction_sha256": file_hash(original_registration), "post_contract": post_contract,
        "history_ledger_sha256": exp.freeze["history_evidence"]["history_result_csv_sha256"],
        "implementation_sha256": file_hash(Path(__file__)),
    }
    return paths, historical, registration


def _numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def _metadata(path):
    data = read_json(path)
    if (not isinstance(data, dict) or
            any(not _numeric(data.get(key)) or data[key] <= 0 for key in ("elapsed_seconds", "peak_memory_mib"))):
        raise ValueError(f"Invalid baseline cost metadata: {path}")
    return data


def _record_archive(atlas, historical, paths, registration):
    key = atlas.method, atlas.brief["id"], atlas.seed
    expected = historical[key]
    if atlas.path.is_file() and file_hash(atlas.path) != expected:
        raise ValueError(f"Historical raw bytes disagree with the frozen E02 ledgers: {atlas.path}")
    if not atlas.path.is_file() or not atlas.metadata.is_file():
        return None
    record = _metadata(atlas.metadata)
    if record.get("raw_sha256", expected) != expected:
        raise ValueError(f"Archived run metadata disagrees with raw provenance: {atlas.path}")
    if atlas.method == "b2_post":
        parent = paths["e01"] / "b2" / atlas.path.name
        evidence = {**registration["post_contract"], "main_color": atlas.brief["main_color"],
                    "b2_atlas_sha256": historical[("b2", *key[1:])]}
        if parent.with_suffix(".run.json").is_file():
            evidence["b2_run_sha256"] = file_hash(parent.with_suffix(".run.json"))
        original_preflight = atlas.path.with_suffix(".preflight.png")
        lineage = record.get("post_input", {})
        if (not isinstance(lineage, dict) or any(lineage.get(name) != value for name, value in evidence.items())
                or (original_preflight.is_file() and file_hash(original_preflight) != record["preflight_sha256"])):
            raise ValueError(f"Archived B2-post LUT/input provenance changed: {atlas.path}")
    return {"source": str(atlas.path), "raw_sha256": expected, "run_sha256": file_hash(atlas.metadata),
            "historical_raw_sha256": expected}


def _phase0_record(atlas, identity):
    if not atlas.path.is_file() or not atlas.metadata.is_file():
        return None
    record = _metadata(atlas.metadata)
    if (record.get("phase0_registration_sha256") != identity or record.get("method") != atlas.method
            or record.get("brief_id") != atlas.brief["id"] or record.get("seed") != atlas.seed
            or record.get("raw_sha256") != file_hash(atlas.path)):
        raise ValueError(f"Changed bytes or inputs in local Phase 0 baseline: {atlas.path}")
    fields = ("raw_sha256", "expected_historical_sha256", "historical_sha256_match", "post_input")
    return {"source": str(atlas.path), "run_sha256": file_hash(atlas.metadata),
            **{name: record[name] for name in fields if name in record}}


def _sample(exp, atlas):
    folder = exp.output / "evaluation" / atlas.method
    return Sample(atlas, folder / f"{atlas.identifier}.metrics.json", folder / f"{atlas.identifier}.preflight.png")


def _score_status(job):
    if not job.score.is_file() or not job.preflight.is_file():
        return "needs_measurement"
    record = read_json(job.score)
    if not isinstance(record, dict):
        raise ValueError(f"Current E02 score cache is not an object: {job.score}")
    if record.get("input") != score_input(job):
        return "needs_measurement"
    variants = record.get("variants", {})
    if (not isinstance(variants, dict) or set(variants) != {"raw", "preflight"}
            or any(not isinstance(scores, dict) or not NEEDED_METRICS <= scores.keys()
                   for scores in variants.values())
            or "glue_ink_pct" not in variants["raw"]):
        raise ValueError(f"Current E02 score cache has an incomplete frozen schema: {job.score}")
    for scores in variants.values():
        if any(not _numeric(scores[name]) for name in NEEDED_METRICS - {"cross_seam_edge_cont"}):
            raise ValueError(f"Current E02 score cache has nonfinite mandatory metrics: {job.score}")
    with Image.open(job.atlas.geometry / "region_map.png") as image:
        labels = np.asarray(image).copy()
    expected = post.preflight_atlas(job.atlas.path, labels, job.atlas.brief["main_color"])
    with Image.open(job.preflight) as image:
        if image.mode != "RGB" or not np.array_equal(np.asarray(image), expected):
            raise ValueError(f"Current preflight pixels violate the common reset: {job.preflight}")
    return "reuse"


def _inspect(exp, paths, historical, registration):
    counts = Counter()
    by_group = {method: {str(seed): {status: 0 for status in STATUSES} for seed in SEEDS}
                for method in BENCHMARK_BASELINES}
    identity = stable_hash(registration)
    receipt = exp.output / "baseline-provenance.json"
    recorded = {}
    if receipt.is_file():
        previous = read_json(receipt)
        if previous.get("registration_sha256") != identity or previous.get("registration") != registration:
            raise ValueError("An existing Phase 0 baseline receipt uses a different registration")
        recorded = previous["slots"]
    slots, jobs, generated = {}, {}, {}
    for method in BENCHMARK_BASELINES:
        geometry = exp.geometry if method == REGIONAL else exp.legacy
        for brief in exp.briefs:
            for seed in SEEDS:
                key = f"{method}/{brief['id']}-{seed}"
                filename = f"{brief['id']}-{seed}.png"
                local = SourceAtlas(method, brief, seed, exp.output / method / filename, geometry)
                generated[key] = local
                status, score, reason, evidence = "missing", "unavailable", None, {}
                try:
                    original = None
                    if method in LEGACY:
                        folder = paths["post"] if method == "b2_post" else paths["e01"]
                        archived = SourceAtlas(method, brief, seed, folder / method / filename, geometry)
                        original = _record_archive(archived, historical, paths, registration)
                    if original is not None:
                        status, selected, evidence = "reuse_archive", archived, original
                    else:
                        local_record = _phase0_record(local, identity)
                        if local_record is not None:
                            status, selected, evidence = "reuse_phase0", local, local_record
                    if status != "missing":
                        before = recorded.get(key, {})
                        if before.get("status") == status and any(
                                before.get(name) != evidence[name] for name in ("raw_sha256", "run_sha256")):
                            raise ValueError(f"Source changed after the completed Phase 0 audit: {selected.identifier}")
                        if method == "b2_post" and status == "reuse_phase0":
                            parent = jobs.get(f"b2/{selected.identifier}")
                            if (parent is None or evidence.get("post_input") != {
                                    **registration["post_contract"], "main_color": brief["main_color"],
                                    "b2_atlas_sha256": file_hash(parent.atlas.path),
                                    "b2_run_sha256": file_hash(parent.atlas.metadata)}):
                                raise ValueError(f"Rebuilt B2-post is not linked to its paired B2: {selected.identifier}")
                        job = _sample(exp, selected)
                        score = _score_status(job)
                        jobs[key] = job
                    else:
                        reason = ("no_registered_test_regional_atlas" if method == REGIONAL
                                  else "historical_atlas_or_run_metadata_missing")
                except (KeyError, OSError, TypeError, ValueError) as error:
                    status, score, reason = "conflict", "unavailable", str(error)
                counts[status] += 1
                by_group[method][str(seed)][status] += 1
                slots[key] = {"method": method, "brief_id": brief["id"], "seed": seed,
                              "status": status, "score_status": score, "reason": reason, "source": None, **evidence}
    if len(slots) != 600:
        raise ValueError("Phase 0 demands 600 unique method / brief / seed keys")
    return {
        "expected": len(slots), "registration_sha256": identity,
        "counts": {status: counts[status] for status in STATUSES},
        "by_method_seed": by_group, "slots": slots,
        "missing": [name for name, item in slots.items() if item["status"] == "missing"],
        "conflicts": [name for name, item in slots.items() if item["status"] == "conflict"],
        "score_needed": [name for name, item in slots.items() if item["score_status"] == "needs_measurement"],
    }, jobs, generated


def audit_baselines(exp):
    """Return a JSON-ready inventory; never generate or alter the original archive."""
    proof, _, _ = _inspect(exp, *_cohort(exp))
    return proof



def _notify(progress, event, key=None):
    if progress is not None:
        progress({"event": event, "key": key})


def _publish(registration, target, raw, record, historical, *, post_input=None):
    rgb_sha = file_hash(raw)
    past = historical.get((target.method, target.brief["id"], target.seed))
    evidence = {
        **record, "method": target.method, "brief_id": target.brief["id"], "seed": target.seed,
        "raw_sha256": rgb_sha, "phase0_registration_sha256": stable_hash(registration),
    }
    if past is not None:
        evidence.update(expected_historical_sha256=past, historical_sha256_match=bool(rgb_sha == past))
    if post_input is not None:
        evidence["post_input"] = post_input
    size = read_json(target.geometry / "topology.json")["image"]
    with Image.open(raw) as image:
        if image.size != (size["width"], size["height"]) or image.mode != "RGB":
            raise ValueError(f"Generated baseline does not honor the registered output RGB geometry: {target.identifier}")
        image.verify()
    target.path.parent.mkdir(parents=True, exist_ok=True)
    raw.replace(target.path)
    write_json(target.metadata, evidence)


def _pin_original(exp, registration):
    from .e02_uniform_ring_baseline import _pin_models

    proof = _pin_models(Path(exp.root) / "cache/models")
    if proof != registration["regional_weights"]:
        raise ValueError("Original SDXL, VAE or ControlNet weights changed")


def _legacy_batch(exp, name, targets, device, work, registration, historical, progress):
    from types import SimpleNamespace

    from .e01 import generate_external, generate_native

    geometry = {"directory": exp.legacy, "topology": read_json(exp.legacy / "topology.json")}
    args = SimpleNamespace(root=exp.root, device=device, lut=exp.lut)
    native = name == "b2"
    generator = generate_native if native else generate_external
    work = work / name
    jobs = [(name, atlas.brief, atlas.seed, work / atlas.path.name) for atlas in targets]
    for target in targets:
        _notify(progress, "generate_started", f"{name}/{target.identifier}")
    generator(name, jobs, registration["legacy_settings"], geometry, args)
    for target, (_, _, _, raw) in zip(targets, jobs, strict=True):
        if name == "b2" and file_hash(raw) != historical[(name, target.brief["id"], target.seed)]:
            raise ValueError(f"B2 reconstruction differs from the historical raw paired with B2-post: {target.identifier}")
        _publish(registration, target, raw, _metadata(raw.with_suffix(".run.json")), historical)
        _notify(progress, "generated", f"{name}/{target.identifier}")


def _post_batch(exp, targets, resolved, work, registration, historical, progress):
    from time import perf_counter

    with Image.open(exp.legacy / "region_map.png") as image:
        labels = np.asarray(image).copy()
    for target in targets:
        key = "b2_post/" + target.identifier
        _notify(progress, "generate_started", key)
        parent = resolved["b2/" + target.identifier]
        original = _metadata(parent.metadata)
        start = perf_counter()
        raw = post.b2_post_atlas(parent.path, exp.lut)
        lut_done = perf_counter()
        post.preflight_atlas(raw, labels, target.brief["main_color"])
        finish = perf_counter()
        local = work / target.path.name
        Image.fromarray(raw).save(local)
        evidence = {**registration["post_contract"], "main_color": target.brief["main_color"],
                    "b2_atlas_sha256": file_hash(parent.path), "b2_run_sha256": file_hash(parent.metadata)}
        telemetry = {"elapsed_seconds": original["elapsed_seconds"] + finish - start,
                     "peak_memory_mib": original["peak_memory_mib"],
                     "b2_elapsed_seconds": original["elapsed_seconds"],
                     "post_lut_seconds": lut_done - start, "post_preflight_seconds": finish - lut_done}
        _publish(registration, target, local, telemetry, historical, post_input=evidence)
        _notify(progress, "generated", key)


def _regional_batch(exp, targets, hardware, work, registration, historical, progress):
    from time import perf_counter

    import torch

    from .methods.v3 import DieLineDiffV3

    settings = registration["regional_settings"]
    engine = DieLineDiffV3(Path(exp.root) / "cache/models", exp.geometry, settings,
                          device=hardware, lut_path=exp.lut)
    expected = {"method": REGIONAL, "steps": settings["steps"], "regional_weight": settings["regional_weight"],
                "projection_strength": settings["projection_strength"], "projection_tail": settings["projection_tail"],
                "projection_interval": settings["projection_interval"], "share_attention": False}
    for target in targets:
        key = f"{REGIONAL}/{target.identifier}"
        _notify(progress, "generate_started", key)
        torch.cuda.synchronize(hardware)
        torch.cuda.reset_peak_memory_stats(hardware)
        start = perf_counter()
        image = engine.generate(target.brief, target.seed, method=REGIONAL).convert("RGB")
        torch.cuda.synchronize(hardware)
        elapsed = perf_counter() - start
        peak = torch.cuda.max_memory_allocated(hardware) / 2**20
        if (any(engine.last_run[name] != value for name, value in expected.items())
                or tuple(engine.last_run["flat_size_px"]) != engine.atlas_size):
            raise RuntimeError(f"The frozen B2-regional sampler changed: {target.identifier}")
        local = work / target.path.name
        image.save(local)
        _publish(registration, target, local, {
            "elapsed_seconds": elapsed, "peak_memory_mib": peak, "gpu": torch.cuda.get_device_name(hardware),
            "details": engine.last_run,
        }, historical)
        _notify(progress, "generated", key)
    del engine
    torch.cuda.empty_cache()


def _repair(exp, device, missing, destinations, existing, inputs, progress):
    from tempfile import TemporaryDirectory

    import torch

    _, historical, registration = inputs
    pending = {name: [destinations[key] for key in missing if destinations[key].method == name]
               for name in BENCHMARK_BASELINES}
    gpu_needed = any(targets for name, targets in pending.items() if name != "b2_post")
    hardware = torch.device(device)
    if gpu_needed:
        if hardware.type != "cuda" or not torch.cuda.is_available():
            raise ValueError("Missing generative baseline jobs require CUDA")
        if (pending["b3"] or pending["b4"]) and hardware.index not in (None, 0):
            raise ValueError("The immutable E01 external adapters require the selected GPU at CUDA device 0")
        torch.cuda.set_device(hardware.index or 0)
    if pending["b2"] or pending[REGIONAL]:
        _pin_original(exp, registration)
    scratch = exp.output / ".baseline-work"
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="repair-", dir=scratch) as temporary:
        work = Path(temporary)
        for name in ("b2", "b3", "b4"):
            if pending[name]:
                _legacy_batch(exp, name, pending[name], hardware, work, registration, historical, progress)
        if pending["b2_post"]:
            parents = {key: job.atlas for key, job in existing.items() if job.atlas.method == "b2"}
            parents.update({f"b2/{target.identifier}": target for target in pending["b2"]})
            _post_batch(exp, pending["b2_post"], parents, work, registration, historical, progress)
        if pending[REGIONAL]:
            _regional_batch(exp, pending[REGIONAL], hardware, work, registration, historical, progress)


def prepare_baselines(exp, device, *, progress=None):
    """Certify the immutable originals and fill only missing baseline keys."""
    inputs = _cohort(exp)
    report, jobs, destinations = _inspect(exp, *inputs)
    if report["conflicts"]:
        details = "; ".join(f"{key}: {report['slots'][key]['reason']}" for key in report["conflicts"][:5])
        raise ValueError(f"Phase 0 baseline audit found {len(report['conflicts'])} conflicts: {details}")
    _notify(progress, "audited")
    if report["missing"]:
        _repair(exp, device, report["missing"], destinations, jobs, inputs, progress)
        report, jobs, _ = _inspect(exp, *inputs)
        if report["missing"] or report["conflicts"]:
            raise ValueError(f"Incomplete Phase 0 baseline audit: {report['missing'] + report['conflicts']}")
    registration = inputs[-1]
    exp.output.mkdir(parents=True, exist_ok=True)
    write_json(exp.output / "baseline-provenance.json", {"registration": registration, **report})
    _notify(progress, "ready")
    return [jobs[key] for key in report["slots"]]
