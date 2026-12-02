"""Join registered atlas evidence and augment the unchanged E02 score rows."""

import csv
from math import isclose
import os
from pathlib import Path
from statistics import fmean

import numpy as np
from skimage.color import rgb2lab

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02 import VARIANTS, score_input
from .e02_capfix_eval import cap_six
from .e02_ring_k1_diagnostic import measure_faces
from .e02_sources import SourceAtlas
from .e02_step2_k3_registration import ABLATIONS, BASELINES, FROZEN_BASELINES, STRESS_METHODS
from .e02_step2_phase0_baselines import _sample as phase0_sample
from .e02_uniform_ring_eval import _measured_texture
from .metrics import DEFAULT_THRESHOLDS, Evaluator
from .metrics.e02_physical import E02PhysicalEvaluator
from .methods.sdxl import prompt_for


def archived_baselines(exp):
    sources = read_json(exp.original.output / "baseline-sources.json")
    briefs = {brief["id"]: brief for brief in exp.test}
    expected = {(method, brief, seed) for method in FROZEN_BASELINES for brief in briefs for seed in exp.seeds}
    seen, jobs = set(), []
    for record in sources:
        key = record["method"], record["brief_id"], record["seed"]
        if key in seen or key not in expected:
            raise ValueError(f"Unregistered Phase 0 provenance slot: {key}")
        seen.add(key)
        method, brief, seed = key
        atlas = SourceAtlas(method, briefs[brief], seed, Path(record["raw_path"]), Path(record["geometry"]))
        job = phase0_sample(exp.original, atlas)
        identity = score_input(job)
        if (identity != {name: record[name] for name in identity}
                or file_hash(job.score) != record["score_sha256"]
                or file_hash(job.preflight) != record["preflight_sha256"]):
            raise ValueError(f"Reviewed Phase 0 atlas or metric evidence changed: {key}")
        jobs.append(job)
    if seen != expected:
        raise ValueError("Expected the 600 reviewed Phase 0 baseline atlases")
    return jobs


def cohorts(exp):
    yield "test", archived_baselines(exp)
    yield "dev", exp.slots("full", "dev")
    for method in ("full", "b2_regional_m", *ABLATIONS):
        yield "test", exp.slots(method, "test")
    for method in STRESS_METHODS:
        yield "stress", exp.slots(method, "stress")


def source_entry(job, cohort):
    atlas = job.atlas
    identity = score_input(job)
    score = read_json(job.score)
    if score["input"] != identity or set(score["variants"]) != set(VARIANTS):
        raise ValueError(f"Stale frozen score provenance for {atlas.method}/{atlas.identifier}")
    meta = read_json(atlas.metadata)
    archived = cohort == "test" and atlas.method in FROZEN_BASELINES
    if meta.get("raw_sha256", identity["atlas_sha256"] if archived else None) != identity["atlas_sha256"]:
        raise ValueError(f"Raw generation provenance differs for {atlas.identifier}")
    return {
        "method": atlas.method, "seed": atlas.seed, "brief_id": atlas.brief["id"], "cohort": cohort,
        "raw_path": str(atlas.path), "geometry": str(atlas.geometry), **identity,
        "score_sha256": file_hash(job.score), "preflight_sha256": file_hash(job.preflight), "gpu": meta.get("gpu"),
    }


def blind_sources(exp):
    from .e02_step2_k3_registration import BLINDED

    items = [source_entry(job, "test") for job in archived_baselines(exp) if job.atlas.method in BLINDED]
    items.extend(source_entry(job, "test") for method in BLINDED if method not in FROZEN_BASELINES
                 for job in exp.slots(method, "test"))
    items.extend(source_entry(job, "stress") for method in STRESS_METHODS for job in exp.slots(method, "stress"))
    if len(items) != 760:
        raise ValueError("The mixed TEST and stress review roster must have 760 atlases")
    return items


def _cap_bleed(physical, rgb, faces):
    """Use the legacy D2 pass definition on the frozen T/Btm-owned bleed subset."""
    lab = {face: rgb2lab(values.astype(np.float32) / 255) for face, values in faces.items()}
    sampled, valid, distance = physical._sample_bleed_lab(rgb, lab)
    caps = physical.bleed_refs["T"][0] | physical.bleed_refs["Btm"][0]
    if not caps.any():
        raise ValueError("Frozen geometry has no cap-owned external bleed samples")
    nonwhite = (sampled < DEFAULT_THRESHOLDS["bleed_white_rgb"]).any(axis=1)
    close = distance <= DEFAULT_THRESHOLDS["bleed_match_delta_e"]
    changed = distance >= DEFAULT_THRESHOLDS["bleed_change_delta_e"]
    return float(100 * (valid & nonwhite & close & changed)[caps].mean())


