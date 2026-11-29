"""Task 30 exact prompt matching and per-region CFG regression checks."""

from hashlib import sha256

import torch

from dielinediff.methods.sdxl import NEGATIVE, STYLE, prompt_for
from dielinediff.methods.v3 import REGIONAL_FACES, DieLineDiffV3
from dielinediff.methods.v3_joint_cap_prompts import joint_cap_negative
from dielinediff.methods.v3_matched_baseline import MatchedRegionalFlat, matched_prompt_plan
from dielinediff.methods.v3_panel_fix_engine import panel_cap_negative, panel_cap_prompt
from dielinediff.methods.v3_step2_prompt import K1_TERMS


BRIEF = {
    "front_prompt": "ripe peppers and cardamom", "side_prompt": "red peppers, green leaves",
    "top_prompt": "red pepper on a handwoven border", "continuous": True, "main_color": "#bb1b28",
}
CAP = {"style": "flat orthographic print artwork, evenly lit, edge-to-edge illustration",
       "negative_additions": ", ".join(K1_TERMS)}


def test_dev_plan_keeps_r0_and_uses_the_archived_k2_cap_contract():
    plan = matched_prompt_plan(BRIEF, CAP)
    assert plan["encoded_regions"] == ["global", "F", "B", "L", "T", "Btm"]
    assert plan["positive"]["global"] == f"{STYLE}, wraparound artwork, #bb1b28"
    for face in ("F", "B", "L", "R"):
        assert plan["positive"][face] == prompt_for(BRIEF, face)
        assert plan["negative"][face] == NEGATIVE
    for face in ("T", "Btm"):
        assert plan["positive"][face] == panel_cap_prompt(BRIEF, CAP)
        assert plan["negative"][face] == panel_cap_negative(CAP)
    assert plan["deduplicated"] == []
    for face, hashes in plan["text_sha256"].items():
        for branch, digest in hashes.items():
            assert digest == sha256(plan[branch][face].encode("utf-8")).hexdigest()


def test_frozen_dedup_changes_only_matching_k1_cap_negative_terms():
    original = matched_prompt_plan(BRIEF, CAP)
    revised = matched_prompt_plan(BRIEF, CAP, dedup=True)
    assert revised["deduplicated"] == ["border"]
    assert revised["positive"] == original["positive"]
    for face in ("global", "F", "B", "L", "R"):
        assert revised["negative"][face] == original["negative"][face]
    for face in ("T", "Btm"):
        expected = panel_cap_negative({**CAP, "negative_additions": ", ".join(
            term for term in K1_TERMS if term != "border")})
        assert revised["negative"][face] == expected
    assert CAP["negative_additions"] == ", ".join(K1_TERMS)


def test_dedup_keeps_j1_when_no_k1_additions_remain():
    plan = matched_prompt_plan({**BRIEF, "top_prompt": ", ".join(K1_TERMS)}, CAP, dedup=True)
    assert plan["deduplicated"] == list(K1_TERMS)
    assert plan["negative"]["T"] == plan["negative"]["Btm"] == joint_cap_negative()


class FakeTokenizer:
    model_max_length = 77

    def __call__(self, texts, *, add_special_tokens, truncation):
        assert add_special_tokens and not truncation
        return {"input_ids": [[49406, *range(len(text.split())), 49407] for text in texts]}


class FakePipeline:
    tokenizer = FakeTokenizer()
    tokenizer_2 = FakeTokenizer()

    def encode_prompt(self, **kwargs):
        self.encoded = kwargs
        positive = torch.arange(18, dtype=torch.float32).reshape(6, 3)
        negative = positive + 100
        pooled = torch.arange(12, dtype=torch.float32).reshape(6, 2)
        self.embeddings = positive, negative, pooled, pooled + 200
        return self.embeddings


def test_flat_routes_each_cfg_negative_slot_and_retains_the_global_pooled_input():
    engine = object.__new__(MatchedRegionalFlat)
    engine.config = {"matched_cap_prompt": CAP, "matched_dedup": False, "regional_weight": 0.25}
    engine.device = torch.device("cpu")
    engine.pipe = FakePipeline()
    contexts, pooled = engine._conditions(BRIEF)
    assert MatchedRegionalFlat.generate is DieLineDiffV3.generate
    assert MatchedRegionalFlat._generate_flat is DieLineDiffV3._generate_flat
    assert engine.pipe.encoded["do_classifier_free_guidance"] is True
    evidence = engine.last_matched_prompt
    assert engine.pipe.encoded["prompt"] == evidence["encoded_positive"]
    assert engine.pipe.encoded["negative_prompt"] == evidence["encoded_negative"]
    assert evidence["encoded_negative"] == [NEGATIVE] * 4 + [panel_cap_negative(CAP)] * 2
    assert len(evidence["tokens"]) == 2
    assert all(not tokenizer["over_capacity"] for tokenizer in evidence["tokens"].values())
    positives, negatives, pool, negative_pool = engine.pipe.embeddings
    assert torch.equal(contexts[0], torch.stack((negatives[0], positives[0])))
    for index, label in enumerate(REGIONAL_FACES, 1):
        assert torch.equal(contexts[label][0], negatives[index])
        assert torch.equal(contexts[label][1], positives[0].lerp(positives[index], 0.25))
    assert torch.equal(pooled, torch.stack((negative_pool[0], pool[0])))
