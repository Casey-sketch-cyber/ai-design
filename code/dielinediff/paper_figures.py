"""Render the DieLineDiff paper's quantitative figures from their frozen inputs."""

import argparse
import csv
import json
from itertools import product
from math import isclose
from pathlib import Path
from statistics import fmean

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import MaxNLocator
import numpy as np
from PIL import Image

from . import paper_evidence as evidence
from .analysis import step2_k3_stats as k3, step2_stats as stats


REPO = Path(__file__).resolve().parents[2]
ARCHIVE = REPO / "docs" / "experiments" / "E02"
DIELINEDIFF_BLUE = "#006E9E"
FIGURE_STYLE = {
    "font.family": "Arial", "font.size": 8.5, "axes.labelsize": 9,
    "axes.titlesize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#5B6469", "axes.linewidth": 0.65,
    "axes.labelcolor": "#232B30", "text.color": "#232B30",
    "xtick.color": "#41494D", "ytick.color": "#41494D",
    "savefig.facecolor": "white", "figure.facecolor": "white",
    "pdf.fonttype": 42, "pdf.use14corefonts": False, "ps.fonttype": 42, "axes.unicode_minus": True,
}


_MAIN_METHODS = {
    "full": "DieLineDiff", "b2_regional_m": "B2-regional-M", "b2_regional": "B2-regional",
    "b2_post": "B2-post", "b2": "B2", "b4": "Paint3D", "b3": "SyncMVD",
}
_ABLATION_CHANGES = (
    "Remove circular padding",
    "MultiDiffusion windows",
    "One front prompt on the ring",
    "Clamp bleed buffers to white",
    "Remove late CMYK projection",
    "Add StyleAligned sharing",
    "Restore 3 mm cap gaps",
    "Harmonic fill only",
    "No layout terms in cap prompts",
    "Remove cap texture uplift",
    "Add SEGA guidance",
    "Remove margin-sparsity gate",
    "Word cleanup on un-gated caps",
)
_SDR = ("non_native_7_sdr", "7-seam SDR\n(lower is better)")
_BLEED = ("bleed_fill_v2_pct", "M3 bleed fill (%)\n(higher is better)")
_BASELINE_PANELS = (
    _SDR, ("non_native_7_lpips", "7-seam LPIPS\n(lower is better)"),
    _BLEED, ("elapsed_seconds", "Runtime (s/box)\n(lower is better)"),
)
_ABLATION_PANELS = (_SDR, _BLEED, ("cap_6_delta_e00", "Cap 6-seam ΔE$_{00}$\n(lower is better)"))
_GRAY = "#91979B"
_INK = "#232B30"
_GRID = "#DCE2E5"


def _estimate(box_values, *, expected=None):
    """Keep seeds and paired fold sides together when resampling boxes."""
    mean = fmean(box_values)
    if expected is not None and not isclose(mean, expected, abs_tol=1e-12):
        raise ValueError(f"Box mean {mean} disagrees with archived mean {expected}")
    ci = stats.bca_intervals(box_values, with_hl=False)["mean"]
    if ci["low"] is None or ci["high"] is None:
        raise ValueError("Undefined BCa interval")
    return mean, ci["low"], ci["high"]


def _test_estimates(archive, methods, panels):
    with (archive / "results-step2.csv").open(encoding="utf-8", newline="") as stream:
        index = k3._index(csv.DictReader(stream))
    estimates = {}
    for method in methods:
        for metric, _ in panels:
            values, missing = stats._extract(index, method, metric, "preflight")
            if missing:
                raise ValueError(f"Incomplete preflight data for {method}/{metric}: {missing}")
            estimates[method, metric] = _estimate(values.mean(axis=1))
    return estimates


