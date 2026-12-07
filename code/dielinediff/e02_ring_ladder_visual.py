"""Create Stage 41 native-pixel visual evidence for Claude's independent review."""

from collections.abc import Mapping
from errno import EEXIST, ENOTEMPTY
from math import isfinite
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .e01 import read_json, write_json
from .e01b import file_hash, stable_hash
from .e02_ring_k1_diagnostic import FOLDS
from .e02_ring_k1_visual import _atlas_rgb, _topology
from .e02_visual import _native_creases
from .methods.v3_ring_ladder_routing import _back_signed_distance


SCHEMA = "e02-ring-ladder-visual-v1"
REVIEW_SCHEMA = "e02-ring-ladder-visual-review-v1"
REFERENCE = "b2_regional_m"
HISTORICAL = (("E01-023", 42), ("E01-032", 42), ("E01-028", 1234))
SEEDS = (42, 1234, 2026)
BRIEFS = tuple(f"E01-{number:03d}" for number in range(11, 51))
ROSTER = {(brief, seed) for brief in BRIEFS for seed in SEEDS}
FOLD_MM = 15
QUIET_FEATHER_MM = 4.0
CHECKS = ("back_quiet_area_usable", "intentional_blank_preserved", "no_new_fold_artifact_or_blur")
_GAP, _LABEL = 14, 25


def _scores(rows, candidate):
    scores = {}
    for row in rows:
        if (row.get("method", candidate) != candidate or row.get("cohort", "test") != "test"
                or row.get("variant", "preflight") != "preflight"):
            continue
        identity = row["brief_id"], int(row["seed"])
        if identity not in ROSTER or identity in scores:
            raise ValueError(f"Unexpected development visual score {identity}")
        score = float(row["stripe_index"])
        if not isfinite(score):
            raise ValueError(f"Non-finite stripe v1 in visual score {identity}")
        scores[identity] = {"stripe_index": score, "atlas_sha256": row.get("atlas_sha256")}
    if set(scores) != ROSTER:
        raise ValueError("Native review ranking requires all 120 frozen development scores")
    return scores


def _bound_source(value, expected=None):
    if isinstance(value, Mapping):
        path = Path(value["raw_path"])
        committed = value.get("atlas_sha256")
    else:
        path = Path(value)
        committed = None
    if path.suffix.lower() != ".png" or path.name.lower().endswith(".preflight.png"):
        raise ValueError(f"Native review requires a raw PNG atlas: {path}")
    metadata = path.with_suffix(".run.json")
    recorded = read_json(metadata)["raw_sha256"] if metadata.is_file() else None
    bindings = {digest for digest in (expected, committed, recorded) if digest is not None}
    if len(bindings) > 1:
        raise ValueError(f"Conflicting visual source hashes for {path}")
    digest = next(iter(bindings)) if bindings else file_hash(path)
    return path, digest


def _back_masks(topology, face_rect):
    left, top, right, bottom = face_rect
    width, height = right - left, bottom - top
    local = SimpleNamespace(latent_shape=(height, width), face_rects={"B": (0, 0, width, height)})
    distance = _back_signed_distance(topology, local)
    center, border = distance >= QUIET_FEATHER_MM, distance <= -QUIET_FEATHER_MM
    if not center.any() or not border.any():
        raise ValueError("Native B face has no measurable center or border region")
    return center, border


def _texture_energy(rgb, mask):
    total, count = 0.0, 0
    for axis in (0, 1):
        first, second = [slice(None)] * 2, [slice(None)] * 2
        first[axis], second[axis] = slice(1, None), slice(None, -1)
        interior = mask[tuple(first)] & mask[tuple(second)]
        squared = np.square(np.diff(rgb, axis=axis)[interior])
        total += float(squared.sum(dtype=np.float64))
        count += squared.size
    if not count:
        raise ValueError("Visual texture selection needs adjacent native pixels in each region")
    return total / count


def _quietness(atlas, back, masks):
    rgb = np.asarray(atlas.crop(back), dtype=np.float32) / 255
    center, border = (_texture_energy(rgb, mask) for mask in masks)
    return {"center_energy": center, "border_energy": border,
            "center_to_border": center / border if border else None}


def _ranked(scores):
    return sorted(scores, key=lambda case: (-scores[case]["stripe_index"], *case))


