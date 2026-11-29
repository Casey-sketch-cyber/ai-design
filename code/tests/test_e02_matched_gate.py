"""Synthetic DEV evidence tests for the Task 30 five-gate recheck."""

import json
from types import SimpleNamespace

import pytest

from dielinediff import e02_matched_gate as evaluation
from dielinediff.e02 import gate


def _cohorts(tmp_path, monkeypatch):
    experiment = SimpleNamespace(config={
        "gate": {"stripe_factor": 1.2, "clip_margin": 0.05, "seconds": 60, "peak_memory_mib": 20480},
    })
    groups, reviews = {}, {}
    for seed in evaluation.SEEDS:
        groups[seed] = {}
        for method in evaluation.DEV_METHODS:
            candidate = method == evaluation.CANDIDATE
            metrics = {
                "non_native_7_sdr": 0.3 if candidate else 0.5,
                "non_native_7_lpips": 0.25 if candidate else 0.35,
                "bleed_fill_pct": 80 if candidate else 70,
                "bleed_fill_v2_pct": 75 if candidate else 65,
                "stripe_index": 1.28 if candidate else (1.1 if method == evaluation.MATCHED else 1.12),
                "clip_score": 0.65 if candidate else 0.60,
                "elapsed_seconds": 50,
                "peak_memory_mib": 16000,
            }
            folder = tmp_path / str(seed) / method
            folder.mkdir(parents=True)
            groups[seed][method] = []
            for num in range(1, 11):
                brief = f"E01-{num:03d}"
                path, score, preflight = (folder / f"{brief}.{suffix}" for suffix in ("raw", "score", "preflight"))
                for file in (path, score, preflight):
                    file.write_text(f"{method}/{seed}/{file.name}", encoding="utf-8")
                atlas = SimpleNamespace(brief={"id": brief}, method=method, seed=seed, path=path)
                groups[seed][method].append((SimpleNamespace(atlas=atlas, score=score, preflight=preflight),
                                             {"raw": {key: -9.0 for key in metrics}, "preflight": dict(metrics)}))
        baseline_gate = gate(experiment, groups[seed], evaluation.CANDIDATE, None)
        reviews[str(seed)] = {
            "fingerprint": baseline_gate["fingerprint"],
            "samples": {job.atlas.brief["id"]: {"visible_artifact": False, "notes": "Synthetic evidence."}
                        for job, _ in groups[seed][evaluation.CANDIDATE]},
        }
    review_path = tmp_path / "review.json"
    review_path.write_text(json.dumps({"k2": reviews}), encoding="utf-8")
    monkeypatch.setattr(evaluation, "FOLD_REVIEW", review_path)
    return experiment, groups


def test_part_a_requires_the_matched_baseline_and_all_original_baselines(tmp_path, monkeypatch):
    experiment, groups = _cohorts(tmp_path, monkeypatch)
    result = evaluation.evaluate_matched(experiment, groups)
    assert result["branch"] == "A" and result["complete"] and result["passed"]
    assert result["baseline_methods"] == [*evaluation.BENCHMARK_BASELINES, evaluation.MATCHED]
    for row in result["seeds"].values():
        assert row["checks"]["fold_stripe"]["baseline"] == evaluation.MATCHED
        assert row["checks"]["fold_stripe"]["threshold"] == pytest.approx(1.32)
        assert row["checks"]["fold_stripe"]["visual_passed"]
        assert row["checks"]["seven_folded_seams"]["metrics"]["non_native_7_lpips"]["baselines"] == {
            "b2_regional": pytest.approx(0.35), "b2_post": pytest.approx(0.35), evaluation.MATCHED: pytest.approx(0.35),
        }
        assert row["failed_checks"] == []

    del groups[42]["b4"]
    with pytest.raises(ValueError, match="all six registered baselines"):
        evaluation.evaluate_matched(experiment, groups)


def test_one_failed_seed_goes_to_b_with_strict_comparison_and_box_evidence(tmp_path, monkeypatch):
    experiment, groups = _cohorts(tmp_path, monkeypatch)
    for _, variants in groups[1234][evaluation.MATCHED]:
        variants["preflight"]["non_native_7_sdr"] = 0.3
        variants["preflight"]["stripe_index"] = 1.03
        variants["preflight"]["bleed_fill_pct"] = 79
    groups[1234][evaluation.MATCHED][2][1]["preflight"]["bleed_fill_pct"] = 91
    result = evaluation.evaluate_matched(experiment, groups)
    row = result["seeds"]["1234"]
    assert result["branch"] == "B" and not result["passed"] and result["seeds"]["42"]["passed"]
    assert row["failed_checks"] == ["seven_folded_seams", "bleed", "fold_stripe"]
    sdr, bleed, stripe = row["failures"]
    assert sdr["threshold"] == pytest.approx(0.3)
    assert sdr["adverse_boxes"][0]["margin"] == 0
    assert [case["brief_id"] for case in bleed["adverse_boxes"]] == ["E01-003"]
    assert stripe["comparison"] == "b2_regional_m" and stripe["threshold"] == pytest.approx(1.236)
    assert stripe["adverse_boxes"][0]["benchmark"] == pytest.approx(1.236)


def test_clip_and_per_box_runtime_keep_original_references_and_limits(tmp_path, monkeypatch):
    experiment, groups = _cohorts(tmp_path, monkeypatch)
    for _, variants in groups[42][evaluation.CANDIDATE]:
        variants["preflight"]["clip_score"] = 0.54
    groups[42][evaluation.CANDIDATE][3][1]["preflight"]["elapsed_seconds"] = 60.01
    groups[42][evaluation.CANDIDATE][4][1]["preflight"]["peak_memory_mib"] = 20481
    result = evaluation.evaluate_matched(experiment, groups)["seeds"]["42"]
    assert result["checks"]["clip"]["minimum"] == pytest.approx(0.55)
    assert result["checks"]["runtime"]["mean_seconds"] < 60
    assert result["checks"]["runtime"]["mean_peak_mib"] < 20480
    assert result["failed_checks"] == ["clip", "runtime"]
    clip, seconds, memory = result["failures"]
    assert clip["comparison"] == "b2"
    assert [case["brief_id"] for case in seconds["adverse_boxes"]] == ["E01-004"]
    assert [case["brief_id"] for case in memory["adverse_boxes"]] == ["E01-005"]


def test_review_must_bind_original_pixels_and_scores(tmp_path, monkeypatch):
    experiment, groups = _cohorts(tmp_path, monkeypatch)
    groups[42][evaluation.CANDIDATE][0][0].preflight.write_text("Changed evidence", encoding="utf-8")
    with pytest.raises(ValueError, match="does not bind the K2 archive"):
        evaluation.evaluate_matched(experiment, groups)