def _stars(archive, estimates, *, ablations):
    """Read adjusted tests for the exact panel endpoint, without refitting a family."""
    frozen = json.loads((archive / "step2-stats.json").read_text(encoding="utf-8"))
    if ablations:
        tests = frozen["ablations"]["tests"]
        if len(tests) != sum(map(len, k3.ABLATIONS.values())):
            raise ValueError("Incomplete prespecified ablation family")
    else:
        tests = [*frozen["primary"]["tests"], *frozen["auxiliary"]["tests"]]
    stars = set()
    for method, metric in estimates:
        if method == "full" or metric == "elapsed_seconds":
            continue
        if ablations and metric not in k3.ABLATIONS[method]:
            continue
        first, second = (method, "full") if ablations else ("full", method)
        matches = [row for row in tests if (row["method"], row["reference"], row["metric"], row["variant"])
                   == (first, second, metric, "preflight")]
        if len(matches) != 1:
            raise ValueError(f"Expected one archived comparison for {method}/{metric}")
        row = matches[0]
        if (row["status"] != "complete" or row["n"] != len(stats.BRIEFS)
                or not isclose(row["method_mean"], estimates[first, metric][0])
                or not isclose(row["reference_mean"], estimates[second, metric][0])):
            raise ValueError(f"Archived comparison disagrees with plotted boxes: {method}/{metric}")
        if row["wilcoxon_p_holm"] >= stats.ALPHA:
            continue
        if not ablations:
            direction = 1 if stats.PHYSICAL[metric] == "greater" else -1
            if direction * row["mean_difference"] <= 0:
                continue
        stars.add((method, metric))
    return stars


def _axes(ax, letter, labels, ylabel, ymax, *, rotation=0, heading=""):
    ax.set_title(f"{letter}   {heading}".rstrip(), loc="left", pad=6, fontweight="bold")
    ax.set_ylabel(ylabel, labelpad=5)
    ax.set_xlim(-0.56, len(labels) - 0.44)
    ax.set_ylim(0, ymax)
    ax.set_xticks(range(len(labels)), labels, rotation=rotation, rotation_mode="anchor",
                  ha="right" if rotation else "center")
    ax.tick_params(axis="x", length=0, pad=5)
    ax.tick_params(axis="y", length=2.5)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=_GRID, linewidth=0.55)
    if labels[0] == "DieLineDiff":
        ax.get_xticklabels()[0].set(color=DIELINEDIFF_BLUE, weight="bold")


def _bars(ax, values, colors, *, offset=0, width=0.66, hatch=None):
    means, lows, highs = np.asarray(values).T
    x = np.arange(len(means)) + offset
    ax.bar(x, means, width, color=colors, hatch=hatch, edgecolor="white", linewidth=0)
    ax.errorbar(x, means, yerr=[means - lows, highs - means], fmt="none",
                ecolor=_INK, elinewidth=0.85, capthick=0.85, capsize=2.7, zorder=4)


def _comparison(archive, axes, methods, panels, *, ablations):
    estimates = _test_estimates(archive, methods, panels)
    stars = _stars(archive, estimates, ablations=ablations)
    colors = [DIELINEDIFF_BLUE] + [_GRAY] * (len(methods) - 1)
    for ax, letter, (metric, ylabel) in zip(axes, "ABC" if ablations else "ABCD", panels, strict=True):
        values = [estimates[method, metric] for method in methods]
        _axes(ax, letter, list(methods.values()), ylabel, max(v[2] for v in values) * 1.16,
              rotation=0 if ablations else 30)
        _bars(ax, values, colors)
        if ablations:
            ax.axhline(values[0][0], color=DIELINEDIFF_BLUE, linewidth=1, linestyle=(0, (4, 2)))
        for i, method in enumerate(methods):
            if (method, metric) in stars:
                ax.annotate("*", (i, values[i][2]), xytext=(0, 1), textcoords="offset points",
                            ha="center", va="bottom", weight="bold", fontsize=9)


def figure3(archive):
    """Four baseline comparisons in Table 1 column order."""
    with mpl.rc_context(FIGURE_STYLE):
        fig, axes = plt.subplots(2, 2, figsize=(7.45, 5.86))
        fig.subplots_adjust(left=0.104, right=0.985, top=0.945, bottom=0.115,
                            wspace=0.30, hspace=0.51)
        _comparison(archive, axes.flat, _MAIN_METHODS, _BASELINE_PANELS, ablations=False)
        return fig


