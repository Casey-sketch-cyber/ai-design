"""Synthetic Task 29 DEV cohorts for promotion and source-ledger binding."""

import csv
from types import SimpleNamespace

import pytest

from dielinediff.e01 import write_json
from dielinediff.e02 import score_input
from dielinediff import e02_ring_k1_eval as evaluation


def _cohorts(tmp_path):
    experiment = SimpleNamespace(output=tmp_path / "results", config={
        "gate": {"stripe_factor": 1.10, "clip_margin": 0.03, "seconds": 60, "peak_memory_mib": 20480},
    }, rk={"promotion": {
        "stripe_v1": evaluation.STRIPE_LIMITS,
        **{key: {"direction": direction, "margin": margin}
           for key, (direction, margin) in evaluation.QUALITY_MARGINS.items()},
    }})
    geometry = tmp_path / "geometry"
    geometry.mkdir()
    (geometry / "topology.json").write_text("{}", encoding="utf-8")
    groups, texture = {}, {}
    for seed in evaluation.SEEDS:
        groups[seed], texture[seed] = {}, {}
        for method in evaluation.METHODS:
            base = method in evaluation.BENCHMARK_BASELINES
            stripe = 1.20 if method == "k2" else (1.12 if method == "rk1" else 1.09)
            metrics = dict(stripe_index=stripe, non_native_7_sdr=0.3 if base else 0.2,
                           non_native_7_lpips=0.5 if base else 0.4,
                           non_native_7_delta_e00=5, wrap_lb_delta_e00=4, wrap_lb_lpips=0.3,
                           bleed_fill_pct=85 if base else 90, bleed_fill_v2_pct=80 if base else 88,
                           clip_score=0.66, image_reward=-1.6, elapsed_seconds=45, peak_memory_mib=15000)
            groups[seed][method], texture[seed][method] = [], {}
            directory = tmp_path / str(seed) / method
            directory.mkdir(parents=True)
            for number in range(1, 11):
                brief = f"E01-{number:03d}"
                path, metadata, score, preflight = (directory / f"{brief}.{extension}"
                                                    for extension in ("raw", "run", "score", "preflight"))
                for file in (path, metadata, preflight):
                    file.write_text(f"{method}/{seed}/{file.name}", encoding="utf-8")
                job = SimpleNamespace(atlas=SimpleNamespace(method=method, seed=seed, brief={"id": brief},
                                                           geometry=geometry, path=path, metadata=metadata),
                                      score=score, preflight=preflight)
                variants = {variant: dict(metrics) for variant in evaluation.VARIANTS}
                write_json(score, {"input": score_input(job), "variants": variants})
                texture[seed][method][brief] = {
                    "ring_interior_texture_energy": 1.0,
                    "top_interior_texture_energy": 0.7,
                    "bottom_interior_texture_energy": 0.8,
                    "top_texture_retention_2x": 1.1,
                    "bottom_texture_retention_2x": 1.2,
                }
                groups[seed][method].append((job, variants))
    return experiment, groups, texture


def _reviews(groups, draft):
    content, folds = {}, {}
    for method in (evaluation.INCUMBENT, *evaluation.CANDIDATES):
        content[method], folds[method] = {}, {}
        for seed in evaluation.SEEDS:
            row = (draft["seeds"][str(seed)]["k2"] if method == "k2"
                   else draft["methods"][method]["seeds"][str(seed)])
            request = evaluation.content_request(groups[seed], method, seed=seed)
            content[method][str(seed)] = {
                "fingerprint": request["fingerprint"],
                "samples": {brief: {**case, "collage": False, "ghosting": False, "mirror_repeat": False,
                                    "notes": "Synthetic observation."}
                            for brief, case in request["samples"].items()},
            }
            folds[method][str(seed)] = {
                "fingerprint": row["frozen_gate"]["fingerprint"],
                "samples": {brief: {"visible_artifact": False, "notes": "Synthetic observation."}
                            for brief in request["samples"]},
            }
    return content, folds