class Supplement:
    def __init__(self, exp, device):
        self.exp = exp
        self.device = device
        self.physical = {}
        self.clip = None

    def close(self):
        if self.clip is not None:
            self.clip.close()

    def values(self, job, cohort):
        atlas, cache = job.atlas, self.exp.output / "supplement" / cohort / job.atlas.method
        path = cache / (atlas.identifier + ".json")
        identity = {**score_input(job), "supplement_sha256": file_hash(Path(__file__))}
        if path.is_file():
            result = read_json(path)
            if result["input"] != identity:
                raise ValueError(f"Supplement cache source changed: {path}")
            return result["values"]
        geometry = atlas.geometry
        if geometry not in self.physical:
            self.physical[geometry] = E02PhysicalEvaluator(geometry, config=self.exp.metric_config["physical"])
        physical = self.physical[geometry]
        rgb = physical._native_atlas(atlas.path)
        faces = physical._physical_faces(rgb)
        folds = measure_faces(faces, physical.creases)
        original = read_json(job.score)["variants"]["preflight"]
        if not isclose(original["stripe_index"], folds["frozen_v1"], rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError("The supplement must reproduce the untouched stripe v1")
        values = _measured_texture(physical, faces)
        for fold in sorted({row["fold"] for row in folds["sides"]}):
            values[f"native_fold_{fold}_stripe_v1"] = fmean(
                row["frozen_v1_side"] for row in folds["sides"] if row["fold"] == fold
            )
        for face, fold, label in (("T", "F-T", "top"), ("Btm", "B-Btm", "bottom")):
            pair = [row for row in folds["sides"] if row["fold"] == fold]
            cap, = [row for row in pair if row["face"] == face]
            values[f"{label}_native_reference_energy_9_12"] = cap["reference_energy"]
            values[f"{label}_native_edge_energy_0_3"] = cap["near_energy"]
            values["front_top_stripe_index" if face == "T" else "back_bottom_stripe_index"] = fmean(
                row["frozen_v1_side"] for row in pair
            )
        if cohort == "test" and atlas.method in ("full", "a7"):
            values["cap_bleed_fill_pct"] = _cap_bleed(physical, rgb, faces)
        if cohort == "test" and atlas.method in ("full", "a3"):
            if self.clip is None:
                self.clip = Evaluator(geometry, self.exp.lut, device=self.device, learned=("clip",))
            # Both methods share the exact current geometry and frozen CLIP scorer.
            side_images = self.clip._upright_images(self.clip._crop_faces(rgb))[:4]
            side_prompts = [prompt_for(atlas.brief, face) for face in ("F", "B", "L", "R")]
            values["side_clip_score"] = self.clip.learned.clip_scores(side_images, side_prompts)[1]
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, {"input": identity, "values": values})
        return values


def _csv(path, rows):
    names = list(dict.fromkeys(key for row in rows for key in row))
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=names, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def assemble(exp, device, *, blind_flags=None):
    sources, rows, scope = [], [], set()
    supplement = Supplement(exp, device)
    try:
        for cohort, jobs in cohorts(exp):
            for job in jobs:
                entry = source_entry(job, cohort)
                key = (cohort, entry["method"], entry["brief_id"], entry["seed"])
                if key in scope:
                    raise ValueError(f"Duplicated analysis slot: {key}")
                scope.add(key)
                scores = read_json(job.score)["variants"]
                extras = supplement.values(job, cohort)
                for variant in VARIANTS:
                    base = scores[variant]
                    flags = None if blind_flags is None else blind_flags.get(key)
                    rows.append({
                        "cohort": cohort, "method": entry["method"], "seed": entry["seed"],
                        "brief_id": entry["brief_id"], "variant": variant, **base, **cap_six(base), **extras,
                        "blind_collage_flag": flags,
                        **{field: entry[field] for field in ("atlas_sha256", "score_sha256", "run_sha256", "gpu")},
                    })
                sources.append(entry)
    finally:
        supplement.close()
    expected = {
        *(( "test", method, brief["id"], seed) for method in ("full", *BASELINES, *ABLATIONS)
          for brief in exp.test for seed in exp.seeds),
        *(("dev", "full", brief["id"], seed) for brief in exp.dev for seed in exp.seeds),
        *(("stress", method, brief["id"], 7777) for method in STRESS_METHODS for brief in exp.stress),
    }
    if scope != expected or len(rows) != 4940:
        raise ValueError("Step 2 requires exactly 2470 registered atlases and 4940 result rows")
    path = exp.output / "results-step2.csv"
    _csv(path, rows)
    write_json(exp.output / "atlas-inventory.json", sources)
    write_json(exp.output / "results-identity.json", {"rows": len(rows), "atlases": len(sources),
               "inventory_sha256": stable_hash(sources), "csv_sha256": file_hash(path)})
    return rows, sources


def hardware_evidence(rows):
    evidence = {}
    for method in ("full", "b2_regional", "a2"):
        values = [row for row in rows if row["cohort"] == "test" and row["method"] == method
                  and row["variant"] == "preflight" and row["gpu"] == "NVIDIA GeForce RTX 3090"]
        if len(values) < 20:
            raise ValueError(f"Task 26 requires at least 20 TEST boxes measured on the 3090: {method}")
        evidence[method] = {"n_cases": len(values), "mean_seconds": fmean(row["elapsed_seconds"] for row in values),
                            "max_seconds": max(row["elapsed_seconds"] for row in values),
                            "max_peak_mib": max(row["peak_memory_mib"] for row in values)}
    return {"3090": evidence, "5090_available": False, "cross_hardware_comparison": "unavailable"}
