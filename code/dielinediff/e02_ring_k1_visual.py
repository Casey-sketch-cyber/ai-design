"""Export Task 29 DEV review boards at the original atlas pixel scale."""

from errno import EEXIST, ENOTEMPTY
import hashlib
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_k2_lock_workflow import fold_request as _frozen_fold_request


METHODS = ("k2", "rk1", "rk1j")
SEEDS = (42, 1234)
BRIEFS = tuple(f"E01-{number:03d}" for number in range(1, 11))
RING_FACES = ("F", "L", "B", "R")
CAP_FACES = ("T", "Btm")
FOCUS_EDGES = {
    "E01-001": ("left", "right"),
    "E01-005": ("right",),
    "E01-007": ("top",),
    "E01-009": ("top",),
}
SCHEMA = "task29-original-pixels-v1"
_EDGE_CONTEXT_MM = 30
_GAP = 14
_LABEL = 23


def _sources(experiment, groups, method, seed):
    if method not in METHODS or seed not in SEEDS:
        raise ValueError("Task 29 original-pixel reviews require a registered DEV method and seed")
    jobs = (experiment.samples(methods=(method,), seed=seed) if groups is None
            else (job for job, _ in groups[method]))
    sources = {}
    for job in jobs:
        atlas = job.atlas
        brief = atlas.brief["id"]
        if (atlas.method != method or atlas.seed != seed or brief not in BRIEFS or brief in sources
                or Path(atlas.geometry).resolve() != Path(experiment.geometry).resolve()):
            raise ValueError(f"Unregistered original-pixel review source: {method}/{seed}/{brief}")
        sources[brief] = job
    if set(sources) != set(BRIEFS):
        raise ValueError(f"Original-pixel review needs all ten DEV briefs: {method}/{seed}")
    return {brief: sources[brief] for brief in BRIEFS}


def _topology(experiment):
    path = Path(experiment.geometry) / "topology.json"
    payload = path.read_bytes()
    topology = json.loads(payload)
    chart = topology["image"]
    size = (chart["width"], chart["height"])
    faces = {face: list(topology["faces"][face]["rect"]) for face in (*RING_FACES, *CAP_FACES)}
    for face, (left, top, right, bottom) in faces.items():
        if not (0 <= left < right <= size[0] and 0 <= top < bottom <= size[1]):
            raise ValueError(f"Invalid native atlas rectangle for {face}")
    return size, float(chart["pixels_per_mm"]), faces, hashlib.sha256(payload).hexdigest()


def _atlas_rgb(path, raw_sha256, size):
    payload = Path(path).read_bytes()
    if hashlib.sha256(payload).hexdigest() != raw_sha256:
        raise ValueError(f"An original atlas changed during visual export: {path}")
    with Image.open(BytesIO(payload)) as image:
        if image.size != size or image.mode not in ("RGB", "RGBA"):
            raise ValueError(f"Review boards require native RGB atlas pixels: {path}")
        return image.convert("RGB")


def _board_file(brief, kind):
    return f"boards/{brief}-{kind}.png"


def _save_board(atlas, faces, names, headline, destination):
    crops = {face: atlas.crop(faces[face]) for face in names}
    row = _GAP + 2 * _LABEL
    size = (sum(crop.width + _GAP for crop in crops.values()) + _GAP,
            row + max(crop.height for crop in crops.values()) + _GAP)
    canvas = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    draw.text((_GAP, 5), headline, fill="black", font=font)
    x = _GAP
    placements = {}
    for face, crop in crops.items():
        draw.text((x, row - _LABEL), face, fill="black", font=font)
        canvas.paste(crop, (x, row))
        placements[face] = [x, row, x + crop.width, row + crop.height]
        x += crop.width + _GAP
    canvas.save(destination)
    return placements


def _checked_request(folder, binding, raw_hashes):
    request = read_json(folder / "request.json")
    entries = request["samples"]
    if any(request.get(key) != value for key, value in binding.items()) or set(entries) != set(BRIEFS):
        raise ValueError(f"Stale original-pixel review request: {folder}")
    if request["evidence_fingerprint"] != stable_hash({key: value for key, value in request.items()
                                                      if key != "evidence_fingerprint"}):
        raise ValueError(f"Original-pixel review evidence manifest changed: {folder}")
    for brief, row in entries.items():
        if row["raw_sha256"] != raw_hashes[brief]:
            raise ValueError(f"Original-pixel review atlas binding changed: {folder}/{brief}")
        for kind in ("ring", "caps"):
            image = row[kind]
            filename = _board_file(brief, kind)
            if image["file"] != filename or file_hash(folder / filename) != image["sha256"]:
                raise ValueError(f"Original-pixel review board changed: {folder / filename}")
    return request


