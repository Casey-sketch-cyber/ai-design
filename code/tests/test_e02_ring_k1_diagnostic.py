"""Synthetic parity and zero-state checks for the frozen Task 29 description."""

import json
import math
from types import SimpleNamespace

import numpy as np
import pytest

from dielinediff.e02_ring_k1_diagnostic import (
    BRIEFS, FINITE, FOLDS, INFINITE, METHODS, SEEDS, UNDEFINED, _selected_cases,
    describe_energies, measure_faces, summarize_boxes, v1_band_energies,
)
from dielinediff.dieline.geometry import BoxSpec, build_geometry
from dielinediff.metrics import FACES
from dielinediff.metrics.physical import _press_creases, stripe_energy
from dielinediff.stripe_diag import side_energy


def test_formula_strict_threshold_zero_states_and_json():
    assert describe_energies(0.5, 0.25)["d"] == pytest.approx(math.log(2))
    assert describe_energies(0.25, 0.5)["d"] == pytest.approx(math.log(2))
    assert describe_energies(0.25, 0.5)["blurred"] is False
    assert describe_energies(0.24, 0.5)["blurred"] is True
    assert describe_energies(0, 0.5) == {
        "energy_ratio": 0.0, "energy_ratio_state": FINITE,
        "d": None, "d_state": INFINITE, "blurred": True,
    }
    upper = describe_energies(0.5, 0)
    flat = describe_energies(0, 0)
    assert upper["energy_ratio_state"] == upper["d_state"] == INFINITE and upper["blurred"] is False
    assert flat["energy_ratio_state"] == flat["d_state"] == UNDEFINED and flat["blurred"] is None
    json.dumps([upper, flat], allow_nan=False)
    for bad in (math.nan, math.inf, -0.1):
        with pytest.raises(ValueError, match="finite"):
            describe_energies(bad, 0.5)


def test_literal_band_energy_for_all_orientations():
    face = np.random.default_rng(29).integers(0, 256, (64, 64, 3), dtype=np.uint8)
    for edge in ("top", "right", "bottom", "left"):
        archived = side_energy(face, edge)
        assert v1_band_energies(face, edge) == (archived["crease_energy"], archived["reference_energy_v1"])
    assert v1_band_energies(np.zeros((48, 48, 3), dtype=np.uint8), "top") == (0, 0)
    with pytest.raises(ValueError, match="uint8"):
        v1_band_energies(face / 255, "top")


def test_box_exports_every_side_and_preserves_undefined_denominators():
    geometry = build_geometry(BoxSpec(), pixels_per_mm=4)
    folds = tuple(_press_creases(geometry))
    faces = {face: np.full((64, 64, 3), 128, dtype=np.uint8) for face in FACES}
    flat = measure_faces(faces, folds)
    assert flat["n_sides"] == 10 and flat["n_undefined_sides"] == 10
    assert flat["mean_d_state"] == UNDEFINED and flat["blurred_side_rate"] is None
    # T is sampled at its bottom edge. Only its 9-12 mm band has variation.
    faces["T"][-48:-36, ::2] = 255
    blurred = measure_faces(faces, folds)
    assert {side["fold"] for side in blurred["sides"]} == set(FOLDS)
    assert blurred["frozen_v1"] == stripe_energy(faces, folds)[0]
    assert blurred["n_valid_sides"] == blurred["n_infinite_sides"] == blurred["n_blurred_sides"] == 1
    assert blurred["mean_d_state"] == INFINITE and blurred["blurred_side_rate"] == 1
    averaged = summarize_boxes([flat, blurred])
    assert averaged["mean_d_state"] == INFINITE and averaged["mean_blurred_side_rate"] == 1
    assert averaged["n_undefined_sides"] == 19 and averaged["n_undefined_boxes"] == 1
    with pytest.raises(ValueError, match="exactly once"):
        measure_faces(faces, (*folds[:-1], folds[0]))


def test_dev_cohort_is_checked_before_accessing_any_image():
    groups = {
        seed: {method: [(SimpleNamespace(atlas=SimpleNamespace(method=method, seed=seed,
                                                                brief={"id": brief})), {})
                       for brief in BRIEFS] for method in METHODS}
        for seed in SEEDS
    }
    assert len(list(_selected_cases(groups))) == 160
    groups[42]["b2"][-1][0].atlas.brief["id"] = "E01-011"
    with pytest.raises(ValueError, match="ten DEV briefs"):
        list(_selected_cases(groups))
