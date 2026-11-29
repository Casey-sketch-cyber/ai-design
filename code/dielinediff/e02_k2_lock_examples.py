"""Publish the exact Task 24 lid comparisons without resampling the caps."""

import numpy as np
from PIL import Image
from skimage.color import deltaE_ciede2000, rgb2lab

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_capgeom_eval import _cohort
from .e02_joint_cap_examples import _lid_plate
from .e02_uniform_ring_examples import _evidence


METHOD_LABELS = {"j0": "J0", "k2": "K2", "k5_w3": "K5 w=3", "k5_w5": "K5 w=5"}
FOCUS = "E01-004"


def publish_examples(experiment, groups):
    folder = experiment.output / "examples"
    file = experiment.geometry / "topology.json"
    topology = read_json(file)
    geom = file_hash(file)
    rects = {face: tuple(topology["faces"][face]["rect"]) for face in ("T", "Btm")}
    compare, validation = {}, {}
    for seed, collection in groups.items():
        names = tuple(method for method in METHOD_LABELS if method in collection)
        paired = {method: _cohort(collection[method], seed=seed) for method in names}
        jobs = [paired[method][FOCUS][0] for method in names]
        dest = folder / f"seed-{seed}"
        dest.mkdir(parents=True, exist_ok=True)
        name = dest / f"{FOCUS}-comparison.png"
        labels = [METHOD_LABELS[method] for method in names]
        _lid_plate(name, jobs, labels, rects)
        compare[str(seed)] = {"file": name.relative_to(folder).as_posix(), "sha256": file_hash(name),
                              "methods": names, "sources": [_evidence(job, geom) for job in jobs]}
        if seed != 1234:
            continue
        for method in (name for name in names if name != "j0"):
            directory = dest / method
            directory.mkdir(exist_ok=True)
            records = {}
            for brief, (job, _) in paired[method].items():
                target = directory / f"{brief}-lids.png"
                _lid_plate(target, [job], [METHOD_LABELS[method]], rects)
                records[brief] = {"file": target.relative_to(folder).as_posix(), "sha256": file_hash(target),
                                  "source": _evidence(job, geom)}
            validation[method] = records
    write_json(folder / "manifest.json", {"geometry_sha256": geom, "native_rectangles": rects,
                                         "comparisons": compare, "validation_lids": validation})


def compare_focus_edge(experiment, groups, sealed_review):
    """Measure both sides of the historical E01-004 edge after the blind review."""
    seed = 42
    face = "Btm"
    x, top, bottom = 47, 24, 78
    topology = read_json(experiment.geometry / "topology.json")
    rect = tuple(topology["faces"][face]["rect"])
    findings = {}
    for method in METHOD_LABELS:
        job, _ = _cohort(groups[method], seed=seed)[FOCUS]
        item = next(row for row in sealed_review["faces"].values() if (
            row["method"], row["seed"], row["brief_id"], row["face"],
        ) == (method, seed, FOCUS, face))
        digest = file_hash(job.atlas.path)
        if item["raw_sha256"] != digest:
            raise ValueError("The matched E01-004 ROI must come from the rated native atlas")
        with Image.open(job.atlas.path) as image:
            lab = rgb2lab(np.asarray(image.crop(rect).convert("RGB")))[top:bottom]

        def sides(column):
            return lab[:, column - 2:column].mean(axis=1), lab[:, column:column + 2].mean(axis=1)

        left, right = sides(x)
        differences = deltaE_ciede2000(left, right)
        scan = {column: float(np.median(deltaE_ciede2000(*sides(column)))) for column in range(36, 61)}
        peak = max(scan, key=scan.get)
        findings[method] = {
            "edge_x": x, "span_y": [top, bottom - 1], "raw_sha256": digest,
            "anonymous_id": item["anonymous_id"], "delta_e00_median": float(np.median(differences)),
            "delta_e00_mean": float(differences.mean()),
            "signed_mean_delta_Lstar": float((right[:, 0] - left[:, 0]).mean()),
            "nearby_search_x": [36, 60], "peak_x": peak, "peak_median_delta_e00": scan[peak],
            **{key: item[key] for key in ("collage", "ghosting", "mirror_repeat", "notes")},
        }
    write_json(experiment.output / "E01-004-edge.json", findings)
