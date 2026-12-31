"""Write docs/EXPERIMENT_DETAILS.md: everything the paper leaves out, computed from the archived results.

    python paper/make_details.py           update the document
    python paper/make_details.py --check   fail if the document is out of date
"""
import csv
import json
import os
import re
import sys

import numpy as np

import evidence as ev

OUT = os.path.join(ev.REPO, "docs", "EXPERIMENT_DETAILS.md")
with open(os.path.join(ev.HERE, "latex", "main.tex"), encoding="utf-8") as f:
    EQ = {label: n for n, label in enumerate(re.findall(r"\\label\{eq:(\w+)\}", f.read()), 1)}      # numbers in the paper
VARIANTS = {                        # column in results-step2.csv -> name, change, what we expected before the runs
    "a1": ("**Ring left open**", "The two ends of the ring see zeros instead of each other", "wraparound seam worse"),
    "a2": ("**Overlapping windows**", "The whole earlier method: windows folded across the seams, averaged in every step", "all seams worse, slower"),
    "a3": ("One prompt for the ring", "All four side panels read the front prompt", "sides match their prompt less, panels more alike"),
    "a4": ("**Bleed closed**", "The area beyond the cut lines is kept blank during drawing", "less bleed, more white in it"),
    "a5": ("No steps toward printable colors", "The color steps during drawing are left out; the export stays", "more unprintable colors"),
    "a6": ("Attention shared with the ring", "The caps also attend to the features of the ring (StyleAligned)", "slower; effect on the cap seams open"),
    "a7": ("**3 mm gap around the caps**", "A narrow open gap lies between the cap and the strips around it", "cap seams worse"),
    "a8": ("**No detail in the start picture**", "The start picture holds only the smooth colors *H*", "plainer caps, worse cap seams, more texture at the folds"),
    "a9": ("Earlier wording for the caps", "Cap prompt with layout words, without the added negative words", "worse cap seams"),
    "a10": ("**No restored detail**", f"Eq. ({EQ['detail']}) is left out", "plainer caps, more texture at the folds"),
    "a11": ("Guidance against framed caps", "Early steps also steer away from a picture with a frame (SEGA, weight 3)", "slower; effect at the folds open"),
    "a12": ("No special case for plain margins", "Caps next to a plain margin are treated like all others", "worse match across the cap seams"),
    "a13": ("Single words removed for all caps", "Scenery words are removed one by one for every cap, not only next to plain margins", "more texture at the folds"),
}
EXTRA = {                           # column -> name, better direction, decimals, definition
    "wrap_lb_lpips": ("Perceptual distance, wraparound seam", "lower", 3, "As in the paper, for the wraparound seam only"),
    "cap_6_lpips": ("Perceptual distance, cap seams", "lower", 3, "As in the paper, for the six cap seams"),
    "cross_seam_edge_cont": ("Lines that continue", "higher", 3, "Agreement of strong image edges in direction and strength across the seven seams, 4 mm on each side; 1 is perfect"),
    "seam_sdr": ("Break over all 12 edges", "lower", 2, "Seam break over the seven seams and the five folds"),
    "seam_lpips": ("Perceptual distance over all 12 edges", "lower", 3, "Perceptual distance over the seven seams and the five folds"),
    "bleed_fill_pct": ("Bleed fill without the texture condition (%)", "higher", 1, "A pixel counts if it is not white and close in color to the panel edge"),
    "d2_white_halo_pct": ("Bleed left white (%)", "lower", 1, "Share of the bleed that is white"),
    "d2_color_jump_pct": ("Bleed with a color jump (%)", "lower", 1, "Share of the bleed whose color is too far from the panel edge"),
    "d2_flat_bg_trap_pct": ("Bleed flat beside texture (%)", "lower", 1, "Share of the bleed that is flat although the panel is textured"),
    "stripe_index": ("Fold score", "lower", 3, "Texture energy within 3 mm of a fold, relative to the band 9–12 mm from it; mean of both sides, highest of the five folds; 1 is even"),
    "m4_repeat_score": ("Similarity of the panels", "lower", 3, "DINOv2 similarity between the four side panels and between the two halves of the front"),
    "clip_score": ("Agreement with the prompts", "higher", 3, "CLIPScore, OpenAI ViT-B/32"),
    "hps_v2": ("Preference score HPS v2", "higher", 3, "Learned model of human preference"),
    "image_reward": ("Preference score ImageReward", "higher", 2, "Learned model of human preference"),
    "oog_pct": ("Unprintable pixels before export (%)", "lower", 2, "Share of pixels outside the range of the printing profile"),
    "peak_memory_mib": ("Graphics memory (GiB)", "lower", 1, "Peak use during drawing"),
}
FOLDS = {"F-L": "left–front", "F-R": "front–right", "B-R": "right–back", "F-T": "top–front", "B-Btm": "bottom–back"}