def _choose_cases(atlas_paths, scores, size, back, masks):
    selected, quietness = {}, {}
    ranked = _ranked(scores)
    for case in HISTORICAL:
        selected[case] = ["historical_outlier"]
    for case in ranked[:4]:
        selected.setdefault(case, []).append("candidate_top_four")

    for seed in SEEDS:
        excluded = {brief for brief, _ in selected}
        cases = [(brief, seed) for brief in BRIEFS if brief not in excluded]
        measured = []
        for case in cases:
            path, digest = _bound_source(atlas_paths["full", *case])
            reading = _quietness(_atlas_rgb(path, digest, size), back, masks)
            measured.append((case, reading))
        finite = [(case, row) for case, row in measured if row["center_to_border"] is not None]
        quieter = [(case, row) for case, row in finite if row["center_to_border"] <= 1.0]
        eligible = quieter or finite
        if eligible:
            typical = median(row["center_to_border"] for _, row in eligible)
            case, reading = min(eligible, key=lambda item: (abs(item[1]["center_to_border"] - typical), item[0]))
            pool = "quiet_center" if quieter else "finite_center_to_border"
        else:
            case, reading = measured[0]
            typical, pool = None, "undefined_center_to_border"
        selected[case] = ["representative_back_quiet"]
        quietness[case] = {**reading, "reference_method": "full", "eligible_pool": pool,
                           "pool_size": len(eligible), "pool_median": typical}

    distinct = {brief for brief, _ in selected}
    for brief, seed in ranked:
        if len(distinct) >= 10:
            break
        if brief not in distinct:
            selected[brief, seed] = ["coverage_fill"]
            distinct.add(brief)
    return selected, quietness


def _fold_specs(topology):
    chart = topology["image"]
    width, height = chart["width"], chart["height"]
    radius = round(FOLD_MM * float(chart["pixels_per_mm"]))
    names = {frozenset((first, second)): name for name, ((first, _), (second, _)) in FOLDS.items()}
    folds = {}
    for first, second, ((x0, y0), (x1, y1)) in _native_creases(topology):
        name = names.get(frozenset((first, second)))
        if name is None or name in folds:
            raise ValueError(f"Unexpected native fold for visual review: {first}/{second}")
        if y0 == y1:
            left, right = sorted((x0, x1))
            rect = left, y0 - radius, right, y0 + radius
            rotated = False
        else:
            top, bottom = sorted((y0, y1))
            rect = x0 - radius, top, x0 + radius, bottom
            rotated = True
        if not (0 <= rect[0] < rect[2] <= width and 0 <= rect[1] < rect[3] <= height):
            raise ValueError(f"The native review crop exceeds the source atlas: {name}")
        folds[name] = {"atlas_rect": list(rect), "rotate_ccw_90": rotated}
    if set(folds) != set(FOLDS):
        raise ValueError("All five native fold geometries must be present")
    return {name: folds[name] for name in FOLDS}


def _crop(image, spec):
    tile = image.crop(spec["atlas_rect"])
    return tile.transpose(Image.Transpose.ROTATE_90) if spec["rotate_ccw_90"] else tile


def _board(path, heading, sources, roles, specs):
    dimensions = {}
    for row, spec in specs.items():
        x0, y0, x1, y1 = spec["atlas_rect"]
        size = (x1 - x0, y1 - y0)
        dimensions[row] = size[::-1] if spec["rotate_ccw_90"] else size
    column = max(width for width, _ in dimensions.values())
    height = _GAP + 2 * _LABEL + sum(tile_height + _LABEL + _GAP for _, tile_height in dimensions.values())
    board = Image.new("RGB", (_GAP + len(roles) * (column + _GAP), height), "white")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=16)
    ink = (29, 43, 56)
    draw.text((_GAP, 5), heading, fill=ink, font=font)
    windows = {}
    for i, (role, descriptor) in enumerate(roles.items()):
        x, y = _GAP + i * (column + _GAP), _GAP + 2 * _LABEL
        draw.text((x, _LABEL + 5), descriptor["label"], fill=ink, font=font)
        windows[role] = {}
        for name, spec in specs.items():
            draw.text((x, y), name, fill=ink, font=font)
            y += _LABEL
            tile = _crop(sources[role], spec)
            board.paste(tile, (x, y))
            windows[role][name] = [x, y, x + tile.width, y + tile.height]
            y += tile.height + _GAP
    board.save(path, format="PNG", compress_level=5)
    return {"sha256": file_hash(path), "size_px": list(board.size), "native_windows": windows}


def _bindings(atlas_paths, identity, score, roles):
    return {
        role: _bound_source(atlas_paths[entry["method"], *identity],
                            score["atlas_sha256"] if role == "candidate" else None)
        for role, entry in roles.items()
    }


def _receipt(request):
    return {"schema": REVIEW_SCHEMA, "reviewer": "claude", "evidence_sha256": request["evidence_sha256"],
            "cases": {entry["case"]: {**dict.fromkeys(CHECKS), "notes": ""} for entry in request["cases"]}}


