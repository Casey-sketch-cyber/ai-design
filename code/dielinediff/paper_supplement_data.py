"""Package the frozen box and fold measurements for the paper's S1 Data."""

import csv
from collections import defaultdict
from hashlib import sha256
from io import StringIO
from math import inf, isfinite
from pathlib import Path
from statistics import fmean
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


E02 = "docs/experiments/E02"
SOURCES = {
    f"{E02}/results-step2.csv": (
        "metrics/results-step2.csv", "Step 2 scores by cohort, method, box, seed and variant.",
    ),
    f"{E02}/results-step2-phase0.csv": (
        "metrics/results-step2-phase0.csv", "Archived Phase 0 TEST baseline scores by box, seed and variant.",
    ),
    f"{E02}/two-sided-test.csv": (
        "metrics/two-sided-test.csv", "Measured preflight energies for every native fold side in TEST and stress.",
    ),
    f"{E02}/step2-stats.json": (
        "metrics/step2-stats.json", "Frozen paired comparisons, permutation tests, intervals and analysis notes.",
    ),
    f"{E02}/route-b2-screen.csv": (
        "metrics/route-b2-screen.csv", "Post-hoc sweep on eight held-out test briefs, with raw RGB fold energies and diagnostics.",
    ),
    f"{E02}/route-b2-screen-quality.csv": (
        "metrics/route-b2-screen-quality.csv", "Preflight quality scores for the post-hoc eight-box sweep.",
    ),
    f"{E02}/route-b2-screen-resources.csv": (
        "metrics/route-b2-screen-resources.csv", "Resource measurements for the post-hoc eight-box sweep.",
    ),
    f"{E02}/paper-evidence/two-sided-summary.csv": (
        "metrics/paper-evidence/two-sided-summary.csv", "TEST observation-level and box-averaged crease metrics.",
    ),
    f"{E02}/paper-evidence/two-sided-paired.csv": (
        "metrics/paper-evidence/two-sided-paired.csv", "Exploratory TEST paired comparisons of box-level d and blur rate.",
    ),
    f"{E02}/paper-evidence/fold-dominance.csv": (
        "metrics/paper-evidence/fold-dominance.csv", "TEST per-fold frozen v1 dominance and B–R ratio quantiles.",
    ),
    f"{E02}/paper-evidence/route-b2-band-decomposition.csv": (
        "metrics/paper-evidence/route-b2-band-decomposition.csv", "Paired band-energy decomposition for the post-hoc sweep.",
    ),
    "data/briefs/E01_briefs.jsonl": (
        "briefs/E01_briefs.jsonl", "50 packaging briefs: 10 development and 40 held-out TEST.",
    ),
    "data/briefs/S2_stress_briefs.jsonl": (
        "briefs/S2_stress_briefs.jsonl", "10 out-of-domain stress briefs.",
    ),
}
DERIVED = {
    "metrics/results-step2-box.csv": (
        "metrics/results-step2.csv", "Unweighted seed means for each box, method, cohort and variant.",
    ),
    "metrics/two-sided-box-seed.csv": (
        "metrics/two-sided-test.csv", "Frozen preflight crease descriptions averaged across sides per box and seed.",
    ),
    "metrics/two-sided-box.csv": (
        "metrics/two-sided-box-seed.csv", "Frozen preflight crease descriptions averaged across seeds per box.",
    ),
}
BOX_KEYS = ("cohort", "method", "brief_id", "variant")
SIDE_KEYS = ("scope", "method", "brief_id")
NON_METRICS = {*BOX_KEYS, "seed", "gpu", "atlas_sha256", "run_sha256", "score_sha256", "blind_collage_flag"}
SEEDS = {"dev": {"42", "1234", "2026"}, "test": {"42", "1234", "2026"}, "stress": {"7777"}}
SIDE_COUNTS = ("n_sides", "n_valid_sides", "n_undefined_sides", "n_infinite_sides", "n_blurred_sides")
FOLD_FACES = {"F-L": {"F", "L"}, "F-R": {"F", "R"}, "B-R": {"B", "R"}, "F-T": {"F", "T"}, "B-Btm": {"B", "Btm"}}


