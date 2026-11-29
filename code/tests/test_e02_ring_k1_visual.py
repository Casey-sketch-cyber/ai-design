"""Pixel identity and provenance checks for the Task 29 DEV visual exporter."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from PIL import Image, ImageChops

from dielinediff.e01b import file_hash
from dielinediff.e02_ring_k1_eval import content_request
from dielinediff.e02_ring_k1_visual import BRIEFS, CAP_FACES, RING_FACES, export_review_request


class RingK1VisualTest(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        directory = Path(scratch.name)
        geometry = directory / "geometry"
        geometry.mkdir()
        self.faces = {face: [50 * (i % 4), 76 * (i // 4), 50 * (i % 4) + 43, 76 * (i // 4) + 61]
                      for i, face in enumerate((*RING_FACES, *CAP_FACES))}
        topology = {"image": {"width": 208, "height": 144, "pixels_per_mm": 6.4},
                    "faces": {face: {"rect": rect} for face, rect in self.faces.items()}}
        (geometry / "topology.json").write_text(json.dumps(topology))
        image = Image.new("RGB", (208, 144))
        for y in range(144):
            for x in range(208):
                image.putpixel((x, y), ((x + 3 * y) % 256, (4 * x + y) % 256, (x + y) % 256))
        self.source = directory / "atlas.png"
        image.save(self.source)
        self.jobs = [SimpleNamespace(atlas=SimpleNamespace(
            seed=42, geometry=geometry, method="k2", brief={"id": name}, path=self.source))
            for name in BRIEFS]
        self.experiment = SimpleNamespace(geometry=geometry, output=directory / "run",
                                          samples=lambda **filters: iter(self.jobs))
        self.folder = self.experiment.output / "visual-requests/k2/seed-42"

    def test_original_pixels_and_content_fingerprint(self):
        expected = content_request({"k2": [(job, None) for job in self.jobs]}, "k2", seed=42)
        request = export_review_request(self.experiment, "k2", seed=42)
        self.assertEqual(request["fingerprint"], expected["fingerprint"])
        self.assertEqual(len(request["samples"]), 10)
        with Image.open(self.source) as raw:
            for sample in request["samples"].values():
                self.assertEqual(sample["raw_sha256"], file_hash(self.source))
                for kind, faces in (("ring", RING_FACES), ("caps", CAP_FACES)):
                    entry = sample[kind]
                    self.assertEqual(set(entry["native_windows"]), set(faces))
                    path = self.folder / entry["file"]
                    self.assertEqual(file_hash(path), entry["sha256"])
                    with Image.open(path) as board:
                        for face, window in entry["native_windows"].items():
                            observed = board.crop(window)
                            expected_crop = raw.crop(self.faces[face])
                            self.assertEqual(observed.size, expected_crop.size)
                            self.assertIsNone(ImageChops.difference(observed, expected_crop).getbbox())
        self.assertEqual(request, export_review_request(self.experiment, "k2", seed=42))

    def test_corrupt_board_invalidates_cached_request(self):
        request = export_review_request(self.experiment, "k2", seed=42)
        (self.folder / request["samples"]["E01-005"]["ring"]["file"]).write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "board changed"):
            export_review_request(self.experiment, "k2", seed=42)

    def test_non_dev_source_is_rejected_without_opening_its_raw_atlas(self):
        self.jobs[-1].atlas.brief["id"] = "E01-011"
        self.jobs[-1].atlas.path = self.source.with_name("not-to-be-opened.png")
        with self.assertRaisesRegex(ValueError, "Unregistered"):
            export_review_request(self.experiment, "k2", seed=42)


if __name__ == "__main__":
    unittest.main()