def figure5(archive):
    """Plot absolute outcomes, with a DieLineDiff reference for each endpoint."""
    methods = {"full": "DieLineDiff", **{key: key.upper() for key in k3.ABLATIONS}}
    with mpl.rc_context(FIGURE_STYLE):
        fig, axes = plt.subplots(3, 1, figsize=(7.45, 7.80))
        fig.subplots_adjust(left=0.103, right=0.985, top=0.963, bottom=0.205, hspace=0.44)
        _comparison(archive, axes, methods, _ABLATION_PANELS, ablations=True)
        fig.add_artist(Line2D([0.036, 0.975], [0.153, 0.153], color=_GRID, linewidth=0.8))
        for i, change in enumerate(_ABLATION_CHANGES):
            column, row = divmod(i, 7)
            x, y = 0.107 + 0.45 * column, 0.128 - 0.018 * row
            fig.text(x, y, f"A{i + 1}", weight="bold", va="center")
            fig.text(x + 0.043, y, change, va="center")
        return fig


def _blur_estimates(archive):
    index = evidence._test_index(evidence._read_csv(archive / "two-sided-test.csv"))
    summary = evidence._read_csv(archive / "paper-evidence" / "two-sided-summary.csv")
    means = {(row["method"], row["group"]): float(row["b_box_mean_blur_rate"]) * 100
             for row in summary if row["group"] in ("ring_8", "cap_2")}
    estimates = {}
    for group, sides in (("ring_8", evidence.RING_SIDES), ("cap_2", evidence.CAP_SIDES)):
        estimates[group] = []
        for method in _MAIN_METHODS:
            # S4A aggregation B thresholds each seed before averaging within a box.
            boxes = []
            for brief in stats.BRIEFS:
                flags = [index[method][brief, seed, *side]["blurred"]
                         for side in sides for seed in stats.SEEDS]
                if "" in flags:
                    raise ValueError(f"Undefined blur indicator: {method}/{brief}/{group}")
                boxes.append(100 * fmean(flag == "True" for flag in flags))
            estimates[group].append(_estimate(boxes, expected=means[method, group]))
    return estimates


def _sweep_estimates(archive):
    """Reconstruct the eight box values for each published S4E mean and its BCa interval."""
    configs = evidence.B2_CONFIGS
    summary = evidence._read_csv(archive / "paper-evidence" / "route-b2-band-decomposition.csv")
    if (tuple(row["configuration"] for row in summary) != configs or
            any((row["analysis"], row["seed"], row["n_boxes"], row["n_ring_side_observations"])
                != ("descriptive", "42", "8", "64") for row in summary)):
        raise ValueError("S3 Fig requires the archived eight-box sweep")
    boxes = tuple(product(evidence.B2_BRIEFS, ("42",)))
    scores = evidence._b2_index(
        (r for r in evidence._read_csv(archive / "route-b2-screen-quality.csv")
         if (r["cohort"], r["variant"]) == ("test", "preflight")),
        ("method", "brief_id", "seed"), set(product(configs, evidence.B2_BRIEFS, ("42",))),
        "route-b2-screen-quality.csv",
    )
    folds = evidence._b2_index(
        (r for r in evidence._read_csv(archive / "route-b2-screen.csv")
         if r["kind"] == "fold" and r["config"] != "c1a"),
        ("config", "brief_id", "seed", "fold", "face"),
        {(config, *box, *side) for config in configs for box in boxes for side in evidence.RING_SIDES},
        "route-b2-screen.csv",
    )
    v1, changes = [], {"R": [], "E": []}
    for row in summary:
        config = row["configuration"]
        scores_by_box = [float(scores[config, *box]["stripe_index"]) for box in boxes]
        v1.append(_estimate(scores_by_box, expected=float(row["v1_mean"])))
        if config in ("zero", "L2_only_e50"):
            continue
        for band in changes:
            field = f"{band}_rms"
            paired = [100 * fmean(float(folds[config, *box, *side][field]) /
                                  float(folds["zero", *box, *side][field]) - 1
                                  for side in evidence.RING_SIDES) for box in boxes]
            changes[band].append(_estimate(paired, expected=100 * float(row[f"delta_{band.lower()}_rms_mean"])))
    return v1, changes


