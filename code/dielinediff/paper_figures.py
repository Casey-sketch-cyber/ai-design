"""Render the DieLineDiff paper's quantitative figures from their frozen inputs."""

import argparse
import csv
import json
from itertools import product
from math import isclose, isfinite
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

from .analysis import step2_stats as _main_frozen_stats
from .paper_evidence import FOLD_FACES, METHODS, TEST_CASES, _test_index


REPO = Path(__file__).resolve().parents[2]
ARCHIVE = REPO / "docs" / "experiments" / "E02"
DIELINEDIFF_BLUE = "#006E9E"
PLOT_METHODS = METHODS[:7]
PLOT_LABELS = ("DieLineDiff", "B2", "B2-post", "B2-regional", "B2-regional-M", "SyncMVD", "Paint3D")
PLOT_COLORS = (DIELINEDIFF_BLUE, "#616A70", "#727B86", "#887A62", "#4E6F62", "#858482", "#76677E")
PLOT_MARKERS = ("o", "x", "s", "+", "D", "v", "^")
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


_MAIN_INK = "#17252B"
_MAIN_ACCENT = "#006E9E"
_MAIN_GRAY = "#585F66"
_MAIN_GRID = "#DEE5E8"
_MAIN_STYLE = {
    **FIGURE_STYLE,
    "axes.titlesize": 10.5,
    "axes.labelcolor": _MAIN_INK,
    "axes.titlecolor": _MAIN_INK,
    "axes.edgecolor": "#75848C",
    "axes.linewidth": 0.65,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "xtick.color": _MAIN_INK,
    "ytick.color": _MAIN_INK,
    "text.color": _MAIN_INK,
    "legend.fontsize": 8.5,
}
_MAIN_METHODS = {
    "full": ("DieLineDiff", "o", 7.0, True),
    "b2_regional_m": ("B2-regional-M", "D", 8.0, False),
    "b2_regional": ("B2-regional", "+", 5.5, False),
    "b2_post": ("B2-post", "s", 8.0, False),
    "b2": ("B2", "x", 5.5, False),
    "b4": ("Paint3D", "^", 6.5, False),
    "b3": ("SyncMVD", "v", 6.5, False),
}
_MAIN_METRICS = (
    ("non_native_7_sdr", "7-seam SDR ↓"),
    ("non_native_7_lpips", "7-seam LPIPS ↓"),
    ("bleed_fill_v2_pct", "M3 bleed fill (%) ↑"),
)
_MAIN_RUNTIME = "elapsed_seconds"


def _main_stats(archive):
    return json.loads((archive / "step2-stats.json").read_text(encoding="utf-8"))