def _checked_request(directory, registered, expected_sources):
    path = directory / "request.json"
    request = read_json(path)
    core = {key: value for key, value in request.items() if key != "evidence_sha256"}
    if (request["evidence_sha256"] != stable_hash(core)
            or any(request.get(key) != value for key, value in registered.items())
            or len(request["cases"]) != len(expected_sources)
            or {row["case"] for row in request["cases"]} != set(expected_sources)):
        raise ValueError("The existing visual evidence request differs from the registered candidate")
    for case in request["cases"]:
        if set(case["files"]) != {"overview", "folds"} or set(case["boards"]) != set(case["files"]):
            raise ValueError(f"Incomplete native visual evidence: {case['case']}")
        if case["atlas_sha256"] != expected_sources[case["case"]]:
            raise ValueError(f"A raw source changed after native visual export: {case['case']}")
        for kind, filename in case["files"].items():
            expected = "boards/" + case["case"].replace("@", "-seed-") + f"-{kind}.png"
            if filename != expected or file_hash(directory / filename) != case["boards"][kind]["sha256"]:
                raise ValueError(f"Native visual evidence changed: {filename}")
    template = directory / "review-template.json"
    if read_json(template) != _receipt(request):
        raise ValueError("Native visual receipt template changed")
    return {**request, "request_sha256": file_hash(path), "template_sha256": file_hash(template)}


def export_boards(directory, atlas_paths, geometry, candidate_result_rows, c1, candidate):
    """Bind four raw sources per case and leave all qualitative decisions for Claude."""
    directory, geometry = Path(directory), Path(geometry)
    scores = _scores(candidate_result_rows, candidate)
    size, pixels_per_mm, faces, geometry_sha256 = _topology(SimpleNamespace(geometry=geometry))
    topology = read_json(geometry / "topology.json")
    back = faces["B"]
    masks = _back_masks(topology, back)
    selected, quietness = _choose_cases(atlas_paths, scores, size, back, masks)
    roles = {
        "k3": {"method": "full", "label": "K3 (Full)"},
        "c1": {"method": c1, "label": f"C1* ({c1})"},
        "candidate": {"method": candidate, "label": f"K4 proposal ({candidate})"},
        "matched": {"method": REFERENCE, "label": "B2-regional-M"},
    }
    sources = {identity: _bindings(atlas_paths, identity, scores[identity], roles) for identity in selected}
    expected = {f"{brief}@{seed}": {role: digest for role, (_, digest) in bindings.items()}
                for (brief, seed), bindings in sources.items()}
    overview = {"Full print atlas": {"atlas_rect": [0, 0, *size], "rotate_ccw_90": False}}
    cuts = {**_fold_specs(topology), "Full B face": {"atlas_rect": back, "rotate_ccw_90": False}}
    registered = {
        "schema": SCHEMA, "status": "pending_claude", "c1": c1, "candidate": candidate,
        "roles": roles, "geometry_sha256": geometry_sha256, "native_scale": 1,
        "atlas_size_px": list(size), "pixels_per_mm": pixels_per_mm, "fold_context_each_side_mm": FOLD_MM,
        "review_receipt": "review.json", "receipt_template": "review-template.json", "checks": list(CHECKS),
        "scope": "E01-011..050 development, seeds 42/1234/2026",
        "selection_sha256": stable_hash([
            {"case": f"{brief}@{seed}", "reason": tags, "score": scores[brief, seed],
             "back_selection": quietness.get((brief, seed))}
            for (brief, seed), tags in selected.items()
        ]),
        "source_rectangles": {"overview": overview, "folds": cuts},
    }
    if (directory / "request.json").is_file():
        for bindings in sources.values():
            for path, digest in bindings.values():
                if file_hash(path) != digest:
                    raise ValueError(f"A raw source changed after native visual export: {path}")
        return _checked_request(directory, registered, expected)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".ladder-visual-", dir=directory.parent) as scratch:
        stage = Path(scratch) / "visual"
        (stage / "boards").mkdir(parents=True)
        records = []
        for (brief, seed), reasons in selected.items():
            identity = brief, seed
            name = f"{brief}@{seed}"
            images = {}
            for role, (path, digest) in sources[identity].items():
                images[role] = _atlas_rgb(path, digest, size)
            files = {kind: f"boards/{brief}-seed-{seed}-{kind}.png" for kind in ("overview", "folds")}
            record = {"case": name, "brief_id": brief, "seed": seed, "selection": reasons,
                      "stripe_index": scores[identity]["stripe_index"], "files": files,
                      "atlas_sha256": expected[name], "boards": {}}
            if identity in quietness:
                record["back_selection"] = quietness[identity]
            for kind, specs in (("overview", overview), ("folds", cuts)):
                title = f"{brief} / seed {seed} / raw atlas pixels 1:1"
                record["boards"][kind] = _board(stage / files[kind], title, images, roles, specs)
            records.append(record)
        request = {**registered, "cases": records}
        request["evidence_sha256"] = stable_hash(request)
        write_json(stage / "request.json", request)
        write_json(stage / "review-template.json", _receipt(request))
        try:
            stage.rename(directory)
        except OSError as error:
            if error.errno not in (EEXIST, ENOTEMPTY):
                raise
    return _checked_request(directory, registered, expected)
