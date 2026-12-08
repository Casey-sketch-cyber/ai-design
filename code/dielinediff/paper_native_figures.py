"""Export original-pixel atlas crops and comparison boards from frozen Step 2 sources."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw, ImageFont

from .render.orthographic import VIEWS, load_mesh, render_texture


TEST_METHODS = ("full", "b2_regional_m", "b2_post", "b4", "b3")
STRESS_METHODS = ("full", "b2_regional_m", "b2_post", "b2_regional")
FIG1_METHODS = ("full", "b2_regional_m", "b4")
PHASE0_METHODS = {"b2_post", "b3", "b4"}
LABELS = {
    "full": "DieLineDiff",
    "b2_regional_m": "B2-regional-M",
    "b2_post": "B2-post",
    "b2_regional": "B2-regional",
    "b4": "Paint3D",
    "b3": "SyncMVD",
}
WINDOW_LABELS = {
    "wrap-seam": "L–B wrap seam",
    "cap-seam": "R–T cap seam",
    "outer-bleed": "3 mm outer bleed",
    "native-fold": "B–R native fold",
}
TRANSPOSE = {
    "swap_axes": Image.Transpose.TRANSPOSE,
    "flip_horizontal": Image.Transpose.FLIP_LEFT_RIGHT,
    "flip_vertical": Image.Transpose.FLIP_TOP_BOTTOM,
}
TEST_IDS = tuple(f"E01-{n:03}" for n in range(11, 51))
STRESS_IDS = tuple(f"S2-{n:03}" for n in range(1, 11))
DPI = 300
SPAN_MM = 18
SEAM_DEPTH_MM = 12
BLEED_INSIDE_MM = 16


def _sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _keys(rows):
    return {(row["cohort"], row["brief_id"], int(row["seed"]), row["method"]): row for row in rows}


def _briefs(path, ids):
    selected = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row["id"] not in ids:
                continue
            if row["id"] in selected or type(row["continuous"]) is not bool:
                raise ValueError(f"Invalid brief for the fixed selection: {row['id']}")
            selected[row["id"]] = row["continuous"]
    if set(selected) != set(ids):
        raise ValueError(f"Missing declared briefs: {set(ids) - selected.keys()}")
    return selected


def _select(repo, k3, ledger):
    test = _briefs(repo / "data/briefs/E01_briefs.jsonl", TEST_IDS)
    stress = _briefs(repo / "data/briefs/S2_stress_briefs.jsonl", STRESS_IDS)
    groups = {flag: [brief for brief in TEST_IDS if test[brief] is flag] for flag in (True, False)}
    main = [(brief, 42, test[brief], "fixed-test") for group in groups.values() for brief in group[:2]]
    support = [(group[2], 42, flag, "fixed-test-holdback") for flag, group in groups.items()]
    used = {brief for brief, *_ in main + support}
    for brief in TEST_IDS:
        if brief in used:
            continue
        receipt = k3 / "test" / "full" / f"{brief}-42.run.json"
        if _sha(receipt) != ledger["test", brief, 42, "full"]["run_sha256"]:
            raise ValueError(f"Unexpected Step 2 gate evidence: {receipt}")
        prompts = json.loads(receipt.read_bytes())["details"]["cap_route_prompts"]
        if any(cap["gate_applied"] for cap in prompts.values()):
            support.append((brief, 42, test[brief], "sparse-margin"))
            break
    else:
        raise ValueError("No remaining TEST brief has a recorded active margin-sparsity gate")
    stress_examples = [(brief, 7777, stress[brief], "fixed-stress") for brief in STRESS_IDS[:2]]
    return main, support, stress_examples


def _archive_images(repo, root):
    step2 = root / "outputs/e02/step2"
    k3 = step2 / "k3/runs/1a406cf88183"
    phase0 = step2 / "phase0/runs/dffe369ea345"
    e02 = repo / "docs/experiments/E02"
    ledger = _keys(row for row in _read_csv(e02 / "results-step2.csv") if row["variant"] == "preflight")
    inventory = _keys(json.loads((k3 / "atlas-inventory.json").read_bytes()))
    selected = _select(repo, k3, ledger)
    wanted = {
        (scope, brief, seed, method)
        for scope, entries, methods in (
            ("test", selected[0] + selected[1], TEST_METHODS),
            ("stress", selected[2], STRESS_METHODS),
        )
        for brief, seed, *_ in entries
        for method in methods
    }
    digests = {}
    for row in _read_csv(e02 / "two-sided-test.csv"):
        key = (row["scope"], row["brief_id"], int(row["seed"]), row["method"])
        if key in wanted:
            hashes = tuple(row[field] for field in ("preflight_sha256", "score_sha256", "geometry_sha256"))
            if digests.setdefault(key, hashes) != hashes:
                raise ValueError(f"Inconsistent frozen evidence: {key}")
    if digests.keys() != wanted:
        raise ValueError(f"Missing TEST or stress provenance: {wanted - digests.keys()}")
    sources = {}
    for key in sorted(wanted):
        scope, brief, seed, method = key
        archived = inventory[key]
        run = phase0 if scope == "test" and method in PHASE0_METHODS else k3 / scope
        path = run / "evaluation" / method / f"{brief}-{seed}.preflight.png"
        geometry = Path(archived["geometry"])
        geometry_file = geometry / "topology.json"
        expected = digests[key]
        actual = (_sha(path), ledger[key]["score_sha256"], _sha(geometry_file))
        fields = ("preflight_sha256", "score_sha256", "geometry_sha256")
        if actual != expected or tuple(archived[field] for field in fields) != expected:
            raise ValueError(f"An atlas or geometry differs from committed hashes: {key}")
        topology = json.loads(geometry_file.read_bytes())
        chart = topology["image"]
        with Image.open(path) as source:
            if source.mode != "RGB" or source.size != (chart["width"], chart["height"]):
                raise ValueError(f"Expected an original RGB preflight atlas: {path}")
            image = source.copy()
        info = {
            "source_path_from_archive_root": path.relative_to(root).as_posix(),
            "geometry_path_from_archive_root": geometry.relative_to(root).as_posix(),
            "pixels_per_mm": chart["pixels_per_mm"],
            "atlas_dimensions_px": list(image.size),
            **dict(zip(fields, expected, strict=True)),
        }
        sources[key] = (image, topology, path, geometry, info)
    return selected, sources


def _midpoint_slice(start, end, size):
    if size > end - start:
        raise ValueError("Window exceeds a physical die-line edge")
    begin = (start + end - size) // 2
    return begin, begin + size


def _strip(topology, face, edge, *, first, reverse=False):
    scale = topology["image"]["pixels_per_mm"]
    span, depth = round(SPAN_MM * scale), round(SEAM_DEPTH_MM * scale)
    left, top, right, bottom = topology["faces"][face]["rect"]
    if edge in ("left", "right"):
        start, end = _midpoint_slice(top, bottom, span)
        rect = (left, start, left + depth, end) if edge == "left" else (right - depth, start, right, end)
        ops = []
    elif edge in ("top", "bottom"):
        start, end = _midpoint_slice(left, right, span)
        rect = (start, top, end, top + depth) if edge == "top" else (start, bottom - depth, end, bottom)
        ops = ["swap_axes"]
    else:
        raise ValueError(f"Unknown atlas edge: {edge}")
    if (edge in ("right", "bottom")) != first:
        ops.append("flip_horizontal")
    if reverse:
        ops.append("flip_vertical")
    return {"face": face, "edge": edge, "crop_px": rect, "transforms": ops}


def _seam(topology, first, second):
    for adjacency in topology["adjacencies"]:
        sides = [(side["face"], side["edge"]) for side in (adjacency["a"], adjacency["b"])]
        if set(sides) == {first, second}:
            return (
                _strip(topology, *first, first=True),
                _strip(topology, *second, first=False, reverse=adjacency["reverse"]),
            )
    raise ValueError(f"Missing folded adjacency: {first}, {second}")


def _crops(atlas, topology):
    left, top, _, bottom = topology["faces"]["L"]["rect"]
    ppm = topology["image"]["pixels_per_mm"]
    if topology["box_mm"]["bleed"] != 3:
        raise ValueError("The frozen bleed width must be 3 mm")
    start, end = _midpoint_slice(top, bottom, round(SPAN_MM * ppm))
    bleed = {"face": "L", "edge": "left", "crop_px":
             (left - round(3 * ppm), start, left + round(BLEED_INSIDE_MM * ppm), end),
             "transforms": []}
    windows = {
        "wrap-seam": _seam(topology, ("B", "right"), ("L", "left")),
        "cap-seam": _seam(topology, ("R", "top"), ("T", "right")),
        "outer-bleed": (bleed,),
        "native-fold": _seam(topology, ("R", "right"), ("B", "left")),
    }
    crops = {}
    for window, specs in windows.items():
        parts = []
        for spec in specs:
            x0, y0, x1, y1 = spec["crop_px"]
            if not (0 <= x0 < x1 <= atlas.width and 0 <= y0 < y1 <= atlas.height):
                raise ValueError(f"Original-pixel window lies outside the frozen atlas: {spec}")
            part = atlas.crop(spec["crop_px"])
            for op in spec["transforms"]:
                part = part.transpose(TRANSPOSE[op])
            parts.append(part)
        if len({part.height for part in parts}) != 1:
            raise ValueError(f"Unequal native spans at a folded edge: {window}")
        tile = Image.new("RGB", (sum(part.width for part in parts), parts[0].height))
        for index, part in enumerate(parts):
            tile.paste(part, (sum(previous.width for previous in parts[:index]), 0))
        crops[window] = (tile, specs)
    return crops


def _font(font, size, *, bold=False):
    if font is not None:
        return ImageFont.truetype(str(font), size)
    try:
        return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    except OSError:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)


def _blob(path):
    return {"filename": path.name, "bytes": path.stat().st_size, "sha256": _sha(path)}


def _board(output, name, scope, cases, methods, sources, crops, font):
    regular, bold = _font(font, 34), _font(font, 36, bold=True)
    pad, gap, heading, case_heading = 22, 20, 75, 58
    label_width = max(round(bold.getlength(text)) for text in WINDOW_LABELS.values()) + 30
    first_column = pad + label_width
    column = max(round(bold.getlength(LABELS[method])) for method in methods) + gap
    rows = []
    for brief, seed, continuous, reason in cases:
        windows = []
        for window in WINDOW_LABELS:
            tiles = [crops[scope, brief, seed, method][window] for method in methods]
            height = max(tile.height for tile, _ in tiles) + 11
            windows.append((window, tiles, height))
        rows.append((brief, seed, continuous, reason, windows))
    width = first_column + len(methods) * column + pad
    height = pad + heading + sum(case_heading + sum(row[2] for row in windows) + 14
                                 for *_, windows in rows) + pad
    if width > 2250 or height > 2625:
        raise ValueError(f"Native sheet exceeds final PLOS ONE dimensions at {DPI} dpi: {width} x {height}")
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    gray, ink, blue = "#f0f3f5", "#252d38", "#00679c"
    for i, method in enumerate(methods):
        x = first_column + i * column + column // 2
        draw.text((x, pad + 28), LABELS[method], font=bold, anchor="mm",
                  fill=blue if method == "full" else ink)
    y = pad + heading
    placements = []
    for brief, seed, continuous, reason, windows in rows:
        draw.rectangle((pad, y, width - pad, y + case_heading - 10), fill=gray)
        flag = "Continuous" if continuous else "Non-continuous"
        extra = "  /  Sparse margin" if reason == "sparse-margin" else ""
        draw.text((pad + 12, y + 23), f"{brief}   /   {flag}{extra}", font=bold, fill=ink, anchor="lm")
        y += case_heading
        for window, tiles, row_height in windows:
            draw.text((pad + 6, y + row_height // 2), WINDOW_LABELS[window], font=regular, fill=ink, anchor="lm")
            for i, (tile, specs) in enumerate(tiles):
                key = (scope, brief, seed, methods[i])
                x = first_column + i * column + (column - tile.width) // 2
                top = y + (row_height - tile.height) // 2
                draw.rectangle((x - 1, top - 1, x + tile.width, top + tile.height), outline="#c4cbd2")
                canvas.paste(tile, (x, top))
                placements.append({
                    "brief_id": brief, "seed": seed, "method": LABELS[methods[i]], "window": window,
                    "board_box_px": (x, top, x + tile.width, top + tile.height), "parts": specs,
                    "source": sources[key][4],
                })
            y += row_height
        y += 14
    result = {"resolution_dpi": DPI, "size_px": [width, height], "placements": placements, "files": []}
    for extension, parameters in (("png", {"optimize": True}), ("tif", {"compression": "tiff_lzw"})):
        file = output / f"{name}.{extension}"
        canvas.save(file, dpi=(DPI, DPI), **parameters)
        result["files"].append(_blob(file))
    return result


def _fig1(destination, case, sources, crops):
    brief, seed, *_ = case
    destination.mkdir(parents=True, exist_ok=True)
    result = []
    for method in FIG1_METHODS:
        key = ("test", brief, seed, method)
        atlas, _, original, geometry, info = sources[key]
        label = LABELS[method]
        full_atlas = destination / f"{label}-atlas.png"
        copyfile(original, full_atlas)
        item = {"method": label, "source": info, "atlas": _blob(full_atlas), "windows": {}}
        for name in ("wrap-seam", "outer-bleed", "native-fold"):
            tile, specs = crops[key][name]
            path = destination / f"{label}-{name}.png"
            tile.save(path, optimize=True)
            item["windows"][name] = {**_blob(path), "size_px": list(tile.size), "parts": specs}
        if method == "full":
            obj = geometry / "box.obj"
            image = render_texture(load_mesh(obj), atlas, *VIEWS["iso"], size=960)
            path = destination / f"{label}-folded-iso.png"
            image.save(path, optimize=True)
            item["folded_render"] = {**_blob(path), "mesh_sha256": _sha(obj), "view": "iso"}
        result.append(item)
    return {"brief_id": brief, "seed": seed, "methods": result}


def export(archive_root, output, *, repo=None, font=None):
    repo = repo or Path(__file__).resolve().parents[2]
    archive_root = archive_root.resolve()
    (main, test_extra, stress), sources = _archive_images(repo, archive_root)
    crops = {key: _crops(*source[:2]) for key, source in sources.items()}
    output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "selection": {
            "Fig6": main, "S2_Fig_TEST": test_extra, "S2_Fig_Stress": stress,
            "strata": "TEST continuous flag, ascending brief ID within each stratum; seed 42",
            "sparse_margin": "Lowest unused TEST ID whose archived DieLineDiff seed-42 cap gate activated",
            "stress": "First two S2 briefs by ascending ID; seed 7777",
            "publication_labels": LABELS,
        },
        "window_definition": {
            "physical_span_mm": SPAN_MM, "one_sided_seam_depth_mm": SEAM_DEPTH_MM,
            "external_bleed_width_mm": 3, "bleed_internal_context_mm": BLEED_INSIDE_MM,
            "atlas_edges": {
                "wrap-seam": "B/right and L/left",
                "cap-seam": "R/top and T/right, paired in folded direction",
                "outer-bleed": "middle of the exposed L/left cut edge",
                "native-fold": "R/right and B/left",
            },
        },
        "boards": {},
    }
    for name, scope, selected, methods in (
        ("Fig6", "test", main, TEST_METHODS),
        ("S2_Fig_TEST", "test", test_extra, TEST_METHODS),
        ("S2_Fig_Stress", "stress", stress, STRESS_METHODS),
    ):
        manifest["boards"][name] = _board(output, name, scope, selected, methods, sources, crops, font)
    manifest["fig1"] = _fig1(output / "fig1-assets", main[0], sources, crops)
    (output / "native-figures-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--font", type=Path, help="Optional path to the installed sans-serif font")
    args = parser.parse_args()
    export(args.archive_root, args.output, font=args.font)


if __name__ == "__main__":
    main()