def table(head, rows, left=1):
    align = ["---"] * left + ["---:"] * (len(head) - left)
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, align, *rows])


def num(x, digits):
    return f"{x:.{digits}f}".replace("-", "−")


def p_value(p):
    return "< 0.001" if p < 0.001 else f"{p:.2g}"


def ci(method, metric, digits, cohort="test"):
    low, high = ev.interval(method, metric, cohort)
    return f"{num(ev.mean(method, metric, cohort), digits)} [{num(low, digits)}, {num(high, digits)}]"


def variant_name(key):
    return ev.METHODS.get(key) or VARIANTS[key][0].strip("*")


def extra(method, metric, cohort="test"):
    digits = EXTRA[metric][2]
    if metric == "oog_pct":
        return num(ev.mean(method, metric, cohort, "raw"), digits)
    return num(ev.mean(method, metric, cohort) / (1024 if metric == "peak_memory_mib" else 1), digits)


def metric_name(metric):
    names = {"side_clip_score": "Agreement of the side panels with their prompt", "wrap_lb_sdr": "Seam break, wraparound seam",
             "cap_bleed_fill_pct": "Bleed fill of the caps (%)", "roundtrip_delta_e00": "Color change by the printing profile (ΔE00)",
             "top_interior_texture_energy": "Fine detail inside the top", "bottom_interior_texture_energy": "Fine detail inside the bottom",
             "top_native_reference_energy_9_12": "Fine detail of the top, 9–12 mm from the fold", "bottom_native_reference_energy_9_12": "Fine detail of the bottom, 9–12 mm from the fold",
             "top_native_edge_energy_0_3": "Fine detail of the top, 0–3 mm from the fold", "bottom_native_edge_energy_0_3": "Fine detail of the bottom, 0–3 mm from the fold",
             "top_cap_to_ring_texture_ratio": "Fine detail of the top relative to the sides", "bottom_cap_to_ring_texture_ratio": "Fine detail of the bottom relative to the sides",
             "front_top_stripe_index": "Fold score, top–front fold", "back_bottom_stripe_index": "Fold score, bottom–back fold",
             "blind_collage_flag": "Caps that look pasted on (visual check)", "peak_memory_mib": "Graphics memory (GiB)"}
    if metric in ev.METRICS:
        return ev.METRICS[metric][0]
    return names.get(metric) or EXTRA[metric][0]


def significant(x):
    """Four significant digits, for measures on very different scales."""
    return num(x, 5) if abs(x) < 0.01 else num(x, 4) if abs(x) < 1 else num(x, 3) if abs(x) < 10 else num(x, 1)


def fold_sides(cohort):
    with open(os.path.join(ev.RESULTS, "two-sided-test.csv"), encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["scope"] == cohort]