def export_review_request(experiment, method, *, seed, groups=None):
    """Publish two named boards per brief, with a content guard and exact evidence binding."""
    from .e02_ring_k1_eval import content_request

    sources = _sources(experiment, groups, method, seed)
    relevant = {method: [(job, None) for job in sources.values()]}
    content = content_request(relevant, method, seed=seed)
    size, _, faces, geometry_sha256 = _topology(experiment)
    raw_hashes = {brief: row["raw_sha256"] for brief, row in content["samples"].items()}
    binding = {key: value for key, value in content.items() if key != "samples"}
    binding.update(schema=SCHEMA, geometry_sha256=geometry_sha256, atlas_size_px=list(size),
                   native_atlas_rects=faces)
    folder = Path(experiment.output) / "visual-requests" / method / f"seed-{seed}"
    if (folder / "request.json").is_file():
        return _checked_request(folder, binding, raw_hashes)

    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".render-review-", dir=folder.parent) as temporary:
        staged = Path(temporary) / "review"
        (staged / "boards").mkdir(parents=True)
        samples = {}
        for brief, job in sources.items():
            digest = raw_hashes[brief]
            raw = _atlas_rgb(job.atlas.path, digest, size)
            record = {"raw_sha256": digest}
            for kind, labels in (("ring", RING_FACES), ("caps", CAP_FACES)):
                filename = _board_file(brief, kind)
                headline = f"{brief} / {method.upper()} / seed {seed} / atlas pixels 1:1"
                placements = _save_board(raw, faces, labels, headline, staged / filename)
                record[kind] = {"file": filename, "sha256": file_hash(staged / filename),
                                "native_windows": placements}
            samples[brief] = record
        request = {**binding, "samples": samples}
        request["evidence_fingerprint"] = stable_hash(request)
        write_json(staged / "request.json", request)
        try:
            staged.rename(folder)
        except OSError as error:
            if error.errno not in (EEXIST, ENOTEMPTY):
                raise
            return _checked_request(folder, binding, raw_hashes)
    return request


def fold_request(experiment, groups, method, *, seed):
    """Publish the five frozen fold crops with the original gate fingerprint."""
    _sources(experiment, groups, method, seed)
    return _frozen_fold_request(experiment, groups, method, seed)


def _focus_rect(front, edge, depth):
    left, top, right, bottom = front
    if edge == "left":
        return (left, top, min(right, left + depth), bottom)
    if edge == "right":
        return (max(left, right - depth), top, right, bottom)
    return (left, top, right, min(bottom, top + depth))


def _save_comparison(brief, seed, atlases, rectangles, path):
    crops = {edge: {method: atlas.crop(rect) for method, atlas in atlases.items()}
             for edge, rect in rectangles.items()}
    row_width = max(next(iter(row.values())).width for row in crops.values())
    row_heights = {edge: next(iter(row.values())).height for edge, row in crops.items()}
    width = len(atlases) * (row_width + _GAP) + _GAP
    height = sum(value + _LABEL + _GAP for value in row_heights.values()) + _GAP + 2 * _LABEL
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    draw.text((_GAP, 5), f"{brief} / seed {seed} / front-face regions / atlas pixels 1:1",
              fill="black", font=font)
    for column, method in enumerate(atlases):
        draw.text((_GAP + column * (row_width + _GAP), _LABEL), method.upper(), fill="black", font=font)
    y = _GAP + 2 * _LABEL
    windows = {}
    for edge, row in crops.items():
        draw.text((_GAP, y), f"F {edge} edge", fill="black", font=font)
        y += _LABEL
        windows[edge] = {}
        for column, (method, crop) in enumerate(row.items()):
            x = _GAP + column * (row_width + _GAP)
            canvas.paste(crop, (x, y))
            windows[edge][method] = [x, y, x + crop.width, y + crop.height]
        y += row_heights[edge] + _GAP
    canvas.save(path)
    return windows


def export_examples(experiment, cohorts, *, output=None):
    """Export the registered four front-face comparisons at native pixel scale."""
    destination = Path(output) if output is not None else Path(experiment.output) / "report-examples"
    size, scale, faces, geometry_sha256 = _topology(experiment)
    manifest = {"geometry_sha256": geometry_sha256, "columns": list(METHODS),
                "edge_context_mm": _EDGE_CONTEXT_MM, "seeds": {}}
    for seed in SEEDS:
        sources = {method: _sources(experiment, cohorts[seed], method, seed) for method in METHODS}
        folder = destination / f"seed-{seed}"
        folder.mkdir(parents=True, exist_ok=True)
        examples = {}
        for brief, edges in FOCUS_EDGES.items():
            rects = {edge: _focus_rect(faces["F"], edge, round(_EDGE_CONTEXT_MM * scale)) for edge in edges}
            jobs = {method: sources[method][brief] for method in METHODS}
            raw_hashes = {method: file_hash(job.atlas.path) for method, job in jobs.items()}
            atlases = {method: _atlas_rgb(job.atlas.path, raw_hashes[method], size) for method, job in jobs.items()}
            filename = folder / f"{brief}-ring.png"
            windows = _save_comparison(brief, seed, atlases, rects, filename)
            examples[brief] = {"file": filename.relative_to(destination).as_posix(),
                               "sha256": file_hash(filename), "raw_sha256": raw_hashes,
                               "native_atlas_rects": {edge: list(rect) for edge, rect in rects.items()},
                               "native_windows": windows}
        manifest["seeds"][str(seed)] = examples
    write_json(destination / "manifest.json", manifest)
    return manifest