def _read_csv(data):
    reader = csv.DictReader(StringIO(data.decode("utf-8"), newline=""))
    rows = list(reader)
    if not rows or any(None in row or None in row.values() for row in rows):
        raise ValueError("Missing or malformed source CSV rows")
    return rows


def _csv_bytes(rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def _groups(rows, fields):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[field] for field in fields)].append(row)
    return groups.items()


def _check_seeds(cohort, rows):
    seeds = SEEDS[cohort]
    if len(rows) != len(seeds) or {row["seed"] for row in rows} != seeds:
        raise ValueError(f"Unexpected seed coverage for {cohort}/{rows[0]['method']}/{rows[0]['brief_id']}")


def _box_scores(rows):
    metric_fields = [field for field in rows[0] if field not in NON_METRICS]
    output = []
    for key, cases in _groups(rows, BOX_KEYS):
        _check_seeds(key[0], cases)
        means = {}
        for field in metric_fields:
            values = [float(case[field]) for case in cases if case[field] != ""]
            if not all(map(isfinite, values)):
                raise ValueError(f"Non-finite Step 2 score in {field} for {key}")
            means[field] = fmean(values) if len(values) == len(cases) else None
        output.append({**dict(zip(BOX_KEYS, key, strict=True)), "n_seeds": len(cases), **means})
    return output


def _distance_mean(rows, value_field, state_field):
    values = []
    for row in rows:
        state = row[state_field]
        if state == "finite":
            values.append(float(row[value_field]))
        elif state == "positive_infinity":
            values.append(inf)
        elif state != "undefined":
            raise ValueError(f"Unrecognized distance state: {state}")
    if not values:
        return None, "undefined"
    if inf in values:
        return None, "positive_infinity"
    return fmean(values), "finite"


def _fold_boxes(rows):
    fields = (*SIDE_KEYS, "seed")
    seed_rows = []
    for key, sides in _groups(rows, fields):
        if len(sides) != 10 or {(row["fold"], row["face"]) for row in sides} != {
            (fold, face) for fold, faces in FOLD_FACES.items() for face in faces
        }:
            raise ValueError(f"Native fold sides must occur exactly once for {key}")
        mean_d, state = _distance_mean(sides, "d", "d_state")
        blur = [row["blurred"] for row in sides if row["blurred"]]
        if any(value not in {"True", "False"} for value in blur):
            raise ValueError(f"Unrecognized blur flag for {key}")
        blurred_count = blur.count("True")
        v1 = max(fmean(float(side["frozen_v1_side"]) for side in fold_sides)
                 for _, fold_sides in _groups(sides, ("fold",)))
        seed_rows.append({
            **dict(zip(fields, key, strict=True)),
            "variant": "preflight",
            "mean_d": mean_d,
            "mean_d_state": state,
            "blurred_side_rate": blurred_count / len(blur) if blur else None,
            "n_sides": len(sides),
            "n_valid_sides": len(blur),
            "n_undefined_sides": len(sides) - len(blur),
            "n_infinite_sides": sum(row["d_state"] == "positive_infinity" for row in sides),
            "n_blurred_sides": blurred_count,
            "frozen_v1": v1,
        })
    box_rows = []
    for key, seeds in _groups(seed_rows, SIDE_KEYS):
        _check_seeds(key[0], seeds)
        mean_d, state = _distance_mean(seeds, "mean_d", "mean_d_state")
        blur = [row["blurred_side_rate"] for row in seeds if row["blurred_side_rate"] is not None]
        box_rows.append({
            **dict(zip(SIDE_KEYS, key, strict=True)),
            "variant": "preflight",
            "n_seeds": len(seeds),
            "n_seeds_with_defined_d": sum(row["mean_d_state"] != "undefined" for row in seeds),
            "n_seeds_with_defined_blur": len(blur),
            "mean_d": mean_d,
            "mean_d_state": state,
            "blurred_side_rate": fmean(blur) if blur else None,
            **{field: sum(row[field] for row in seeds) for field in SIDE_COUNTS},
            "frozen_v1": fmean(row["frozen_v1"] for row in seeds),
        })
    return seed_rows, box_rows


