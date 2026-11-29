import unittest
from types import SimpleNamespace
from unittest.mock import patch

from diffusers import DDIMScheduler
from diffusers.models.attention_processor import Attention
import numpy as np
import torch
from torch import nn

from dielinediff.dieline.geometry import build_geometry
from dielinediff.methods.v3_attention import RegionRouting, region_attention
from dielinediff.methods.v3_capgeom_geometry import build_capgeom_layout
from dielinediff.methods.v3_geometry import build_cap_layout, build_ring_layout
from dielinediff.methods.v3_k2_lock_engine import (
    K2LockEngine, PANEL_STEPS, panel_repulsion, panel_soft_mask,
)
from dielinediff.methods.v3_panel_fix_engine import PanelFixEngine


class PanelDirectionTests(unittest.TestCase):
    def test_physical_mask_on_both_registered_caps(self):
        topology = build_geometry(pixels_per_mm=6.4).topology
        ring = build_ring_layout(topology, 1280, 1024)
        for face in ("T", "Btm"):
            layout = build_capgeom_layout(build_cap_layout(topology, ring, face), ring, 16, 2)
            mask = panel_soft_mask(layout, topology["box_mm"])
            l, t, r, b = layout.center_rect
            self.assertEqual(mask.shape, layout.latent_shape)
            self.assertTrue(np.all(mask[layout.known_mask] == 0))
            self.assertEqual(np.count_nonzero(mask), np.count_nonzero(mask[t:b, l:r]))
            h, w = b - t, r - l
            center_column = mask[t:b, l + w // 2]
            depth = (np.minimum(np.arange(h), np.arange(h)[::-1]) + 0.5) * 45 / h
            self.assertTrue(np.all(center_column[depth <= 3] == 0))
            self.assertTrue(np.all(center_column[depth >= 5] == 1))
            feather = center_column[(depth > 3) & (depth < 5)]
            self.assertGreater(len(feather), 0)
            self.assertTrue(np.all((feather > 0) & (feather < 1)))

    def test_sega_uses_signed_percentiles_per_channel_and_mask(self):
        base = torch.arange(100, dtype=torch.float32).reshape(1, 1, 10, 10)
        delta = torch.cat((base, -base * 2, base * 3 + 1, -base * 4), dim=1)
        reference = torch.ones_like(delta) * 0.25
        guided = torch.ones_like(delta) * 5
        mask = torch.ones((10, 10))
        mask[-1, -1] = 0
        mask[-1, -2] = 0.5
        result, report = panel_repulsion(guided, reference, reference + delta, mask, 3)
        abs_delta = delta.abs().numpy()
        expected_threshold = np.quantile(abs_delta, 0.95, axis=(-2, -1))
        keep = abs_delta >= expected_threshold[..., None, None]
        expected = guided.numpy() - 3 * np.where(keep, delta.numpy(), 0) * mask.numpy()
        np.testing.assert_allclose(result.numpy(), expected, rtol=0, atol=1e-6)
        np.testing.assert_allclose(report[0].numpy(), expected_threshold.ravel())
        self.assertTrue(torch.equal(result[..., -1, -1], guided[..., -1, -1]))
        self.assertGreater(result[0, 1, -1, -2], guided[0, 1, -1, -2])
        self.assertLess(result[0, 0, -1, -2], guided[0, 0, -1, -2])


class PanelSamplerTests(unittest.TestCase):
    def test_executes_one_extra_branch_per_selected_cap_step(self):
        torch.manual_seed(24)
        shape = (24, 24)
        test = self
        requested = {
            "tight": True, "inpaint": True, "panel_prompt": True, "prompt_mode": "plain",
            "cap_backend": "inpaint", "strength": 0.85, "guidance_gamma": 0.40,
        }

        class Network(nn.Module):
            def __init__(self):
                super().__init__()
                self.attention = Attention(query_dim=4, cross_attention_dim=4, heads=1, dim_head=4)
                self.batches = []

            def forward(self, model_input, timestep, *, encoder_hidden_states, added_cond_kwargs, return_dict):
                batch = model_input.shape[0]
                test.assertEqual(model_input.shape[1], 9)
                test.assertEqual(added_cond_kwargs["time_ids"].shape, (batch, 6))
                test.assertEqual(added_cond_kwargs["text_embeds"].shape, (batch, 6))
                test.assertTrue(torch.equal(model_input[0], model_input[-1]))
                test.assertIs(self.attention.processor.contexts[0], encoder_hidden_states)
                self.batches.append(batch)
                # Exercise the actual installed regional attention for both batch sizes.
                q = model_input[:, :4].flatten(2).transpose(1, 2)
                result = self.attention(q, encoder_hidden_states=encoder_hidden_states)
                return (result.transpose(1, 2).reshape(batch, 4, *shape),)

        class Probe(K2LockEngine):
            device = "cpu"
            config = {"guidance": 5.0, "steps": 30}
            topology = {"box_mm": {"length": 70, "width": 45}}

            def __init__(self):
                self.pipe = SimpleNamespace(scheduler=DDIMScheduler())
                self.network = Network()
                self.concept_calls = 0

            def _concept(self):
                self.concept_calls += 1
                return torch.ones((1, 3, 4)) * 2, torch.ones((1, 6)) * 8, {}

        def cap_conditions(_engine, _brief, _layout, _mode):
            text = torch.stack((torch.zeros((3, 4)), torch.ones((3, 4))))
            return {0: text}, torch.zeros((2, 6)), RegionRouting(np.zeros(shape, dtype=np.uint8)), ["prompt"]

        def candidate_cap(engine, layout, prepared, rng, network, text, pooled, routing, candidate):
            mask = torch.zeros((1, 1, *shape))
            masked = torch.zeros((1, 4, *shape))
            condition = {"text_embeds": pooled, "time_ids": torch.zeros((2, 6))}
            engine.pipe.scheduler.set_timesteps(30)
            try:
                with routing:
                    engine._active_inpaint = network, mask, masked
                    for t in engine.pipe.scheduler.timesteps[5:]:
                        engine._predict(masked, t, text, condition, None)
            finally:
                engine._active_inpaint = None
            return None, {"executed_steps": 25}

        def generate(engine, brief, prepared, candidate):
            proofs = {}
            for face in ("T", "Btm"):
                layout = SimpleNamespace(center_rect=(3, 4, 21, 20), latent_shape=shape,
                                         known_mask=np.zeros(shape, dtype=bool))
                contexts, pooled, router, _ = engine._cap_conditions(brief, layout, "plain")
                routing = region_attention((engine.network,), router, contexts)
                _, proof = engine._candidate_cap(layout, prepared, None, engine.network,
                                                contexts[0], pooled, routing, candidate)
                test.assertEqual(contexts[0].shape[0], 2)
                proofs[face] = {"sdedit": proof}
            return None, {"caps": proofs}

        engine = Probe()
        with (patch.object(PanelFixEngine, "generate_caps", generate),
              patch.object(PanelFixEngine, "_cap_conditions", cap_conditions),
              patch.object(PanelFixEngine, "_candidate_cap", candidate_cap)):
            _, plain = engine.generate_caps({}, object(), requested)
            self.assertNotIn("sega", plain)
            self.assertEqual(engine.network.batches, [2] * 50)
            self.assertEqual(engine.concept_calls, 0)
            engine.network.batches.clear()
            _, guided = engine.generate_caps({}, object(), {**requested, "w_panel": 3})
        expected = [3 if step in PANEL_STEPS else 2 for step in range(1, 26)]
        self.assertEqual(engine.network.batches, expected * 2)
        self.assertEqual(engine.concept_calls, 1)
        self.assertIsNone(engine._k5_cap)
        self.assertIsNone(engine._k5_run)
        self.assertEqual(guided["sega"]["extra_concept_predictions_per_box"], 8)
        for face in ("T", "Btm"):
            self.assertEqual(guided["caps"][face]["sdedit"]["sega"]["steps"], list(PANEL_STEPS))
