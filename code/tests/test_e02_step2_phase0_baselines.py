"""Synthetic-only checks for the audit boundary, receipts, and exact repair set."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import csv
import numpy as np
from PIL import Image

from dielinediff import e02_step2_phase0_baselines as module
from dielinediff.e01 import write_json
from dielinediff.e01b import file_hash
from dielinediff.e02 import score_input


class Phase0BaselinesTest(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.phase = self.root / "outputs/e02/step2/runs/fixture"
        self.phase.mkdir(parents=True)
        self.geometry = self.root / "geometry"
        self.geometry.mkdir()
        write_json(self.geometry / "topology.json", {"image": {"width": 2, "height": 2}})
        Image.fromarray(np.array(((0, 1), (7, 8)), dtype=np.uint8)).save(self.geometry / "region_map.png")
        self.exp = SimpleNamespace(root=self.root, output=self.phase, seeds=module.SEEDS,
                                   briefs=[{"id": case, "main_color": "#446688"} for case in module.TEST],
                                   geometry=self.geometry, legacy=self.geometry)
        self.paths = module._paths(self.exp)
        self.historical = {(name, brief, seed): "0" * 64
                           for name in module.LEGACY for brief in module.TEST for seed in module.SEEDS}
        self.registration = {"fixture": True}

    def archived_raw(self):
        directory = self.paths["e01"] / "b2"
        directory.mkdir(parents=True)
        atlas = module.SourceAtlas("b2", self.exp.briefs[0], 42, directory / "E01-011-42.png", self.geometry)
        Image.new("RGB", (2, 2), "#111111").save(atlas.path)
        write_json(atlas.metadata, {"elapsed_seconds": 15.0, "peak_memory_mib": 1000.0})
        self.historical["b2", "E01-011", 42] = file_hash(atlas.path)
        return atlas

    def test_exact_600_keys_and_raw_reuse_from_two_signed_ledgers(self):
        atlas = self.archived_raw()
        report, work, destinations = module._inspect(self.exp, self.paths, self.historical, self.registration)
        self.assertEqual(report["expected"], 600)
        self.assertEqual(report["counts"], {"reuse_archive": 1, "reuse_phase0": 0, "missing": 599, "conflict": 0})
        first = "b2/E01-011-42"
        self.assertEqual(work[first].atlas, atlas)
        self.assertEqual(report["slots"][first]["score_status"], "needs_measurement")
        self.assertEqual(report["score_needed"], [first])
        self.assertIn("b2_regional/E01-050-2026", destinations)
        self.assertTrue(all(int(item["brief_id"][4:]) >= 11 for item in report["slots"].values()))
        module._check_scope(self.exp, self.paths)
        self.exp.seeds = (42, 1234)
        with self.assertRaisesRegex(ValueError, "three registered seeds"):
            module._check_scope(self.exp, self.paths)

    def test_tampered_original_is_conflict_not_candidate_for_regeneration(self):
        atlas = self.archived_raw()
        Image.new("RGB", (2, 2), "#222222").save(atlas.path)
        report, _, _ = module._inspect(self.exp, self.paths, self.historical, self.registration)
        key = "b2/E01-011-42"
        self.assertEqual(report["conflicts"], [key])
        self.assertNotIn(key, report["missing"])
        with (patch.object(module, "_cohort", return_value=(self.paths, self.historical, self.registration)),
              patch.object(module, "_repair") as forbidden):
            with self.assertRaisesRegex(ValueError, "Historical raw bytes disagree"):
                module.prepare_baselines(self.exp, "cpu")
            forbidden.assert_not_called()

    def test_frozen_history_parser_requires_matching_artifact_hashes_and_keys(self):
        folder = self.paths["step0"]
        data = dict(self.historical)
        sources = {}
        for pipeline in ("physical", "m4"):
            dest = folder / f"{pipeline}-fixture" / "results.csv"
            dest.parent.mkdir(parents=True)
            with dest.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("method", "brief_id", "seed", "atlas_sha256"))
                writer.writerows([(*key, value) for key, value in data.items()])
            sources[str(dest.relative_to(self.root))] = file_hash(dest)
        self.exp.freeze = {"history_evidence": {"history_result_csv_sha256": sources}}
        self.assertEqual(module._frozen_hashes(self.exp, folder), data)
        metric_rows = folder / "m4-fixture/results.csv"
        changed = metric_rows.read_text().replace("0" * 64, "1" * 64, 1)
        metric_rows.write_text(changed)
        with self.assertRaisesRegex(ValueError, "historical ledger changed"):
            module._frozen_hashes(self.exp, folder)
        sources[str(metric_rows.relative_to(self.root))] = file_hash(metric_rows)
        with self.assertRaisesRegex(ValueError, "identical legacy TEST"):
            module._frozen_hashes(self.exp, folder)

    def test_score_cache_authenticates_complete_schema_input_and_reset(self):
        atlas = self.archived_raw()
        job = module._sample(self.exp, atlas)
        job.score.parent.mkdir(parents=True)
        Image.new("RGB", (2, 2), "white").save(job.preflight)
        body = {metric: 1.0 for metric in module.NEEDED_METRICS}
        record = {"input": {}, "variants": {"raw": {**body, "glue_ink_pct": 1.0}, "preflight": body}}
        write_json(job.score, record)
        self.assertEqual(module._score_status(job), "needs_measurement")
        record["input"] = score_input(job)
        write_json(job.score, record)
        with self.assertRaisesRegex(ValueError, "common reset"):
            module._score_status(job)
        with Image.open(self.geometry / "region_map.png") as image:
            labels = np.asarray(image).copy()
        raw = module.post.preflight_atlas(atlas.path, labels, atlas.brief["main_color"])
        Image.fromarray(raw).save(job.preflight)
        self.assertEqual(module._score_status(job), "reuse")

    def test_prepare_calls_only_missing_slots_and_writes_completed_receipt(self):
        key = "b2_regional/E01-011-2026"
        destinations = {key: object()}
        returned = object()
        before = {"slots": {key: {}}, "missing": [key], "conflicts": []}
        after = {"slots": {key: {}}, "missing": [], "conflicts": []}
        report = self.paths, self.historical, self.registration
        callback = Mock()
        with (patch.object(module, "_cohort", return_value=report),
              patch.object(module, "_inspect", side_effect=[(before, {}, destinations),
                                                            (after, {key: returned}, destinations)]),
              patch.object(module, "_repair") as repaired):
            self.assertEqual(module.prepare_baselines(self.exp, "cuda:0", progress=callback), [returned])
        repaired.assert_called_once_with(self.exp, "cuda:0", [key], destinations, {}, report, callback)
        self.assertEqual([call.args[0]["event"] for call in callback.call_args_list], ["audited", "ready"])
        self.assertTrue((self.phase / "baseline-provenance.json").is_file())

    def test_phase0_receipt_cannot_adopt_changed_rgb(self):
        target = module.SourceAtlas("b3", self.exp.briefs[0], 42, self.phase / "b3/E01-011-42.png", self.geometry)
        raw = self.root / "synthetic.png"
        Image.new("RGB", (2, 2), "#222222").save(raw)
        module._publish(self.registration, target, raw, {"elapsed_seconds": 100.0, "peak_memory_mib": 5000.0},
                        self.historical)
        result = module._phase0_record(target, module.stable_hash(self.registration))
        self.assertFalse(result["historical_sha256_match"])
        self.assertEqual(result["expected_historical_sha256"], "0" * 64)
        Image.new("RGB", (2, 2), "#333333").save(target.path)
        with self.assertRaisesRegex(ValueError, "Changed bytes"):
            module._phase0_record(target, module.stable_hash(self.registration))

    def test_regional_generation_uses_only_the_unmodified_original_entry_point(self):
        from dielinediff.methods.v3 import DieLineDiffV3

        self.exp.lut = self.root / "fixture-lut.npy"
        target = module.SourceAtlas(module.REGIONAL, self.exp.briefs[0], 2026,
                                   self.phase / module.REGIONAL / "E01-011-2026.png", self.geometry)
        settings = {"steps": 30, "guidance": 5.0, "regional_weight": 1.0, "share_attention": False,
                    "projection_strength": 0.20, "projection_tail": 0.30, "projection_interval": 3,
                    "controlnet_scale": 0.65}
        registration = {**self.registration, "regional_settings": settings}
        fake = Mock()
        fake.generate.return_value = Image.new("RGB", (2, 2), "#488647")
        fake.atlas_size = (64, 64)
        fake.last_run = {"method": module.REGIONAL, "steps": 30, "regional_weight": 1.0,
                         "projection_strength": 0.20, "projection_tail": 0.30, "projection_interval": 3,
                         "share_attention": False, "atlas_size_px": [2, 2], "flat_size_px": [64, 64]}
        with (patch("dielinediff.methods.v3.DieLineDiffV3", autospec=DieLineDiffV3, return_value=fake) as engine,
              patch("torch.cuda.synchronize"), patch("torch.cuda.reset_peak_memory_stats"),
              patch("torch.cuda.max_memory_allocated", return_value=5 * 2**20),
              patch("torch.cuda.get_device_name", return_value="synthetic test"), patch("torch.cuda.empty_cache")):
            module._regional_batch(self.exp, [target], "cuda:0", self.root, registration, self.historical, None)
        engine.assert_called_once_with(self.root / "cache/models", self.geometry, settings,
                                       device="cuda:0", lut_path=self.exp.lut)
        fake.generate.assert_called_once_with(self.exp.briefs[0], 2026, method="b2_regional")
        self.assertTrue(target.path.is_file())
        self.assertEqual(module._metadata(target.metadata)["seed"], 2026)