# Definitions shared across the archived score tables. Percent denotes the 0–100 scale.
FIELDS = {
    "cohort": ("category", "Study partition: test, dev, or stress. The post-hoc sweep used eight briefs from the test cohort."),
    "scope": ("category", "Study partition: test or out-of-domain stress."),
    "method": ("id", "Archived method or configuration key. See README.md for paper names."),
    "reference": ("id", "Archived comparison method key. See README.md for paper names."),
    "brief_id": ("id", "Packaging brief ID matching id in briefs/*.jsonl."),
    "seed": ("integer", "Generation random seed."),
    "variant": ("category", "raw before preflight, or preflight after deterministic print preparation."),
    "n_seeds": ("count", "Number of archived seeds in the box group."),
    "n_seeds_with_defined_d": ("count", "Seeds with a defined distance, including positive infinity."),
    "n_seeds_with_defined_blur": ("count", "Seeds with at least one classifiable fold side."),
    "seam_lpips": ("score", "LPIPS v0.1 distance (AlexNet backbone) averaged over folded seams."),
    "upright_rate": ("proportion", "Share of faces where CLIP prefers the expected upright orientation."),
    "clip_score": ("score", "Mean CLIP image-to-assigned-prompt similarity."),
    "hps_v2": ("score", "Human Preference Score v2 on upright face images and prompts."),
    "flap_ocr_count": ("count", "Number of OCR lines on flaps when OCR is enabled."),
    "ocr_upright_rate": ("proportion", "Share of valid OCR orientation predictions that are upright."),
    "seam_sdr": ("ratio", "Mean folded-seam CIEDE2000 distance divided by the SDR denominator."),
    "glue_ink_pct": ("percent", "Share of glue pixels below the frozen white threshold in at least one RGB channel."),
    "flap_edge_pct": ("percent", "Percentage of horizontal or vertical neighbor pairs within the same flap label whose absolute L*/100 difference exceeds 0.10."),
    "bleed_fill_pct": ("percent", "Share of exterior bleed pixels passing the legacy D2 test."),
    "lighting_residual": ("score", "Mean low-frequency lightness-gradient score across faces."),
    "oog_pct": ("percent", "Share of printable pixels exceeding the frozen CMYK round-trip color difference threshold."),
    "roundtrip_delta_e00": ("Delta E00", "Mean CIEDE2000 difference of printable pixels after RGB–CMYK–RGB round trip."),
    "elapsed_seconds": ("s", "Recorded per-box wall-clock time."),
    "peak_memory_mib": ("MiB", "Recorded peak GPU memory."),
    "image_reward": ("score", "Mean ImageReward score on the upright face images and prompts."),
    "inside_dE00": ("Delta E00", "Mean adjacent-pixel CIEDE2000 difference inside faces before SDR flooring."),
    "sdr_denominator": ("Delta E00", "Inside-face CIEDE2000 with the frozen floor of 1.0 applied."),
    "stripe_index": ("ratio", "Frozen stripe v1: maximum across five folds of the mean of the two side scores."),
    "front_top_stripe_index": ("ratio", "Frozen stripe v1 for the F–T fold."),
    "back_bottom_stripe_index": ("ratio", "Frozen stripe v1 for the B–Btm fold."),
    "cross_seam_edge_cont": ("score", "M2 salient-edge gradient continuity across non-native seams."),
    "m2_salient_seam_count": ("count", "Non-native seams with salient evidence included in M2."),
    "bleed_fill_v2_pct": ("percent", "M3 share of exterior bleed pixels passing color and structure tests."),
    "d2_pass_pct": ("percent", "Share of exterior bleed pixels meeting all legacy D2 conditions."),
    "d2_white_halo_pct": ("percent", "Share of exterior bleed pixels classified as white halo."),
    "d2_flat_bg_trap_pct": ("percent", "Share of exterior bleed pixels below the minimum legacy color-change threshold."),
    "d2_color_jump_pct": ("percent", "Share of exterior bleed pixels too far from the nearest boundary color."),
    "d2_invalid_pct": ("percent", "Share of exterior bleed pixels outside valid sampling support."),
    "top_upright_rate": ("score", "CLIP upright preference for the top cap."),
    "bottom_upright_rate": ("score", "CLIP upright preference for the bottom cap."),
    "m4_side_mean_cosine": ("cosine", "Mean DINOv2 embedding cosine over side-face pairs."),
    "m4_front_halves_cosine": ("cosine", "DINOv2 embedding cosine between the two front-face halves."),
    "m4_repeat_score": ("score", "Frozen DINOv2-based M4 repetition score."),
    "m4_side_max_cosine": ("cosine", "Largest DINOv2 embedding cosine over side-face pairs."),
    "blind_collage_flag": ("unmeasured", "Legacy schema placeholder. Every row is empty."),
    "gpu": ("text", "Recorded evaluation or generation GPU model, when available."),
    "cap_bleed_fill_pct": ("percent", "Legacy bleed-fill pass share on top and bottom cap-owned exterior bleed pixels."),
    "side_clip_score": ("score", "Mean CLIP similarity between upright ring faces and their prompts."),
    "fold": ("id", "Native fold joining the two named faces, or tied_max for a tied dominance case."),
    "face": ("id", "Named fold-side face: F front, L left, B back, R right, T top, Btm bottom."),
    "flank": ("category", "First (a) or second (b) side of the archived fold."),
    "edge": ("category", "Edge of the upright face sampled along the fold."),
    "near_energy": ("normalized RGB squared", "Along-fold squared-difference energy in the 0–3 mm band (E)."),
    "reference_energy": ("normalized RGB squared", "Along-fold squared-difference energy in the 9–12 mm band (R)."),
    "frozen_v1_side": ("ratio", "Frozen one-sided stripe score: 1 + max(0, E − R) / (R + (3/255)^2)."),
    "energy_ratio": ("ratio", "E/R with no v1 denominator floor. Read together with energy_ratio_state."),
    "d": ("natural log distance", "Absolute natural logarithm of E/R. Read together with d_state."),
    "blurred": ("boolean", "Whether this fold-side E/R is strictly below 0.5. Blank means undefined."),
    "mean_d": ("natural log distance", "Equal-weight mean of defined d values across sides, then across seeds if applicable."),
    "blurred_side_rate": ("proportion", "Share of defined sides with E/R below 0.5, then equal-weight seed mean if applicable."),
    "n_sides": ("count", "Number of fold-side observations represented."),
    "n_valid_sides": ("count", "Number of sides with defined blur status."),
    "n_undefined_sides": ("count", "Number of sides with undefined blur and E/R."),
    "n_infinite_sides": ("count", "Number of sides with d equal to positive infinity."),
    "n_blurred_sides": ("count", "Number of sides where E/R is below 0.5."),
    "frozen_v1": ("ratio", "Maximum of five fold v1 scores in a box-seed, then seed mean if applicable."),
    "group": ("category", "Pooled ring_8, cap_2, all_10, or a single fold_side."),
    "analysis": ("text", "Analysis designation: descriptive or exploratory, not pre-specified."),
    "metric": ("id", "Endpoint key: d or blur_rate in the exploratory comparison."),
    "n_boxes": ("count", "Number of distinct boxes in the stated analysis."),
    "n_box_seeds": ("count", "Number of box-seed observations represented."),
    "k3_mean": ("endpoint unit", "Mean DieLineDiff box score. Column name retains the frozen audit key."),
    "reference_mean": ("endpoint unit", "Mean reference-method box score."),
    "mean_difference": ("endpoint unit", "Mean box difference, DieLineDiff minus reference."),
    "hodges_lehmann": ("endpoint unit", "Median of Walsh averages of the box-paired differences."),
    "wilcoxon_p_two_sided_unadjusted": ("probability", "Exploratory exact two-sided signed-rank p value before multiplicity adjustment."),
    "wins": ("count", "Boxes where DieLineDiff gives the lower endpoint after frozen rounding."),
    "ties": ("count", "Boxes where the endpoint differences round to zero."),
    "losses": ("count", "Boxes where the reference gives the lower endpoint after frozen rounding."),
    "mean_box_v1": ("ratio", "Mean of each box-seed's maximum over the five fold v1 scores."),
    "mean_fold_v1": ("ratio", "Mean archived v1 across box-seeds for the named fold."),
    "max_count": ("count", "Number of sole maxima for this fold, or tied maxima for the tied_max row."),
    "max_share": ("proportion", "Maximum count divided by the number of box-seeds."),
    "configuration": ("id", "Post-hoc sweep configuration key."),
    "n_ring_side_observations": ("count", "Number of paired box-by-ring-side observations."),
    "v1_mean": ("ratio", "Mean preflight per-box frozen v1 across the eight held-out test boxes."),
    "mean_abs_log_energy_ratio": ("natural log distance", "Mean abs(ln(E/R)) across raw RGB ring-side observations."),
    "m4_mean": ("score", "Mean preflight M4 repetition across the eight held-out test boxes."),
    "delta_m4_mean": ("score", "Mean paired preflight M4 repetition difference from zero."),
    "config": ("id", "Post-hoc sweep configuration key, including c1a source and zero reference."),
    "kind": ("category", "Row kind: per-box, fold-side, denoising step, valley diagnostic, or pair identity check."),
    "E0_rms": ("normalized RGB RMS", "Source near-fold band RMS."),
    "R0_rms": ("normalized RGB RMS", "Source reference-band RMS."),
    "I0_rms": ("normalized RGB RMS", "Source interior RMS."),
    "floor0_rms": ("normalized RGB RMS", "Maximum of source reference-band and interior RMS."),
    "E_rms": ("normalized RGB RMS", "Candidate near-fold band RMS."),
    "R_rms": ("normalized RGB RMS", "Candidate reference-band RMS."),
    "I_rms": ("normalized RGB RMS", "Candidate interior RMS."),
    "triggered0": ("boolean", "Whether source near-fold energy exceeds 1.10 times the source floor energy."),
    "peak_realization": ("ratio", "Fraction of the initial excess RMS removed on a triggered side."),
    "E_over_I": ("ratio", "Candidate near-fold RMS divided by candidate interior RMS."),
    "atlas_matches_c1a": ("boolean", "Whether the atlas bytes match the C1a source."),
    "latent_matches_c1a": ("boolean", "Whether the latent bytes match the C1a source."),
    "z0_realization": ("ratio", "Fraction of the target deficit closed in the clean latent."),
    "valley_realization": ("ratio", "Fraction of the source texture deficit closed in the recorded stage."),
    "rgb_over_z0": ("ratio", "RGB valley realization divided by clean-latent realization."),
    "initial_triggered_sides": ("count", "Source fold sides that triggered peak reduction."),
    "fp16_rewrite_rate": ("proportion", "Fraction of active entries changed in FP16; mean over steps on box rows."),
    "peak_violations": ("count", "Triggered latent fold channels that fall below the FP16 audit floor."),
    "endpoint_peak_violations": ("count", "Peak violations after the final latent projection."),
    "endpoint_valley_realization": ("ratio", "Fraction of the deficit closed by the final latent update."),
    "stage": ("category", "Measurement stage: guidance (L1), clean latent (z0), or decoded RGB (rgb)."),
    "axis": ("category", "Finite-difference axis for a valley diagnostic."),
    "valley_pixels": ("count", "Positions with a source texture deficit in the chosen axis."),
    "i0_sigma": ("RMS", "Frozen interior texture target for the valley measurement."),
    "sigma_c1a": ("RMS", "Local high-frequency variation of the C1a source."),
    "sigma_candidate": ("RMS", "Local high-frequency variation of the candidate."),
    "step": ("integer", "Denoising step index as recorded by the protocol."),
    "gamma_valley": ("coefficient", "Texture-floor lifting strength at this step."),
    "gamma_peak": ("coefficient", "Peak reduction strength at this step."),
    "active_pixels": ("count", "Latent entries eligible for a projection update."),
    "rewritten_pixels": ("count", "Eligible latent entries whose FP16 value changed."),
    "abs_delta_sum": ("latent value", "Sum of absolute FP16 update magnitudes."),
    "mean_abs_delta": ("latent value", "Mean absolute FP16 update magnitude across active entries."),
    "latent_triggered_channels": ("count", "Latent fold-side channels triggering peak reduction."),
    "minimum_fp16_rms_over_projection_floor": ("ratio", "Smallest post-update RMS-to-floor ratio among triggered latent channels."),
    "peak_backoffs": ("count", "Projection updates reduced because of the FP16 peak floor."),
    "peak_zeroed": ("count", "Projection updates suppressed because of the FP16 peak floor."),
    "valley_gap_before": ("RMS", "Aggregate texture deficit immediately before endpoint correction."),
    "valley_gain_after": ("RMS", "Aggregate deficit recovered by endpoint correction."),
    "valley_realization_before": ("ratio", "Valley realization before endpoint correction."),
    "valley_realization_after": ("ratio", "Valley realization after endpoint correction."),
    "other_config": ("id", "Second configuration in an atlas identity check."),
    "identical": ("boolean", "Whether the paired atlas digests are identical."),
    "protocol_revision": ("SHA-256", "Digest binding the score to the archived post-hoc sweep protocol."),
    "initial_elapsed_seconds": ("s", "Separate initial timing, when present in the resource receipt."),
}


