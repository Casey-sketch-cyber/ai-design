"""Bind the Task 34 amendment, frozen K3, and immutable Phase 0 inputs."""

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import yaml

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_cap_route import CONFIG as K3_CONFIG, Experiment as DevArchive
from .e02_step2_phase0 import (
    PREREGISTERED, SEEDS, SETS, TEST_IDS, Experiment as Phase0,
)
from .e02_sources import SourceAtlas
from .e02_uniform_ring_full import _sample
from .methods.v3_step2_prompt import step2_k1_negative_settings


CONFIG = Path("code/configs/E02_step2_k3.yaml")
PROTOCOL = "e02-step2-k3-v1"
DOCS = Path("docs/experiments/E02")
AMENDMENT = Path("docs/STEP2_PREREG_K3.md")
BLIND_CONFIG = Path("docs/STEP2_BLIND_FOLDS.md")
QWEN_ERRATUM = Path("docs/STEP2_QWEN_SERIALIZATION_ERRATUM.md")
HERE = Path("code/dielinediff")
K3_COMMIT = "8f752f94d107a109872b5391d8dd34b76f704cf7"
METRICS_COMMIT = "33fe37229119c47f7aafdb0b5ee5f3116a2a57d1"
PHASE0_COMMIT = "7d7d727270cc2989e02279821bbb4c946c700b4c"
DEV_IDS = tuple(f"E01-{i:03d}" for i in range(1, 11))
STRESS_IDS = tuple(f"S2-{i:03d}" for i in range(1, 11))
STRESS_SEED = 7777
STRESS_BRIEFS = Path("data/briefs/S2_stress_briefs.jsonl")
FROZEN_BASELINES = ("b2", "b2_post", "b2_regional", "b3", "b4")
BASELINES = (*FROZEN_BASELINES, "b2_regional_m")
ABLATIONS = tuple(f"a{i}" for i in range(1, 14))
STRESS_METHODS = ("full", "b2_regional", "b2_regional_m", "b2_post")
PRIMARY = ("b2_regional", "b2_post", "b2_regional_m")
BLINDED = ("full", "b2_regional", "b2_regional_m", "b2_post", "a9", "a12")
REGISTERED_FILES = (
    CONFIG, AMENDMENT, BLIND_CONFIG, Path("docs/STEP2_K3_STATS_PREREG.md"), Path("docs/VISUAL_RUBRIC.md"), K3_CONFIG, STRESS_BRIEFS, *PREREGISTERED,
    Path("code/scripts/run_E02_step2.sh"), HERE / "e02_step2_k3.py", HERE / "e02_step2_k3_registration.py",
    HERE / "e02_step2_k3_generation.py", HERE / "e02_step2_k3_metrics.py",
    HERE / "e02_step2_k3_blind.py", HERE / "e02_step2_k3_qwen.py", HERE / "analysis/step2_k3_stats.py",
    HERE / "methods/v3_step2_caps.py", HERE / "methods/v3_step2_ring.py",
)


def _git(*args, decode=True):
    return subprocess.check_output(["git", *args], text=decode)


def _config():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    scope, full, blind = (config[key] for key in ("scope", "full", "blind"))
    if (config["protocol"] != PROTOCOL or config["phase0_commit"] != PHASE0_COMMIT
            or config["metrics_commit"] != METRICS_COMMIT
            or full["name"] != "k3" or full["cap_route"] != "s3a" or full["implementation_commit"] != K3_COMMIT
            or full["recipe_yaml_sha256"] != file_hash(K3_CONFIG) or full["ring"] != [1280, 1024]
            or scope != {"dev": [DEV_IDS[0], DEV_IDS[-1]], "test": [TEST_IDS[0], TEST_IDS[-1]],
                         "e01_seeds": list(SEEDS), "stress": STRESS_BRIEFS.as_posix(),
                         "stress_seed": STRESS_SEED, "stress_methods": list(STRESS_METHODS)}
            or config["ablations"] != list(ABLATIONS) or config["primary_comparisons"] != list(PRIMARY)
            or config["stripe_comparisons"] != list(BASELINES)
            or config["holm"] != {"primary": 12, "original": 9, "clip_guard": 3}
            or blind["methods"] != list(BLINDED) or blind["folds"] != ["F-T", "B-Btm"]
            or blind["half_width_mm"] != 15 or blind["model"] != "Qwen/Qwen2.5-VL-7B-Instruct"
            or blind["do_sample"] is not False or blind["temperature"] != 0 or blind["top_p"] != 1
            or blind["max_new_tokens"] != 256 or blind["release"] != "step2-blind-v1"):
        raise ValueError("Use the exact registered Task 34 design")
    return config