def _main_absolute_estimates(archive):
    expected = set(product(_main_frozen_stats.BRIEFS, _main_frozen_stats.SEEDS))
    metrics = (*[key for key, _ in _MAIN_METRICS], _MAIN_RUNTIME)
    seen = {method: {} for method in _MAIN_METHODS}
    with (archive / "results-step2.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            method = row["method"]
            if row["cohort"] != "test" or row["variant"] != "preflight" or method not in seen:
                continue
            case = row["brief_id"], int(row["seed"])
            if case not in expected or case in seen[method]:
                raise ValueError(f"Unexpected or duplicate Step 2 test row: {method}/{case}")
            numbers = tuple(float(row[metric]) for metric in metrics)
            if not all(isfinite(number) for number in numbers):
                raise ValueError(f"Non-finite Step 2 result for {method}/{case}")
            seen[method][case] = numbers

    estimates = {}
    for method, cases in seen.items():
        if cases.keys() != expected:
            raise ValueError(f"Step 2 needs all 40 boxes × 3 seeds for {method}")
        for i, metric in enumerate(metrics):
            box_means = [fmean(cases[brief, seed][i] for seed in _main_frozen_stats.SEEDS)
                         for brief in _main_frozen_stats.BRIEFS]
            interval = _main_frozen_stats.bca_intervals(box_means, with_hl=False)["mean"]
            estimates[method, metric] = (fmean(box_means), interval["low"], interval["high"])
    return estimates


def _main_holm_results(stats, estimates):
    tests = [*stats["primary"]["tests"], *stats["auxiliary"]["tests"]]
    holm = {}
    for metric, _ in _MAIN_METRICS:
        for method in _MAIN_METHODS:
            if method == "full":
                continue
            matches = [row for row in tests if (row["method"], row["reference"], row["metric"], row["variant"])
                       == ("full", method, metric, "preflight")]
            if len(matches) != 1:
                raise ValueError(f"Expected one archived Holm result for {method}/{metric}")
            row = matches[0]
            if row["status"] != "complete" or row["n"] != len(_main_frozen_stats.BRIEFS):
                raise ValueError(f"Incomplete archived Holm result for {method}/{metric}")
            if (not isclose(row["method_mean"], estimates["full", metric][0], rel_tol=1e-9)
                    or not isclose(row["reference_mean"], estimates[method, metric][0], rel_tol=1e-9)):
                raise ValueError(f"CSV and archived inference disagree for {method}/{metric}")
            holm[method, metric] = row["wilcoxon_p_holm"]
    return holm


def _main_symbol(method):
    _, shape, size, highlight = _MAIN_METHODS[method]
    color = _MAIN_ACCENT if highlight else _MAIN_GRAY
    return {
        "marker": shape, "markersize": size, "markeredgewidth": 1.15,
        "markerfacecolor": color if highlight else "none", "markeredgecolor": color,
        "color": color, "linestyle": "none",
    }


def _main_interval(axis, low, high, position, *, color, horizontal=True, cap=0.10):
    if low is None or high is None:
        return
    if horizontal:
        axis.hlines(position, low, high, color=color, linewidth=1.0)
        axis.vlines((low, high), position - cap, position + cap, color=color, linewidth=0.78)
    else:
        axis.vlines(position, low, high, color=color, linewidth=1.0)
        axis.hlines((low, high), position - cap, position + cap, color=color, linewidth=0.78)


def figure3(archive):
    """Plot the archived primary outcomes and per-box runtime."""
    estimates = _main_absolute_estimates(archive)
    holm = _main_holm_results(_main_stats(archive), estimates)
    methods = tuple(_MAIN_METHODS)
    with mpl.rc_context(_MAIN_STYLE):
        fig, panels = plt.subplots(2, 2, figsize=(7.42, 5.66))
        fig.subplots_adjust(left=0.185, right=0.970, top=0.933, bottom=0.169,
                            wspace=0.36, hspace=0.40)
        for panel, (metric, title), letter in zip(panels.flat[:3], _MAIN_METRICS, "ABC", strict=True):
            limits = [estimates[method, metric][bound] for method in methods for bound in (1, 2)]
            span = max(limits) - min(limits)
            panel.set_xlim(min(limits) - 0.10 * span, max(limits) + 0.17 * span)
            panel.set_ylim(len(methods) - 0.45, -0.58)
            panel.set_yticks(range(len(methods)),
                             [_MAIN_METHODS[method][0] if letter != "B" else "" for method in methods])
            panel.tick_params(axis="y", length=0, pad=5)
            panel.xaxis.set_major_locator(MaxNLocator(nbins=5))
            panel.set_axisbelow(True)
            panel.grid(axis="x", color=_MAIN_GRID, linewidth=0.65)
            panel.set_title(f"{letter}  {title}", loc="left", pad=9, fontweight="bold")
            for index, method in enumerate(methods):
                average, low, high = estimates[method, metric]
                symbol = _main_symbol(method)
                _main_interval(panel, low, high, index, color=symbol["color"])
                panel.plot(average, index, **symbol)
                if holm.get((method, metric), 1.0) < 0.05:
                    panel.annotate("*", (high, index), xytext=(5, 0), textcoords="offset points",
                                   va="center_baseline", fontsize=10, color=_MAIN_INK)
            if letter != "B":
                tick = panel.get_yticklabels()[0]
                tick.set_color(_MAIN_ACCENT)
                tick.set_weight("bold")

        tradeoff = panels[1, 1]
        tradeoff.set_title("D  Runtime and 7-seam SDR", loc="left", pad=9, fontweight="bold")
        tradeoff.set_xlabel("Runtime (s/box)")
        tradeoff.set_ylabel("7-seam SDR")
        tradeoff.set_axisbelow(True)
        tradeoff.grid(color=_MAIN_GRID, linewidth=0.65)
        tradeoff.xaxis.set_major_locator(MaxNLocator(nbins=5))
        tradeoff.yaxis.set_major_locator(MaxNLocator(nbins=5))
        x_limits = [estimates[method, _MAIN_RUNTIME][bound] for method in methods for bound in (1, 2)]
        y_limits = [estimates[method, "non_native_7_sdr"][bound] for method in methods for bound in (1, 2)]
        x_span, y_span = max(x_limits) - min(x_limits), max(y_limits) - min(y_limits)
        tradeoff.set_xlim(min(x_limits) - 0.08 * x_span, max(x_limits) + 0.08 * x_span)
        tradeoff.set_ylim(min(y_limits) - 0.08 * y_span, max(y_limits) + 0.08 * y_span)
        for method in methods:
            x, x_low, x_high = estimates[method, _MAIN_RUNTIME]
            y, y_low, y_high = estimates[method, "non_native_7_sdr"]
            symbol = _main_symbol(method)
            _main_interval(tradeoff, x_low, x_high, y, color=symbol["color"], cap=0.18)
            _main_interval(tradeoff, y_low, y_high, x, color=symbol["color"], horizontal=False, cap=0.9)
            tradeoff.plot(x, y, **symbol)
        handles = [Line2D([], [], label=_MAIN_METHODS[method][0], **_main_symbol(method))
                   for method in methods]
        handles.append(Line2D([], [], color=_MAIN_INK, marker="$*$", linestyle="none",
                              label="Holm p < 0.05"))
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.51, 0.02), ncols=4,
                   frameon=False, handletextpad=0.5, columnspacing=1.4)
        return fig