def _field_definition(field):
    if field in FIELDS:
        return FIELDS[field]
    if field.endswith("_state"):
        return "category", "Numeric status: finite, positive_infinity, or undefined."
    if field.endswith("_sha256"):
        return "SHA-256", f"Archived digest of {field.removesuffix('_sha256').replace('_', ' ')}."
    if field.startswith(("native_fold_", "top_texture_retention_", "bottom_texture_retention_")):
        return "ratio", (
            "Frozen v1 score averaged across the two sides of the named fold." if field.startswith("native_fold_")
            else "Cap interior texture energy after 2×2 averaging divided by full-resolution energy."
        )
    if field.endswith(("_texture_energy", "_texture_energy_2x")):
        return "normalized RGB squared", "Average of horizontal and vertical first-difference energies in the named interior region."
    if field.endswith("_cap_to_ring_texture_ratio"):
        return "ratio", "Named cap's interior energy divided by the mean interior energy across the four ring faces."
    if field.endswith("_near_seam_energy_gap"):
        return "normalized RGB squared", "Mean absolute gap in tangential energy between opposing strips of the named seam group."
    if field.endswith(("_native_edge_energy_0_3", "_native_reference_energy_9_12")):
        return "normalized RGB squared", "Along-fold energy of the named cap's near-fold (0–3 mm) or reference (9–12 mm) band."
    seam_groups = {
        "native_5": "the five native folds", "non_native_7": "the seven non-native seams",
        "wrap_lb": "the L–B closure seam", "cap_6": "the six non-native cap seams",
        "top_seam": "top-cap seams", "bottom_seam": "bottom-cap seams",
    }
    for prefix, group in seam_groups.items():
        definitions = {
            "_sdr": ("ratio", f"Mean seam discontinuity ratio over {group}."),
            "_lpips": ("score", f"Mean LPIPS v0.1 distance (AlexNet backbone) over {group}."),
            "_delta_e00": ("Delta E00", f"Mean CIEDE2000 discontinuity over {group}."),
        }
        if field.startswith(prefix) and (suffix := field.removeprefix(prefix)) in definitions:
            return definitions[suffix]
    if field.startswith(("o_box_seed_side_", "b_box_side_seed_mean_")):
        prefix = "o_box_seed_side_" if field.startswith("o_") else "b_box_side_seed_mean_"
        sample = "box-seed-side observations" if field.startswith("o_") else "box sides after averaging the seed ratios"
        suffix = field.removeprefix(prefix)
        if suffix == "n_defined":
            return "count", f"Number of defined {sample}."
        if suffix == "blur_rate":
            return "proportion", f"Share of {sample} with E/R below 0.5."
        return "ratio", f"E/R {suffix.removeprefix('e_over_r_')} across {sample}."
    if field == "b_box_mean_blur_rate":
        return "proportion", "Mean of box blur rates calculated before averaging the seed ratios."
    if field == "b_seed_mean_ratio_below_0_5_share":
        return "proportion", "Share of box-side seed-mean ratios below 0.5."
    if "_bca_95_" in field:
        statistic = "Hodges–Lehmann shift" if field.startswith("hodges_lehmann") else "mean paired difference"
        position = field.rsplit("_", 1)[-1]
        if position == "status":
            return "category", f"Computation status of the 95% BCa interval for the {statistic}."
        return "endpoint unit", f"{position.capitalize()} bound of the 95% BCa interval for the {statistic}."
    if field.startswith(("o_b_e_over_r_", "o_r_e_over_r_")):
        face = "B" if field.startswith("o_b_") else "R"
        return "ratio", f"E/R {field.rsplit('_', 1)[-1]} for the {face} side of B–R across box-seeds."
    if field.startswith("energy_ratio_"):
        return "ratio", f"Raw RGB ring-side E/R {field.removeprefix('energy_ratio_')}."
    if field.startswith(("delta_e_", "delta_r_")):
        _, band, measure, statistic = field.split("_")
        region = "near-fold" if band == "e" else "reference"
        return "proportion", f"Paired {statistic} relative change from zero in the {region} band {measure.upper()}."
    if field.endswith("_drift"):
        return "endpoint unit", f"Candidate minus zero in {field.removesuffix('_drift')}."
    if field.startswith(("ring_", "caps_")):
        stage, telemetry = field.split("_", 1)
        unit, description = {
            "samples": ("count", "number of GPU telemetry samples"),
            "clocks.sm": ("MHz", "mean GPU streaming multiprocessor clock"),
            "clocks.mem": ("MHz", "mean GPU memory clock"),
            "temperature.gpu": ("degrees C", "mean GPU temperature"),
            "power.draw": ("W", "mean GPU power draw"),
        }[telemetry]
        return unit, f"{description.capitalize()} during {stage} generation."
    raise ValueError(f"No S1 Data definition for {field}")