def preregistration():
    revision = _git("log", "-1", "--diff-filter=A", "--format=%H", "--", AMENDMENT.as_posix()).strip()
    if not revision:
        raise ValueError("Commit the complete K3 amendment before Step 2 generation")
    correction, repairable = _qwen_serialization_erratum(revision)
    files = {}
    for path in REGISTERED_FILES:
        name = path.as_posix()
        original = _git("show", f"{revision}:{name}", decode=False)
        active = path.read_bytes()
        if original != active:
            if path not in repairable or _git("show", f"{correction}:{name}", decode=False) != active:
                raise ValueError(f"File differs from the K3 preregistration: {path}")
        files[name] = sha256(original).hexdigest()
    subprocess.run(["git", "merge-base", "--is-ancestor", K3_COMMIT, revision], check=True)
    subprocess.run(["git", "merge-base", "--is-ancestor", PHASE0_COMMIT, revision], check=True)
    return {"commit": revision, "committed_at": _git("show", "-s", "--format=%cI", revision).strip(),
            "files": files}


def _qwen_serialization_erratum(preregistered):
    """Permit the one audited receipt parser correction without altering the original commitment."""
    if not QWEN_ERRATUM.is_file():
        return None, set()
    correction = _git("log", "-1", "--diff-filter=A", "--format=%H", "--", QWEN_ERRATUM.as_posix()).strip()
    if not correction or correction == preregistered:
        raise ValueError("The Qwen formatting erratum must be a separate committed correction")
    subprocess.run(["git", "merge-base", "--is-ancestor", preregistered, correction], check=True)
    changes = {Path(path) for path in _git("diff-tree", "--no-commit-id", "--name-only", "-r", correction).splitlines()}
    repairable = {HERE / "e02_step2_k3_qwen.py", HERE / "e02_step2_k3_registration.py"}
    allowed = {*repairable, QWEN_ERRATUM, Path("code/tests/test_e02_step2_k3_qwen.py")}
    if not {*repairable, QWEN_ERRATUM} <= changes <= allowed:
        raise ValueError("The Qwen serialization correction may only affect receipt parsing and its registration")
    if _git("show", f"{correction}:{QWEN_ERRATUM.as_posix()}", decode=False) != QWEN_ERRATUM.read_bytes():
        raise ValueError("The committed Qwen serialization erratum changed")
    return correction, repairable


