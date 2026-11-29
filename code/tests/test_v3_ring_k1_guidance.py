"""CPU checks for the RK1J schedule, physical edit support, and one-sided gain."""

from types import SimpleNamespace
import unittest

import torch

from dielinediff.dieline import build_geometry
from dielinediff.methods.v3_geometry import build_ring_layout
from dielinediff.methods.v3_ring_k1_guidance import (
    _balanced_delta,
    _interior_slice,
    ring_texture_guidance,
)


class RingK1GuidanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.topology = build_geometry(pixels_per_mm=6.4).topology
        cls.ring = build_ring_layout(cls.topology, 1280, 1024)
        cls.alpha = 0.64
        scheduler = SimpleNamespace(
            config=SimpleNamespace(prediction_type="epsilon"),
            alphas_cumprod=torch.full((10,), cls.alpha),
        )
        cls.engine = SimpleNamespace(
            topology=cls.topology, device="cpu", pipe=SimpleNamespace(scheduler=scheduler),
        )
        height, width = cls.ring.latent_shape
        ys, xs = torch.meshgrid(torch.arange(height), torch.arange(width), indexing="ij")
        cls.pattern = ((xs + ys).remainder(2) * 2 - 1).float()

    def _clean_fixture(self):
        clean = torch.zeros((1, 4, *self.ring.latent_shape), dtype=torch.float32)
        for index, face in enumerate(self.ring.face_rects):
            x0, y0, x1, y1 = self.ring.face_rects[face]
            # The top has an exactly flat sky and the body contains weaker real texture.
            clean[:, :3, y0 + 8:y0 + 32, x0:x1] = self.pattern[y0 + 8:y0 + 32, x0:x1] * 0.04
            clean[:, :3, y0 + 40:y1 - 12, x0:x1] = (
                self.pattern[y0 + 40:y1 - 12, x0:x1] * (index + 1) * 0.3
            )
            clean[:, 2, y0:y1, x0:x1] *= 0.5
        return clean

    def test_physical_scope_strictly_excludes_cell_centers_at_boundary(self):
        self.assertEqual(_interior_slice(20, 120, 3), slice(1, 19))
        self.assertEqual(_interior_slice(20, 160, 12), slice(2, 18))
        guide = ring_texture_guidance(self.engine, self.ring)
        proof = guide.evidence()
        for face, domain in proof["faces"].items():
            left, top, right, bottom = self.ring.face_rects[face]
            width_mm = self.topology["box_mm"]["width" if face in ("L", "R") else "length"]
            height_mm = self.topology["box_mm"]["height"]
            x = torch.arange(right - left, dtype=torch.float64)
            y = torch.arange(bottom - top, dtype=torch.float64)
            xd = (torch.minimum(x, right - left - 1 - x) + 0.5) * width_mm / (right - left)
            yd = (torch.minimum(y, bottom - top - 1 - y) + 0.5) * height_mm / (bottom - top)
            distance = torch.minimum(yd[:, None], xd[None, :])
            for key, mm in (("edit_rect_latent", 3.0), ("reference_rect_latent", 12.0)):
                x0, y0, x1, y1 = domain[key]
                expected = torch.zeros_like(distance, dtype=torch.bool)
                expected[y0 - top:y1 - top, x0 - left:x1 - left] = True
                self.assertTrue(torch.equal(expected, distance > mm))

    def test_schedule_preserves_away_from_edit_scope_and_flat_sky(self):
        guide = ring_texture_guidance(self.engine, self.ring)
        clean = self._clean_fixture()
        epsilon = torch.zeros_like(clean)
        latent = self.alpha ** 0.5 * clean
        for index in range(24):
            result = guide(index, torch.tensor(4), latent, epsilon)
            if index not in range(5, 22, 2):
                self.assertIs(result, epsilon)
                continue
            self.assertGreater(int(result.count_nonzero()), 0)
            self.assertEqual(int(result[:, 3].count_nonzero()), 0)
            allowed = torch.zeros(self.ring.latent_shape, dtype=torch.bool)
            for domain in guide.domains.values():
                left, top, right, bottom = domain.rect
                local = (slice(top, bottom), slice(left, right))
                y, x = domain.editable
                allowed[top + y.start:top + y.stop, left + x.start:left + x.stop] = True
                sky = result[..., top:top + 5, left:right]
                self.assertEqual(int(sky.count_nonzero()), 0)
                self.assertLess(float(result[..., local[0], local[1]].mean((-2, -1)).abs().max()), 1e-8)
            self.assertTrue(torch.equal(result[..., ~allowed], epsilon[..., ~allowed]))
        self.assertEqual(guide.evidence()["executed_steps"], list(range(6, 23, 2)))

    def test_reference_is_same_step_same_face_and_same_channel(self):
        guide = ring_texture_guidance(self.engine, self.ring)
        original = self._clean_fixture()
        update = original.clone()
        left, top, right, bottom = self.ring.face_rects["R"]
        update[..., top:bottom, left:right] *= 2
        epsilon = torch.zeros_like(original)
        before = guide(5, 4, original * self.alpha ** 0.5, epsilon)
        after = guide(7, 4, update * self.alpha ** 0.5, epsilon)
        proof = guide.evidence()["faces"]
        for face, entry in proof.items():
            first, second = torch.tensor(entry["reference_std_per_sample_channel"])
            self.assertGreater(float(first[0, 0]), 0)
            self.assertAlmostEqual(float(first[0, 2] / first[0, 0]), 0.5)
            self.assertEqual(float(first[0, 3]), 0)
            if face == "R":
                torch.testing.assert_close(second, first * 2)
            else:
                torch.testing.assert_close(second, first, rtol=0, atol=0)
                x0, y0, x1, y1 = entry["face_rect_latent"]
                self.assertTrue(torch.equal(before[..., y0:y1, x0:x1], after[..., y0:y1, x0:x1]))

    def test_gain_only_raises_existing_detail_below_target(self):
        detail = torch.tensor([[[[0.0, 0.001, -0.001, 1.0, -1.0, 0.05, -0.10, 0.25]]]])
        sigma = torch.tensor([[[[0.0, 0.001, 0.001, 1.0, 1.0, 0.10, 0.10, 0.10]]]])
        editable = torch.tensor([[[[True, True, True, True, True, True, True, False]]]])
        delta = _balanced_delta(detail, sigma, torch.full((1, 1, 1, 1), 0.2), editable)
        self.assertGreater(float(delta[0, 0, 0, 5]), 0)
        self.assertLess(float(delta[0, 0, 0, 6]), 0)
        self.assertTrue(torch.equal(delta[..., [0, 3, 4, 7]], torch.zeros(1, 1, 1, 4)))
        self.assertTrue((delta.abs() <= detail.abs() * 0.20).all())
        self.assertTrue((delta * detail >= 0).all())
        self.assertLess(float(delta.sum().abs()), 1e-8)


if __name__ == "__main__":
    unittest.main()
