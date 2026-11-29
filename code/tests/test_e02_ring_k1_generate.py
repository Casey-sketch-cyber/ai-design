from types import SimpleNamespace
from unittest.mock import patch

from dielinediff.e02_ring_k1_generate import _caps_on_ring


def test_both_cap_cohorts_load_rings_from_the_registered_run(tmp_path):
    registered = SimpleNamespace(
        output=tmp_path, k2={"unchanged": True},
        graphics=lambda seed: tmp_path if seed == 42 else tmp_path / "validation",
        ring_folder=lambda method, seed: tmp_path / "rings" / method / f"seed-{seed}",
    )
    loaded = []

    def trial(cohort, method, parameters, device, *, seed, ring_loader, **kwargs):
        ring_loader(cohort, None, {"id": "E01-001"}, seed)

    def load_ring(cohort, engine, brief, seed, *, registered_run, method, registration):
        assert registered_run is registered
        assert registered_run.output == tmp_path
        assert cohort.output == registered.graphics(seed)
        loaded.append(seed)

    module = "dielinediff.e02_ring_k1_generate"
    with (patch(f"{module}.trial", side_effect=trial), patch(f"{module}._load_new_ring", side_effect=load_ring),
          patch(f"{module}.file_hash", return_value="original"), patch(f"{module}.write_candidate_curves")):
        _caps_on_ring(registered, "rk1", "cuda:0", {"registered": True})
    assert loaded == [42, 1234]
