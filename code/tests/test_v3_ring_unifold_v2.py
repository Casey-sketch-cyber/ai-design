"""Deterministic CPU regressions for the UniFold v2 latent mechanism."""

from itertools import combinations
from types import SimpleNamespace

import pytest
import torch

from dielinediff.dieline import build_geometry
from dielinediff.methods import v3_ring_unifold_v2 as unifold
from dielinediff.methods.v3_geometry import build_ring_layout


@pytest.fixture(scope="module", autouse=True)
def one_torch_thread():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(previous)


@pytest.fixture(scope="module")
def ring_engine():
    topology = build_geometry(pixels_per_mm=6.4).topology
    ring = build_ring_layout(topology, 1280, 1024)
    scheduler = SimpleNamespace(
        config=SimpleNamespace(prediction_type="epsilon"),
        alphas_cumprod=torch.tensor([0.64], dtype=torch.float32),
    )
    engine = SimpleNamespace(topology=topology, device="cpu", pipe=SimpleNamespace(scheduler=scheduler))
    return ring, engine


def _checkerboard(ring):
    y, x = (torch.arange(size) for size in ring.latent_shape)
    pattern = ((y[:, None] + x[None, :]).remainder(2) * 2 - 1).float()
    return pattern.expand(1, 4, *ring.latent_shape).clone()


def _sampler_inputs(clean, engine):
    generator = torch.Generator().manual_seed(45)
    epsilon = torch.randn(clean.shape, generator=generator).half()
    epsilon[0, 0, 0, 0] = -0.0
    alpha = engine.pipe.scheduler.alphas_cumprod[0]
    return (alpha.sqrt() * clean + (1 - alpha).sqrt() * epsilon.float()).half(), epsilon


def _guide(ring, engine, valley, peak):
    return unifold.UniFoldGuidanceV2(engine, ring, gamma_valley=valley, gamma_peak=peak)


def test_zero_strength_executes_all_guidance_steps_without_rewriting_epsilon(ring_engine, monkeypatch):
    ring, engine = ring_engine
    latent, epsilon = _sampler_inputs(_checkerboard(ring), engine)
    guide = _guide(ring, engine, 0.0, 0.0)
    calls = {"valley": 0, "peak": 0}

    def observe(name, function):
        def counted(*args, **kwargs):
            calls[name] += 1
            return function(*args, **kwargs)
        return counted

    monkeypatch.setattr(unifold, "_valley", observe("valley", unifold._valley))
    monkeypatch.setattr(unifold, "_peak", observe("peak", unifold._peak))
    assert guide(0, 0, latent, epsilon) is epsilon
    original = epsilon.numpy().tobytes()
    for step in unifold.GUIDE_STEPS:
        assert guide(step - 1, 0, latent, epsilon).numpy().tobytes() == original
    evidence = guide.evidence()
    assert evidence["executed_steps"] == list(unifold.GUIDE_STEPS)
    assert calls == {"valley": 6 * len(unifold.GUIDE_STEPS), "peak": 8 * len(unifold.GUIDE_STEPS)}
    for step in evidence["steps"]:
        assert step["rewritten_pixels"] == 0
        assert step["mean_abs_delta"] == 0.0
        assert len(step["folds"]) == 8
        assert all(fold["E_before"] == fold["E_final"] for fold in step["folds"].values())


def test_valley_strengths_produce_distinct_fp16_updates_on_paired_geometry(ring_engine):
    ring, engine = ring_engine
    clean = _checkerboard(ring)
    top, _ = ring.body_rows
    clean[..., top + 8:top + 28, :] *= 0.5
    latent, epsilon = _sampler_inputs(clean, engine)
    outputs = []
    for strength in unifold.VALLEY_GAMMAS:
        guide = _guide(ring, engine, strength, 0.0)
        outputs.append(guide(unifold.GUIDE_STEPS[0] - 1, 0, latent, epsilon))
        proof = guide.evidence()["steps"][0]
        assert proof["active_pixels"] >= proof["rewritten_pixels"] > 0
        assert proof["mean_abs_delta"] > 0
    assert all(not torch.equal(first, second) for first, second in combinations(outputs, 2))


def test_projection_and_fp16_peak_preserve_dominant_reference_floor(ring_engine):
    ring, engine = ring_engine
    guide = _guide(ring, engine, 0.35, 0.30)
    clean = _checkerboard(ring)
    domain = guide.domains["R"]
    direction, = domain.directions
    fold = next(fold for fold in direction.folds if fold.name == "B-R")
    x0, y0, x1, y1 = domain.rect
    face = clean[..., y0:y1, x0:x1]
    face *= torch.where(fold.reference.cells, 1.4, 1.0)
    face *= torch.where(fold.band.cells, 1.9, 1.0)
    g0 = fold.band.gradient(face)
    energy = unifold._rms(g0, fold.band)
    floor = unifold._rms(fold.reference.gradient(face), fold.reference)
    assert (floor > unifold._rms(direction.support.gradient(face), direction.support)).all()
    assert (energy > 1.10 * floor).all()
    # Removing the whole crease would undershoot the hard bound. The quadratic
    # must return a nonzero partial step at the documented 1% safety margin.
    proposal = torch.where(fold.edit, -face, 0.0)
    projected = unifold._project_peak(proposal, g0, energy, floor, fold.band)
    projected_energy = unifold._rms(fold.band.gradient(face + projected), fold.band)
    assert torch.count_nonzero(projected) > 0
    torch.testing.assert_close(projected_energy, 1.01 * floor, rtol=1e-5, atol=1e-6)

    latent, epsilon = _sampler_inputs(clean, engine)
    result = guide(unifold.GUIDE_STEPS[0] - 1, 0, latent, epsilon)
    assert result.dtype == torch.float16
    step = guide.evidence()["steps"][0]
    observed = step["folds"]["R:B-R"]
    assert all(observed["triggered"])
    assert all(floor <= final < before for floor, final, before in zip(
        observed["fp16_audit_floor"], observed["E_final"], observed["E_before"], strict=True,
    ))
    assert step["peak_violations"] == 0
