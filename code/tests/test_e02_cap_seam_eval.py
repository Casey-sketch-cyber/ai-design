"""DEV-only checks for the Task 32 gate and single-lot review."""

from types import SimpleNamespace

import pytest

from dielinediff import e02_cap_seam_eval as evaluation
from dielinediff.e01b import file_hash, stable_hash
from dielinediff.e02 import gate


def _fixture(tmp_path, monkeypatch):
    experiment = SimpleNamespace(config={
        "gate": {"stripe_factor": 1.2, "clip_margin": 0.05, "seconds": 60, "peak_memory_mib": 20480},
    })
    groups, native = {}, {method: {} for method in evaluation.CANDIDATES}
    rubric = tmp_path / "rubric.md"
    rubric.write_text("Frozen sample rubric.", encoding="utf-8")
    monkeypatch.setattr(evaluation, "RUBRIC", rubric)

    def textures(indexed):
        return {
            method: {brief: {"cap_energy_0_3mm": 0.02, "cap_blurred_side_rate": 0.0,
                             "n_valid_cap_sides": 2, "n_blurred_cap_sides": 0}
                     for brief in indexed[method]}
            for method in (*evaluation.CONTROLS, *evaluation.CANDIDATES)
        }

    monkeypatch.setattr(evaluation, "cap_measures", textures)
    manifest = {"protocol": evaluation.BLIND_PROTOCOL, "rubric_sha256": file_hash(rubric), "samples": {}}
    records = []
    for seed in evaluation.SEEDS:
        groups[seed] = {}
        for method in evaluation.METHODS:
            candidate = method in evaluation.CANDIDATES
            values = {
                "non_native_7_sdr": 0.3 if candidate else 0.5,
                "non_native_7_lpips": 0.30 if candidate else 0.38,
                "non_native_7_delta_e00": 4.0,
                "wrap_lb_lpips": 0.2, "wrap_lb_delta_e00": 4.0,
                "top_seam_lpips": 0.31, "bottom_seam_lpips": 0.29,
                "bleed_fill_pct": 80.0 if candidate or method == "k2" else 71.0,
                "bleed_fill_v2_pct": 63.0 if candidate or method == "k2" else 55.0,
                "stripe_index": 1.2 if candidate else 1.0,
                "clip_score": 0.65, "elapsed_seconds": 50.0, "peak_memory_mib": 16000.0,
            }
            folder = tmp_path / str(seed) / method
            folder.mkdir(parents=True)
            entries = []
            for brief in evaluation.BRIEFS:
                path, score, preflight = (folder / f"{brief}.{kind}" for kind in ("raw", "score", "preflight"))
                for file in (path, score, preflight):
                    file.write_text(f"{method}/{seed}/{file.name}", encoding="utf-8")
                atlas = SimpleNamespace(brief={"id": brief}, method=method, seed=seed, path=path)
                job = SimpleNamespace(atlas=atlas, score=score, preflight=preflight)
                entries.append((job, {"raw": dict(values), "preflight": dict(values)}))
                if method in evaluation.BLIND_METHODS:
                    for face in evaluation.CAP_FACES:
                        alias = f"blind_{len(records) + 1:04d}"
                        manifest["samples"][alias] = {
                            "method": method, "seed": seed, "brief_id": brief, "face": face,
                            "raw_sha256": file_hash(path), "png_sha256": "a" * 64,
                        }
                        records.append({"id": alias, **dict.fromkeys(evaluation.ARTIFACTS, False),
                                        "reason": "枝叶纹样在统一浅色底面自然过渡。"})
            groups[seed][method] = entries
        for method in evaluation.CANDIDATES:
            check = gate(experiment, groups[seed], method, None)
            native[method][str(seed)] = {
                "fingerprint": check["fingerprint"],
                "samples": {brief: {"visible_artifact": False, "notes": "Synthetic original-pixel review."}
                            for brief in evaluation.BRIEFS},
            }
    receipt = {"reviewer": "synthetic", "rubric_version": evaluation.RUBRIC_VERSION,
               "manifest_sha256": stable_hash(manifest), "records": records}
    return experiment, groups, {"native_reviews": native, "blind_manifest": manifest, "blind_receipt": receipt}


