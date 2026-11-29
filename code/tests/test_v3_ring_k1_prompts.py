"""Check that RK1 alters regional strings without rerouting the original sampler."""

from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

import torch

from dielinediff.e02_ring_k1_baseline import RingK1RegionalFlat, fair_baseline_atlases
from dielinediff.methods.sdxl import NEGATIVE
from dielinediff.methods.v3 import DieLineDiffV3
from dielinediff.methods.v3_capfix import CapFixEngine
from dielinediff.methods.v3_ring_k1_prompts import (
    ENCODED_REGIONS,
    PANEL_TERMS,
    RING_K1_STYLE,
    RingK1PromptMixin,
    panel_terms_in_positive,
    ring_k1_prompt_plan,
)


BRIEF = {
    "id": "E01-001", "continuous": True, "main_color": "#347750",
    "front_prompt": "mountain peaks under sky", "side_prompt": "rhythmic brushwork around the package",
    "top_prompt": "upright pine branch",
}


class Tokenizer:
    model_max_length = 77

    def __call__(self, prompts, *, add_special_tokens, truncation):
        assert add_special_tokens and not truncation
        return {"input_ids": [list(range(len(text.split()) + 2)) for text in prompts]}


class Pipe:
    tokenizer = Tokenizer()
    tokenizer_2 = Tokenizer()

    def encode_prompt(self, **kwargs):
        self.last = kwargs
        x = torch.arange(len(kwargs["prompt"]), dtype=torch.float32).reshape(-1, 1, 1)
        return x, x + 10, x + 20, x + 30


class RingProbe(RingK1PromptMixin, CapFixEngine):
    pass


class RingK1PromptsTest(TestCase):
    def test_preserves_six_face_motifs_and_changes_only_registered_phrases(self):
        info = ring_k1_prompt_plan(BRIEF)
        prefix = RING_K1_STYLE + ", wraparound artwork"
        self.assertEqual(info["positive"], {
            "global": f"{prefix}, #347750",
            "F": f"{prefix}, mountain peaks under sky, color accent #347750",
            "B": f"{prefix}, rhythmic brushwork around the package, calm continuous background, color accent #347750",
            "L": f"{prefix}, rhythmic brushwork around the package, color accent #347750",
            "R": f"{prefix}, rhythmic brushwork around the package, color accent #347750",
            "T": f"{prefix}, upright pine branch, color accent #347750",
            "Btm": f"{prefix}, upright pine branch, simple ornamental treatment, color accent #347750",
        })
        self.assertEqual(info["encoded_regions"], list(ENCODED_REGIONS))
        self.assertEqual(info["negative"], ", ".join((NEGATIVE, *PANEL_TERMS)))
        self.assertEqual(info["deduplicated"], [])

    def test_deduplicates_whole_terms_case_insensitively_across_all_faces(self):
        brief = {**BRIEF, "front_prompt": "Foil BORDER with cardamom and postcard",
                 "side_prompt": "an inset PICTURE with Embossed RECTANGLE and borderline herbs",
                 "top_prompt": "Painted PatchWork near framed LABELINGS"}
        plan = ring_k1_prompt_plan(brief)
        self.assertEqual(plan["deduplicated"], ["border", "inset picture", "patchwork", "rectangle"])
        for phrase in ("card", "panel", "frame", "label", "split layout"):
            self.assertIn(phrase, plan["negative"].split(", "))
        self.assertEqual(panel_terms_in_positive(["salt-and-PANEL, label-shaped"]),
                         ("panel", "label"))
        self.assertEqual(panel_terms_in_positive(["paneling and split layout-like"]),
                         ("split layout",))

    def test_original_condition_blend_and_routes_remain_identical(self):
        original = SimpleNamespace(pipe=Pipe(), config={"regional_weight": 0.37}, device="cpu")
        raw_contexts, raw_pooled = DieLineDiffV3._conditions(original, BRIEF)
        observed = []
        for kind in (RingProbe, RingK1RegionalFlat):
            engine = kind.__new__(kind)
            engine.pipe, engine.config, engine.device = Pipe(), original.config, original.device
            contexts, pooled = engine._conditions(BRIEF)
            self.assertEqual(tuple(contexts), tuple(raw_contexts))
            self.assertTrue(all(torch.equal(contexts[key], raw_contexts[key]) for key in contexts))
            self.assertTrue(torch.equal(pooled, raw_pooled))
            self.assert_encode_contract(engine.pipe.last, original.pipe.last)
            self.assertNotIn("encode_prompt", vars(engine.pipe))
            observed.append(engine.last_ring_k1_prompt)
        self.assertEqual(*observed)
        self.assertIs(RingProbe._cap_conditions, CapFixEngine._cap_conditions)

    def assert_encode_contract(self, transformed, original):
        self.assertNotEqual(transformed["prompt"], original["prompt"])
        self.assertNotEqual(transformed["negative_prompt"], original["negative_prompt"])
        text = {"prompt", "negative_prompt"}
        self.assertEqual({k: v for k, v in transformed.items() if k not in text},
                         {k: v for k, v in original.items() if k not in text})

    def test_restores_existing_encoder_override_on_failure(self):
        def fail(**kwargs):
            raise RuntimeError("probe")

        engine = RingK1RegionalFlat.__new__(RingK1RegionalFlat)
        engine.pipe, engine.config, engine.device = Pipe(), {}, "cpu"
        engine.pipe.encode_prompt = fail
        with self.assertRaisesRegex(RuntimeError, "probe"):
            engine._conditions(BRIEF)
        self.assertIs(engine.pipe.encode_prompt, fail)

    def test_fair_baseline_keeps_original_flat_control_and_selected_dev_cohort(self):
        for method in ("generate", "_generate_flat", "_control", "_denoise", "_predict"):
            self.assertIs(getattr(RingK1RegionalFlat, method), getattr(DieLineDiffV3, method))
        root = Path("/data/fixtures")
        experiment = SimpleNamespace(
            output=root / "task29", geometry=root / "geometry",
            briefs=[{"id": f"E01-{n:03d}"} for n in range(1, 11)],
        )
        outputs = fair_baseline_atlases(experiment, 1234)
        self.assertEqual(len(outputs), 10)
        self.assertEqual(outputs[-1].path, root / "task29/b2_regional_k1/E01-010-1234.png")
        with self.assertRaisesRegex(ValueError, "DEV"):
            fair_baseline_atlases(experiment, 2026)
        experiment.briefs[-1]["id"] = "E01-011"
        with self.assertRaisesRegex(ValueError, "DEV"):
            fair_baseline_atlases(experiment, 42)