_MAIN_ABLATIONS = (
    ("Ring topology & schedule", (
        ("a1", "wrap_lb_delta_e00", "L–B ΔE00"),
        ("a2", "non_native_7_sdr", "7-seam SDR"),
        ("a2", "elapsed_seconds", "Runtime (s)"),
        ("a3", "side_clip_score", "Side CLIPScore"),
    )),
    ("Bleed continuation", (
        ("a4", "bleed_fill_v2_pct", "M3 bleed fill (pp)"),
        ("a4", "d2_white_halo_pct", "White halo (pp)"),
    )),
    ("Cap geometry & init.", (
        ("a7", "cap_6_delta_e00", "Cap 6-seam ΔE00"),
        ("a8", "top_interior_texture_energy", "Top interior energy"),
        ("a8", "bottom_interior_texture_energy", "Bottom interior energy"),
        ("a8", "stripe_index", "v1"),
    )),
    ("Prompts & texture uplift", (
        ("a9", "cap_6_delta_e00", "Cap 6-seam ΔE00"),
        ("a10", "top_cap_to_ring_texture_ratio", "Top cap-to-ring ratio"),
        ("a10", "bottom_cap_to_ring_texture_ratio", "Bottom cap-to-ring ratio"),
        ("a10", "stripe_index", "v1"),
    )),
    ("Other components", (
        ("a5", "oog_pct", "Raw OOG (pp)"),
        ("a6", "cap_6_delta_e00", "Cap 6-seam ΔE00"),
        ("a6", "elapsed_seconds", "Runtime (s)"),
        ("a11", "top_native_edge_energy_0_3", "Top near-fold energy"),
        ("a11", "elapsed_seconds", "Runtime (s)"),
        ("a12", "cap_6_lpips", "Cap 6-seam LPIPS"),
        ("a13", "stripe_index", "v1"),
    )),
)