class Experiment:
    def __init__(self, root, *, registered=True):
        self.root = Path(root).resolve()
        self.config = _config()
        self.original = Phase0(self.root)
        self.dev_archive = DevArchive(self.root)
        self.legacy, self.geometry, self.lut = self.original.legacy, self.original.geometry, self.original.lut
        self.metric_config, self.dino_model = self.original.metric_config, self.original.dino_model
        self.engine_config = self.dev_archive.engine_config
        self.k2 = self.dev_archive.k2
        self.seeds = SEEDS
        briefs = self.dev_archive.all_briefs
        if tuple(brief["id"] for brief in briefs) != (*DEV_IDS, *TEST_IDS):
            raise ValueError("The Step 2 DEV/TEST brief ordering changed")
        self.dev, self.test = tuple(briefs[:10]), self.original.briefs
        self.stress = tuple(json.loads(line) for line in STRESS_BRIEFS.read_text(encoding="utf-8").splitlines()
                            if line.strip())
        required = ("id", "category", "region_style", "main_color", "product_name_zh",
                    "front_prompt", "side_prompt", "top_prompt")
        if (tuple(brief["id"] for brief in self.stress) != STRESS_IDS
                or any(any(not brief.get(field) for field in required) or type(brief.get("continuous")) is not bool
                       for brief in self.stress)):
            raise ValueError("The registered ten stress briefs changed")
        self.k3_hash = stable_hash({"engine_config": self.engine_config, "candidate": {**self.k2, "cap_route": "s3a"}})
        if self.k3_hash != self.config["full"]["full_configuration_sha256"]:
            raise ValueError("Resolved K3 configuration changed from the registered original")
        phase0 = read_json(DOCS / "step2-phase0-proof.json")
        if (phase0["run_id"] != self.original.output.name or phase0["metrics_commit"] != METRICS_COMMIT
                or phase0["preregistration"]["commit"] != PHASE0_COMMIT):
            raise ValueError("The reviewed Phase 0 scope changed")
        for file, digest in phase0["input_sha256"].items():
            if file_hash(self.original.output / file) != digest:
                raise ValueError(f"Phase 0 provenance changed: {file}")
        self.amendment = preregistration() if registered else None
        if registered:
            evidence = {"config": self.config, "amendment": self.amendment, "k3_config_sha256": self.k3_hash,
                        "phase0_proof_sha256": file_hash(DOCS / "step2-phase0-proof.json"),
                        "k3_dev_registration_sha256": file_hash(self.dev_archive.output / "candidate-registration.json")}
            if read_json(self.dev_archive.output / "candidate-registration.json")["commit"] != K3_COMMIT:
                raise ValueError("The DEV K3 archive is not the promoted S3a")
            self.output = self.root / "outputs/e02/step2/k3/runs" / stable_hash(evidence)[:12]
            self.output.mkdir(parents=True, exist_ok=True)
            baseline = self.output / "inputs.json"
            if baseline.is_file() and read_json(baseline) != evidence:
                raise ValueError("An existing Step 2 run is bound to different inputs")
            if not baseline.is_file():
                write_json(baseline, evidence)

    def slots(self, method, cohort):
        if cohort == "dev":
            if method != "full":
                raise ValueError("Only Full is run on DEV")
            briefs, seeds = self.dev, SEEDS
        elif cohort == "test":
            if method not in ("full", *BASELINES, *ABLATIONS):
                raise ValueError(f"Unknown TEST method {method}")
            briefs, seeds = self.test, SEEDS
        elif cohort == "stress" and method in STRESS_METHODS:
            briefs, seeds = self.stress, (STRESS_SEED,)
        else:
            raise ValueError(f"Unknown cohort/method {cohort}/{method}")
        output = self.output / cohort
        geometry = self.legacy if method == "b2_post" else self.geometry
        return tuple(_sample(SourceAtlas(method, brief, seed, output / method / f"{brief['id']}-{seed}.png", geometry),
                             output) for seed in seeds for brief in briefs)

    def start(self, cohort, atlas):
        if cohort == "dev":
            return
        if atlas.method == "full" and cohort == "test":
            receipt = self.output / "first-full-test.json"
        else:
            receipt = self.output / f"first-{cohort}-{atlas.method}.json"
        if receipt.is_file():
            proof = read_json(receipt)
            if (proof["preregistration_commit"] != self.amendment["commit"]
                    or proof["inputs_sha256"] != file_hash(self.output / "inputs.json")):
                raise ValueError(f"Preregistration evidence changed for {receipt.name}")
            return
        now = datetime.now(timezone.utc)
        if now <= datetime.fromisoformat(self.amendment["committed_at"]):
            raise ValueError("Generation must follow the registered amendment")
        write_json(receipt, {"first_slot": f"{atlas.method}/{atlas.identifier}", "started_at": now.isoformat(),
                             "preregistration_commit": self.amendment["commit"],
                             "inputs_sha256": file_hash(self.output / "inputs.json")})

    def dedup_plan(self, briefs):
        settings = self.engine_config["panel_fix"]["cap_prompt"]
        return {brief["id"]: list(step2_k1_negative_settings(brief, settings)[1]) for brief in briefs}