def test_requires_both_reviews_and_uses_seed_limits(tmp_path, monkeypatch):
    experiment, groups, review = _fixture(tmp_path, monkeypatch)
    objective = evaluation.evaluate(experiment, groups)
    assert not objective["complete"] and objective["reason"] == "awaiting_reviews"
    first = objective["candidates"]["s1"]["seeds"]["42"]["checks"]
    assert first["fold_stripe"]["objective_passed"]
    assert first["fold_stripe"]["visual_passed"] is None
    del review["native_reviews"]["s2"]["1234"]
    assert not evaluation.evaluate(experiment, groups, **review)["complete"]
    del review["native_reviews"]["s1"]["42"]["fingerprint"]
    with pytest.raises(ValueError, match="Stale or incomplete native-fold"):
        evaluation.evaluate(experiment, groups, **review)


def test_strict_matched_pair_both_bleeds_and_individual_runtime(tmp_path, monkeypatch):
    experiment, groups, review = _fixture(tmp_path, monkeypatch)
    for _, variants in groups[1234]["b2_regional_m"]:
        variants["preflight"]["non_native_7_lpips"] = 0.30
    for _, variants in groups[1234]["s1"]:
        variants["preflight"]["bleed_fill_v2_pct"] = 61.99
    groups[1234]["s1"][4][1]["preflight"]["elapsed_seconds"] = 60.001
    result = evaluation.evaluate(experiment, groups, **review)
    assert result["complete"] and result["selected"] is None and result["reason"] == "no_candidate_passed"
    first = result["candidates"]["s1"]["seeds"]["1234"]
    assert first["failed_checks"] == ["seven_folded_seams", "runtime"]
    assert first["checks"]["fold_stripe"]["threshold"] == 1.3832
    assert first["checks"]["runtime"]["mean_seconds"] < 60
    assert first["checks"]["runtime"]["over_limit"][0]["brief_id"] == "E01-005"
    assert not first["protection"]["bleed_fill_v2_pct"]["passed"]
    assert first["protection"]["bleed_fill_pct"]["passed"]
    sdr_lpips = first["checks"]["seven_folded_seams"]["metrics"]
    assert set(sdr_lpips["non_native_7_lpips"]["baselines"]) == set(evaluation.COMPARATORS)
    assert first["failures"][0]["comparison"] == "b2_regional_m"
    assert len(first["failures"][0]["adverse_boxes"]) == 10


def test_single_blind_batch_counts_boxes_across_both_caps_and_rejects_new_types(tmp_path, monkeypatch):
    experiment, groups, review = _fixture(tmp_path, monkeypatch)
    samples = review["blind_manifest"]["samples"]
    for record in review["blind_receipt"]["records"]:
        source = samples[record["id"]]
        if source["seed"] == 42 and source["brief_id"] == "E01-004":
            if source["method"] == "k2":
                record.update(collage=True, reason="画面左上存在直边截断贴片。")
            if source["method"] == "s1":
                record.update(ghosting=True, reason="画面左上存在叶片偏移重影。")
    result = evaluation.evaluate(experiment, groups, **review)
    assert result["complete"] and result["selected"] == "s2"
    assert result["blind"]["methods"]["k2"]["marked_caps"] == 2
    assert result["blind"]["methods"]["k2"]["marked_boxes"] == 1
    assert result["candidates"]["s1"]["visual"]["value"] == 1
    assert result["candidates"]["s1"]["visual"]["new_types"] == ["ghosting"]
    review["blind_receipt"]["records"].pop()
    with pytest.raises(ValueError, match="missing a cap"):
        evaluation.evaluate(experiment, groups, **review)