def _main_ablation_estimate(index, method, metric):
    variant = "raw" if metric == "oog_pct" else "preflight"
    row = index.get((method, metric, variant))
    if row is None or row["status"] != "complete" or row["n"] != len(_main_frozen_stats.BRIEFS):
        return None
    center = row["mean_difference"]
    low = row["bca_95"]["mean"]["low"]
    high = row["bca_95"]["mean"]["high"]
    if None in (center, low, high):
        return None
    direction = row["expected_ablation_minus_full"]
    rank = row["rank_biserial_at_zero"]
    sign = {None: 1, "increase": 1, "decrease": -1}[direction]
    if rank is not None and not -1.0 <= rank <= 1.0:
        raise ValueError(f"Invalid archived rank-biserial correlation: {method}/{metric}")
    effect = sign * rank if rank is not None else None
    return (center, low, high), effect, row["wilcoxon_p_holm"], direction


def _main_number(value, *, signed=False):
    formatted = f"{value:+.3g}" if signed else f"{value:.3g}"
    return formatted.replace("-", "−")


def figure5(archive):
    """Align directed effects to worsening and retain the raw sign for two-sided endpoints."""
    index = {(row["method"], row["metric"], row["variant"]): row
             for row in _main_stats(archive)["ablations"]["tests"]
             if row["reference"] == "full"}
    positions = []
    offset = 0
    for label, rows in _MAIN_ABLATIONS:
        positions.append((offset, label, True, None))
        offset += 1.00
        for method, metric, name in rows:
            positions.append((offset, f"{method.upper()}  {name}", False,
                              _main_ablation_estimate(index, method, metric)))
            offset += 1.00
        offset += 0.27
    with mpl.rc_context(_MAIN_STYLE):
        fig = plt.figure(figsize=(7.42, 8.55))
        grid = fig.add_gridspec(1, 3, width_ratios=(2.20, 2.98, 2.17), wspace=0.045,
                               left=0.044, right=0.974, top=0.930, bottom=0.125)
        labels = fig.add_subplot(grid[0, 0])
        forest = fig.add_subplot(grid[0, 1], sharey=labels)
        values = fig.add_subplot(grid[0, 2], sharey=labels)
        labels.set_axis_off()
        values.set_axis_off()
        forest.spines["left"].set_visible(False)
        forest.tick_params(left=False, labelleft=False, axis="y")
        forest.set_ylim(offset - 0.30, -0.6)
        forest.set_xlim(-1, 1)
        forest.set_xticks((-1, -0.5, 0, 0.5, 1), ("−1", "−0.5", "0", "0.5", "1"))
        forest.set_xlabel("Rank-biserial r", labelpad=7)
        forest.set_axisbelow(True)
        forest.grid(axis="x", color=_MAIN_GRID, linewidth=0.65)
        forest.axvline(0, color="#697881", linewidth=0.85)
        labels.set_title("Ablation and endpoint", loc="left", pad=12, fontweight="bold")
        values.set_title("Original Δ [95% BCa CI]", loc="left", pad=12, fontweight="bold")

        for position, label, heading, result in positions:
            if heading:
                for axis in (labels, forest, values):
                    axis.axhspan(position - 0.42, position + 0.42, color="#EFF3F4", linewidth=0, zorder=-2)
                labels.text(0.018, position, label, ha="left", va="center", fontsize=9, fontweight="bold")
                continue
            labels.text(0.024, position, label, ha="left", va="center")
            if result is None:
                values.text(0.030, position, "Unavailable", ha="left", va="center")
                continue
            native, effect, p, direction = result
            significant = p is not None and p < 0.05
            if effect is None:
                forest.text(0, position, "Undefined r",
                            ha="center", va="center", fontsize=8, color=_MAIN_GRAY,
                            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0})
            else:
                marker = "D" if direction is None else "o"
                color = "#75496E" if direction is None else _MAIN_ACCENT
                forest.plot(effect, position, marker=marker, linestyle="none",
                            clip_on=False, markersize=4.6, markeredgecolor=color, markeredgewidth=1.0,
                            markerfacecolor=color if significant else "white")
            values.text(0.025, position,
                        f"{_main_number(native[0], signed=True)} [{_main_number(native[1])}, {_main_number(native[2])}]",
                        ha="left", va="center", fontsize=8.25)
        legend = (
            Line2D([], [], color=_MAIN_ACCENT, marker="o", markersize=5, linestyle="none",
                   label="Directed endpoint (+ = worse)"),
            Line2D([], [], color="#75496E", marker="D", markersize=5, linestyle="none",
                   label="two-sided endpoint (raw sign)"),
        )
        fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.51, 0.035),
                   ncols=2, frameon=False, handletextpad=0.5, columnspacing=1.5)
        fig.text(0.51, 0.022, "Filled: Holm p < 0.05    Open: Holm p ≥ 0.05",
                 ha="center", va="center", fontsize=8)
        return fig


