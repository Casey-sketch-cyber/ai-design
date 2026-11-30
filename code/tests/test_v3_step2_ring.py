from types import SimpleNamespace

import numpy as np
import pytest
import torch

from dielinediff.dieline.geometry import REGION_LABELS
from dielinediff.methods.v3_step2_ring import (
    _FREE,
    _cap_walls,
    _ring_walls,
    _wall_ddim,
    ring_config,
    synchronized_config,
)


def test_walled_ring_keeps_original_body_rows_fully_free():
    labels = np.full((24, 16), REGION_LABELS["F"], dtype=np.uint8)
    labels[:8, :8] = REGION_LABELS["Dust"]
    labels[:8, 8:] = REGION_LABELS["Bleed"]
    labels[16:, :] = REGION_LABELS["Tuck"]
    topology = {"faces": {"F": {"rect": (0, 8, 16, 16)}}}
    ring = SimpleNamespace(width_px=16, height_px=24, face_rects={"F": (0, 1, 2, 2)})

    result = _ring_walls(topology, labels, ring)

    assert np.all(result[:8, :8] == REGION_LABELS["Dust"])
    assert np.all(result[:8, 8:] == REGION_LABELS["Outside"])
    assert np.all(result[8:16] == _FREE)
    assert np.all(result[16:] == REGION_LABELS["Tuck"])


def test_walled_cap_does_not_touch_print_core_bleed_or_frozen_neighbors():
    labels = np.zeros((24, 24), dtype=np.uint8)
    labels[8:16, :8] = REGION_LABELS["Glue"]
    labels[8:16, 8:16] = REGION_LABELS["T"]
    labels[8:16, 16:] = REGION_LABELS["Tuck"]
    labels[16:] = REGION_LABELS["Bleed"]
    topology = {"faces": {"T": {"rect": (8, 8, 16, 16)}}}
    known = np.zeros((3, 3), dtype=bool)
    known[1, 0] = True
    layout = SimpleNamespace(face="T", center_rect=(1, 1, 2, 2),
                             width_px=24, height_px=24, known_mask=known)

    result = _cap_walls(topology, labels, layout)

    assert np.all(result[:8] == REGION_LABELS["Outside"])
    assert np.all(result[8:16, :16] == _FREE)
    assert np.all(result[8:16, 16:] == REGION_LABELS["Tuck"])
    assert np.all(result[16:] == _FREE)


def test_walled_cap_reuses_k3_noise_and_clamps_through_the_last_step():
    class Scheduler:
        timesteps = torch.tensor((5, 3, 1))

        def add_noise(self, clean, sample, timestep):
            return clean + sample * timestep

        def step(self, epsilon, timestep, latent, return_dict=False):
            return (latent + 100, epsilon)

    scheduler = Scheduler()
    clean = torch.tensor([[[[10.0, 20.0]]]])
    mask = torch.tensor([[[[True, False]]]])
    original = torch.zeros_like(clean)
    noise = torch.full_like(clean, 2)
    with _wall_ddim(scheduler, clean, mask) as proof:
        latent = scheduler.add_noise(original, noise, scheduler.timesteps[1:2])
        assert latent.flatten().tolist() == [16.0, 6.0]
        latent, predicted_clean = scheduler.step(clean, scheduler.timesteps[1], latent)
        assert predicted_clean is clean
        assert latent.flatten().tolist() == [12.0, 106.0]
        latent, predicted_clean = scheduler.step(clean, scheduler.timesteps[2], latent)
        assert predicted_clean is clean
        assert latent.flatten().tolist() == [10.0, 206.0]

    assert proof == {"clamped_steps": 2, "first_timestep": 3}
    assert not vars(scheduler)


def test_projection_ablation_isolated_from_other_method_configs():
    common = {"projection_strength": 0.2, "steps": 30}
    assert ring_config(common, "a5") == {
        "projection_strength": 0.0, "steps": 30, "step2_ring_method": "a5",
    }
    for method in ("full", "a1", "a3", "a4", "a8", "a13"):
        configured = ring_config(common, method)
        assert configured["projection_strength"] == 0.2
        assert configured["step2_ring_method"] == (method if method in ("a1", "a3", "a4") else "full")
    assert common["projection_strength"] == 0.2
    with pytest.raises(ValueError, match="not a sequential Step 2 method"):
        ring_config(common, "a2")


def test_synchronized_recipe_uses_historical_windows():
    recipe = synchronized_config()
    assert (recipe["steps"], recipe["window_stride"], recipe["transition_mm"], recipe["top_band"]) == (
        30, 512, 2.0, 16,
    )
