"""Export original-pixel atlas crops and comparison boards from frozen Step 2 sources."""

import argparse
import csv
import hashlib
import json
from math import isclose
from pathlib import Path
from shutil import copyfile

import numpy as np
from PIL import Image, ImageFont

from .dieline.geometry import REGION_LABELS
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
DPI = 600
SPAN_MM = 18
SEAM_DEPTH_MM = 12
BLEED_INSIDE_MM = 16
PIXEL_COPIES = ((6.4, 2), (128 / 31, 3))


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


def _pixel_copies(ppm):
    for density, copies in PIXEL_COPIES:
        if isclose(ppm, density, rel_tol=1e-9):
            return copies
    raise ValueError(f"Unrecognized native grid: {ppm} pixels/mm")


def _cut_offset(window, specs, ppm):
    if window == "outer-bleed":
        return round(3 * ppm)
    x0, y0, x1, y1 = specs[0]["crop_px"]
    return y1 - y0 if "swap_axes" in specs[0]["transforms"] else x1 - x0


def _max_text_width(font, labels):
    return max(round(font.getlength(label)) + 1 for label in labels)


def _board(output, name, scope, cases, methods, sources, crops, font):
    from matplotlib import rc_context
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Rectangle
    from numpy import asarray

    font_pt, heading_pt = 8.2, 8.6
    regular = _font(font, round(font_pt * DPI / 72))
    bold = _font(font, round(heading_pt * DPI / 72), bold=True)
    fonts = (FontProperties(fname=regular.path, size=font_pt), FontProperties(fname=bold.path, size=heading_pt))
    pad, gap, heading, case_heading, tick_space = 32, 36, 96, 86, 32
    displayed, method_scales = {}, {}
    for brief, seed, *_ in cases:
        for method in methods:
            key = (scope, brief, seed, method)
            ppm = sources[key][4]["pixels_per_mm"]
            copies = _pixel_copies(ppm)
            method_scales.setdefault(method, set()).add(copies)
            for window, (tile, specs) in crops[key].items():
                offset = _cut_offset(window, specs, ppm) * copies
                enlarged = tile.resize((tile.width * copies, tile.height * copies), Image.Resampling.NEAREST)
                repeated = asarray(tile).repeat(copies, axis=0).repeat(copies, axis=1)
                if enlarged.tobytes() != repeated.tobytes():
                    raise RuntimeError(f"An enlarged crop differs from its native source: {key}/{window}")
                displayed[brief, seed, method, window] = enlarged, specs, copies, offset
    frames = {}
    for window in WINDOW_LABELS:
        tiles = [(tile, offset) for (*_, label), (tile, _, _, offset) in displayed.items() if label == window]
        frames[window] = (max(offset for _, offset in tiles), max(tile.width - offset for tile, offset in tiles),
                          max(tile.height for tile, _ in tiles))
    first_column = pad + _max_text_width(regular, WINDOW_LABELS.values()) + gap
    column = max(_max_text_width(bold, (LABELS[m] for m in methods)),
                 max(left + right for left, right, _ in frames.values())) + gap
    width = first_column + len(methods) * column + pad
    case_height = case_heading + sum(ht + tick_space for _, _, ht in frames.values()) + 14
    height = 2 * pad + heading + len(cases) * case_height + 172
    if not 1578 <= width <= 4500 or height > 5250:
        raise ValueError(f"Native sheet exceeds final PLOS ONE dimensions at {DPI} dpi: {width} x {height}")

    fig = Figure(figsize=((width + 0.01) / DPI, (height + 0.01) / DPI), dpi=DPI, facecolor="white")
    agg = FigureCanvasAgg(fig)
    ax = fig.add_axes((0, 0, 1, 1), xlim=(0, width), ylim=(height, 0), autoscale_on=False)
    ax.set_axis_off()
    gray, ink, blue = "#f0f3f5", "#252d38", "#00679c"

    def label(x, y, value, *, strong=False, color=ink, ha="left"):
        ax.text(x, y, value, fontproperties=fonts[strong], color=color, ha=ha, va="center")

    for i, method in enumerate(methods):
        x = first_column + i * column + column // 2
        label(x, pad + 34, LABELS[method], strong=True, color=blue if method == "full" else ink, ha="center")
    y = pad + heading
    placements = []
    for brief, seed, continuous, reason in cases:
        ax.add_patch(Rectangle((pad, y), width - 2 * pad, case_heading - 12, facecolor=gray, edgecolor="none"))
        flag = "Continuous" if continuous else "Non-continuous"
        extra = "  /  Sparse margin" if reason == "sparse-margin" else ""
        label(pad + 16, y + 35, f"{brief}   /   {flag}{extra}", strong=True)
        y += case_heading
        for window, (left, right, frame_height) in frames.items():
            frame_top = y + tick_space // 2
            label(pad + 8, frame_top + frame_height // 2, WINDOW_LABELS[window])
            for i, method in enumerate(methods):
                key = (scope, brief, seed, method)
                tile, specs, copies, offset = displayed[brief, seed, method, window]
                frame_left = first_column + i * column + (column - left - right) // 2
                seam = frame_left + left
                x, top = seam - offset, frame_top + (frame_height - tile.height) // 2
                box = x, top, x + tile.width, top + tile.height
                ax.add_patch(Rectangle((frame_left - 3, frame_top - 3), left + right + 6, frame_height + 6,
                                       fill=False, edgecolor="#9eabb4", lw=0.38))
                bottom = frame_top + frame_height
                ticks = ((frame_top - 13, frame_top - 4), (bottom + 4, bottom + 13))
                for low, high in ticks:
                    ax.plot((seam, seam), (low, high), lw=0.55, color=ink, solid_capstyle="butt")
                placements.append({
                    "brief_id": brief, "seed": seed, "method": LABELS[method], "window": window,
                    "board_box_px": box,
                    "frame_box_px": (frame_left - 3, frame_top - 3, frame_left + left + right + 3, bottom + 3),
                    "marker_x_px": seam, "marker_y_spans_px": ticks,
                    "nearest_neighbor_copies": copies,
                    "display_pixels_per_mm": sources[key][4]["pixels_per_mm"] * copies,
                    "parts": specs, "source": sources[key][4],
                })
            y += frame_height + tick_space
        y += 14
    caption = [f"{LABELS[method]} " + "/".join(f"×{n}" for n in sorted(method_scales[method])) for method in methods]
    label(pad + 8, y + 52, "Nearest-neighbor pixel copies   ·   " + "   ·   ".join(caption[:3]))
    label(pad + 8, y + 124, "   ·   ".join(caption[3:]))

    agg.draw()
    board = Image.frombytes("RGBA", agg.get_width_height(), agg.buffer_rgba()).convert("RGB")
    if board.size != (width, height):
        raise RuntimeError(f"Plot renderer changed the pixel grid: {board.size}")
    method_keys = {LABELS[method]: method for method in methods}
    for placement in placements:
        key = placement["brief_id"], placement["seed"], method_keys[placement["method"]], placement["window"]
        x0, y0, x1, y1 = placement["board_box_px"]
        box = (x0, y0, x1, y1)
        tile = displayed[key][0]
        if board.crop(box).getextrema() != ((255, 255),) * 3:
            raise RuntimeError(f"A board mark overlaps the original-pixel window: {key}")
        board.paste(tile, (x0, y0))
        if board.crop(box).tobytes() != tile.tobytes():
            raise RuntimeError(f"The rendered board changed a crop: {key}")
        # Only the PDF backend places embedded images on the vector decoration layer.
        ax.imshow(tile, extent=(x0, x1, y1, y0), aspect="auto", interpolation="none")
    result = {"resolution_dpi": DPI, "size_px": [width, height], "placements": placements, "files": []}
    for extension, parameters in (("png", {"optimize": True}),
                                  ("tif", {"compression": "tiff_lzw", "tiffinfo": {317: 2}})):
        file = output / f"{name}.{extension}"
        board.save(file, dpi=(DPI, DPI), **parameters)
        if extension == "tif" and file.stat().st_size >= 10_000_000:
            raise ValueError(f"Native sheet TIFF exceeds the paper upload limit: {file}")
        result["files"].append(_blob(file))
    pdf = output / f"{name}.pdf"
    with rc_context({"pdf.fonttype": 42, "pdf.use14corefonts": False}):
        fig.savefig(pdf, format="pdf", dpi=DPI, metadata={"CreationDate": None, "ModDate": None})
    result["files"].append(_blob(pdf))
    return result


def _white_flap_atlas(atlas, geometry):
    """White the flap labels of a display copy, preserving the measured preflight raster."""
    mask_path = geometry / "region_map.png"
    with Image.open(mask_path) as image:
        labels = np.array(image)
    pixels = np.asarray(atlas)
    if labels.shape != pixels.shape[:2] or pixels.shape[2:] != (3,):
        raise ValueError(f"Preflight atlas and its archived flap mask differ in shape: {mask_path}")
    flap_labels = {name: REGION_LABELS[name] for name in ("Glue", "Tuck", "Dust")}
    flap_mask = np.isin(labels, tuple(flap_labels.values()))
    white = pixels.copy()
    white[flap_mask] = 255
    changed = np.any(white != pixels, axis=-1)
    if np.any(changed & ~flap_mask) or not np.all(white[flap_mask] == 255):
        raise ValueError("White-flap display pixels must differ only in the archived flap mask")
    region_audit = {}
    for name, label in flap_labels.items():
        inside = labels == label
        source = pixels[inside]
        if not len(source):
            raise ValueError(f"Archived flap mask has no {name} pixels: {mask_path}")
        region_audit[name] = {
            "label": label,
            "pixel_count": len(source),
            "source_rgb_if_uniform": source[0].tolist() if np.all(source == source[0]) else None,
            "changed_pixel_count": int(np.count_nonzero(changed & inside)),
        }
    audit = {
        "operation": "Set only archived Glue, Tuck and Dust labels to RGB 255,255,255",
        "region_map_sha256": _sha(mask_path),
        "changed_pixel_count": int(np.count_nonzero(changed)),
        "changed_nonflap_pixel_count": 0,
        "archived_flap_regions": region_audit,
    }
    return Image.fromarray(white), flap_mask, audit


def _fig1(destination, case, sources, crops):
    brief, seed, *_ = case
    destination.mkdir(parents=True, exist_ok=True)
    result = []
    for method in FIG1_METHODS:
        key = ("test", brief, seed, method)
        atlas, _, original, geometry, info = sources[key]
        label = LABELS[method]
        full_atlas = destination / f"{label}-atlas-preflight.png"
        copyfile(original, full_atlas)
        archived_atlas = _blob(full_atlas)
        if archived_atlas["sha256"] != info["preflight_sha256"]:
            raise ValueError(f"Copied Fig 1 preflight is not the scored archive: {label}")
        white, flap_mask, audit = _white_flap_atlas(atlas, geometry)
        production_atlas = destination / f"{label}-atlas-white-flaps.png"
        white.save(production_atlas, optimize=True)
        item = {
            "method": label,
            "source": info,
            "atlas": archived_atlas,
            "atlas_white_flaps": {**_blob(production_atlas), **audit},
            "windows": {},
        }
        for name in ("wrap-seam", "outer-bleed", "native-fold"):
            tile, specs = crops[key][name]
            for spec in specs:
                x0, y0, x1, y1 = spec["crop_px"]
                if np.any(flap_mask[y0:y1, x0:x1]):
                    raise ValueError(f"Fig 1 window intersects the white-flap display mask: {label}/{name}")
            path = destination / f"{label}-{name}.png"
            tile.save(path, optimize=True)
            item["windows"][name] = {
                **_blob(path),
                "size_px": list(tile.size),
                "parts": specs,
                "source_atlas_sha256": archived_atlas["sha256"],
                "flap_overlap_px": 0,
            }
        if method == "full":
            obj = geometry / "box.obj"
            mesh = load_mesh(obj)
            image = render_texture(mesh, white, *VIEWS["iso"], size=960)
            reference = render_texture(mesh, atlas, *VIEWS["iso"], size=960)
            changed = np.any(np.asarray(image) != np.asarray(reference), axis=-1)
            path = destination / f"{label}-folded-iso.png"
            image.save(path, optimize=True)
            item["folded_render"] = {
                **_blob(path),
                "mesh_sha256": _sha(obj),
                "view": "iso",
                "source_atlas_sha256": item["atlas_white_flaps"]["sha256"],
                "changed_pixels_vs_archived_preflight_render": int(np.count_nonzero(changed)),
            }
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
            "Fig4": main, "S2_Fig_TEST": test_extra, "S2_Fig_Stress": stress,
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
        "board_display": {
            "native_grid_multipliers": [{"pixels_per_mm": ppm, "integer_pixel_copies": copies,
                                          "display_pixels_per_mm": ppm * copies} for ppm, copies in PIXEL_COPIES],
            "frame": "Same physical window and common frame within each row; rounded native pixel bounds",
            "markers": "External top/bottom ticks at the seam, fold or trim boundary",
        },
        "boards": {},
    }
    for name, scope, selected, methods in (
        ("Fig4", "test", main, TEST_METHODS),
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