def _dictionary(files):
    rows = []
    for path, data in files.items():
        if path.endswith(".csv"):
            columns = next(csv.reader(StringIO(data.decode("utf-8"), newline="")))
            for field in columns:
                unit, description = _field_definition(field)
                rows.append({"file": path, "field": field, "unit_or_type": unit, "description": description})
    return _csv_bytes(rows)


def _readme():
    source_rows = [
        f"| {path} | {description} | {source} |"
        for source, (path, description) in SOURCES.items()
    ]
    derived_rows = [
        f"| {path} | {description} | {source} (in this ZIP) |"
        for path, (source, description) in DERIVED.items()
    ]
    return ("\n".join([
        "# S1 Data — DieLineDiff minimal underlying measurements",
        "",
        "The tables and statistical records use UTF-8. Archived measurements and identifiers",
        "retain their original values and Git line endings. The companion public data archive",
        "holds the atlas PNGs, topology, model checksums, and full provenance receipts.",
        "",
        "| File | Grain and scope | Source |",
        "| --- | --- | --- |",
        *source_rows,
        *derived_rows,
        "",
        "## Identifiers and units",
        "",
        "Repository method keys map to paper names as follows: full → DieLineDiff, b2 → B2,",
        "b2_post → B2-post, b2_regional → B2-regional, b2_regional_m → B2-regional-M,",
        "b3 → SyncMVD, b4 → Paint3D, and a1–a13 → A1–A13. The original sweep configuration",
        "keys are retained for traceability. Each brief describes a product and region style,",
        "its main RGB hex color, Chinese product display name, face prompts, and a Boolean",
        "continuous design flag.",
        "",
        "The Step 2 ledger has 4,940 box × seed × variant rows: 4,800 TEST, 60 development,",
        "and 80 stress. The corresponding box table has 1,700 rows. Its numerical scores are",
        "the arithmetic mean of all archived seeds for that cohort and variant. TEST and",
        "development use 42, 1234, and 2026. Stress uses 7777. A blank seed score leaves the",
        "box aggregate for that metric blank. The baseline Phase 0 ledger retains its own",
        "original measurement schema. The frozen Step 2 blind-collage placeholder is empty.",
        "",
        "In the Step 2 ledger, supplemental texture and fold fields attached to both variants",
        "come from the same archived atlas measurements. The raw atlas, score and run hashes",
        "identify source files. The fold-side ledger identifies the specific preflight PNG.",
        "",
        "After fixing and evaluating DieLineDiff, we ran a post-hoc sensitivity sweep on",
        "eight held-out test briefs (E01-011, E01-017, E01-020, E01-022, E01-023, E01-024,",
        "E01-032 and E01-043) with seed 42. We adopted none of the settings tested in this",
        "sweep. The preflight quality CSV retains the cohort label test. The fold rows in",
        "route-b2-screen.csv record raw RGB RMS for the near-fold, reference and interior",
        "bands. Squaring the ratio of band RMS values yields the corresponding energy ratio.",
        "",
        "All two-sided TEST and stress fold-side measurements are preflight. Near-fold E and",
        "reference R are mean squared tangential RGB differences in 0–3 mm and 9–12 mm bands.",
        "A fold-side d is abs(ln(E/R)), and blur is E/R < 0.5. Ten native fold sides contribute",
        "to each box-seed summary. Defined sides receive equal weight, and defined seed",
        "summaries receive equal weight within a box. A positive infinite d propagates through",
        "either mean. Status columns decode blanks as undefined or positive infinity. Other",
        "blank values are unrecorded, undefined, or inapplicable to that row type.",
        "",
        "Rates labeled proportion use the 0–1 scale; percent fields use 0–100. The unadjusted",
        "two-sided paired comparisons are exploratory. O summary columns pool box-seed-side",
        "observations. B ratio columns average the seed ratios for each box-side first. The",
        "B box-mean blur rate averages the box blur rates evaluated before averaging",
        "ratios. The B threshold share uses the seed-mean ratios.",
        "",
        "data-dictionary.csv describes the columns of every measurement CSV. MANIFEST.csv",
        "records each other member's bytes and SHA-256.",
        "",
    ])).encode("utf-8")


