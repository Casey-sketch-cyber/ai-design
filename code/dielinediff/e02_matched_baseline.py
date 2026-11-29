"""Task 30 DEV-only matched-prompt flat control against the locked K2 archive."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import torch
from transformers import CLIPTokenizer

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import grouped, measure
from .e02_cap_energy_sources import original_baselines
from .e02_capfix_ring import protect_ring
from .e02_captexture import DOCS
from .e02_k2_lock import Experiment as K2Experiment, SEEDS
from .e02_ring_k1_baseline import _archived_cohort
from .e02_sources import SourceAtlas
from .e02_uniform_ring_baseline import ORIGINAL, TASK07_RUN, _completed, _pin_models
from .e02_uniform_ring_full import _sample
from .methods.sdxl import prompt_for
from .methods.v3 import DieLineDiffV3, REGIONAL_FACES
from .methods.v3_joint_cap_prompts import joint_token_proof
from .methods.v3_matched_baseline import MatchedRegionalFlat, matched_prompt_plan, matched_token_proof
from .methods.v3_panel_fix_engine import PanelFixEngine

METHOD = "b2_regional_m"
DEV = tuple(f"E01-{i:03d}" for i in range(1, 11))
FACES = ("L", "F", "R", "B", "T", "Btm")
ENCODED = ("global", *REGIONAL_FACES.values())
CAPS = ("T", "Btm")


def _text_hash(text):
    return sha256(text.encode("utf-8")).hexdigest()


def _capture_r0_prompts(brief, settings):
    if PanelFixEngine._conditions is not DieLineDiffV3._conditions:
        raise ValueError("The frozen K2 ring no longer uses the original regional encoder entry")
    captured = []

    def record(**payload):
        positives, negatives = payload["prompt"], payload["negative_prompt"]
        captured.append((positives, negatives))
        dense = torch.zeros((len(positives), 1, 1))
        pooled = torch.zeros((len(positives), 1))
        return dense, dense, pooled, pooled

    engine = SimpleNamespace(config=settings, device=torch.device("cpu"), pipe=SimpleNamespace(encode_prompt=record))
    DieLineDiffV3._conditions(engine, brief)
    (positives, negatives), = captured
    prompts = {face: {"positive": positive, "negative": negative}
               for face, positive, negative in zip(ENCODED, positives, negatives, strict=True)}
    if prompt_for(brief, "R") != prompts["L"]["positive"]:
        raise ValueError("The frozen R label may share L only when their text is identical")
    prompts["R"] = dict(prompts["L"])
    return prompts


def _k2_evidence(experiment, sample, curve, tokenizers, settings):
    atlas = sample.atlas
    source = curve["cases"][atlas.brief["id"]]["source"]
    ring = experiment.r0[atlas.seed] / f"{atlas.identifier}.npz"
    files = {
        "raw_sha256": atlas.path, "run_sha256": atlas.metadata, "score_sha256": sample.score,
        "ring_sha256": ring, "ring_proof_sha256": ring.with_suffix(".json"),
    }
    if (Path(source["raw_path"]) != atlas.path or Path(source["ring_path"]) != ring
            or not sample.validate_generation() or any(file_hash(path) != source[name] for name, path in files.items())):
        raise ValueError(f"Locked Task 24 K2 evidence changed for {atlas.identifier}")
    metadata = read_json(atlas.metadata)
    sidecar = read_json(files["ring_proof_sha256"])
    if (metadata["candidate"] != experiment.k2 or not metadata["ring"]["matches_seed_ring"]
            or metadata["ring"]["cache_sha256"] != source["ring_sha256"]
            or sidecar["cache_sha256"] != source["ring_sha256"]
            or sidecar["rng_state_sha256"] != metadata["ring"]["rng_state_sha256"]):
        raise ValueError(f"K2 did not identify the registered R0 ring for {atlas.identifier}")
    cap = metadata["details"]["joint_prompt"]
    if (cap["protocol"] != "panel_fix"
            or any(metadata["details"]["caps"][face]["prompts"] != [cap["positive"]] for face in CAPS)
            or cap["tokens"] != joint_token_proof(tokenizers, cap["positive"], cap["negative"])):
        raise ValueError(f"K2 cap encoding evidence is incomplete for {atlas.identifier}")
    region = {**_capture_r0_prompts(atlas.brief, settings),
              **{face: {key: cap[key] for key in ("positive", "negative")} for face in CAPS}}
    return {**{name: source[name] for name in files}, "regions": region, "cap_tokens": cap["tokens"]}


def _registration(exp):
    reference_dir = exp.root / "outputs/e02/step1" / TASK07_RUN
    reference = read_json(reference_dir / "inputs.json")
    task15 = read_json(DOCS / "uniform-ring-inputs.json")
    previous = exp.root / "outputs/e02/uniform-ring/runs" / stable_hash(task15)[:12]
    metadata = read_json(DOCS / "uniform-ring-baseline-inputs.json")
    if (stable_hash(reference)[:12] != TASK07_RUN or stable_hash(list(exp.briefs)) != reference["briefs"]
            or task15 != read_json(previous / "inputs.json")
            or metadata != read_json(previous / "baseline-inputs.json")
            or task15["task07_inputs_sha256"] != file_hash(reference_dir / "inputs.json")):
        raise ValueError("The reviewed Task 07/15 original baseline registration changed")
    settings = reference["generation_config"]["common"]
    geometry = {name: file_hash(exp.geometry / name) for name in reference["geometry"]}
    model_dir = exp.root / "cache/models"
    models = _pin_models(model_dir)
    lut = file_hash(exp.lut)
    protected = protect_ring(reference)
    if (settings != exp.base_experiment_config.get("common", exp.base_experiment_config)
            or settings != metadata["settings"] or settings["steps"] != 30 or settings["regional_weight"] != 1
            or geometry != reference["geometry"] or geometry != metadata["geometry"]
            or lut != reference["lut_sha256"] or lut != metadata["lut_sha256"]
            or models != metadata["models"] or protected != metadata["generation_source"]):
        raise ValueError("The original B2-regional sampler, geometry, LUT or weights changed")
    paired = _archived_cohort(exp, reference_dir, previous, reference, metadata)
    tokenizers = tuple(CLIPTokenizer.from_pretrained(model_dir / "sdxl" / directory, local_files_only=True)
                       for directory in ("tokenizer", "tokenizer_2"))
    plans = {}
    case_sources = {}
    for seed in SEEDS:
        curve_path = DOCS / f"k2-lock-curves/k2-{seed}.json"
        curve = read_json(curve_path)
        samples = tuple(exp.locate(methods=("k2",), seed=seed))
        exp.k2_jobs[seed] = samples
        for sample in samples:
            brief = sample.atlas.brief
            source = _k2_evidence(exp, sample, curve, tokenizers, settings)
            plan = matched_prompt_plan(brief, exp.options["cap_prompt"])
            if any(source["regions"][face][kind] != plan[kind][face]
                   for face in (*FACES, "global") for kind in ("positive", "negative")):
                raise ValueError(f"Task 30 plan is unequal to K2 for {sample.atlas.identifier}")
            tokens = matched_token_proof(tokenizers, plan)
            if any(item["over_capacity"] for item in tokens.values()):
                raise ValueError(f"Task 30 text would be truncated for {sample.atlas.identifier}")
            if plan["deduplicated"]:
                raise ValueError("DEV generation must use unmodified K2 prompt text")
            plans[brief["id"]] = {**plan, "tokens": tokens}
            case_sources[sample.atlas.identifier] = {
                **source, "curve_sha256": file_hash(curve_path), "baseline": paired[sample.atlas.identifier],
            }
    return {
        "protocol": "e02-matched-control-dev-v1", "method": METHOD, "seeds": list(SEEDS), "briefs": list(DEV),
        "task07_inputs_sha256": file_hash(reference_dir / "inputs.json"),
        "task15_controls_sha256": file_hash(previous / "baseline-inputs.json"),
        "task24_inputs_sha256": file_hash(exp.output / "inputs.json"),
        "task24_selection_sha256": file_hash(exp.output / "selection.json"),
        "settings": settings, "cap_prompt": exp.options["cap_prompt"], "models": models,
        "geometry": geometry, "lut_sha256": lut, "original_generation_source": protected,
        "implementation": {path.name: file_hash(path) for path in (
            Path(__file__), Path(__file__).parent / "methods/v3_matched_baseline.py",
        )}, "planned_text": plans, "case_sources": case_sources,
    }


class Experiment(K2Experiment):
    def __init__(self, root):
        super().__init__(root)
        if tuple(brief["id"] for brief in self.briefs) != DEV:
            raise ValueError("Task 30 generation is restricted to the ten DEV briefs")
        for name in ("inputs", "selection"):
            if read_json(self.output / f"{name}.json") != read_json(DOCS / f"k2-lock-{name}.json"):
                raise ValueError(f"The Task 24 archive differs from its reviewed {name}")
        self.k2_jobs = {}
        self.registration = _registration(self)
        self.registration_sha = stable_hash(self.registration)
        self.output = self.root / "outputs/e02/matched-baseline/runs" / self.registration_sha[:12]
        self.output.mkdir(parents=True, exist_ok=True)
        path = self.output / "inputs.json"
        if path.exists() and read_json(path) != self.registration:
            raise ValueError("The matched baseline input registration changed")
        if not path.exists():
            write_json(path, self.registration)

    def matched_jobs(self, seed):
        if seed not in SEEDS:
            raise ValueError("Task 30 generation is restricted to the two registered DEV seeds")
        for brief in self.briefs:
            target = self.output / METHOD / f"{brief['id']}-{seed}.png"
            yield _sample(SourceAtlas(METHOD, brief, seed, target, self.geometry), self.output)

    def cohort(self, seed):
        return grouped([*original_baselines(self, seed), *self.k2_jobs[seed], *self.matched_jobs(seed)])


def _registered_encoding(exp, brief, actual):
    plan = exp.registration["planned_text"][brief["id"]]
    if ({key: actual[key] for key in plan} != plan
            or any(actual[f"encoded_{key}"] != [plan[key][face] for face in ENCODED]
                   for key in ("positive", "negative"))):
        raise ValueError(f"Actual matched encoder input differs from registration for {brief['id']}")


def _validate_run(exp, job):
    if not _completed(job.atlas, exp.registration_sha):
        return False
    atlas = job.atlas
    record = read_json(atlas.metadata)
    _registered_encoding(exp, atlas.brief, record["matched_prompt"])
    source = exp.registration["case_sources"][atlas.identifier]
    if (record["details"] != source["baseline"]["sampling"]
            or record["k2_run_sha256"] != source["run_sha256"]
            or record["gpu"] != "NVIDIA GeForce RTX 3090"):
        raise ValueError(f"Matched baseline provenance changed for {atlas.identifier}")
    return True


def generate(exp, device):
    jobs = [job for seed in SEEDS for job in exp.matched_jobs(seed)]
    pending = [job for job in jobs if not _validate_run(exp, job)]
    if pending:
        hardware = torch.device(device)
        if hardware.type != "cuda" or not torch.cuda.is_available():
            raise ValueError("Use the registered CUDA device for the matched baseline")
        torch.cuda.set_device(hardware)
        if torch.cuda.get_device_name(hardware) != "NVIDIA GeForce RTX 3090":
            raise ValueError("The Task 30 DEV comparison uses the AutoDL RTX 3090")
        config = {**exp.registration["settings"], "matched_cap_prompt": exp.registration["cap_prompt"],
                  "matched_dedup": False}
        engine = MatchedRegionalFlat(exp.root / "cache/models", exp.geometry, config,
                                     device=hardware, lut_path=exp.lut)
        for job in pending:
            atlas = job.atlas
            torch.cuda.synchronize(hardware)
            torch.cuda.reset_peak_memory_stats(hardware)
            started = perf_counter()
            image = engine.generate(atlas.brief, atlas.seed, method=ORIGINAL).convert("RGB")
            torch.cuda.synchronize(hardware)
            seconds = perf_counter() - started
            peak = torch.cuda.max_memory_allocated(hardware) / 2**20
            source = exp.registration["case_sources"][atlas.identifier]
            _registered_encoding(exp, atlas.brief, engine.last_matched_prompt)
            if (engine.last_run != source["baseline"]["sampling"]
                    or image.size != tuple(source["baseline"]["sampling"]["atlas_size_px"])):
                raise ValueError(f"The matched control changed the registered flat sampler for {atlas.identifier}")
            atlas.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = atlas.path.with_suffix(f".{os.getpid()}.tmp.png")
            image.save(temporary)
            temporary.replace(atlas.path)
            write_json(atlas.metadata, {
                "method": METHOD, "brief_id": atlas.brief["id"], "seed": atlas.seed,
                "elapsed_seconds": seconds, "peak_memory_mib": peak, "gpu": torch.cuda.get_device_name(hardware),
                "raw_sha256": file_hash(atlas.path), "registration_sha256": exp.registration_sha,
                "k2_run_sha256": source["run_sha256"], "details": engine.last_run,
                "matched_prompt": engine.last_matched_prompt,
            })
            print(f"{METHOD} {atlas.identifier}: {seconds:.2f}s ({peak:.0f} MiB)", flush=True)
        del engine
        torch.cuda.empty_cache()
    measure(exp, jobs, device)


def prompt_proof(exp):
    pairs = {}
    for seed in SEEDS:
        for job in exp.matched_jobs(seed):
            if not _validate_run(exp, job):
                raise ValueError(f"Incomplete matched baseline: {job.atlas.identifier}")
            atlas = job.atlas
            record = read_json(atlas.metadata)
            source = exp.registration["case_sources"][atlas.identifier]
            encoded = {kind: dict(zip(ENCODED, record["matched_prompt"][f"encoded_{kind}"], strict=True))
                       for kind in ("positive", "negative")}
            faces = {}
            for face in FACES:
                label = "L" if face == "R" else face
                hashes = {
                    "k2": {kind: _text_hash(source["regions"][face][kind]) for kind in encoded},
                    "matched": {kind: _text_hash(encoded[kind][label]) for kind in encoded},
                }
                if hashes["k2"] != hashes["matched"] or hashes["matched"] != record["matched_prompt"]["text_sha256"][face]:
                    raise ValueError(f"Nonidentical text at {atlas.identifier}/{face}")
                faces[face] = hashes
            pairs[f"{seed}/{atlas.brief['id']}"] = {
                "faces": faces, "k2_run_sha256": source["run_sha256"],
                "matched_run_sha256": file_hash(atlas.metadata), "matched_raw_sha256": record["raw_sha256"],
            }
    return {
        "protocol": "e02-k2-matched-prompts-v1", "all_equal": True, "n_faces": len(pairs) * len(FACES),
        "n_strings": len(pairs) * len(FACES) * 2, "input_registration_sha256": exp.registration_sha,
        "source_notes": {
            "lateral": "R0 归档保存缓存及哈希。侧面文本通过冻结的 R0 区域编码入口重放并截取编码器入参，R 与 L 共用区域路由。",
            "caps": "顶底盖逐字使用 K2 运行归档的 joint_prompt，经逐盖 prompts 及两套 CLIP tokenizer 复核。",
            "pooled": "平面采样保留原 B2-regional 全局 pooled，逐区域更改交叉注意力输入。",
        },
        "pairs": pairs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all", choices=("paths", "generate", "collect", "all"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    if args.root is None:
        parser.error("--root must point to the AutoDL data disk")
    exp = Experiment(args.root)
    print(f"Task 30 DEV: {exp.output}", flush=True)
    if args.action in ("generate", "all"):
        generate(exp, args.device)
    if args.action in ("collect", "all"):
        from .e02_matched_gate import evaluate_matched
        from .e02_matched_report import package

        proof = prompt_proof(exp)
        groups = {seed: exp.cohort(seed) for seed in SEEDS}
        decision = evaluate_matched(exp, groups)
        package(exp, groups, decision, proof)
        print(f"Task 30 branch {decision['branch']}", flush=True)


if __name__ == "__main__":
    main()