def faded(rows, method, sides=None):
    """Median of (texture near the fold / texture further inside) and share of fold sides below one half."""
    rows = [r for r in rows if r["method"] == method and (sides is None or r["face"] in sides)]
    ratio = [float(r["energy_ratio"]) if r["energy_ratio"] else np.nan for r in rows]
    ratio = np.array(ratio)
    return float(np.median(ratio[~np.isnan(ratio)])), 100 * float(np.mean([r["blurred"] == "True" for r in rows]))


def picked_runs():
    """Apply the selection rules of Figs. 4 and 5."""
    ours, flat = ev.runs("full", "non_native_7_sdr"), ev.runs(ev.FLAT, "non_native_7_sdr")
    gain = {k: flat[k] - ours[k] for k in ours}
    values = list(gain.values())
    fig4 = [min(gain, key=lambda k: abs(gain[k] - np.percentile(values, q))) for q in (25, 50, 75)]
    changes = []
    for variant, metric in (("a1", "wrap_lb_delta_e00"), ("a7", "cap_6_delta_e00"), ("a4", "bleed_fill_v2_pct")):
        a, b = ev.runs(variant, metric), ev.runs("full", metric)
        d = {k: a[k] - b[k] for k in a}
        middle, spread = np.median(list(d.values())), np.std(list(d.values()))
        changes.append({k: abs(d[k] - middle) / spread for k in d})
    return fig4, min(changes[0], key=lambda k: max(c[k] for c in changes))


