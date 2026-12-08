"""Export the ten registered seed-42 original-pixel K4 comparison boards."""

import numpy as np

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02_ring_k1_visual import _atlas_rgb
from .e02_ring_ladder_generation import REFERENCE
from .e02_ring_ladder_visual import _board, _bound_source, _fold_specs
from .e02_route_b2_screen import _low_valley_spec
from .e02_unifold_v2_mechanism import _atlas_measurement, _fixed_valleys, _physical_inside
from .metrics.physical import PhysicalEvaluator


OUTLIERS = ("E01-023", "E01-025", "E01-031", "E01-039")


def export_review(archive, c1a, batch, directory):
    """Rank the remaining C1a cases before opening any candidate atlas."""
    evaluator = PhysicalEvaluator(archive.geometry, learned=False)
    topology = evaluator.native_topology
    chart = topology["image"]
    size = (chart["width"], chart["height"])
    brief_ids = tuple(brief["id"] for brief in archive.test)
    inventory = {
        (row["method"], row["brief_id"]): row for row in read_json(archive.output / "atlas-inventory.json")
        if row["cohort"] == "test" and int(row["seed"]) == 42 and row["method"] in ("full", REFERENCE)
    }
    jobs = {job.atlas.brief["id"]: job for job in batch.jobs if job.atlas.seed == 42}
    if set(jobs) != set(brief_ids):
        raise ValueError("K4 boards require all forty registered seed-42 atlases")
    scores, valleys = {}, {}
    for brief in brief_ids:
        path, digest = _bound_source(c1a / f"{brief}-42.png")
        if file_hash(path) != digest:
            raise ValueError(f"The archived C1a atlas changed: {brief}")
        fields, _ = _atlas_measurement(evaluator, path)
        valleys[brief] = _fixed_valleys(fields)["F", 0][0]
        physical = evaluator._physical_faces(evaluator._native_atlas(path))
        inside_rgb = np.concatenate([
            physical[face][_physical_inside(face, physical[face].shape[:2])]
            for face in ("F", "B", "L", "R")
        ])
        sigmas = np.concatenate([sigma[inside] for sigma, inside, _ in fields.values()])
        scores[brief] = {
            "light_pixel_share": float((inside_rgb.min(axis=1) >= 217).mean()),
            "texture_p25_sigma": float(np.quantile(sigmas, 0.25)),
        }
    selected = dict.fromkeys(OUTLIERS, "historical_high_v1")
    for criterion, role in (("light_pixel_share", "light_or_blank"), ("texture_p25_sigma", "dense_texture")):
        ranked = sorted((brief for brief in brief_ids if brief not in selected),
                        key=lambda brief: (-scores[brief][criterion], brief))
        selected.update(dict.fromkeys(ranked[:3], role))
    roles = {
        "full": {"label": "K3"},
        "c1a": {"label": "C1a"},
        batch.recipe.name: {"label": f"K4 proposal ({batch.recipe.name})"},
        REFERENCE: {"label": "B2-regional-M"},
    }
    directory.mkdir(parents=True, exist_ok=True)
    cases = []
    for brief, role in selected.items():
        sources = {
            "full": _bound_source(inventory["full", brief]),
            "c1a": _bound_source(c1a / f"{brief}-42.png"),
            batch.recipe.name: _bound_source(jobs[brief].atlas.path),
            REFERENCE: _bound_source(inventory[REFERENCE, brief]),
        }
        images = {method: _atlas_rgb(path, digest, size) for method, (path, digest) in sources.items()}
        specs = {**_fold_specs(topology), "F interior valley": _low_valley_spec(topology, valleys[brief])}
        filename = f"{brief}-42.png"
        overview = f"{brief}-42-atlases.png"
        title = f"{brief} / seed 42 / native atlas pixels 1:1"
        board = _board(directory / filename, title, images, roles, specs)
        whole = _board(directory / overview, title, images, roles, {
            "Full print atlas": {"atlas_rect": [0, 0, *size], "rotate_ccw_90": False},
        })
        cases.append({"brief_id": brief, "seed": 42, "reason": role, "file": filename, **scores[brief],
                      "sources": {method: digest for method, (_, digest) in sources.items()},
                      "crops": specs, **board, "overview": {"file": overview, **whole}})
    result = {"status": "pending_claude", "cases": cases, "candidate": batch.recipe.name, "native_scale": 1}
    write_json(directory / "manifest.json", result)
    return result