def _read_crease_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _fold_boxes(fig, spec, archive):
    source = _test_index(_read_crease_rows(archive / "two-sided-test.csv"))
    values = {}
    for method in PLOT_METHODS:
        for fold, faces in FOLD_FACES.items():
            for face in faces:
                rows = [source[method][(*case, fold, face)] for case in TEST_CASES]
                energy = np.asarray([float(row["energy_ratio"]) for row in rows])
                if not np.all(np.isfinite(energy) & (energy > 0)):
                    raise ValueError(f"S3 Fig requires finite positive archived E/R: {method}/{fold}/{face}")
                values[method, fold, face] = np.log(energy)
    offsets = np.linspace(-0.54, 0.54, len(PLOT_METHODS))
    faces_at = np.array([0.0, 1.46])
    bound_low, bound_high = -4.0, 3.0
    previous = None
    for column, (fold, faces) in enumerate(FOLD_FACES.items()):
        ax = fig.add_subplot(spec[0, column], sharey=previous)
        if previous is None:
            previous = ax
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#DFE3E6", linewidth=0.55)
        ax.axhline(0, ls=(0, (3, 2)), color="#222B30", lw=0.85, zorder=1)
        for method, color, marker, offset in zip(PLOT_METHODS, PLOT_COLORS, PLOT_MARKERS, offsets, strict=True):
            series = [values[method, fold, face] for face in faces]
            ax.boxplot(
                series, positions=faces_at + offset, widths=0.135, manage_ticks=False,
                patch_artist=True, whis=1.5, showcaps=False,
                boxprops={"facecolor": mpl.colors.to_rgba(color, 0.21), "edgecolor": color, "linewidth": 0.68},
                medianprops={"color": color, "linewidth": 0.85},
                whiskerprops={"color": color, "linewidth": 0.6},
                flierprops={"marker": ".", "markersize": 1.2, "markeredgecolor": color, "alpha": 0.40},
            )
            ax.scatter(faces_at + offset, [np.median(a) for a in series], marker=marker,
                       color=color, s=7 if method != "full" else 10, linewidths=0.6, zorder=4)
        ax.set_title(fold.replace("-", "–"), fontweight="bold", pad=17)
        ax.set_xticks(faces_at, faces)
        ax.set_xlim(-0.70, 2.16)
        ax.set_ylim(bound_low, bound_high)
        ax.set_yticks((-4, -3, -2, -1, 0, 1, 2, 3))
        ax.tick_params(axis="x", length=0, pad=14)
        for position, face in zip(faces_at, faces, strict=True):
            side_values = np.concatenate([values[method, fold, face] for method in PLOT_METHODS])
            for count, y, symbol, alignment in (
                (np.count_nonzero(side_values < bound_low), -0.022, "↓", "top"),
                (np.count_nonzero(side_values > bound_high), 1.022, "↑", "bottom"),
            ):
                if count:
                    ax.text(position, y, f"{symbol}{count}", transform=ax.get_xaxis_transform(),
                            ha="center", va=alignment, fontsize=8, color="#3F494F")
        if column:
            ax.tick_params(axis="y", left=False, labelleft=False)
            ax.spines["left"].set_visible(False)
        else:
            ax.set_ylabel("ln(E/R)")
    legend = [Line2D([], [], ls="none", marker=marker, ms=5, color=color, label=label)
              for label, color, marker in zip(PLOT_LABELS, PLOT_COLORS, PLOT_MARKERS, strict=True)]
    fig.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.54, 0.995), ncol=7,
               borderaxespad=0.0, handletextpad=0.32, columnspacing=0.82, frameon=False)


