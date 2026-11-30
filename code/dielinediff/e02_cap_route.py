"""Task 33: the registered two-seed DEV cap-routing experiment."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

import yaml

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import grouped
from .e02_cap_energy_sources import EnergySample, initial_paths, original_baselines
from .e02_cap_seam import DEV, MATCHED, SEEDS, Experiment as SeamExperiment, _variant
from .e02_capfix_ring import METHODS_DIR
from .e02_captexture import DOCS
from .e02_k2_lock_blind import _native_image
from .e02_k2_lock_workflow import fold_request
from .e02_sources import SourceAtlas
from .e02_uniform_ring_full import _sample

CONFIG = Path("code/configs/E02_cap_route.yaml")
PROTOCOL = "e02-cap-route-dev-v1"
CANDIDATES = ("s3a", "s3b")
DIAGNOSTIC = ("k2_s10", "k2_s1b")
DIAGNOSTIC_SEED = 42
IMPLEMENTATION = ("v3_cap_route.py", "v3_cap_route_diagnostic.py", "v3_cap_seam_prompts.py",
                  "v3_cap_seam_direction.py")
NATIVE_RECEIPTS = "cap-route-native-fold-reviews.json"
BLIND_RECEIPT = "cap-route-blind-receipt.json"
DECISION = "cap-route-decision.json"


def registration():
    value = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    expected = {
        "protocol": PROTOCOL, "briefs": list(DEV), "seeds": list(SEEDS),
        "candidates": {"s3a": "wordwise_v2", "s3b": "k2_legacy"},
        "diagnostic": {"seed": DIAGNOSTIC_SEED,
                       "recipes": {"k2_s10": "wordwise_v1_only", "k2_s1b": "edge_local_target_and_ramp_only"}},
        "margin": {"band_mm": 5.0, "threshold": 0.15},
        "blank_margin": {"prompt": "border_tone", "guidance_gamma": 0.0},
        "regular_margin": {"prompt": "k2", "guidance_gamma": 0.4, "reference_mm": [9.0, 12.0],
                           "hard_protection_mm": 3.0},
        "selection_priority": list(CANDIDATES),
        "acceptance": {"stripe": {42: 1.2528, 1234: 1.3832}, "cap_delta_e": {42: 4.3, 1234: 5.4},
                       "bleed_drop_pp": 1.0, "near_energy_fraction": 0.9},
    }
    if value != expected:
        raise ValueError("Task 33 requires its exact registered DEV methods and protection thresholds")
    return value


class Experiment(SeamExperiment):
    def __init__(self, root):
        super().__init__(root)
        self.route = registration()
        self.task32_inputs_sha256 = file_hash(self.output / "inputs.json")
        acceptance = {key: value for key, value in self.seam["acceptance"].items() if key != "lpips_tie"}
        if self.route["acceptance"] != acceptance or self.route["margin"] != self.seam["margin"]:
            raise ValueError("Task 33 must retain the Task 32 DEV thresholds")
        self.engine_config = {**self.engine_config, "cap_route": self.route, "cap_seam": self.seam}
        inputs = {
            "registration": self.route, "configuration_sha256": file_hash(CONFIG),
            "task32_inputs_sha256": self.task32_inputs_sha256,
            "implementation_sha256": {name: file_hash(METHODS_DIR / name) for name in IMPLEMENTATION},
        }
        inputs = json.loads(json.dumps(inputs))
        self.output = self.root / "outputs/e02/cap-route/runs" / stable_hash(inputs)[:12]
        self.output.mkdir(parents=True, exist_ok=True)
        path = self.output / "inputs.json"
        if path.is_file() and stable_hash(read_json(path)) != stable_hash(inputs):
            raise ValueError("Existing Task 33 archive differs from the registered inputs")
        if not path.is_file():
            write_json(path, inputs)
        self.samples = self.route_samples

    def route_samples(self, *, methods, seed=42):
        if seed not in SEEDS:
            raise ValueError("Task 33 is restricted to the two DEV seeds")
        for method in methods:
            if method in ("j0", "k2", MATCHED):
                yield from self.cap_seam_samples(methods=(method,), seed=seed)
            elif method in CANDIDATES or (method in DIAGNOSTIC and seed == DIAGNOSTIC_SEED):
                run = self.graphics(seed)
                for brief in self.briefs:
                    atlas = SourceAtlas(method, brief, seed, run / method / f"{brief['id']}-{seed}.png", self.geometry)
                    job = _sample(atlas, run)
                    yield EnergySample(atlas, job.score, job.preflight)
            else:
                raise ValueError(f"Unregistered Task 33 recipe {method!r} at seed {seed}")

    def diagnostic_cohort(self):
        return grouped(list(self.samples(methods=("k2", *DIAGNOSTIC), seed=DIAGNOSTIC_SEED)))

    def cohort(self, seed):
        return grouped([*original_baselines(self, seed),
                        *self.samples(methods=("j0", "k2", MATCHED, *CANDIDATES), seed=seed)])


def _freeze_implementation(experiment):
    method = METHODS_DIR / IMPLEMENTATION[0]
    revision = subprocess.check_output(
        ["git", "log", "-1", "--diff-filter=A", "--format=%H", "--", str(method)], text=True,
    ).strip()
    if not revision:
        raise ValueError("Commit the complete Task 33 methods and protocol before first generation")
    paths = (CONFIG, Path("code/dielinediff/e02_cap_route.py"),
             Path("code/dielinediff/e02_cap_seam_eval.py"), Path("code/dielinediff/e02_cap_seam_review.py"),
             Path("code/scripts/run_E02_cap_route.sh"), *(METHODS_DIR / name for name in IMPLEMENTATION))
    hashes = {}
    for path in paths:
        committed = subprocess.check_output(["git", "show", f"{revision}:{path}"])
        if committed != path.read_bytes():
            raise ValueError(f"Task 33 implementation changed since preregistration: {path}")
        hashes[str(path)] = file_hash(path)
    frozen = {"protocol": PROTOCOL, "commit": revision, "implementation_sha256": hashes,
              "inputs_sha256": file_hash(experiment.output / "inputs.json"),
              "candidates": list(CANDIDATES), "diagnostics": list(DIAGNOSTIC)}
    marker = experiment.output / "candidate-registration.json"
    if marker.is_file() and read_json(marker) != frozen:
        raise ValueError("Do not revise the one-shot registration")
    if not marker.is_file():
        write_json(marker, frozen)


def _engine(experiment, device):
    from .methods.v3_cap_route import CapRouteEngine

    return CapRouteEngine(experiment.root / "cache/models", experiment.geometry, experiment.engine_config,
                          device=device, lut_path=experiment.lut)


def _verify_sources(experiment, methods, seed):
    ref = {job.atlas.identifier: job for job in experiment.samples(methods=("k2",), seed=seed)}
    geometry = read_json(experiment.geometry / "topology.json")
    proof = {}
    for job in experiment.samples(methods=methods, seed=seed):
        atlas = job.atlas
        if not job.validate_generation():
            raise ValueError(f"Invalid Task 33 atlas or its saved initials: {atlas.method}/{atlas.identifier}")
        control = ref[atlas.identifier].atlas
        metadata, k2 = read_json(atlas.metadata), read_json(control.metadata)
        if metadata["ring"] != k2["ring"]:
            raise ValueError(f"The frozen R0 binding changed: {atlas.method}/{atlas.identifier}")
        initials, originals = initial_paths(atlas), initial_paths(control)
        routes = metadata["details"]["cap_route_prompts"]
        caps = {}
        for face in ("T", "Btm"):
            initial_hash = file_hash(initials[face])
            if initial_hash != file_hash(originals[face]):
                raise ValueError(f"The K2 harmonic initial changed: {atlas.method}/{atlas.identifier}/{face}")
            rect = geometry["faces"][face]["rect"]
            actual = _native_image(atlas.path, rect).tobytes()
            reference = _native_image(control.path, rect).tobytes()
            exact_k2 = actual == reference
            route = routes[face]
            same_path = atlas.method in CANDIDATES and not route["gate_applied"]
            if same_path and not exact_k2:
                raise ValueError(f"A regular-margin cap differs in pixels from K2: {atlas.method}/{atlas.identifier}/{face}")
            caps[face] = {"initial_sha256": initial_hash, "rgb_sha256": sha256(actual).hexdigest(),
                          "k2_rgb_sha256": sha256(reference).hexdigest(), "rgb_equal_k2": exact_k2,
                          "route": route}
        proof[f"{atlas.method}/{atlas.identifier}"] = {
            "raw_sha256": file_hash(atlas.path), "k2_raw_sha256": file_hash(control.path),
            "run_sha256": file_hash(atlas.metadata), "ring_sha256": metadata["ring"]["cache_sha256"],
            "caps": caps,
        }
    return proof


def generate(experiment, device, *, diagnostics):
    _freeze_implementation(experiment)
    plan = [(method, DIAGNOSTIC_SEED) for method in DIAGNOSTIC] if diagnostics else [
        (method, seed) for method in CANDIDATES for seed in SEEDS
    ]
    proof = {}
    for method, seed in plan:
        recipe = {**experiment.k2, "cap_route": method}
        _variant(experiment, method, recipe, device, seed=seed, engine_factory=_engine, files=IMPLEMENTATION)
        proof.update(_verify_sources(experiment, (method,), seed))
        if not diagnostics:
            group = grouped([*original_baselines(experiment, seed), *experiment.samples(methods=(method,), seed=seed)])
            folder = fold_request(experiment, group, method, seed)
            print(f"Task 33 native-fold request: {folder}", flush=True)
    kind = "diagnostic" if diagnostics else "candidate"
    write_json(experiment.output / f"{kind}-source-proof.json", proof)
    print(f"Task 33 {kind} scored: {len(proof)} cases", flush=True)


def _read_optional(path):
    return read_json(path) if path.is_file() else None


def _receipts(experiment, groups):
    accepted = _read_optional(DOCS / NATIVE_RECEIPTS) or {}
    reviews = {method: {} for method in CANDIDATES}
    for method in CANDIDATES:
        for seed in SEEDS:
            folder = fold_request(experiment, groups[seed], method, seed)
            record = _read_optional(folder / "review.json") or accepted.get(method, {}).get(str(seed))
            if record is not None:
                reviews[method][str(seed)] = record
            else:
                print(f"Awaiting original-pixel five-fold review at {folder}", flush=True)
    return reviews


def _seam_rows(experiment, diagnostic, groups, device):
    from .e02_cap_seam_eval import seam_lpips

    cohorts = {seed: dict(items) for seed, items in groups.items()}
    cohorts[DIAGNOSTIC_SEED].update({method: diagnostic[method] for method in DIAGNOSTIC})
    scope = {
        f"{seed}/{method}/{job.atlas.identifier}": file_hash(job.score)
        for seed, entries in cohorts.items() for method, jobs in entries.items() for job, _ in jobs
    }
    registration = {"sources_sha256": stable_hash(scope), "device": device,
                    "evaluator_sha256": file_hash(Path(__file__).with_name("e02_cap_seam_eval.py"))}
    path = experiment.output / "individual-seam-lpips.json"
    cached = _read_optional(path)
    if cached is not None and cached["registration"] == registration:
        return cached["rows"]
    rows = seam_lpips(cohorts, device=device, protocol=PROTOCOL)
    if len(rows) != len(scope) * 12:
        raise ValueError("Task 33 requires twelve LPIPS scores for each bound atlas")
    write_json(path, {"registration": registration, "rows": rows})
    return rows


def collect(experiment, device, *, reviews_only=False):
    from .e02_cap_seam_eval import evaluate
    from .e02_cap_seam_review import ROUTE_BLIND_PROTOCOL, export_blind

    groups = {seed: experiment.cohort(seed) for seed in SEEDS}
    public, request = export_blind(experiment, groups, protocol=ROUTE_BLIND_PROTOCOL)
    print(f"Task 33 blind request: {public} ({len(request['images'])} anonymous caps)", flush=True)
    reviews = _receipts(experiment, groups)
    if reviews_only:
        return
    manifest = read_json(public.parent / "private" / "manifest.json")
    receipt_path = public.parent / "receipt.json"
    receipt = _read_optional(receipt_path)
    if receipt is None:
        archived = _read_optional(DOCS / BLIND_RECEIPT)
        if archived and archived.get("manifest_sha256") == request["manifest_sha256"]:
            receipt = archived
    decision = evaluate(experiment, groups, blind_manifest=manifest, blind_receipt=receipt,
                        native_reviews=reviews, protocol=PROTOCOL)
    if not decision["complete"]:
        write_json(experiment.output / "cap-route-preview.json", decision)
        print(f"Task 33 requires the sealed mixed cap receipt and all fold reviews at {receipt_path}", flush=True)
        return
    from .e02_cap_route_report import package

    diagnostic = experiment.diagnostic_cohort()
    rows = _seam_rows(experiment, diagnostic, groups, device)
    package(experiment, decision, diagnostic, groups, rows)
    for name, value in ((DECISION, decision), (NATIVE_RECEIPTS, reviews), (BLIND_RECEIPT, receipt)):
        write_json(experiment.output / name, value)
        write_json(DOCS / name, value)
    print(f"Task 33 selected {decision['selected'] or 'no candidate'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all",
                        choices=("paths", "candidates", "diagnose", "reviews", "collect", "all"))
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT"))
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    if args.root is None:
        parser.error("--root must refer to the AutoDL data disk")
    experiment = Experiment(args.root)
    print(f"Task 33 DEV: {experiment.output}", flush=True)
    if args.action in ("candidates", "all"):
        generate(experiment, args.device, diagnostics=False)
    if args.action in ("reviews", "all"):
        collect(experiment, args.device, reviews_only=True)
    if args.action in ("diagnose", "all"):
        generate(experiment, args.device, diagnostics=True)
    if args.action in ("collect", "all"):
        collect(experiment, args.device)


if __name__ == "__main__":
    main()
