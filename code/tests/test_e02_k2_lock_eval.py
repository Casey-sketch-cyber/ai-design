"""Test the calibrated panel criterion and K5 promotion/fallback policy."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from dielinediff import e02_k2_lock_eval as evaluation


BRIEFS = [f"E01-{i:03d}" for i in range(1, 11)]
NAMES = (*evaluation.BLIND_BASELINES, "j0", "k2")


def grouped_reviews(seed, flags):
    groups, annotated = {}, {}
    for method in NAMES:
        groups[method], annotated[method] = [], {}
        for brief in BRIEFS:
            atlas = SimpleNamespace(method=method, seed=seed, brief={"id": brief}, path=f"{method}/{brief}")
            groups[method].append((SimpleNamespace(atlas=atlas), None))
            annotation = {kind: brief in flags.get(method, {}).get(kind, ())
                          for kind in evaluation.ARTIFACT_TYPES}
            annotated[method][brief] = {**annotation, "notes": "Observed both lids.", "raw_sha256": atlas.path}
    return groups, {str(seed): annotated}


def report(method, seed, *, complete=True, passed=True):
    return {"selected": method, "seed": seed, "complete": complete, "passed": passed}


class LockPolicyTest(TestCase):
    @patch.object(evaluation, "file_hash", side_effect=lambda path: path)
    def test_baseline_tiebreak_and_j0_type_union(self, _hash):
        groups, reviews = grouped_reviews(42, {
            "b2": {"collage": BRIEFS[:2]},
            "b2_post": {"ghosting": BRIEFS[:2]},
            "b2_regional": {"collage": BRIEFS[:3]},
            "j0": {"mirror_repeat": BRIEFS[:2]},
            "k2": {"mirror_repeat": BRIEFS[:1], "collage": BRIEFS[:1]},
        })
        comparison = evaluation.blind_cap_gate(groups, "k2", seed=42, blind=reviews)
        self.assertTrue(comparison["passed"])
        self.assertEqual(comparison["candidate"]["count"], 1)
        self.assertEqual(comparison["best_baseline"], "b2")
        self.assertEqual(comparison["best_baseline_ties"], ["b2", "b2_post"])
        self.assertEqual(comparison["allowed_types"], ["collage", "mirror_repeat"])

    @patch.object(evaluation, "file_hash", side_effect=lambda path: path)
    def test_new_type_fails_even_within_the_count_and_zero_is_a_threshold(self, _hash):
        groups, reviews = grouped_reviews(1234, {
            "b2": {"collage": BRIEFS[:1]},
            "b2_post": {"collage": BRIEFS[:1]},
            "b2_regional": {"collage": BRIEFS[:3]},
            "j0": {"collage": BRIEFS[:2]},
            "k2": {"ghosting": BRIEFS[:1]},
        })
        review = evaluation.blind_cap_gate(groups, "k2", seed=1234, blind=reviews)
        self.assertFalse(review["passed"])
        self.assertEqual(review["maximum_flagged_boxes"], 1)
        self.assertEqual(review["new_types"], ["ghosting"])
        reviews["1234"]["b2"]["E01-001"]["collage"] = False
        review = evaluation.blind_cap_gate(groups, "k2", seed=1234, blind=reviews)
        self.assertEqual(review["maximum_flagged_boxes"], 0)
        self.assertEqual(review["flagged_boxes_over_limit"], 1)

    @patch.object(evaluation, "file_hash", side_effect=lambda path: path)
    def test_missing_and_wrong_reviews_are_distinct(self, _hash):
        groups, reviews = grouped_reviews(42, {})
        rows = reviews["42"].pop("j0")
        missing = evaluation.blind_cap_gate(groups, "k2", seed=42, blind=reviews)
        self.assertFalse(missing["complete"])
        self.assertEqual(missing["missing"], ["j0"])
        reviews["42"]["j0"] = rows
        rows["E01-003"]["raw_sha256"] = "stale"
        with self.assertRaisesRegex(ValueError, "real j0/E01-003"):
            evaluation.blind_cap_gate(groups, "k2", seed=42, blind=reviews)

    def test_texture_floor_is_per_native_cap_and_nonnative_is_diagnostic(self):
        control = {brief: {"T_native": 10.0, "Btm_native": 10.0, "T_non_native": 10.0,
                           "Btm_non_native": 10.0} for brief in BRIEFS}
        candidate = {brief: {"T_native": 9.5, "Btm_native": 9.49, "T_non_native": 6.0,
                             "Btm_non_native": 20.0} for brief in BRIEFS}
        actual = evaluation._edge_comparison(candidate, control)
        self.assertTrue(actual["T_native"]["within_5_percent"])
        self.assertFalse(actual["Btm_native"]["within_5_percent"])
        self.assertFalse(actual["T_non_native"]["applies_to_gate"])

    def test_validation_keeps_original_texture_selection_guards_report_only(self):
        base = {key: {"passed": True} for key in ("hardware", "clip", "image_reward", "maximum_texture")}
        base["minimum_texture"] = {
            "top_interior_texture_energy": {"passed": True},
            "bottom_interior_texture_energy": {"passed": False},
        }
        base["passed"] = False
        required = evaluation._lock_guards(base, seed=42, edge_guard=None)
        self.assertFalse(required["minimum_texture"])
        self.assertEqual(evaluation._lock_guards(base, seed=1234, edge_guard=None), {})
        required = evaluation._lock_guards(base, seed=1234, edge_guard={"passed": False})
        self.assertEqual(required, {"hardware": True, "clip": True, "image_reward": True,
                                    "native_cap_edge_energy": False})

    def test_promoted_k5_has_priority_and_fallback_requires_two_complete_k2_seeds(self):
        passing_k2 = {seed: report("k2", seed) for seed in evaluation.SEEDS}
        trial = {"selected": "k5_w3", "complete": True}
        single_k5 = {42: report("k5_w3", 42)}
        awaiting = evaluation.lock_recipe(passing_k2, k5_trial=trial, k5_by_seed=single_k5)
        self.assertEqual(awaiting["reason"], "awaiting_k5_replication")
        self.assertIsNone(awaiting["selected"])
        failed_k5 = {**single_k5, 1234: report("k5_w3", 1234, passed=False)}
        self.assertEqual(evaluation.lock_recipe(passing_k2, k5_trial=trial, k5_by_seed=failed_k5)["selected"], "k2")
        passed_k5 = {**single_k5, 1234: report("k5_w3", 1234)}
        self.assertEqual(evaluation.lock_recipe(passing_k2, k5_trial=trial, k5_by_seed=passed_k5)["selected"], "k5_w3")
        with self.assertRaisesRegex(ValueError, "different recipe"):
            evaluation.lock_recipe(passing_k2, k5_trial=trial, k5_by_seed=passing_k2)