def _tradeoff(fig, box, archive):
    rows = _read_crease_rows(archive / "paper-evidence" / "route-b2-band-decomposition.csv")
    if (len(rows) != 10 or len({row["configuration"] for row in rows}) != 10
            or any((row["analysis"], row["seed"], row["n_boxes"], row["n_ring_side_observations"])
                   != ("descriptive", "42", "8", "64") for row in rows)):
        raise ValueError("S3 Fig panel b needs the archived Task 49 eight-box descriptive results")
    shape = {"zero": "o", "L1": "D", "L3": "^", "L2": "s"}
    labels = {"zero": "Unguided", "L1": "Steps 8–29", "L3": "8–29 + endpoint", "L2": "Endpoint only"}
    band = box.subgridspec(1, 3, width_ratios=(5.7, 0.17, 1.85), wspace=0.42)
    ax = fig.add_subplot(band[0])
    scale = mpl.colors.Normalize(vmin=0, vmax=max(float(row["delta_m4_mean"]) for row in rows))
    colormap = mpl.colormaps["cividis"]
    points = [tuple(float(row[field]) for field in ("v1_mean", "energy_ratio_median", "delta_m4_mean"))
              for row in rows]
    if not np.isfinite(points).all():
        raise ValueError("Non-finite archived values in S3 Fig panel b")
    for row, (v1, ratio, drift) in zip(rows, points, strict=True):
        key = row["configuration"].split("_", 1)[0]
        ax.scatter(v1, ratio, s=37, marker=shape[key], color=colormap(scale(drift)), edgecolors="#21272A",
                   linewidths=0.7, zorder=3)
    v1_values, ratios, _ = zip(*points, strict=True)
    xpad = (max(v1_values) - min(v1_values)) * 0.075
    ypad = (max(1.0, max(ratios)) - min(ratios)) * 0.11
    ax.set_xlim(min(v1_values) - xpad, max(v1_values) + xpad)
    ax.set_ylim(min(ratios) - ypad, max(1.0, max(ratios)) + ypad)
    ax.set_xlabel("One-sided strip v1")
    ax.set_ylabel("Median ring E/R")
    ax.set_title("8 boxes, seed 42, descriptive", loc="left", pad=6)
    ax.grid(color="#DFE3E6", linewidth=0.55)
    ax.set_axisbelow(True)
    ax.axhline(1.0, ls=(0, (3, 2)), color="#434C50", lw=0.75)
    colorbar = fig.colorbar(mpl.cm.ScalarMappable(norm=scale, cmap=colormap), cax=fig.add_subplot(band[1]),
                           ticks=(0.00, 0.01, 0.02), format="%.2f")
    colorbar.solids.set_rasterized(False)
    colorbar.solids.set_edgecolor("face")
    colorbar.set_label("ΔM4", labelpad=4)
    colorbar.outline.set_linewidth(0.6)
    legend = fig.add_subplot(band[2])
    legend.set_axis_off()
    legend.legend(handles=[
        Line2D([], [], ls="none", marker=shape[key], ms=5, markerfacecolor="#E3E8EA",
               markeredgecolor="#222B30", label=label) for key, label in labels.items()
    ], loc="center left", bbox_to_anchor=(0.04, 0.5), frameon=False, borderaxespad=0, handletextpad=0.45)
    return ax


def figure6(archive):
    fig = plt.figure(figsize=(7.45, 5.42))
    grid = fig.add_gridspec(2, 5, left=0.10, right=0.97, bottom=0.12, top=0.85,
                           hspace=0.57, wspace=0.14, height_ratios=(1.25, 1.0))
    _fold_boxes(fig, grid, archive)
    tradeoff = _tradeoff(fig, grid[1, :], archive)
    fig.text(0.018, 0.890, "a", fontweight="bold", fontsize=11)
    fig.text(0.018, tradeoff.get_position().y1 + 0.018, "b", fontweight="bold", fontsize=11)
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