def briefs(name):
    with open(os.path.join(ev.REPO, "data", "briefs", name), encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def sweep():
    with open(os.path.join(ev.RESULTS, "paper-evidence", "route-b2-band-decomposition.csv"), encoding="utf-8", newline="") as f:
        rows = {r["configuration"]: r for r in csv.DictReader(f)}
    return rows["zero"], [r for k, r in rows.items() if k not in ("zero", "L2_only_e50")]


def document():
    st = ev.tests()
    main = list(ev.METRICS)
    methods, new = list(ev.METHODS), [m for m in ev.METHODS if ev.cartons(m, main[0], "stress")]
    guard = st["stripe_guard"]
    test_rows, new_rows = fold_sides("test"), fold_sides("stress")
    fig4, fig5 = picked_runs()
    zero, swept = sweep()
    run = lambda k: f"{k[0]}, seed {k[1]}"
    v1 = [float(r["v1_mean"]) for r in swept]
    even = [float(r["energy_ratio_median"]) for r in swept]
    test_briefs = briefs("E01_briefs.jsonl")[10:]
    products = list(dict.fromkeys(b["category"].replace("_", " ") for b in test_briefs))
    new_products = [b["category"].replace("_", " ") for b in briefs("S2_stress_briefs.jsonl")]
    # Three groups of tests: what the paper claims against the flat generators, against the others, and the earlier versions.
    claims = [t for t in st["primary"]["tests"] if t["metric"] != "stripe_index"]
    others = [t for t in st["auxiliary"]["tests"] if t["metric"] in ("non_native_7_sdr", "non_native_7_lpips", "bleed_fill_v2_pct", "wrap_lb_delta_e00", "cap_6_delta_e00")]
    earlier, clip = st["legacy_corroboration"]["tests"], st["clip_guard"]["tests"]

    def test_row(t):
        d = 1 if "pct" in t["metric"] else 3
        return [metric_name(t["metric"]), ev.METHODS[t["reference"]], num(t["method_mean"], d), num(t["reference_mean"], d),
                f"{t['win_tie_loss']['win']} of {t['n']}", p_value(t["wilcoxon_p_holm"])]

    def variant_row(t):
        direction = {"increase": "higher", "decrease": "lower", None: "open"}[t["expected_ablation_minus_full"]]
        if t["status"] != "complete":
            return [variant_name(t["method"]), metric_name(t["metric"]), "–", "–", direction, "not run", "–"]
        scale = 1024 if t["metric"] == "peak_memory_mib" else 1
        seen = {"True": "yes", "False": "no", "None": "–"}[str(t["holm_supports_expected_direction"])]
        return [variant_name(t["method"]), metric_name(t["metric"]), significant(t["method_mean"] / scale), significant(t["reference_mean"] / scale),
                direction, seen, p_value(t["wilcoxon_p_holm"])]

    test_head = ["Measure", "DieLineDiff against", "DieLineDiff", "Other method", "Designs on which DieLineDiff is better", "*p* (Holm)"]
    parts = [f"""# Experiment details for the DieLineDiff paper

This document holds what the paper leaves out: the settings, all test results, the further variants of the method and the additional measures, also where they do not favor the method. The tables are computed from the archived result files by [`paper/make_details.py`](../paper/make_details.py). Unless stated otherwise, values are means over 40 test designs, each averaged over three runs, and square brackets show 95% confidence intervals.

[Names](#1-names-in-the-paper-and-in-the-code) · [Settings](#2-settings-of-dielinediff) · [Compared methods](#3-compared-methods) · [Designs](#4-designs-and-runs) · [Measures](#5-measures) · [Results](#6-results-for-the-test-designs) · [Limits fixed before the tests](#7-what-was-fixed-before-the-tests-and-what-came-out) · [Further variants](#8-further-variants-of-the-method) · [Folds](#9-folds) · [New products](#10-new-product-categories) · [Tests](#11-statistical-tests) · [Figures](#12-how-the-pictures-were-chosen) · [Rebuild](#13-rebuilding-this-document)

## 1 Names in the paper and in the code

The paper uses everyday names. The code and the result files use short codes.

{table(["Paper", "Code", "What it is"], [
    ["DieLineDiff", "`full`, `K3`, `DieLineDiff`", "The method"],
    ["Flat generator with the same prompts", "`b2_regional_m`, `B2-regional-M`", "SDXL on the whole sheet, with our prompt for every panel"],
    ["Flat, earlier prompts", "`b2_regional`, `B2-regional`", "The same, with the earlier wording of the cap prompts"],
    ["Flat, one prompt", "`b2`, `B2`", "SDXL on the whole sheet, with one prompt"],
    ["Flat, one prompt, corrected", "`b2_post`, `B2-post`", "The same, followed by the color correction for print"],
    ["SyncMVD, Paint3D", "`b3`, `b4`", "Published methods that paint a 3D model"],
    ["Seam break", "`non_native_7_sdr`", f"Eq. ({EQ['break']})"],
    ["Wraparound step, cap step", "`wrap_lb_delta_e00`, `cap_6_delta_e00`", "Color steps at the seams"],
    ["Perceptual distance", "`non_native_7_lpips`", "LPIPS across the seams"],
    ["Bleed fill", "`bleed_fill_v2_pct`", f"Eq. ({EQ['fill']})"],
    ["Texture near the folds", "`stripe_index`, `v1`", "Fold score, Section 9"],
    ["Left, front, right, back, top, bottom", "`L`, `F`, `R`, `B`, `T`, `Btm`", "Panels"],
    ["Test designs, new product categories", "`test` (E01-011 to E01-050), `stress` (S2-001 to S2-010)", "Design sets"],
    ["As exported, before export", "`preflight`, `raw`", "All results use the exported sheets unless stated otherwise"]], left=3)}

## 2 Settings of DieLineDiff

The paper was run with the entry `full` in [`code/configs/E02_step2_k3.yaml`](../code/configs/E02_step2_k3.yaml).

{table(["Step", "Setting"], [
    ["Image models", "SDXL base 1.0 for the ring, SDXL inpainting 0.1 for the caps, both with 16-bit weights and unchanged"],
    ["Noise removal", "DDIM, 30 steps, guidance 5.0"],
    [f"Ring, Eqs. ({EQ['ring']})–({EQ['prompt']})", "Canvas 1280 × 1024 pixels, about 5.6 pixels per millimeter; 11.4 mm open above and below; wrapped borders in every convolution of the image model and the decoder; each place reads only the prompt of its panel"],
    ["Prompts", "Front: front prompt. Left and right: side prompt. Back: side prompt with “calm background for an information panel”. Caps: motif of the side prompt as a pattern over the whole surface. Words that a brief asks for are removed from the negative prompt"],
    ["Caps", "Canvas 1408 × 1152 pixels at twice the scale of the ring; strips of the four side panels, 22.9 mm deep, touch the empty cap without a gap"],
    [f"Start picture, Eqs. ({EQ['harmonic']})–({EQ['start']})", "Blur for the detail: Gaussian, σ = 28 pixels on the cap canvas; coarse remainders of the mixed detail are removed again further than 8 pixels (ring scale) from the edge; the detail of each edge is shifted sideways by 18–32% of its length, so that it does not mirror the side panel; factor *a* falls from 1 to 0.6 as a squared cosine"],
    ["Noise added to the start picture", "Strength 0.85"],
    [f"Restored detail, Eq. ({EQ['detail']})", "Steps 6, 8, …, 22; γ = 0.4; outer 3 mm left out; fine detail over 1.5 mm, local strength over 3 mm; target measured in the side panels 9–12 mm from the cap"],
    ["Plain margins", "A cap counts as next to a plain margin if the outer 5 mm of a side panel hold less than 15% of the fine detail of the ring"],
    ["Colors", "Last 30% of the steps, every third step, strength 0.2, table with 33³ entries from the ISO Coated v2 profile"],
    ["Sheet", "1592 × 1792 pixels, 6.4 pixels per millimeter, 3 mm bleed; glue flap white, other flaps in the main color"]], left=2)}

## 3 Compared methods

{table(["Method", "Image model", "Picture size", "Other settings"], [
    ["Flat, same prompts; flat, earlier prompts", "SDXL with ControlNet (panel outlines, strength 0.65)", "Whole sheet, 1592 × 1792", "DDIM, 30 steps, guidance 5.0, one prompt per panel, color steps as in Section 2"],
    ["Flat, one prompt; flat, one prompt, corrected", "SDXL with ControlNet (panel outlines, strength 0.65)", "Whole sheet, 1024 × 1160, enlarged for the comparison", "DDIM, 30 steps, guidance 5.0"],
    ["SyncMVD", "Stable Diffusion 1.5 with depth ControlNet", "Texture of the box", "Published code and settings, 30 steps, views of 1536 pixels"],
    ["Paint3D", "Stable Diffusion 1.5 with the published ControlNets", "Texture of the box", "Published code and settings, both stages, 30 steps"]], left=4)}

The 3D methods paint a model of the carton whose texture is the print sheet. All methods get the same export: flaps in one color, colors within the printing profile. Every method ran on the same NVIDIA RTX 3090.

## 4 Designs and runs

{table(["Set", "Designs", "Runs per design (seeds)", "Use"], [
    ["Development", "E01-001 to E01-010, one design per product", "3 (42, 1234, 2026)", "Choosing all settings; not part of any result in the paper"],
    ["Test", f"E01-011 to E01-050, four designs for each of {len(products)} products: {', '.join(products)}", "3 (42, 1234, 2026)", "Main comparison and all variants"],
    ["New product categories", f"S2-001 to S2-010, one design each: {', '.join(new_products)}", "1 (7777)", "Section 4.4 of the paper"]], left=4)}

Two earlier versions of the method had been measured on the test designs before ([E01](experiments/E01/REPORT.md), [E01b](experiments/E01b)), and their weak results led to the present design. The settings of DieLineDiff were then chosen on the development designs only. No version had seen the new product categories.

The briefs are in [`data/briefs`](../data/briefs). They carry a prompt for the top that DieLineDiff does not use, because its caps repeat the motif of the side panels.

## 5 Measures

The paper defines the seam break, the color steps, the perceptual distance and the bleed fill. All are taken on a common grid of 4 pixels per millimeter. The texture condition of Eq. ({EQ['fill']}) holds if the panel edge is flat, or if the color changes by at least 0.8 ΔE00 across the cut line and the pattern of the bleed is not a copy or a stretched copy of the edge. The following measures are additional.

{table(["Measure", "Column", "Better", "Meaning"], [[n, f"`{c}`", d, text] for c, (n, d, _, text) in EXTRA.items()], left=4)}

## 6 Results for the test designs

### 6.1 Measures of the paper, with 95% confidence intervals

{table(["Method"] + [ev.METRICS[m][0] for m in main], [[ev.METHODS[k]] + [ci(k, m, ev.METRICS[m][2]) for m in main] for k in methods])}

### 6.2 On how many of the 40 designs is DieLineDiff better?

{table(["Compared with"] + [ev.METRICS[m][0] for m in main[:5]], [[ev.METHODS[k]] + [ev.better_on("full", k, m) for m in main[:5]] for k in methods[1:]])}

### 6.3 Additional measures

{table(["Method"] + [EXTRA[m][0] for m in EXTRA], [[ev.METHODS[k]] + [extra(k, m) for m in EXTRA] for k in methods])}

DieLineDiff leads on every measure of the seams and on the bleed fill. The three shares below the bleed fill tell why a pixel fails and have to be read together: SyncMVD, for example, shows few color jumps because most of its bleed is flat. DieLineDiff does not lead on the fold score (Section 9), on graphics memory, on the similarity of the panels, on the agreement with the prompts and on the learned preference scores. There, the flat generators with one prompt or the 3D methods are ahead.

### 6.4 By run

{table(["Method", "Seed"] + [ev.METRICS[m][0] for m in main[:5]], [[ev.METHODS[k], s] + [num(np.mean([v for (b, q), v in ev.runs(k, m).items() if q == s]), ev.METRICS[m][2]) for m in main[:5]] for k in methods for s in (42, 1234, 2026)], left=2)}

### 6.5 By kind of design

{table(["Method", "Sides"] + [ev.METRICS[m][0] for m in main[:5]], [[ev.METHODS[k], label] + [num(np.mean([v for b, v in ev.cartons(k, m).items() if ev.designs()[b] == kind]), ev.METRICS[m][2]) for m in main[:5]] for k in methods for kind, label in ((True, "panorama (20 designs)"), (False, "quiet pattern (20 designs)"))], left=2)}

## 7 What was fixed before the tests, and what came out

The plan was committed before DieLineDiff drew its first test design ([plan](STEP2_PREREG_K3.md), commit `{st['preregistration_commit'][:7]}`; [statistics](STEP2_K3_STATS_PREREG.md); settings of the method frozen in commit `{st['implementation_commit'][:7]}`). Its main comparison is with the three flat generators *same prompts*, *earlier prompts* and *one prompt, corrected*.

{table(["Fixed in advance", "Result", "Met"], [
    ["Seam break, perceptual distance and bleed fill better than each of the three flat generators", f"all nine tests at *p* ≤ {max(t['wilcoxon_p_holm'] for t in claims):.2g} after Holm correction (Section 11)", "yes"],
    ["The same with the earlier versions of the three measures (over all 12 edges, without the texture condition)", f"all nine tests at *p* ≤ {max(t['wilcoxon_p_holm'] for t in earlier):.2g}", "yes"],
    ["Agreement with the prompts at most 0.05 lower than for the flat generators", "largest loss " + num(-min(t["mean_difference"] for t in clip), 3) + ", lower end of its interval " + num(min(t["bca_95"]["mean"]["low"] for t in clip), 3), "yes"],
    [f"Fold score at most 1.2 times the best of the six other methods (limit {num(guard['threshold'], 3)})", f"{num(guard['full_mean'], 3)} [{num(guard['full_mean_bca_95']['low'], 3)}, {num(guard['full_mean_bca_95']['high'], 3)}]", "**no**"]], left=3)}

Two consequences and one deviation:

- According to the plan, the method counts as fully successful only if every line is met. The missed fold limit is therefore reported in the paper (Section 4.4).
- An extension to four carton types was planned for the case that all limits were met. It was not run, so all results are for one carton: a reverse-tuck carton of 70 mm × 45 mm × 160 mm.
- A visual check of the caps and folds by several readers was planned as an additional measure. It was not carried out. Three comparisons of variants that depend on it have no result (Section 8.2).

## 8 Further variants of the method

Each variant changes one thing and keeps the designs, the prompts and the noise. *Overlapping windows* is the exception: it is the complete earlier version of the method. The paper discusses the variants in bold.

### 8.1 Results

{table(["Variant", "Code", "Change"] + [ev.METRICS[m][0] for m in main] + ["Fold score"], [["DieLineDiff", "`full`", "–"] + [num(ev.mean("full", m), ev.METRICS[m][2]) for m in main] + [extra("full", "stripe_index")]] + [[n, f"`{k}`", change] + [num(ev.mean(k, m), ev.METRICS[m][2]) for m in main] + [extra(k, "stripe_index")] for k, (n, change, _) in VARIANTS.items()], left=3)}

What the variants outside the paper show:

- **One prompt for the ring** does not harm the seams. Separate prompts give each panel its own content; they do not close seams.
- **No steps toward printable colors** changes almost nothing. With and without them, {num(ev.mean('full', 'oog_pct', 'test', 'raw'), 2)}% of the pixels lie outside the range of the printing profile.
- **Attention shared with the ring** makes the cap seams slightly worse and costs time and memory.
- The variants of the **cap prompts** and the **guidance against framed caps** have small effects or none.
- When the **ring is left open**, the perceptual distance over all seven seams does not rise, although it does rise at the wraparound seam itself ({extra('full', 'wrap_lb_lpips')} to {extra('a1', 'wrap_lb_lpips')}).

### 8.2 Tests against the expectation written down before the runs

*Expected* is the direction of the measure for the variant, compared with DieLineDiff. *Seen* means that the difference has this direction and is significant after Holm correction over all {st['ablations']['size']} tests. Energies are mean squared differences between neighboring pixels.

{table(["Variant", "Measure", "Variant value", "DieLineDiff", "Expected", "Seen", "*p* (Holm)"], [variant_row(t) for t in st["ablations"]["tests"]], left=2)}

## 9 Folds

The fold score compares the texture energy within 3 mm of a fold with the band 9–12 mm away from it. A score of 1.45 means 45% more energy near the fold. It is the only limit that the method missed. The score sees only surplus texture. A side whose texture fades toward the fold gets the best value, so the table also lists the ratio itself and the share of sides on which less than half of the texture is left.

{table(["Method", "Fold score", "Ratio, side panels (median)", "Ratio, top (median)", "Ratio, bottom (median)", "Faded sides (%)", "Faded sides on the caps (%)"], [[ev.METHODS[k], extra(k, "stripe_index"), num(faded(test_rows, k, "LFRB")[0], 2), num(faded([r for r in test_rows if r["fold"] == "F-T"], k, ["T"])[0], 2), num(faded([r for r in test_rows if r["fold"] == "B-Btm"], k, ["Btm"])[0], 2), num(faded(test_rows, k)[1], 1), num(faded(test_rows, k, ["T", "Btm"])[1], 1)] for k in methods])}

Fold by fold, the score of DieLineDiff and of the flat generator with the same prompts:

{table(["Method"] + list(FOLDS.values()), [[ev.METHODS[k]] + [num(np.mean([float(r["frozen_v1_side"]) for r in test_rows if r["method"] == k and r["fold"] == f]), 3) for f in FOLDS] for k in ("full", ev.FLAT)])}

**Can the score be lowered directly?** After the settings had been fixed, we tried {len(swept)} ways to steer the texture at the folds, on eight test designs with one run each. None was adopted. All lowered the score, from {num(float(zero['v1_mean']), 2)} to values between {num(min(v1), 2)} and {num(max(v1), 2)}. They did so mainly by adding texture further inside the panels, and the typical fold side became less even (ratio {num(float(zero['energy_ratio_median']), 2)} before, {num(min(even), 2)} to {num(max(even), 2)} after). Report: [ROUTE-B2.md](experiments/E02/ROUTE-B2.md).

## 10 New product categories

Ten designs, one run each, with 95% confidence intervals.

{table(["Method"] + [ev.METRICS[m][0] for m in main] + ["Fold score"], [[ev.METHODS[k]] + [ci(k, m, ev.METRICS[m][2], "stress") for m in main] + [extra(k, "stripe_index", "stress")] for k in new])}

Faded fold sides on these designs:

{table(["Method", "Top side of the top–front fold (%)", "Bottom side of the bottom–back fold (%)", "All fold sides (%)"], [[ev.METHODS[k]] + [num(faded([r for r in new_rows if r["fold"] == f], k, [s])[1], 0) for f, s in (("F-T", "T"), ("B-Btm", "Btm"))] + [num(faded(new_rows, k)[1], 0)] for k in new])}

On this dark artwork, the caps of DieLineDiff lose texture toward the fold on most designs. The paper names this price in Section 4.4.

## 11 Statistical tests

The unit is the design. The three runs of a design are averaged first, which leaves {st['n_registered_boxes']} pairs. We use the exact paired Wilcoxon test at the 0.05 level and check it with {st['resamples']:,} random sign changes. Intervals are BCa bootstrap intervals over designs with {st['resamples']:,} samples. Holm's correction is applied within each group of tests. Groups with a direction fixed in advance are tested in this direction.

**Main comparison** (with the fold score, a group of {st['primary']['size']} tests):

{table(test_head, [test_row(t) for t in claims], left=2)}

**All other methods** (part of a group of {st['auxiliary']['size']} tests):

{table(test_head, [test_row(t) for t in others], left=2)}

**Earlier versions of the measures** (a group of {st['legacy_corroboration']['size']} tests):

{table(test_head, [test_row(t) for t in earlier], left=2)}

**Agreement with the prompts** (tested against a loss of 0.05, a group of {st['clip_guard']['size']} tests):

{table(test_head, [test_row(t) for t in clip], left=2)}

Every test, with effect sizes, both corrections and all intervals, is in [`step2-stats.json`](experiments/E02/step2-stats.json). The [results directory](experiments/E02) contains the per-run scores in `results-step2.csv`.

## 12 How the pictures were chosen

The rules were applied to the result files, not to the pictures. The pictures are orthographic views of the folded sheet and are not retouched.

{table(["Figure", "Rule", "Run"], [
    ["Figs. 1 and 2", "First test design with a panorama, first run", "E01-012, seed 42"],
    ["Fig. 4", "Runs at the 25th, 50th and 75th percentile of the gain in seam break over the flat generator with the same prompts", "; ".join(map(run, fig4))],
    ["Fig. 5", "Run closest to the median of the three changes shown in the charts", run(fig5)]], left=3)}

## 13 Rebuilding this document

No graphics card is needed:

```bash
python -m pip install numpy scipy
python paper/make_details.py
```

Redrawing the cartons is described in [`code/README.md`](../code/README.md). All sheets are in the [data set on Zenodo](https://doi.org/10.5281/zenodo.25077557).
"""]
    return "".join(parts)


if __name__ == "__main__":
    text = document()
    if "--check" in sys.argv:
        sys.exit(0 if open(OUT, encoding="utf-8").read() == text else "docs/EXPERIMENT_DETAILS.md is out of date: run paper/make_details.py")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(len(text.split()), "words")
