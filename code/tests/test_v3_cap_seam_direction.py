from types import SimpleNamespace

import numpy as np
import torch

from dielinediff.methods.v3_capfix_geometry import _span, _strip
from dielinediff.methods.v3_cap_seam_direction import (
    cap_edge_distances,
    directional_texture_guidance,
    raised_cosine,
)
from dielinediff.methods.v3_geometry import EDGES


SETTINGS = {"first_step": 6, "last_step": 22, "stride": 2, "protected_mm": 3, "reference_mm": [9, 12]}


def _fixture():
    rect, shape = (14, 14, 34, 34), (48, 48)
    known = np.zeros(shape, dtype=bool)
    latents = torch.zeros((1, 2, *shape))
    for edge, (near, far) in zip(EDGES, ((1, 2), (3, 3), (4, 1), (2, 3)), strict=True):
        span = _span(rect, edge)
        yy, xx = _strip(rect, edge, span, 12, 0)
        known[yy, xx] = True
        depth = torch.arange(12)[:, None]
        along = torch.arange(span)[None, :]
        latents[..., torch.as_tensor(yy), torch.as_tensor(xx)] = torch.where(
            depth < 6, near, far
        ) * (1 - 2 * (along % 2)).float()
    layout = SimpleNamespace(
        center_rect=rect, latent_shape=shape, known_mask=known, band=12, scale=1,
        bleed_cells=dict.fromkeys(EDGES, 0), read_frozen_ring=lambda source: source,
    )
    scheduler = SimpleNamespace(config=SimpleNamespace(prediction_type="epsilon"),
                                alphas_cumprod=torch.tensor([0.25]))
    engine = SimpleNamespace(topology={"box_mm": {"length": 20, "width": 20}},
                             device=torch.device("cpu"), pipe=SimpleNamespace(scheduler=scheduler))
    return engine, layout, latents


def test_distance_uses_physical_cell_centers_and_the_registered_ramp():
    _, layout, _ = _fixture()
    distances, cell = cap_edge_distances(layout, {"length": 20, "width": 40}, torch.device("cpu"))
    assert cell == (2, 1)
    assert distances.shape == (4, 20, 20)
    torch.testing.assert_close(distances[:, 0, 0], torch.tensor([1.0, 19.5, 39.0, 0.5]))
    torch.testing.assert_close(raised_cosine(torch.tensor([0.0, 3.0, 5.0, 7.0, 9.0])),
                               torch.tensor([0.0, 0.0, 0.5, 1.0, 1.0]))


def test_reference_chooses_the_smaller_band_and_blends_four_oriented_edges():
    engine, layout, frozen = _fixture()
    guide = directional_texture_guidance(engine, layout, frozen, 0.4, SETTINGS)
    torch.testing.assert_close(guide.edge_targets, torch.minimum(guide.near, guide.far))
    assert torch.all(guide.near[0, :, :2] < guide.far[0, :, :2])
    assert torch.all(guide.near[2, :, :2] > guide.far[2, :, :2])
    assert torch.all(guide.edge_targets[1, :, :2] == 0)
    assert torch.all(guide.edge_targets[1, :, 2:] > 0)

    distances, _ = cap_edge_distances(layout, engine.topology["box_mm"], engine.device)
    weights = (distances[:, 0, 0] + 3).pow(-2)
    expected = (guide.edge_targets * (weights / weights.sum())[:, None, None]).sum(dim=0)
    torch.testing.assert_close(guide.target[..., 0, 0], expected)
    proofs = guide.evidence()["edge_latent_std"]
    assert list(proofs) == list(EDGES)
    assert all(row["near_cells"] == 120 and row["far_cells"] == 60 for row in proofs.values())


def test_only_active_steps_and_eligible_core_cells_change_epsilon():
    engine, layout, frozen = _fixture()
    edit = np.ones(layout.latent_shape, dtype=bool)
    edit[23, 23] = False
    guide = directional_texture_guidance(engine, layout, frozen, 0.4, SETTINGS, editable_mask=edit)
    latent = 0.01 * torch.randn(frozen.shape, generator=torch.Generator().manual_seed(5))
    epsilon = torch.zeros_like(latent)
    timestep = torch.tensor(0)

    assert guide(5, timestep, latent, epsilon) is epsilon
    assert guide(7, timestep, latent, epsilon) is epsilon
    assert guide(23, timestep, latent, epsilon) is epsilon

    result = guide(6, timestep, latent, epsilon)
    allowed = torch.zeros(layout.latent_shape, dtype=torch.bool)
    allowed[14:34, 14:34] = guide.ramp[0, 0] > 0
    assert torch.equal(result[..., ~allowed], epsilon[..., ~allowed])
    assert torch.count_nonzero(result[..., allowed]).item() > 0
    torch.testing.assert_close(result.sum(dim=(-2, -1)), torch.zeros((1, 2)), atol=1e-5, rtol=0.0)
    assert guide.evidence()["executed_steps"] == [6]


def test_constant_estimate_does_not_acquire_texture_from_the_reference():
    engine, layout, frozen = _fixture()
    guide = directional_texture_guidance(engine, layout, frozen, 0.4, SETTINGS)
    latent = torch.zeros_like(frozen)
    result = guide(22, torch.tensor(0), latent, latent)
    assert torch.equal(result, latent)
    assert guide.evidence()["updated_channels_or_cells"] == [0]
