from types import SimpleNamespace

import numpy as np
import torch

from dielinediff.methods import v3_cap_route
from dielinediff.methods.v3_cap_route_diagnostic import S1bTextureGuidance
from dielinediff.methods.v3_cap_seam_prompts import (
    CONTINUATION,
    REMOVED_BACKGROUND_TERMS,
    cap_seam_text,
)
from dielinediff.methods.v3_capfix_geometry import _span, _strip
from dielinediff.methods.v3_geometry import EDGES
from dielinediff.methods.v3_panel_fix_engine import panel_cap_negative, panel_cap_prompt


BRIEF = {
    "side_prompt": "restrained patterns based on orchard rows on rolling hills, sparse product motifs",
    "main_color": "ivory",
}
SETTINGS = {"style": "editorial ink illustration", "negative_additions": "frame, border, panel"}


def test_wordwise_v2_trims_repeated_edge_function_words():
    trim = v3_cap_route.cap_local_side_v2
    assert trim(BRIEF["side_prompt"]) == "rolling"
    assert trim("Of the mountain, on a grove, An etched leaf over the hills") == "etched leaf"
    assert trim("continue a single panoramic composition of printed hills of mixed grain around the package") == (
        "printed of mixed grain"
    )
    assert trim("on a mountain with the hills") == "local motifs from the adjacent artwork"
    assert trim("of the hills, etched leaves on the ridges") == "etched leaves"


def test_untriggered_routes_and_removed_gate_have_exact_k2_text_and_guidance():
    legacy = panel_cap_prompt(BRIEF, SETTINGS), panel_cap_negative(SETTINGS)
    for mode in ("s3a", "s3b"):
        for triggered, disabled in ((False, False), (True, True)):
            plan = v3_cap_route.cap_route_plan(BRIEF, SETTINGS, mode=mode,
                                               evidence={"triggered": triggered}, disable_margin_gate=disabled)
            assert plan["triggered"] is triggered
            assert plan["gate_applied"] is False
            assert (plan["positive"], plan["negative"]) == legacy
            assert (plan["guidance_mode"], plan["gamma"]) == ("isotropic", 0.4)


def test_triggered_routes_share_gate_and_disable_guidance():
    new, old = (v3_cap_route.cap_route_plan(BRIEF, SETTINGS, mode=mode, evidence={"triggered": True})
                for mode in ("s3a", "s3b"))
    assert "rolling" in new["positive"] and "on rolling" not in new["positive"]
    assert "local motifs from the adjacent artwork" in old["positive"]
    assert new["negative"] == old["negative"]
    assert not (set(REMOVED_BACKGROUND_TERMS) & set(new["negative"].split(", ")))
    for plan in (new, old):
        assert CONTINUATION in plan["positive"]
        assert "frame, border, panel" in plan["negative"]
        assert plan["gate_applied"] is True
        assert (plan["guidance_mode"], plan["gamma"]) == ("off", 0.0)


def test_diagnostics_ignore_gate_and_change_only_their_named_factor():
    evidence = {"triggered": True}
    words = v3_cap_route.cap_route_plan(BRIEF, SETTINGS, mode="k2_s10", evidence=evidence)
    target = v3_cap_route.cap_route_plan(BRIEF, SETTINGS, mode="k2_s1b", evidence=evidence)
    assert not words["gate_applied"] and not target["gate_applied"]
    assert (words["positive"], words["negative"]) == cap_seam_text(BRIEF, SETTINGS, smooth_margin=False)
    assert (words["guidance_mode"], words["gamma"]) == ("isotropic", 0.4)
    assert (target["positive"], target["negative"]) == (panel_cap_prompt(BRIEF, SETTINGS),
                                                           panel_cap_negative(SETTINGS))
    assert (target["guidance_mode"], target["gamma"]) == ("isotropic_edge_local", 0.4)


def test_off_route_uses_k2_sampler_with_zero_gamma(monkeypatch):
    calls = []

    def record(*args):
        calls.append(args[-1])

    monkeypatch.setattr(v3_cap_route, "generate_refined_cap", record)
    engine = v3_cap_route.CapRouteEngine.__new__(v3_cap_route.CapRouteEngine)
    engine._cap_route_prompts = {"T": {"guidance_mode": "off", "gamma": 0.0}}
    candidate = {"guidance_gamma": 0.4}
    cap = SimpleNamespace(face="T")
    engine._candidate_cap(cap, None, None, None, None, None, None, candidate)
    assert calls == [{"guidance_gamma": 0.0}]
    assert candidate == {"guidance_gamma": 0.4}


def test_s1b_hard_protection_and_k2_update_invariants():
    rect, shape = (14, 14, 34, 34), (48, 48)
    known = np.zeros(shape, dtype=bool)
    frozen = torch.zeros((1, 2, *shape))
    for edge, (near, far) in zip(EDGES, ((1, 2), (3, 3), (4, 1), (2, 3)), strict=True):
        span = _span(rect, edge)
        yy, xx = _strip(rect, edge, span, 12, 0)
        known[yy, xx] = True
        depth = torch.arange(12)[:, None]
        along = torch.arange(span)[None, :]
        frozen[..., yy, xx] = torch.where(depth < 6, near, far) * (1 - 2 * (along % 2)).float()
    layout = SimpleNamespace(center_rect=rect, latent_shape=shape, known_mask=known, band=12, scale=1,
                             bleed_cells=dict.fromkeys(EDGES, 0), read_frozen_ring=lambda value: value)
    scheduler = SimpleNamespace(config=SimpleNamespace(prediction_type="epsilon"),
                                alphas_cumprod=torch.tensor([0.25]))
    engine = SimpleNamespace(topology={"box_mm": {"length": 20, "width": 20}}, device="cpu",
                             pipe=SimpleNamespace(scheduler=scheduler))
    settings = {"first_step": 6, "last_step": 22, "stride": 2, "protected_mm": 3, "reference_mm": [9, 12]}
    guide = S1bTextureGuidance(engine, layout, frozen, 0.4, settings)
    epsilon = torch.zeros_like(frozen)
    latent = 0.01 * torch.randn(frozen.shape, generator=torch.Generator().manual_seed(5))
    timestep = torch.tensor(0)
    assert guide(7, timestep, latent, epsilon) is epsilon
    result = guide(6, timestep, latent, epsilon)
    protected = ~guide.editable[0, 0]
    assert torch.equal(result[..., protected], epsilon[..., protected])
    assert torch.count_nonzero(result[..., ~protected]) > 0
    torch.testing.assert_close(result.sum(dim=(-2, -1)), torch.zeros((1, 2)), atol=1e-5, rtol=0)
    proof = guide.evidence()
    assert proof["mode"] == "isotropic_edge_local"
    assert proof["executed_steps"] == [6]
    for edge in proof["edge_latent_std"].values():
        assert edge["target_std"] == [min(near, far) for near, far in zip(edge["near_std"], edge["far_std"], strict=True)]