def test_seed_strata_and_cap_side_definition():
    groups = {}
    for offset, method in enumerate(evaluation.DIAGNOSTIC_METHODS):
        entries = []
        for index, brief in enumerate(evaluation.BRIEFS, start=1):
            atlas = SimpleNamespace(brief={"id": brief}, method=method, seed=1234)
            scores = {"top_seam_lpips": (index + offset) / 100, "bottom_seam_lpips": 0.30,
                      "non_native_7_lpips": 0.32, "wrap_lb_lpips": 0.2,
                      "non_native_7_delta_e00": 4.0, "wrap_lb_delta_e00": 4.0, "stripe_index": 1.20}
            entries.append((SimpleNamespace(atlas=atlas), {"raw": dict(scores), "preflight": scores}))
        groups[method] = entries
    result = evaluation.stage0(groups)
    blank = result["strata"]["blank_margin"]
    assert blank["n_caps"] == 6 and result["strata"]["other"]["n_caps"] == 14
    assert blank["briefs"] == ["E01-001", "E01-003", "E01-007"]
    assert blank["methods"]["j0"]["top_seam_lpips"] == pytest.approx((1 + 3 + 7) / 300)
    assert blank["methods"]["j0"]["cap_6_lpips"] == pytest.approx((7 * 0.32 - 0.2) / 6)

    cap = evaluation._cap_row({"sides": [
        {"fold": "F-T", "face": "F", "near_energy": 0.8, "blurred": True},
        {"fold": "F-T", "face": "T", "near_energy": 0.2, "blurred": False},
        {"fold": "B-Btm", "face": "Btm", "near_energy": 0.0, "blurred": None},
    ]})
    assert cap["cap_energy_0_3mm"] == pytest.approx(0.1)
    assert cap["n_valid_cap_sides"] == 1 and cap["cap_blurred_side_rate"] == 0


def test_lpips_tie_really_is_strictly_below_two_thousandths():
    candidates = {"s1": {"eligible": True, "mean_lpips": 0.352},
                  "s2": {"eligible": True, "mean_lpips": 0.350}}
    assert evaluation._select(candidates, True)[0] == "s2"
    candidates["s1"]["mean_lpips"] = 0.351999
    assert evaluation._select(candidates, True) == ("s1", "lpips_difference_below_0.002")


def test_per_seam_reuses_frozen_raw_input_and_rejects_aggregate_drift(tmp_path, monkeypatch):
    import numpy as np

    topology = [
        ("F", "L"), ("F", "R"), ("B", "L"), ("B", "R"),
        ("F", "T"), ("B", "T"), ("L", "T"), ("R", "T"),
        ("F", "Btm"), ("B", "Btm"), ("L", "Btm"), ("R", "Btm"),
    ]
    individual = np.linspace(0.12, 0.23, 12)
    native = np.array([i in (0, 1, 3, 4, 9) for i in range(12)])
    wrap = np.array([i == 2 for i in range(12)])
    masks = {"native_5": native, "non_native_7": ~native, "wrap_lb": wrap}
    caps = {face: np.array([face in seam for seam in topology]) for face in evaluation.CAP_FACES}
    expected = {"seam_lpips": float(individual.mean()),
                "top_seam_lpips": float(individual[caps["T"]].mean()),
                "bottom_seam_lpips": float(individual[caps["Btm"]].mean()),
                **{f"{name}_lpips": float(individual[mask].mean()) for name, mask in masks.items()}}
    closed, read = [], []

    class Backend:
        def seam_lpips(self, pairs, *, per_seam):
            assert pairs == "pairs" and per_seam
            return individual

        def close(self):
            closed.append(True)

    fake = SimpleNamespace(
        learned=Backend(), caps=caps, groups=masks,
        seams=[{"a": {"face": a}, "b": {"face": b}} for a, b in topology],
        _native_atlas=lambda path: read.append(path) or "raw",
        _physical_faces=lambda atlas: atlas,
    )

    def pairs(faces, seams, width):
        assert faces == "raw" and seams == fake.seams
        assert width == round(evaluation.LPIPS_MM * evaluation.PIXELS_PER_MM)
        return "pairs"

    monkeypatch.setattr(evaluation, "_lpips_pairs", pairs)
    monkeypatch.setattr(evaluation, "E02PhysicalEvaluator", lambda geometry, device: fake)
    rows = [(SimpleNamespace(atlas=SimpleNamespace(seed=42, method="s1", brief={"id": brief},
              identifier=f"{brief}-42", geometry=tmp_path, path=tmp_path / f"{brief}.png")),
              {variant: dict(expected) for variant in ("raw", "preflight")})
            for brief in evaluation.BRIEFS]
    result = evaluation.seam_lpips({42: {"s1": rows}})
    assert len(result) == 120 and sum(row["native_fold"] for row in result) == 50
    assert len(read) == 10 and len(closed) == 1
    rows[0][1]["preflight"]["non_native_7_lpips"] += 0.001
    with pytest.raises(ValueError, match="does not reproduce a frozen aggregate"):
        evaluation.seam_lpips({42: {"s1": rows}})
    assert len(closed) == 2
