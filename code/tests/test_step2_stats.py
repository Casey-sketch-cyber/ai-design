"""Only synthetic score rows and small numerical references are used here."""

import itertools
import json

import numpy as np
import pytest
from scipy.stats import rankdata, wilcoxon

from dielinediff.analysis import step2_stats as s


def test_wilcoxon_ties_and_zeros_against_explicit_sign_enumeration():
    observed = np.array([-2, 1, 2, -3, 3, 0], dtype=float)
    nonzero = observed[observed != 0]
    ranks = rankdata(abs(nonzero))
    positives = ranks[nonzero > 0].sum()
    support = np.array([sum(rank for rank, included in zip(ranks, flags, strict=True) if included)
                        for flags in itertools.product((False, True), repeat=len(ranks))])
    lower, upper = (support <= positives).mean(), (support >= positives).mean()
    assert s.wilcoxon_signed_rank(observed, "less")["p"] == lower
    assert s.wilcoxon_signed_rank(observed, "greater")["p"] == upper
    result = s.wilcoxon_signed_rank(observed)
    assert result["p"] == min(1.0, 2 * min(lower, upper))
    assert result["n_zero"] == 1 and result["tied_absolute_ranks"]
    assert result["r_rb"] == pytest.approx((2 * positives - ranks.sum()) / ranks.sum())
    exact = s.wilcoxon_signed_rank([1, -2, 3, -5])
    assert exact["p"] == wilcoxon([1, -2, 3, -5], method="exact").pvalue
    assert s.wilcoxon_signed_rank([0, 0])["p"] == 1.0
    assert s.wilcoxon_signed_rank([0, 0])["r_rb"] is None


def test_10000_parallels_fixed_seed_and_box_bca_degeneracies():
    assert s.hodges_lehmann([1, 2, 100]) == 26.25
    assert s.sign_flip(np.zeros(40))["p"] == 1.0
    extreme = s.sign_flip(np.ones(40), "greater")
    assert extreme["p"] == 1 / 10001 and extreme["resamples"] == 10000
    assert s.sign_flip([1, 2, 10], "greater") == s.sign_flip([1, 2, 10], "greater")
    assert s.bca_intervals([5] * 40)["mean"] == {"low": 5.0, "high": 5.0, "status": "point_mass"}
    values = np.arange(40, dtype=float)
    intervals = s.bca_intervals(values)
    assert intervals == s.bca_intervals(values)
    for field in ("mean", "hodges_lehmann"):
        ci = intervals[field]
        assert ci["low"] < 19.5 < ci["high"]
        assert ci["status"] in {"bca", "bca_zero_acceleration"}
    assert s.bca_intervals([1, 2])["mean"]["status"] == "insufficient_jackknife"
    assert s.holm([0.02, 0.025, None, 0.01]) == pytest.approx([0.06, 0.06, None, 0.04])


def _registered_sets():
    return {"conflict": list(s.CONFLICT), "continuous": list(s.BRIEFS[:20]),
            "non_continuous": list(s.BRIEFS[20:])}


def _rows(clip):
    metrics = {}
    for method in ("full", *s.STRIPE_BASELINES):
        main = method == "full"
        metrics[method] = {
            "non_native_7_sdr": 1 if main else 2,
            "non_native_7_lpips": 0.3 if main else 0.5,
            "bleed_fill_v2_pct": 85 if main else 69,
            "seam_sdr": 2 if main else 4,
            "seam_lpips": 0.3 if main else 0.6,
            "bleed_fill_pct": 88 if main else 79,
            "stripe_index": 1.18 if main else 1 if method == "b4" else 1.3,
            "clip_score": clip if main else 0.70,
            "top_cap_to_ring_texture_ratio": 2.01 if main else 1.0,
            "bottom_cap_to_ring_texture_ratio": 1.5,
        }
    for method, values in metrics.items():
        for number, brief in enumerate(s.BRIEFS):
            for seed in s.SEEDS:
                shift = ((number % 3) * 0.001 + (seed == 42) * 0.01)
                yield {"method": method, "brief_id": brief, "seed": seed, "variant": "preflight", **values,
                       "non_native_7_sdr": values["non_native_7_sdr"] + shift}


def test_main_success_preserves_pairing_families_and_exclusive_clip_boundary():
    rows = list(_rows(0.66))
    result = s.analyze(iter(reversed(rows)), _registered_sets())
    assert result["success"]["passed"] is True
    assert result["full_configuration_sha256"] is None
    assert result["primary"]["size"] == 8 and result["legacy_corroboration"]["size"] == 6
    assert all(row["n"] == 40 for row in result["primary"]["tests"])
    assert all(row["sign_flip"]["resamples"] == 10000 for row in result["primary"]["tests"])
    assert result["clip_guard"]["size"] == 3
    assert result["stripe_guard"]["best_baseline"] == "b4"
    assert result["stripe_guard"]["threshold"] == 1.2
    assert result["ablations"]["n_complete"] == 0
    assert len(result["strata"]["by_subset"]["conflict"]["brief_ids"]) == 8
    row = result["cap_ring_texture_ratios"]["full"]
    assert row["any_cap_over_two_seed_box_pairs"] == 120
    assert row["any_cap_over_two_distinct_briefs"] == 40
    assert json.dumps(result, allow_nan=False)
    boundary = s.analyze(_rows(0.65), _registered_sets())
    assert boundary["success"]["passed"] is False
    assert all(value is False for value in boundary["success"]["clip_noninferiority"].values())
    assert all(row["wilcoxon"]["p"] == 1.0 for row in boundary["clip_guard"]["tests"])
    partial = s.analyze((row for row in rows if row["method"] != "full"), _registered_sets())
    assert partial["success"]["passed"] is None and not partial["success"]["complete"]
    assert partial["input_scope"]["state"] == "phase0_baselines_only"
    assert partial["input_scope"]["score_rows_by_method_and_variant"]["b2"]["preflight"] == 120
    assert partial["input_scope"]["full_present"] is False
    assert partial["primary"]["size"] == 8 and partial["primary"]["n_complete"] == 0
    with pytest.raises(ValueError, match="Duplicate"):
        s.analyze([rows[0], rows[0]], _registered_sets())
    with pytest.raises(ValueError, match="Unregistered"):
        s.analyze([dict(rows[0], brief_id="E01-010")], _registered_sets())


def test_stripe_gate_uses_full_absolute_upper_limit_not_paired_sensitivity():
    rows = []
    for method in ("full", *s.STRIPE_BASELINES):
        for brief, baseline in zip(s.BRIEFS, np.linspace(1.0, 3.0, 40), strict=True):
            value = baseline if method == "b4" else 1.2 * baseline - 0.10 if method == "full" else 3
            for seed in s.SEEDS:
                rows.append({"method": method, "brief_id": brief, "seed": seed, "variant": "preflight",
                             "stripe_index": value})
    report = s._frozen_stripe_guard(s._index(rows))
    assert report["full_mean"] < report["threshold"] < report["full_mean_bca_95"]["high"]
    assert report["paired_gap_sensitivity"]["bca_95"]["high"] < 0
    assert report["passed"] is False
