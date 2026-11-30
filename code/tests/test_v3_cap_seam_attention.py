"""Regression tests for scoped nearest-edge SDXL attention bias."""

from types import SimpleNamespace

import numpy as np
import pytest
import torch
from diffusers.models.attention_processor import Attention
from torch import nn
from torch.nn import functional as F

from dielinediff.methods.v3_cap_seam_attention import (
    _apply_bias,
    _bias_columns,
    _spatial_plan,
    cap_seam_attention,
)


def _layout():
    known = np.zeros((32, 32), dtype=bool)
    known[:8, 8:24] = True
    known[8:24, 24:] = True
    known[24:, 8:24] = True
    known[8:24, :8] = True
    return SimpleNamespace(latent_shape=known.shape, center_rect=(8, 8, 24, 24), known_mask=known)


def test_plan_assigns_only_frozen_keys_and_nearest_physical_queries():
    layout = _layout()
    dimensions = {"length": 64, "width": 48}  # A latent cell is 4 mm tangentially by 3 mm.
    plan = _spatial_plan(layout.latent_shape, layout.center_rect, layout.known_mask, dimensions, 32**2)
    assigned = dict(zip(plan.indices, zip(plan.nearest, plan.bias, strict=True), strict=True))
    assert plan.stride == 1
    assert np.array_equal(plan.keys.any(axis=1), layout.known_mask.ravel())
    assert np.all(plan.keys.sum(axis=1) <= 1)
    assert np.flatnonzero(plan.keys[7 * 32 + 13]).tolist() == [0]
    assert np.flatnonzero(plan.keys[13 * 32 + 24]).tolist() == [1]
    assert np.flatnonzero(plan.keys[24 * 32 + 13]).tolist() == [2]
    assert np.flatnonzero(plan.keys[13 * 32 + 7]).tolist() == [3]
    assert assigned[8 * 32 + 13] == pytest.approx((0, 0.4 * np.exp(-1.5 / 8)))
    assert assigned[13 * 32 + 23] == pytest.approx((1, 0.4 * np.exp(-2.0 / 8)))
    assert 16 * 32 + 16 not in assigned
    assert 7 * 32 + 13 not in assigned
    assert 7 * 32 + 7 not in assigned

    coarse = _spatial_plan(layout.latent_shape, layout.center_rect, layout.known_mask, dimensions, 16**2)
    assert coarse.stride == 2
    assert np.array_equal(coarse.keys.any(axis=1), layout.known_mask[1::2, 1::2].ravel())
    coarse_rows = dict(zip(coarse.indices, coarse.nearest, strict=True))
    assert coarse_rows[4 * 16 + 7] == 0


def test_bias_overlay_matches_explicit_logits_and_keeps_native_rows_identical():
    layout = _layout()
    plan = _spatial_plan(layout.latent_shape, layout.center_rect, layout.known_mask,
                         {"length": 64, "width": 48}, 8**2)
    gen = torch.Generator().manual_seed(32)
    q, k, v = [torch.randn((2, 2, 8**2, 8), generator=gen, dtype=torch.float64) for _ in range(3)]
    columns = _bias_columns(plan, q, q.shape[-1])
    output = _apply_bias(q, k, v, columns)
    native = F.scaled_dot_product_attention(q, k, v)
    unaffected = torch.ones(q.shape[-2], dtype=torch.bool)
    unaffected[columns.indices] = False
    assert torch.equal(output[..., unaffected, :], native[..., unaffected, :])

    query_index, edge = columns.indices, torch.from_numpy(plan.nearest)
    row_keys = torch.from_numpy(plan.keys)[:, edge].transpose(0, 1)
    bias = torch.from_numpy(plan.bias)[:, None] * row_keys
    score = q.index_select(-2, query_index) @ k.transpose(-2, -1) / np.sqrt(q.shape[-1])
    expected = (score + bias).softmax(dim=-1) @ v
    torch.testing.assert_close(output.index_select(-2, query_index), expected, rtol=2e-7, atol=2e-8)
    assert not torch.equal(output.index_select(-2, query_index), native.index_select(-2, query_index))


def _decoder_block():
    block = nn.Module()
    block.attn1 = Attention(query_dim=8, heads=1, dim_head=8)
    block.attn2 = Attention(query_dim=8, cross_attention_dim=8, heads=1, dim_head=8)
    return block


def test_context_preserves_other_processors_restores_on_error_and_limits_steps():
    network = nn.Module()
    network.up_blocks = nn.ModuleList([_decoder_block() for _ in range(3)])
    layout = _layout()
    layer = network.up_blocks[1].attn1
    old = [block.attn1.processor for block in network.up_blocks]
    old_cross = network.up_blocks[1].attn2.processor
    hidden = torch.randn((2, 8**2, 8), generator=torch.Generator().manual_seed(222))
    baseline = layer(hidden)
    with pytest.raises(RuntimeError, match="test exit"), cap_seam_attention(
        network, layout, {"length": 64, "width": 48},
    ) as state:
        assert network.up_blocks[0].attn1.processor is old[0]
        assert network.up_blocks[1].attn2.processor is old_cross
        assert network.up_blocks[1].attn1.processor is not old[1]
        assert network.up_blocks[2].attn1.processor is not old[2]
        for step in (3, 21):
            state.step = step
            assert torch.equal(layer(hidden), baseline)
        for step in (4, 20):
            state.step = step
            assert not torch.equal(layer(hidden), baseline)
        evidence = state.evidence()
        assert evidence["steps_one_based"] == [4, 20]
        assert evidence["layers"] == ["up_blocks.1.attn1", "up_blocks.2.attn1"]
        assert evidence["active_layers"] == ["up_blocks.1.attn1"]
        assert evidence["resolutions"]["64"]["latent_stride"] == 4
        raise RuntimeError("test exit")
    assert [block.attn1.processor for block in network.up_blocks] == old
