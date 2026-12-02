import pytest

from dielinediff.analysis import step2_k3_stats as k3
from dielinediff.analysis import step2_stats as phase0
from dielinediff.e02_step2_k3_report import write_report


SETS = {"conflict": phase0.CONFLICT, "continuous": k3.BRIEFS[:20], "non_continuous": k3.BRIEFS[20:]}
PREREG = "a" * 40
MODEL_COMMIT = "b" * 40
CONFIG = "c" * 64


def metrics(method, *, adverse_clip=False):
    own = method == "full"
    values = {
        "non_native_7_sdr": 1.0 if own else 2.0,
        "non_native_7_lpips": 0.25 if own else 0.4,
        "bleed_fill_v2_pct": 60 if own else 50,
        "seam_sdr": 1.0 if own else 2.0,
        "seam_lpips": 0.25 if own else 0.4,
        "bleed_fill_pct": 65 if own else 55,
        "stripe_index": 1.0 if own else 0.85 if method == "b2_regional_m" else 1.2,
        "clip_score": (0.63 if adverse_clip else 0.72) if own else 0.70,
    }
    return values


def inputs(methods, *, adverse_clip=False):
    for method in methods:
        for brief in k3.BRIEFS:
            for seed in k3.SEEDS:
                for variant in k3.VARIANTS:
                    yield {"method": method, "brief_id": brief, "seed": seed, "variant": variant,
                           **metrics(method, adverse_clip=adverse_clip and brief == "E01-018")}


def analyze(rows):
    return k3.analyze(rows, SETS, full_configuration_sha256=CONFIG, implementation_commit=MODEL_COMMIT,
                      preregistration_commit=PREREG)


@pytest.fixture(scope="module")
def complete():
    rows = list(inputs(k3.METHODS))
    return rows, analyze(rows)


def test_registered_main_ablation_and_aux_slots(complete):
    _, report = complete
    assert report["primary"]["size"] == report["primary"]["n_complete"] == 12
    assert report["legacy_corroboration"]["size"] == report["legacy_corroboration"]["n_complete"] == 9
    assert report["clip_guard"]["size"] == 3
    assert report["stripe_guard"]["best_baseline"] == "b2_regional_m"
    assert report["stripe_guard"]["threshold"] == pytest.approx(1.02)
    assert report["success"]["tier"] == 1
    assert report["input_scope"]["all_registered_test_slots_present"]
    assert len(report["expected_ablation_directions"]) == 13
    assert report["expected_ablation_directions"]["a12"]["non_native_7_lpips"] == "increase"
    assert report["expected_ablation_directions"]["a13"]["front_top_stripe_index"] == "increase"
    assert all(row["n"] == 40 for row in report["primary"]["tests"])


def test_missing_matched_baseline_keeps_holm_size_and_defers_verdict():
    report = analyze(inputs(method for method in k3.METHODS if method != "b2_regional_m"))
    assert report["primary"]["size"] == 12 and report["primary"]["n_complete"] == 8
    assert report["legacy_corroboration"]["size"] == 9 and report["legacy_corroboration"]["n_complete"] == 6
    assert report["stripe_guard"]["passed"] is None
    assert report["success"]["tier"] is None


def test_keyword_conflict_can_only_select_tier_two_after_objective_success():
    rows = list(inputs(k3.METHODS, adverse_clip=True))
    report = analyze(rows)
    assert report["success"]["passed"] is True
    assert report["success"]["tier"] == 2
    assert {record["brief_id"] for record in report["success"]["tier_evidence"]} == {"E01-018"}
    for row in rows:
        if row["method"] == "full":
            row["non_native_7_lpips"] = 0.99
    failed = analyze(rows)
    assert failed["success"]["passed"] is False
    assert failed["success"]["tier"] == 3


def test_dev_and_stress_are_not_in_stats_and_duplicate_scope_is_rejected():
    dev = {"cohort": "dev", "method": "full", "brief_id": "E01-001", "seed": 42, "variant": "preflight"}
    stress = {"cohort": "stress", "method": "b2_regional_m", "brief_id": "S2-010",
              "seed": 7777, "variant": "raw"}
    assert k3._index([dev, stress]) == {}
    with pytest.raises(ValueError, match="Duplicate"):
        k3._index([dev, dev])
    with pytest.raises(ValueError, match="Unregistered"):
        k3._index([{**stress, "cohort": "test"}])


def test_blind_pending_report_withholds_original_examples(complete, tmp_path):
    rows, stats = complete
    path = tmp_path / "STEP2.md"
    report = write_report(path, stats, rows, provenance={"metrics_commit": "d" * 40},
                          examples=[{"caption": "example", "path": "private.png"}],
                          blind={"status": "awaiting_reviews", "missing_reviewers": {"folds": ["Gemini"]}})
    text = report.read_text(encoding="utf-8")
    assert "主终点成立，属于情形 1" in text
    assert "正式主家族有 12 项" in text
    assert "原生折线待 Gemini" in text
    assert "private.png" not in text