def _paired_bars(ax, first, second, labels, colors):
    _bars(ax, first, colors, offset=-0.18, width=0.33)
    _bars(ax, second, colors, offset=0.18, width=0.33, hatch="////")
    handles = [Patch(facecolor=_GRAY, edgecolor="white", hatch=hatch, label=label)
               for label, hatch in zip(labels, (None, "////"), strict=True)]
    ax.legend(handles=handles, loc="lower right", bbox_to_anchor=(1, 1.017), frameon=False,
              borderaxespad=0, ncol=2, handletextpad=0.45, columnspacing=1.3)


def figure6(archive):
    """S3 Fig: compare fold sides, then show the separate post-hoc sweep."""
    blur = _blur_estimates(archive)
    v1, changes = _sweep_estimates(archive)
    configs = evidence.B2_CONFIGS
    with mpl.rc_context(FIGURE_STYLE):
        fig, (a, b, c) = plt.subplots(3, 1, figsize=(7.45, 8.55))
        fig.subplots_adjust(left=0.107, right=0.982, top=0.960, bottom=0.171, hspace=0.51)
        _axes(a, "A", list(_MAIN_METHODS.values()), "Blur rate (%)\n(lower is better)", 100,
              heading="Blur across 40 held-out boxes")
        _paired_bars(a, blur["ring_8"], blur["cap_2"], ("Side panels (8 fold sides)", "Caps (2 fold sides)"),
                     [DIELINEDIFF_BLUE] + [_GRAY] * 6)
        _axes(b, "B", configs, "Mean v1\n(lower is better)", 1.08 * max(v[2] for v in v1),
              heading="Sensitivity sweep on eight held-out boxes (seed 42)", rotation=27)
        _bars(b, v1, _GRAY)
        _axes(c, "C", configs[1:-1], "RMS change (%)\n(increase vs. control)",
              1.08 * max(v[2] for series in changes.values() for v in series),
              heading="Paired changes on the same eight boxes", rotation=27)
        _paired_bars(c, changes["R"], changes["E"], ("Reference band (R)", "Near-crease band (E)"), _GRAY)
        fig.text(0.5, 0.068, "Error bars show box-level BCa 95% confidence intervals.", ha="center", fontsize=8)
        fig.text(0.5, 0.044, "zero = no guidance. L1 applies guidance at steps 8–29, L2 at the endpoint and L3 at both.",
                 ha="center", fontsize=8)
        fig.text(0.5, 0.023, "c = constant, r = ramp, p = peak, e = endpoint, vonly = valley only (gains in hundredths).",
                 ha="center", fontsize=8)
        return fig


def _layout_rect(ax, coords, color, label=None, **kwargs):
    x0, y0, x1, y1 = coords
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=color,
                           linewidth=0.75, edgecolor="#475157", **kwargs))
    if label:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, label, ha="center", va="center", fontweight="bold")


def _layout_axes(ax, width, height):
    ax.set_aspect("equal")
    ax.set(xlim=(-0.03 * width, 1.03 * width), ylim=(1.03 * height, -0.03 * height))
    ax.axis("off")