def write_s1_data(repo: Path, output_dir: Path) -> Path:
    """Build the S1 Data ZIP with stable member names and fixed ZIP timestamps."""
    # Convert Windows checkout line endings back to the source Git representation.
    files = {path: (repo / source).read_bytes().replace(b"\r\n", b"\n")
             for source, (path, _) in SOURCES.items()}
    files["metrics/results-step2-box.csv"] = _csv_bytes(_box_scores(_read_csv(files["metrics/results-step2.csv"])))
    seed_rows, box_rows = _fold_boxes(_read_csv(files["metrics/two-sided-test.csv"]))
    files["metrics/two-sided-box-seed.csv"] = _csv_bytes(seed_rows)
    files["metrics/two-sided-box.csv"] = _csv_bytes(box_rows)
    files["data-dictionary.csv"] = _dictionary(files)
    files["README.md"] = _readme()
    files["MANIFEST.csv"] = _csv_bytes([
        {"file": path, "size_bytes": len(data), "sha256": sha256(data).hexdigest()}
        for path, data in sorted(files.items())
    ])
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "S1_Data.zip"
    with NamedTemporaryFile(dir=output_dir, prefix=".S1_Data-", suffix=".zip", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with ZipFile(temporary, "w") as archive:
            for path, data in sorted(files.items()):
                archive.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED, compresslevel=6)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return output
