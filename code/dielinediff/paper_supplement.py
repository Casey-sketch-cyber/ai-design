"""Generate the four supplementary workbooks and S1 Data from committed evidence."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from itertools import product
import json
from pathlib import Path
import re
from statistics import fmean, median
from textwrap import fill
from typing import Sequence

from xlsxwriter import Workbook

REPO = Path(__file__).resolve().parents[2]
ARCHIVE = Path("docs/experiments/E02")
S4_TITLE = "S4 Table. One-sided and two-sided crease measures and band-energy decomposition"
SEEDS = (42, 1234, 2026)
TEST_BOXES = tuple(f"E01-{number:03d}" for number in range(11, 51))
STRESS_BOXES = tuple(f"S2-{number:03d}" for number in range(1, 11))

MAIN_METHODS = {
    "full": "DieLineDiff",
    "b2_regional_m": "B2-regional-M",
    "b2_regional": "B2-regional",
    "b2_post": "B2-post",
    "b2": "B2",
    "b4": "Paint3D",
    "b3": "SyncMVD",
}
ABLATIONS = {
    "a1": "A1 (no circular pad)",
    "a2": "A2 (MultiDiffusion)",
    "a3": "A3 (single ring prompt)",
    "a4": "A4 (white-wall clamp)",
    "a5": "A5 (no late LUT)",
    "a6": "A6 (+StyleAligned)",
    "a7": "A7 (3 mm cap halos)",
    "a8": "A8 (harmonic only)",
    "a9": "A9 (no de-bordered cap)",
    "a10": "A10 (no cap texture uplift)",
    "a11": "A11 (+SEGA)",
    "a12": "A12 (no sparsity gate)",
    "a13": "A13 (word cleanup regular)",
}
METHODS = MAIN_METHODS | ABLATIONS
SHORT_METHODS = MAIN_METHODS | {method: method.upper() for method in ABLATIONS}
REFERENCES = ("b2_regional", "b2_post", "b2_regional_m")

METRICS = {
    "non_native_7_sdr": "7-seam SDR",
    "non_native_7_lpips": "7-seam LPIPS",
    "seam_sdr": "12-seam SDR",
    "seam_lpips": "12-seam LPIPS",
    "bleed_fill_v2_pct": "M3 bleed (%)",
    "bleed_fill_pct": "Original bleed (%)",
    "d2_white_halo_pct": "White halo (%)",
    "stripe_index": "One-sided v1",
    "cross_seam_edge_cont": "M2 edge continuity",
    "m4_repeat_score": "M4 repetition",
    "clip_score": "CLIPScore",
    "hps_v2": "HPS v2",
    "image_reward": "ImageReward",
    "oog_pct": "Out-of-gamut (%)",
    "roundtrip_delta_e00": "Round-trip ΔE00",
    "flap_edge_pct": "Flap edge (%)",
    "elapsed_seconds": "Time (s per box)",
    "peak_memory_mib": "Peak VRAM (MiB)",
    "wrap_lb_delta_e00": "L–B ΔE00",
    "wrap_lb_sdr": "Wrap L–B SDR",
    "wrap_lb_lpips": "Wrap L–B LPIPS",
    "side_clip_score": "Side CLIPScore",
    "d2_color_jump_pct": "Color jump (%)",
    "cap_6_delta_e00": "Cap 6-seam ΔE00",
    "cap_6_lpips": "Cap 6-seam LPIPS",
    "cap_bleed_fill_pct": "Cap bleed (%)",
    "top_interior_texture_energy": "Top interior texture energy",
    "bottom_interior_texture_energy": "Bottom interior texture energy",
    "front_top_stripe_index": "F–T v1",
    "back_bottom_stripe_index": "B–Btm v1",
    "top_native_reference_energy_9_12": "Top 9–12 mm reference energy",
    "bottom_native_reference_energy_9_12": "Bottom 9–12 mm reference energy",
    "top_native_edge_energy_0_3": "Top 0–3 mm edge energy",
    "bottom_native_edge_energy_0_3": "Bottom 0–3 mm edge energy",
    "top_cap_to_ring_texture_ratio": "Top cap-to-ring texture ratio",
    "bottom_cap_to_ring_texture_ratio": "Bottom cap-to-ring texture ratio",
}
S1_METRICS = (
    "non_native_7_sdr", "non_native_7_lpips", "seam_sdr", "seam_lpips", "bleed_fill_v2_pct",
    "bleed_fill_pct", "d2_white_halo_pct", "stripe_index", "cross_seam_edge_cont", "m4_repeat_score",
    "clip_score", "hps_v2", "image_reward", "oog_pct", "roundtrip_delta_e00", "flap_edge_pct",
    "elapsed_seconds", "peak_memory_mib",
)
S2_SEED_METRICS = (
    "non_native_7_sdr", "non_native_7_lpips", "bleed_fill_v2_pct", "stripe_index",
    "clip_score", "hps_v2", "image_reward", "elapsed_seconds",
)
S2_PAIRED_METRICS = (
    "non_native_7_sdr", "non_native_7_lpips", "bleed_fill_v2_pct",
    "stripe_index", "clip_score", "image_reward",
)


@dataclass
class Section:
    title: str
    headers: Sequence[str]
    rows: Sequence[Sequence[str | int | float | None]]
    note: str = ""


def markdown_section(source: str, heading: str, next_heading: str | None = None) -> str:
    start = re.search(rf"^{re.escape(heading)}\b", source, re.MULTILINE)
    if not start:
        raise ValueError(f"Missing section: {heading}")
    content = source[start.start():]
    boundary = rf"^{re.escape(next_heading)}\b" if next_heading else r"\n#{2,3} "
    end = re.search(boundary, content, re.MULTILINE)
    if not end:
        raise ValueError(f"Missing section after {heading}: {next_heading}")
    return content[:end.start()].strip().removesuffix("---").rstrip()


def _spreadsheet_text(value: str) -> str:
    # The overview and notes use inline code, emphasis, math variables and powers of ten.
    value = re.sub(r"10\^\{(-?\d+)\}", r"10^\1", value)
    return value.replace(r"\times", "×").translate(str.maketrans("", "", "$*`"))


def _table_note(source: str, section: str, columns: str = "") -> str:
    """Keep the published note and identify any split or renamed spreadsheet columns."""
    block = markdown_section(source, f"### {section}")
    notes = re.findall(r"^\*Notes?:\* .*?(?=\n\s*\n|\Z)", block, re.MULTILINE | re.DOTALL)
    if len(notes) != 1:
        raise ValueError(f"Expected one note in {section}, found {len(notes)}.")
    note = _spreadsheet_text(notes[0])
    return "\n".join(fill(line, 135, break_on_hyphens=False) for line in (note, columns) if line)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _test_scores(archive: Path) -> dict[tuple[str, str, str, int], dict[str, str]]:
    scores = {}
    for row in _read_csv(archive / "results-step2.csv"):
        if row["cohort"] != "test":
            continue
        key = row["method"], row["variant"], row["brief_id"], int(row["seed"])
        if key in scores:
            raise ValueError(f"Duplicate held-out test score: {key}")
        scores[key] = row
    expected = set(product(METHODS, ("raw", "preflight"), TEST_BOXES, SEEDS))
    if scores.keys() != expected:
        raise ValueError("The held-out test archive does not have the registered 4,800 rows.")
    return scores


def _s1(scores) -> list[Section]:
    raw_keys = {"oog_pct", "roundtrip_delta_e00"}
    variants = ["raw" if metric in raw_keys else "preflight" for metric in S1_METRICS]
    headers = ["Method"] + [
        f"{METRICS[metric]} ({variant})" for metric, variant in zip(S1_METRICS, variants)
    ]
    rows = []
    for method, label in METHODS.items():
        values = []
        for metric, variant in zip(S1_METRICS, variants):
            box_means = [
                fmean(float(scores[method, variant, box, seed][metric]) for seed in SEEDS)
                for box in TEST_BOXES
            ]
            values.append(fmean(box_means))
        rows.append([label, *values])
    return [Section(
        "Held-out test means across 20 methods", headers, rows,
        "Each of the 40 boxes contributes its mean over seeds 42, 1234 and 2026. "
        "Percent columns use a 0–100 scale.",
    )]


def _s2(scores, strata, source: str) -> list[Section]:
    seed_rows = []
    for method, label in MAIN_METHODS.items():
        for seed in SEEDS:
            means = [
                fmean(float(scores[method, "preflight", box, seed][metric]) for box in TEST_BOXES)
                for metric in S2_SEED_METRICS
            ]
            seed_rows.append([label, seed, len(TEST_BOXES), *means])

    variance_rows = []
    for reference in REFERENCES:
        for metric in S2_PAIRED_METRICS:
            row = strata["paired_seed_variance"][reference][metric]
            partition = row["paired_difference_variance_partition"]
            variance_rows.append([
                METHODS[reference], METRICS[metric], partition["between_box_variance"],
                partition["within_box_seed_variance"], partition["within_box_seed_fraction"],
            ])

    subset_rows = []
    for subset, label in [("continuous", "Continuous wraparound"), ("non_continuous", "Non-continuous")]:
        block = strata["by_subset"][subset]
        for reference in REFERENCES:
            stats = block["comparisons"][f"full/{reference}"]
            subset_rows.append([
                label, len(block["brief_ids"]), METHODS[reference],
                *(stats[metric]["mean_difference"] for metric in S2_PAIRED_METRICS),
            ])
    return [
        Section(
            "S2A. Seed-level preflight means",
            ["Method", "Seed", "Boxes", *(METRICS[metric] for metric in S2_SEED_METRICS)],
            seed_rows,
        ),
        Section(
            "S2B. Variance decomposition of paired box–seed differences",
            ["Baseline reference", "Metric", "Between-box variance", "Within-box seed variance",
             "Within-box share"], variance_rows,
            _table_note(source, "S2B"),
        ),
        Section(
            "S2C. Continuity-stratum paired mean shifts",
            ["Stratum", "Boxes", "Reference", "Δ 7-seam SDR", "Δ 7-seam LPIPS",
             "Δ M3 bleed (pp)", "Δ One-sided v1", "Δ CLIPScore", "Δ ImageReward"],
            subset_rows, "Shifts are DieLineDiff minus baseline. pp = percentage points.",
        ),
    ]


def _s3(stats, source: str) -> list[Section]:
    ablation_rows = []
    for row in stats["ablations"]["tests"]:
        if row["metric"] == "blind_collage_flag":
            continue
        counts = row["win_tie_loss"]
        bca = row["bca_95"]["mean"]
        ablation_rows.append([
            row["method"].upper(), METRICS[row["metric"]], row["variant"], row["n"],
            row["method_mean"], row["reference_mean"], row["mean_difference"],
            bca["low"], bca["high"], row["hodges_lehmann"],
            row["expected_ablation_minus_full"] or "Two-sided endpoint",
            counts["win"], counts["tie"], counts["loss"], counts["greater"], counts["less"],
            row["wilcoxon_p_holm"], row["sign_flip_p_holm"],
        ])
    caps = stats["cap_ring_texture_ratios"]
    ratio_rows = []
    method_order = ("full", "b2", "b2_post", "b2_regional", "b3", "b4", "b2_regional_m", *ABLATIONS)
    for method in method_order:
        for cap, label in [("top", "Top (T)"), ("bottom", "Bottom (Btm)")]:
            row = caps[method]["caps"][f"{cap}_cap_to_ring_texture_ratio"]
            quantiles = row["quantiles"]
            ratio_rows.append([
                SHORT_METHODS[method], label, row["mean"],
                *(quantiles[key] for key in ("0.25", "0.5", "0.75", "0.9", "1")),
            ])
    return [
        Section(
            "S3A. Paired ablation comparisons",
            ["Ablation", "Metric", "Variant", "Boxes", "Ablation mean", "DieLineDiff mean",
             "Mean difference", "Mean BCa 95% lower", "Mean BCa 95% upper", "Hodges–Lehmann shift",
             "Expected ablation change", "Wins", "Ties", "Losses", "Positive pairs",
             "Negative pairs", "Wilcoxon Holm p", "Sign-flip Holm p"], ablation_rows,
            _table_note(
                source, "S3A",
                "For two-sided endpoints, read Positive pairs, Ties and Negative pairs. Wins and Losses are blank.",
            ),
        ),
        Section(
            "S3B. Preflight cap-to-ring interior texture energy ratios",
            ["Method", "Cap face", "Mean ratio", "P25", "Median (P50)", "P75", "P90", "Max"],
            ratio_rows, _table_note(source, "S3B"),
        ),
    ]


def _s4_overview(source: str) -> Section:
    overview = markdown_section(source, "### S4 Overview", "### S4A")
    title, *lines = overview.splitlines()
    header, divider, *rows = [
        [_spreadsheet_text(cell.strip()) for cell in line.strip("|").split("|")]
        for line in lines if line.startswith("|")
    ]
    if not all(re.fullmatch(r":?-+:?", cell) for cell in divider):
        raise ValueError("Missing S4 Overview table header")
    for row in rows:
        # The other cells contain paired medians or intervals at their printed precision.
        for column in (1, 2, 3):
            if row[column]:
                row[column] = float(row[column])
    note, = [_spreadsheet_text(line) for line in lines if line.startswith("*Notes:*")]
    return Section(_spreadsheet_text(title[4:]), header, rows, note)


def _s4_groups(rows, source: str) -> Section:
    groups = {"ring_8": "Ring (8 sides)", "cap_2": "Cap (2 sides)", "all_10": "All (10 sides)"}
    out = []
    for row in rows:
        group = row["group"]
        if row["scope"] != "test" or group not in groups:
            continue
        out.append([
            SHORT_METHODS[row["method"]],
            groups[group],
            int(row["o_box_seed_side_n_defined"]),
            float(row["o_box_seed_side_e_over_r_median"]),
            float(row["o_box_seed_side_e_over_r_p10"]),
            float(row["o_box_seed_side_e_over_r_p90"]),
            100 * float(row["o_box_seed_side_blur_rate"]),
            int(row["b_box_side_seed_mean_n_defined"]),
            float(row["b_box_side_seed_mean_e_over_r_median"]),
            float(row["b_box_side_seed_mean_e_over_r_p10"]),
            float(row["b_box_side_seed_mean_e_over_r_p90"]),
            100 * float(row["b_box_mean_blur_rate"]),
            100 * float(row["b_seed_mean_ratio_below_0_5_share"]),
        ])
    return Section(
        "S4A. Grouped two-sided crease energy ratios",
        ["Method", "Group", "O: N", "O: Median E/R", "O: P10", "O: P90", "O: Blur (%)",
         "B: N", "B: Median E/R", "B: P10", "B: P90", "B: Box-mean blur (%)",
         "B: Mean ratio below 0.5 (%)"], out,
        _table_note(source, "S4A", "The Mean<0.5 Share column is labeled B: Mean ratio below 0.5 (%) here."),
    )


def _s4_paired(rows) -> Section:
    estimates = (
        "k3_mean", "reference_mean", "mean_difference", "mean_bca_95_low", "mean_bca_95_high",
        "hodges_lehmann", "hodges_lehmann_bca_95_low", "hodges_lehmann_bca_95_high",
    )
    out = []
    for row in rows:
        blur = row["metric"] == "blur_rate"
        scale = 100 if blur else 1
        out.append([
            "Near-crease blur rate (%)" if blur else "Mean d",
            SHORT_METHODS[row["reference"]],
            int(row["n_boxes"]),
            *(scale * float(row[key]) for key in estimates),
            *(int(row[key]) for key in ("wins", "ties", "losses")),
            float(row["wilcoxon_p_two_sided_unadjusted"]),
            row["analysis"],
        ])
    return Section(
        "S4B. Exploratory box-level paired comparisons",
        ["Metric", "Reference", "Boxes", "DieLineDiff mean", "Reference mean", "Mean difference",
         "Mean BCa 95% lower", "Mean BCa 95% upper", "Hodges–Lehmann shift",
         "Shift BCa 95% lower", "Shift BCa 95% upper", "Wins", "Ties", "Losses",
         "Unadjusted Wilcoxon p", "Analysis"], out,
        "Differences are DieLineDiff minus reference. Blur differences and intervals are in percentage points.",
    )


def _s4_dominance(rows, source: str) -> Section:
    numeric_keys = (
        "o_b_e_over_r_median", "o_b_e_over_r_p90", "o_r_e_over_r_median", "o_r_e_over_r_p90",
    )
    out = [
        [
            METHODS[row["method"]], row["fold"].replace("tied_max", "Tied maximum"),
            int(row["n_box_seeds"]), float(row["mean_box_v1"]),
            float(row["mean_fold_v1"]) if row["mean_fold_v1"] else None,
            int(row["max_count"]), 100 * float(row["max_share"]),
            *(float(row[key]) if row[key] else None for key in numeric_keys),
        ]
        for row in rows
    ]
    return Section(
        "S4C. Fold dominance and B–R energy ratio quantiles",
        ["Method", "Fold", "Box-seeds", "Mean box v1", "Mean fold v1", "Maximum count",
         "Maximum share (%)", "B-side E/R median (O)", "B-side E/R P90 (O)",
         "R-side E/R median (O)", "R-side E/R P90 (O)"], out,
        _table_note(source, "S4C", "This sheet labels Sole-Max Count as Maximum count and tied_max as Tied maximum."),
    )


def _s4_stress(rows) -> Section:
    fold_sides = (
        ("F-T", "F"), ("F-T", "T"), ("B-Btm", "B"), ("B-Btm", "Btm"), ("F-L", "F"), ("F-L", "L"),
        ("F-R", "F"), ("F-R", "R"), ("B-R", "B"), ("B-R", "R"),
    )
    ratios = defaultdict(dict)
    for row in rows:
        if row["scope"] != "stress":
            continue
        if row["seed"] != "7777" or row["energy_ratio_state"] != "finite":
            raise ValueError("Invalid seed or energy ratio in the stress scope.")
        key = row["method"], row["fold"], row["face"]
        if row["brief_id"] in ratios[key]:
            raise ValueError(f"Duplicate stress observation: {key}, {row['brief_id']}")
        ratios[key][row["brief_id"]] = float(row["energy_ratio"])

    out = []
    for method in ("full", "b2_post", "b2_regional", "b2_regional_m"):
        values = [ratios[method, fold, face] for fold, face in fold_sides]
        if any(box_values.keys() != set(STRESS_BOXES) for box_values in values):
            raise ValueError(f"Incomplete stress coverage for {MAIN_METHODS[method]}.")
        out.append([METHODS[method], *(median(box_values.values()) for box_values in values)])
    return Section(
        "S4D. Out-of-domain stress-test energy ratio medians",
        ["Method", *(f"{fold} ({face} side)" for fold, face in fold_sides)], out,
        "Descriptive medians over S2-001 to S2-010 at seed 7777.",
    )


def _s4_decomposition(rows) -> Section:
    levels = ("v1_mean", "energy_ratio_median", "energy_ratio_p10", "energy_ratio_p90",
              "mean_abs_log_energy_ratio")
    changes = (
        "delta_e_rms_mean", "delta_e_rms_median", "delta_r_rms_mean", "delta_r_rms_median",
        "delta_e_energy_mean", "delta_e_energy_median", "delta_r_energy_mean", "delta_r_energy_median",
    )
    out = [
        [
            row["configuration"], int(row["seed"]), int(row["n_boxes"]),
            int(row["n_ring_side_observations"]), *(float(row[key]) for key in levels),
            *(100 * float(row[key]) for key in changes), float(row["m4_mean"]),
            float(row["delta_m4_mean"]),
        ]
        for row in rows
    ]
    return Section(
        "S4E. Post-hoc eight-box band-energy decomposition",
        ["Configuration", "Seed", "Boxes", "Ring side observations",
         "Mean v1", "Ring median E/R", "Ring E/R P10", "Ring E/R P90", "Mean |log(E/R)|",
         "ΔE RMS mean (%)", "ΔE RMS median (%)", "ΔR RMS mean (%)", "ΔR RMS median (%)",
         "ΔE energy mean (%)", "ΔE energy median (%)", "ΔR energy mean (%)", "ΔR energy median (%)",
         "Mean M4", "Δ Mean M4"], out,
        "Descriptive only. Relative changes compare each box and ring fold side with the unguided "
        "control (zero) before aggregation. E is the near-crease band and R the reference band.",
    )


def _s4(archive: Path, source: str) -> list[Section]:
    evidence = archive / "paper-evidence"
    return [
        _s4_overview(source),
        _s4_groups(_read_csv(evidence / "two-sided-summary.csv"), source),
        _s4_paired(_read_csv(evidence / "two-sided-paired.csv")),
        _s4_dominance(_read_csv(evidence / "fold-dominance.csv"), source),
        _s4_stress(_read_csv(archive / "two-sided-test.csv")),
        _s4_decomposition(_read_csv(evidence / "route-b2-band-decomposition.csv")),
    ]


def _write_workbook(path: Path, title: str, sections: list[Section]) -> None:
    ncols = max(len(section.headers) for section in sections)
    with Workbook(path, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False}) as book:
        book.set_properties({"title": title, "created": datetime(2026, 12, 8)})
        sheet = book.add_worksheet(path.stem.replace("_", " "))
        sheet.hide_gridlines(2)
        sheet.freeze_panes(1, 1)
        sheet.set_landscape()
        sheet.fit_to_pages(1, 0)

        title_format = book.add_format({
            "bg_color": "#173047", "font_color": "white", "bold": True, "font_size": 14, "valign": "vcenter",
        })
        section_format = book.add_format({
            "bg_color": "#DDEAF3", "font_color": "#173047", "bold": True, "valign": "vcenter",
        })
        header_format = book.add_format({
            "bg_color": "#31536E", "font_color": "white", "bold": True, "valign": "vcenter", "text_wrap": True,
        })
        note_format = book.add_format({"font_color": "#385064", "text_wrap": True, "valign": "vcenter"})
        body_formats = [
            {
                key: book.add_format({"bg_color": color, "num_format": number_format, "valign": "vcenter"})
                for key, number_format in [
                    ("plain", "General"), ("decimal", "0.0000"), ("scientific", "0.000E+00"),
                ]
            }
            for color in ("#FFFFFF", "#F1F6FA")
        ]

        widths = [15] * ncols
        sheet.merge_range(0, 0, 0, ncols - 1, title, title_format)
        sheet.set_row(0, 26)
        y = 2
        for section in sections:
            sheet.merge_range(y, 0, y, ncols - 1, section.title, section_format)
            sheet.set_row(y, 21)
            y += 1
            if section.note:
                sheet.merge_range(y, 0, y, ncols - 1, section.note, note_format)
                sheet.set_row(y, max(24, 16 * len(section.note.splitlines()) + 4))
                y += 1
            sheet.write_row(y, 0, section.headers, header_format)
            sheet.set_row(y, 32)
            y += 1
            for idx, header in enumerate(section.headers):
                widths[idx] = max(widths[idx], min(len(header) + 2, 29))
            for idx, row in enumerate(section.rows):
                if len(row) != len(section.headers):
                    raise ValueError(f"Mismatched row and header in {section.title}")
                style = body_formats[idx % 2]
                for x, value in enumerate(row):
                    fmt = "plain"
                    if isinstance(value, str):
                        widths[x] = max(widths[x], len(value) + 3)
                    elif isinstance(value, float):
                        fmt = "scientific" if (
                            section.headers[x].endswith(" p") or 0 < abs(value) < 0.001
                        ) else "decimal"
                    sheet.write(y, x, value, style[fmt])
                y += 1
            y += 1
        for x, width in enumerate(widths):
            sheet.set_column(x, x, width)


def write_workbooks(repo: Path, output: Path) -> list[Path]:
    """Write one worksheet per PLOS supporting table from the committed archive."""
    archive = repo / ARCHIVE
    source = (repo / "paper/supporting-information.md").read_text(encoding="utf-8")
    scores = _test_scores(archive)
    stats = json.loads((archive / "step2-stats.json").read_text(encoding="utf-8"))
    tables = [
        ("S1 Table. Complete held-out test summary", _s1(scores)),
        ("S2 Table. Seed-level means, variance decomposition and continuity strata", _s2(scores, stats["strata"], source)),
        ("S3 Table. Single-factor ablations and cap-to-ring texture energy ratios", _s3(stats, source)),
        (S4_TITLE, _s4(archive, source)),
    ]
    output.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, (title, sections) in enumerate(tables, start=1):
        path = output / f"S{index}_Table.xlsx"
        _write_workbook(path, title, sections)
        paths.append(path)
    return paths


def main() -> None:
    if __package__:
        from .paper_supplement_data import write_s1_data
    else:
        from paper_supplement_data import write_s1_data

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Directory for the five supplementary files")
    args = parser.parse_args()
    paths = write_workbooks(REPO, args.output)
    paths.append(write_s1_data(REPO, args.output))
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