def figure_registration():
    """Draw the archived physical registration and the exact frozen canvas geometry."""
    from .dieline.geometry import build_geometry
    from .methods.v3_capgeom_geometry import build_capgeom_layout
    from .methods.v3_geometry import LATENT_SCALE, build_cap_layout, build_ring_layout

    geometry = build_geometry()
    topology = geometry.topology
    ring = build_ring_layout(topology, 1280, 1024)
    cap_names = ("T", "Btm")
    caps = {side: build_capgeom_layout(build_cap_layout(topology, ring, side, 16), ring, 16, 2)
            for side in cap_names}
    colors = {"L": "#DCEAF1", "F": "#A9CEE0", "R": "#DDE7DF", "B": "#B7CDCA",
              "T": "#ECE6D6", "Btm": "#ECE6D6"}
    fig, axes = plt.subplots(2, 2, figsize=(7.45, 6.0))
    fig.subplots_adjust(left=0.055, right=0.95, top=0.90, bottom=0.12, wspace=0.24, hspace=0.28)
    ax = axes[0, 0]
    for side, rect in geometry.faces_mm.items():
        _layout_rect(ax, rect, colors[side], side)
    for outline, color, style in ((geometry.outline, "#303A3E", "-"),
                                  (geometry.bleed_outline, DIELINEDIFF_BLUE, (0, (3, 2)))):
        x, y = outline.exterior.xy
        ax.plot(x, y, lw=0.9, ls=style, color=color)
    x0, y0, x1, y1 = geometry.bleed_outline.bounds
    ax.set(xlim=(x0 - 4, x1 + 4), ylim=(y1 + 4, y0 - 4), aspect="equal")
    ax.set_title("a   RTE die-line · 70 × 45 × 160 mm", loc="left", fontweight="bold")
    ax.axis("off")
    ax = axes[0, 1]
    cy0, cy1 = [value * LATENT_SCALE for value in ring.body_rows]
    for bounds in ((0, 0, ring.width_px, cy0), (0, cy1, ring.width_px, ring.height_px)):
        _layout_rect(ax, bounds, "#F4F5F3", hatch="////")
    for side, rect in ring.face_rects.items():
        _layout_rect(ax, tuple(value * LATENT_SCALE for value in rect), colors[side], side)
    _layout_axes(ax, ring.width_px, ring.height_px)
    ax.set_title(f"b   Side ring · {ring.width_px} × {ring.height_px} px", loc="left", fontweight="bold")
    for label, side, ax in zip(("c", "d"), cap_names, axes[1], strict=True):
        cap = caps[side]
        _layout_rect(ax, (0, 0, cap.width_px, cap.height_px), "#F4F5F3")
        x0, y0, x1, y1 = [value * LATENT_SCALE for value in cap.center_rect]
        band = cap.band * cap.scale * LATENT_SCALE
        _layout_rect(ax, (x0, y0, x1, y1), colors[side], side)
        strips = {
            "top": (x0, y0 - band, x1, y0), "right": (x1, y0, x1 + band, y1),
            "bottom": (x0, y1, x1, y1 + band), "left": (x0 - band, y0, x0, y1),
        }
        for edge, rect in strips.items():
            source, _, _, _ = cap.original.edge_sources[edge]
            _layout_rect(ax, rect, colors[source], source, hatch="//")
        _layout_axes(ax, cap.width_px, cap.height_px)
        ax.set_title(f"{label}   {side} cap · {cap.width_px} × {cap.height_px} px · 2×", loc="left", fontweight="bold")
    fig.legend(handles=[
        Line2D([], [], color=DIELINEDIFF_BLUE, ls=(0, (3, 2)), label="3 mm outer bleed"),
        Patch(facecolor="#F4F5F3", edgecolor="#475157", hatch="////", label="Ring buffer"),
        Patch(facecolor="#ECE6D6", edgecolor="#475157", label="Cap core"),
        Patch(facecolor="#A9CEE0", edgecolor="#475157", hatch="//", label="Frozen ring strip"),
    ], loc="lower center", bbox_to_anchor=(0.5, 0.025), ncol=4, frameon=False)
    return fig


def _export(fig, output, name):
    width, height = fig.get_size_inches()
    if not 2.63 <= width <= 7.5 or not height <= 8.75:
        raise ValueError(f"{name} canvas exceeds PLOS ONE specifications: {width} × {height} in")
    fig.savefig(output / f"{name}.pdf", format="pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(output / f"{name}.png", format="png", dpi=240)
    fig.set_dpi(600)
    fig.canvas.draw()
    tiff = output / f"{name}.tif"
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB").save(
        tiff, compression="tiff_lzw", dpi=(600, 600),
    )
    if tiff.stat().st_size > 10_000_000:
        raise ValueError(f"{name} TIFF exceeds the PLOS ONE size limit")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=REPO / "paper" / "figures")
    parser.add_argument("--registration", action="store_true", help="Include S1 geometric registration")
    args = parser.parse_args()
    font_manager.findfont("Arial", fallback_to_default=False)
    args.output.mkdir(parents=True, exist_ok=True)
    with mpl.rc_context(FIGURE_STYLE):
        for name, build in (("Fig3", figure3), ("Fig5", figure5), ("S3_Fig", figure6)):
            _export(build(ARCHIVE), args.output, name)
        if args.registration:
            _export(figure_registration(), args.output, "S1_Fig")


if __name__ == "__main__":
    main()
