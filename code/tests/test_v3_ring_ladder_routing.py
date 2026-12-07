"""Check the registered Task 41 attention geometry and reflect codec."""

from types import SimpleNamespace

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from dielinediff.methods.v3_ring_ladder_routing import (
    _BACK_BORDER,
    _BACK_CENTER,
    _FRONT,
    _SIDE,
    _narrow_attention,
    _reflect_downsample_input,
    RingLadderRouting,
    back_center_mask,
    ring_ladder_codec,
    ring_ladder_prompts,
    ring_ladder_schedule,
)


def _registered_ring():
    topology = {"box_mm": {"length": 70.0, "width": 45.0, "height": 160.0}}
    ring = SimpleNamespace(
        latent_shape=(128, 160),
        face_rects={
            "L": (0, 8, 31, 120), "F": (31, 8, 80, 120),
            "R": (80, 8, 111, 120), "B": (111, 8, 160, 120),
        },
    )
    return topology, ring


def test_frontends_preserve_the_original_style_and_registered_step_change():
    brief = {"continuous": True, "front_prompt": "two persimmons", "side_prompt": "leaves", "main_color": "#a10000"}
    plain = ring_ladder_prompts(brief, "C1a-textB")
    split = ring_ladder_prompts(brief, "c1a")
    assert "B_center" not in plain
    assert "calm central panel area with the pattern continuing at the edges" in plain["B_border"]
    assert "calm uncluttered background for an information panel" in split["B_center"]
    assert split["side"] == split["B_border"]
    assert "side" not in ring_ladder_prompts(brief, "c2-narrow")
    assert all("centered graphic elements with clear margins" not in text for text in split.values())
    assert ring_ladder_schedule("c1a") == (1.0,) * 30
    assert ring_ladder_schedule("c2") == ring_ladder_schedule("c2-narrow") == (0.0,) * 9 + (1.0,) * 21


def test_c2_keeps_the_wrap_hard_and_averages_the_odd_native_fold_footprint():
    topology, ring = _registered_ring()
    baseline = RingLadderRouting(topology, ring, "c1a")
    assert baseline.weights[_SIDE, 64, 110] == 1
    assert baseline.weights[_BACK_BORDER, 64, 111] == 1

    center = back_center_mask(topology, ring)
    assert center[64, 135] and not center[64, 120] and not center[10, 135]
    assert np.all(baseline.weights[_BACK_CENTER, :, :111] == 0)
    routing = RingLadderRouting(topology, ring, "c2")
    assert np.all(routing.weights[_SIDE, :, 0] == 1)
    assert np.all(routing.weights[_BACK_BORDER, :, -1] == 1)
    assert np.all((routing.weights[_SIDE, :, 111] > 0) & (routing.weights[_BACK_BORDER, :, 111] > 0))

    for stride in (1, 2, 4, 8):
        coarse = routing.weights_at_stride(stride)
        column = 111 // stride
        footprint = slice(column * stride, (column + 1) * stride)
        expected = routing.weights[_BACK_BORDER, 64:64 + stride, footprint].mean()
        np.testing.assert_allclose(coarse[_BACK_BORDER, 64 // stride, column], expected, atol=1e-7)
        np.testing.assert_allclose(coarse.sum(axis=0), 1, atol=1e-7)
        assert np.all(coarse[_BACK_BORDER, :, 0] == 0)
        assert np.all(coarse[_SIDE, :, -1] == 0)


def test_narrow_columns_interpolate_contexts_before_the_attention_softmax():
    gen = torch.Generator().manual_seed(41)
    attn = SimpleNamespace(
        heads=2, norm_cross=False, norm_k=None,
        to_k=nn.Linear(4, 4, bias=True), to_v=nn.Linear(4, 4, bias=True),
    )
    contexts = {_FRONT: torch.randn(2, 3, 4, generator=gen), _BACK_BORDER: torch.randn(2, 3, 4, generator=gen)}
    query = torch.randn(2, 2, 9, 2, generator=gen)
    indices = torch.tensor([[1, 4, 7], [2, 5, 8]])
    fractions = torch.tensor([0.15, 0.80])
    spatial_weights = torch.tensor([0.6, 0.9])
    actual_indices, actual = _narrow_attention(attn, query, contexts, indices, fractions, spatial_weights)

    def split(tensor):
        return tensor.reshape(2, 3, 2, 2).transpose(1, 2)

    expected = []
    for cells, fraction, strength in zip(indices, fractions, spatial_weights, strict=True):
        token_context = contexts[_BACK_BORDER].lerp(contexts[_FRONT], fraction)
        expected.append(F.scaled_dot_product_attention(
            query.index_select(2, cells), split(attn.to_k(token_context)), split(attn.to_v(token_context)),
        ) * strength)
    assert torch.equal(actual_indices, indices.flatten())
    torch.testing.assert_close(actual, torch.cat(expected, dim=2), rtol=1e-5, atol=1e-6)


def test_reflect_codec_changes_only_y_and_restores_the_original_convolution():
    class TiledCodec(nn.Module):
        def __init__(self):
            super().__init__()
            self.use_tiling = True

        def disable_tiling(self):
            self.use_tiling = False

        def enable_tiling(self, enabled):
            self.use_tiling = enabled

    conv = nn.Conv2d(1, 1, 3, padding=1, bias=False)
    codec = TiledCodec()
    source = torch.arange(35, dtype=torch.float32).reshape(1, 1, 5, 7)
    baseline = conv(source)
    horizontal = F.pad(source, (1, 1, 0, 0), mode="circular")
    reflected = F.pad(horizontal, (0, 0, 1, 1), mode="reflect")
    with ring_ladder_codec(conv, codec, reflect_y=True):
        assert not codec.use_tiling
        torch.testing.assert_close(conv(source), F.conv2d(reflected, conv.weight))
    assert codec.use_tiling and "forward" not in vars(conv)
    torch.testing.assert_close(conv(source), baseline)

    native_pad = F.pad(source, (0, 1, 0, 1))
    (advanced,) = _reflect_downsample_input(None, (native_pad,))
    expected = torch.cat((source, source[..., :1]), dim=-1)
    torch.testing.assert_close(advanced[..., :-1, :], expected)
    torch.testing.assert_close(advanced[..., -1, :], expected[..., -2, :])
