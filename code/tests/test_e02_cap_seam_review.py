"""Synthetic Task 32 review fixtures. No project images, scores or rubrics are read."""

from itertools import product
import json
import os
from pathlib import Path
from stat import S_IMODE
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, PngImagePlugin

from dielinediff.e01b import stable_hash
from dielinediff.e02_cap_seam_review import (
    BRIEFS, FACES, METHODS, PROTOCOL, SEEDS, _anonymous_order, export_blind,
)
from dielinediff.e02_k2_lock_blind import _hash


class CapSeamBlindTest(unittest.TestCase):
    def test_hmac_order_is_stable_and_mixes_all_sources(self):
        entries = [
            {"method": method, "seed": seed, "brief_id": brief, "face": face}
            for method, seed, brief, face in product(METHODS, SEEDS, BRIEFS, FACES)
        ]
        key = bytes(range(32))
        order = _anonymous_order(entries, key)
        self.assertEqual(order, _anonymous_order(reversed(entries), key))
        self.assertNotEqual(order, _anonymous_order(entries, key[::-1]))
        self.assertEqual(len({identifier for identifier, _ in order}), 120)
        self.assertTrue(all(identifier.startswith("blind_") and identifier[6:].isascii()
                            and identifier[6:].isdigit() and len(identifier) == 22 for identifier, _ in order))
        self.assertEqual({tuple(row.values()) for _, row in order}, set(product(METHODS, SEEDS, BRIEFS, FACES)))
        self.assertNotEqual([entry for _, entry in order], entries)
        with self.assertRaisesRegex(ValueError, "32 bytes"):
            _anonymous_order(entries, b"short")

    def test_held_out_and_incomplete_sources_are_rejected_before_images_open(self):
        experiment = SimpleNamespace(geometry=Path("synthetic-geometry"))
        atlas = SimpleNamespace(method="k2", seed=42, brief={"id": "E01-011"}, geometry=experiment.geometry)
        job = SimpleNamespace(atlas=atlas)
        with patch("dielinediff.e02_cap_seam_review._source_entries",
                   side_effect=AssertionError("Source was opened before DEV validation")):
            with self.assertRaisesRegex(ValueError, "Unregistered"):
                export_blind(experiment, {42: {"k2": [(job, None)]}, 1234: {}})
            with self.assertRaisesRegex(ValueError, "ten DEV boxes"):
                export_blind(experiment, {42: {}, 1234: {}})

    @unittest.skipUnless(os.name == "posix", "The published AutoDL custody paths use POSIX owner-only permissions")
    def test_original_pixels_privacy_and_interrupted_export_replay(self):
        with TemporaryDirectory(prefix="task32-blind-test-") as dirname:
            base = Path(dirname)
            geometry = base / "geometry"
            geometry.mkdir()
            topology = geometry / "topology.json"
            topology.write_text(json.dumps({
                "image": {"width": 8, "height": 6},
                "faces": {"T": {"rect": [1, 1, 5, 3]}, "Btm": {"rect": [4, 3, 8, 6]}},
            }), encoding="utf-8")
            data = base / "synthetic-source"
            data.mkdir()
            rubric = base / "synthetic-rubric.md"
            rubric.write_text("fixture rubric only", encoding="utf-8")
            groups = {seed: {method: [] for method in METHODS} for seed in SEEDS}
            for index, (method, seed, brief) in enumerate(product(METHODS, SEEDS, BRIEFS), start=1):
                stem = f"{method}-{seed}-{brief}"
                atlas = data / f"{stem}.png"
                image = Image.new("RGB", (8, 6))
                for y in range(6):
                    for x in range(8):
                        image.putpixel((x, y), (index, x * 23, y * 29))
                metadata = PngImagePlugin.PngInfo()
                metadata.add_text("source-identity", stem)
                image.save(atlas, pnginfo=metadata)
                score = data / f"{stem}.json"
                score.write_text(json.dumps({
                    "input": {"atlas_sha256": _hash(atlas), "geometry_sha256": _hash(topology)},
                }), encoding="utf-8")
                job = SimpleNamespace(atlas=SimpleNamespace(path=atlas, geometry=geometry, method=method,
                                                           seed=seed, brief={"id": brief}), score=score)
                groups[seed][method].append((job, None))
            experiment = SimpleNamespace(output=base / "run", geometry=geometry)
            public, request = export_blind(experiment, groups, rubric=rubric)
            private = public.parent / "private"
            manifest_file = private / "manifest.json"
            key_file = private / "shuffle.key"
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))

            self.assertEqual(S_IMODE(private.stat().st_mode), 0o700)
            self.assertEqual(S_IMODE(key_file.stat().st_mode), 0o600)
            self.assertEqual(S_IMODE(manifest_file.stat().st_mode), 0o600)
            key = key_file.read_bytes()
            self.assertEqual(manifest["shuffle_key_sha256"], _hash(key_file))
            self.assertEqual(len(key), 32)
            self.assertEqual(len(request["images"]), 120)
            self.assertEqual(set(request), {"protocol", "rubric_sha256", "manifest_sha256", "images"})
            self.assertEqual(request["protocol"], PROTOCOL)
            self.assertEqual(request["manifest_sha256"], stable_hash(manifest))
            self.assertEqual(request["rubric_sha256"], _hash(rubric))
            public_names = {path.name for path in public.iterdir()}
            self.assertEqual(public_names, {"request.json", *(f"{row['id']}.png" for row in request["images"])})
            request_bytes = (public / "request.json").read_bytes()
            for secret in (str(data).encode(), b"E01-", b"k2", b"raw_sha256", key.hex().encode()):
                self.assertNotIn(secret, request_bytes)
            for row in request["images"]:
                self.assertEqual(set(row), {"id", "png_sha256", "size_px"})
                entry = manifest["samples"][row["id"]]
                filename = public / f"{row['id']}.png"
                self.assertEqual(row["png_sha256"], _hash(filename))
                self.assertEqual(entry["png_sha256"], row["png_sha256"])
                with Image.open(filename) as native, Image.open(entry["raw_path"]) as source:
                    self.assertEqual(list(native.size), row["size_px"])
                    self.assertEqual(native.tobytes(), source.crop(tuple(entry["native_rect"])).tobytes())
                    self.assertEqual(native.info, {})

            self.assertEqual(export_blind(experiment, groups, rubric=rubric), (public, request))
            public.rename(base / "simulated-interruption-public")
            self.assertEqual(export_blind(experiment, groups, rubric=rubric), (public, request))
            self.assertEqual(key_file.read_bytes(), key)

            first = public / (request["images"][0]["id"] + ".png")
            first.write_bytes(b"invalid synthetic crop")
            with self.assertRaisesRegex(ValueError, "changed"):
                export_blind(experiment, groups, rubric=rubric)


if __name__ == "__main__":
    unittest.main()
