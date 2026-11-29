"""Synthetic protocol checks. No image pixels or project data are opened."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import BytesIO, StringIO
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from dielinediff.e02_k2_lock_blind import _json
from dielinediff.e02_step2_blind import (
    BRIEFS, FACES, FLAGS, METHODS, SEEDS, _anonymous_order, _by_identity, _write_archive, export, main, plan,
)


class Step2BlindTest(unittest.TestCase):
    def test_phase_zero_stays_static_even_if_paths_are_supplied(self):
        forbidden = {key: Path("/unread/synthetic") for key in
                     ("approval", "inventory", "full_config", "rubric", "key_file", "private_dir", "output")}
        with patch("pathlib.Path.resolve", side_effect=AssertionError("Phase zero touched a path")):
            with self.assertRaisesRegex(ValueError, "disabled"):
                export(phase=0, **forbidden)
            with redirect_stdout(StringIO()) as output:
                main(["plan", "--inventory", "/unread/synthetic"])
            record = json.loads(output.getvalue())
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                main(["export", "--inventory", "/unread/synthetic"])
        self.assertEqual(error.exception.code, 2)
        self.assertEqual(record, plan())
        self.assertEqual(record["n"], 960)
        self.assertIsNone(record["full_config_sha256"])

    def test_complete_holdout_identity_and_three_seed_factorial_order(self):
        rows = [{"method": method, "brief_id": brief, "seed": seed,
                 "raw_sha256": "ab" * 32, "geometry_sha256": "cd" * 32}
                for method, brief, seed in product(METHODS, BRIEFS, SEEDS)]
        self.assertEqual(set(_by_identity(reversed(rows))), set(_by_identity(rows)))
        with self.assertRaisesRegex(ValueError, "480"):
            _by_identity(rows[:-1])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            _by_identity([*rows, rows[0]])
        with self.assertRaisesRegex(ValueError, "Unregistered"):
            _by_identity([{**rows[0], "brief_id": "E01-010"}, *rows[1:]])
        with self.assertRaisesRegex(ValueError, "hashes"):
            _by_identity([{**rows[0], "raw_sha256": ""}, *rows[1:]])

        key = bytes(range(32))
        first = _anonymous_order(key)
        self.assertEqual(len({tag for tag, _ in first}), 960)
        self.assertEqual({identity for _, identity in first}, set(product(METHODS, BRIEFS, SEEDS, FACES)))
        self.assertEqual(first, _anonymous_order(key))
        self.assertNotEqual(first, _anonymous_order(key[::-1]))
        with self.assertRaisesRegex(ValueError, "32 bytes"):
            _anonymous_order(b"bad")

    def test_public_package_commits_mapping_without_source_labels(self):
        key = bytes(range(32))
        order = _anonymous_order(key)[:2]
        hidden_path = "/synthetic-private/do-not-read.png"
        views = {identity: {"raw_path": hidden_path, "raw_sha256": "a" * 64,
                            "native_rect": [1, 2, 3, 4], "private_test_marker": "secret-source"}
                 for _, identity in order}
        registration = {"rubric_sha256": "bc" * 32, "preregistration_commit": "9" * 40,
                        "full_config_sha256": "05" * 32, "shuffle_key_sha256": hashlib.sha256(key).hexdigest()}
        fixture = b"fixture payload; no pixels"
        stand_in = SimpleNamespace(save=lambda stream, **kwargs: stream.write(fixture))
        buffer = BytesIO()
        with patch("dielinediff.e02_k2_lock_blind._hash", return_value="a" * 64), patch(
                "dielinediff.e02_k2_lock_blind._native_image", return_value=stand_in):
            private, public = _write_archive(buffer, views, order, registration)
        self.assertEqual(public["mapping_sha256"], hashlib.sha256(_json(private)).hexdigest())
        with ZipFile(buffer) as package:
            public_bytes = b"".join(package.read(name) for name in package.namelist())
            self.assertNotIn(hidden_path.encode(), public_bytes)
            self.assertNotIn(b"secret-source", public_bytes)
            self.assertNotIn(b"raw_sha256", public_bytes)
            self.assertNotIn(b"native_rect", public_bytes)
            self.assertNotIn(b"shuffle_key", public_bytes)
            request_path = "section-01/request.json"
            request = json.loads(package.read(request_path))
            template = json.loads(package.read("section-01/review-template.json"))
            self.assertEqual(template["request_sha256"], hashlib.sha256(package.read(request_path)).hexdigest())
            for item in request["images"]:
                self.assertEqual(item["image_sha256"], hashlib.sha256(
                    package.read("section-01/" + item["filename"])).hexdigest())
                self.assertTrue(all(template["samples"][item["id"]][flag] is None for flag in FLAGS))


if __name__ == "__main__":
    unittest.main()