def test_two_seed_decision_distinguishes_pending_exception_and_promotion(tmp_path):
    experiment, groups, texture = _cohorts(tmp_path)
    draft = evaluation.evaluate_promotion(experiment, groups, texture=texture)
    assert not draft["complete"] and draft["selected"] is None
    content, folds = _reviews(groups, draft)
    result = evaluation.evaluate_promotion(experiment, groups, content=content, folds=folds, texture=texture)
    assert result["selected"] == "rk1j"
    assert result["methods"]["rk1"]["only_stripe_exception"]
    assert not result["rk1_only_stripe_exception"]
    assert result["methods"]["rk1"]["seeds"]["42"]["failed_checks"] == ["stripe_v1"]
    assert result["methods"]["rk1"]["seeds"]["1234"]["passed"]
    assert all(set(row["frozen_gate"]["checks"]) == {
        "fold_stripe", "seven_folded_seams", "bleed", "clip", "runtime",
    } for row in result["methods"]["rk1j"]["seeds"].values())

    content["rk1j"]["1234"]["samples"]["E01-002"]["ghosting"] = True
    result = evaluation.evaluate_promotion(experiment, groups, content=content, folds=folds, texture=texture)
    assert result["complete"] and result["selected"] is None and result["rk1_only_stripe_exception"]
    assert result["methods"]["rk1j"]["seeds"]["1234"]["content"]["new_types"] == ["ghosting"]

    content["rk1j"]["1234"]["samples"]["E01-002"]["raw_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="does not match"):
        evaluation.evaluate_promotion(experiment, groups, content=content, folds=folds, texture=texture)


def test_paired_quality_and_lid_gate_are_independent_of_fair_baseline(tmp_path):
    experiment, groups, texture = _cohorts(tmp_path)
    draft = evaluation.evaluate_promotion(experiment, groups, texture=texture)
    content, folds = _reviews(groups, draft)
    control = texture[1234]["k2"]
    challenger = texture[1234]["rk1j"]
    control["E01-001"]["top_interior_texture_energy"] = 2.01
    challenger["E01-002"]["top_interior_texture_energy"] = 2.02
    challenger["E01-003"]["bottom_texture_retention_2x"] = 1.19
    result = evaluation.evaluate_promotion(experiment, groups, content=content, folds=folds, texture=texture)
    lid = result["methods"]["rk1j"]["seeds"]["1234"]["lid_texture"]
    assert lid["maximum_texture"]["passed"]
    assert lid["maximum_texture"]["candidate"][0]["brief_id"] == "E01-002"
    assert lid["maximum_texture"]["k2"][0]["brief_id"] == "E01-001"
    assert not lid["retention_2x"]["bottom"]["passed"]
    quality = result["methods"]["rk1j"]["seeds"]["1234"]["paired_quality"]["metrics"]
    assert quality["non_native_7_sdr"]["margin"] == 0
    assert quality["bleed_fill_pct"]["limit"] == 87
    assert result["supplemental_baseline"] not in result["original_baselines"]


def test_promotion_rank_and_stripe_exception_are_deterministic():
    row = {"complete": True, "passed": True, "mean_stripe_v1": 1.08, "only_stripe_exception": False}
    assert evaluation._select({"rk1": row, "rk1j": dict(row)})["selected"] == "rk1"
    assert evaluation._select({"rk1": row, "rk1j": dict(row, mean_stripe_v1=1.07)})["selected"] == "rk1j"


def test_result_exports_preserve_both_variants_and_reject_changed_source(tmp_path, monkeypatch):
    experiment, groups, texture = _cohorts(tmp_path)
    draft = evaluation.evaluate_promotion(experiment, groups, texture=texture)

    def fixture_stripes(rows, *, seed):
        folds = [
            {"method": method, "seed": seed, "brief_id": job.atlas.brief["id"], "fold": fold,
             "controls_whole_stripe": fold == "F-T"}
            for method, cases in rows.items() for job, _ in cases
            for fold in ("F-L", "F-R", "B-R", "F-T", "B-Btm")
        ]
        return folds, {"seed": seed}

    monkeypatch.setattr(evaluation, "stripe_sources", fixture_stripes)
    result = evaluation.write_results(experiment, groups, draft)
    assert result["stripe_breakdown"]["1234"]["seed"] == 1234
    with (experiment.output / "results-ring-k1.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 360
    assert all(row["controlling_fold"] == "F-T" for row in rows)
    assert {row["variant"] for row in rows} == {"raw", "preflight"}
    assert {row["method"] for row in rows} == set(evaluation.METHODS)
    with (experiment.output / "ring-k1-folds.csv").open(encoding="utf-8", newline="") as stream:
        assert len(list(csv.DictReader(stream))) == 900
    (groups[42]["rk1"][0][0].preflight).write_text("new preflight", encoding="utf-8")
    with pytest.raises(ValueError, match="sources changed"):
        evaluation.write_results(experiment, groups, draft)
