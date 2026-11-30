from types import SimpleNamespace

import numpy as np

from dielinediff.methods import v3_step2_caps as caps
from dielinediff.methods.sdxl import STYLE
from dielinediff.methods.v3_cap_route import cap_route_plan
from dielinediff.methods.v3_joint_cap_prompts import J1_NEGATIVE_SUFFIX, J1_POSITIVE
from dielinediff.methods.v3_k2_lock_engine import K2LockEngine
from dielinediff.methods.v3_step2_prompt import K1_TERMS


BRIEF = {
    "front_prompt": "ink drawing of blossoms",
    "side_prompt": "restrained patterns based on orchard rows on rolling hills, sparse product motifs",
    "top_prompt": "simple vines",
    "main_color": "ivory",
    "continuous": True,
}
CONFIG = {
    "panel_fix": {
        "cap_prompt": {"style": "editorial ink illustration", "negative_additions": ", ".join(K1_TERMS)},
        "guidance_gamma": {"k2": 0.40},
    },
    "joint_cap": {
        "cap_prompt": {"positive": J1_POSITIVE, "negative": J1_NEGATIVE_SUFFIX},
        "guidance": {"first_step": 6, "last_step": 22, "stride": 2, "protected_mm": 3.0,
                     "reference_mm": [9.0, 12.0]},
    },
}


def test_full_keeps_task33_plan_when_deduplication_is_empty():
    config = caps.step2_cap_config(CONFIG)
    assert "cap_route" not in CONFIG
    for triggered in (True, False):
        evidence = {"triggered": triggered}
        legacy = cap_route_plan(BRIEF, CONFIG["panel_fix"]["cap_prompt"], mode="s3a", evidence=evidence)
        updated = caps.step2_cap_plan(BRIEF, config, "full", evidence)
        assert all(updated[key] == value for key, value in legacy.items())
        assert updated["negative_removed"] == []


def test_negative_deduplication_removes_only_exact_registered_terms():
    brief = {**BRIEF, "top_prompt": "a woven BORDER with labeled vines and patchwork accents"}
    before = caps.step2_cap_plan(brief, CONFIG, "full", {"triggered": True}, deduplicate=False)
    after = caps.step2_cap_plan(brief, CONFIG, "full", {"triggered": True})
    assert after["negative_removed"] == ["border", "patchwork"]
    assert after["positive"] == before["positive"]
    assert after["negative"] == ", ".join(
        term for term in before["negative"].split(", ") if term not in ("border", "patchwork")
    )
    full_match = {**BRIEF, "top_prompt": ", ".join(K1_TERMS).upper()}
    cleared = caps.step2_cap_plan(full_match, CONFIG, "full", {"triggered": False})
    assert cleared["negative_removed"] == list(K1_TERMS)
    assert not (set(cleared["negative"].split(", ")) & set(K1_TERMS))


def test_cap_ablation_variants_leave_the_other_route_factors_fixed():
    ordinary = {"triggered": False}
    triggered = {"triggered": True}
    regular = caps.step2_cap_plan(BRIEF, CONFIG, "full", ordinary)
    gated = caps.step2_cap_plan(BRIEF, CONFIG, "full", triggered)
    no_gate = caps.step2_cap_plan(BRIEF, CONFIG, "a12", triggered)
    assert (no_gate["positive"], no_gate["negative"], no_gate["gamma"], no_gate["gate_applied"]) == (
        regular["positive"], regular["negative"], regular["gamma"], regular["gate_applied"]
    )
    for evidence, reference in ((ordinary, regular), (triggered, gated)):
        restored = caps.step2_cap_plan(BRIEF, CONFIG, "a9", evidence)
        prefix = CONFIG["panel_fix"]["cap_prompt"]["style"]
        assert restored["positive"] == reference["positive"].replace(prefix, STYLE, 1)
        assert not (set(restored["negative"].split(", ")) & set(K1_TERMS))
        assert restored["gamma"] == reference["gamma"]
        off = caps.step2_cap_plan(BRIEF, CONFIG, "a10", evidence)
        assert off["gamma"] == 0.0 and off["gate_applied"] == reference["gate_applied"]
        assert (off["positive"], off["negative"]) == (reference["positive"], reference["negative"])
        repaired = caps.step2_cap_plan(BRIEF, CONFIG, "a13", evidence)
        assert "rolling" in repaired["positive"] and repaired["motif_mode"] == "v2"
        assert (repaired["negative"], repaired["gamma"]) == (reference["negative"], reference["gamma"])
        assert (repaired["positive"] == reference["positive"]) is evidence["triggered"]


def test_halo_prior_uses_attached_sources_and_preserves_noncore_pixels(monkeypatch):
    known = np.zeros((4, 4), dtype=bool)
    known[1, 0] = True
    rgb = np.zeros((32, 32, 3), dtype=np.uint8)
    rgb[8:16, :8] = 123
    shape, rect = (4, 4), (1, 1, 3, 3)
    layout = SimpleNamespace(center_rect=rect, latent_shape=shape, original=object(), ring=object(),
                             band=1, scale=2, bleed_cells={"left": 2})
    attached = SimpleNamespace(center_rect=rect, latent_shape=shape, known_mask=known,
                               read_frozen_ring_rgb=lambda _: rgb)
    monkeypatch.setattr(caps, "build_capgeom_layout", lambda *_: attached)

    def inject(harmonic, frozen, used, *, sigma_px_at_scale_1):
        assert used is attached and sigma_px_at_scale_1 == 14.0
        np.testing.assert_array_equal(harmonic[8:16, :8], frozen[8:16, :8].astype(np.float32) / 255)
        harmonic[:] = 0.25
        return harmonic, {"source": "mock"}

    monkeypatch.setattr(caps, "inject_texture_at_scale", inject)
    actual, proof = caps._halo_u1_prior(np.ones((32, 32, 3), dtype=np.float32), layout, None, 14.0)
    core = np.zeros((32, 32), dtype=bool)
    core[8:24, 8:24] = True
    assert np.all(actual[core] == 0.25)
    assert np.all(actual[~core] == 1.0)
    assert proof["halo_latents"] == {"left": 2}


def test_a11_reuses_the_original_k5_execution_before_cap_routing():
    order = caps.Step2CapEngine.__mro__
    assert order.index(K2LockEngine) < order.index(caps._Step2RoutedCaps)
    assert "a2" not in caps.CAP_METHODS
