"""Nearest frozen-edge logit bias at registered SDXL inpaint decoder layers."""

from contextlib import contextmanager
from dataclasses import dataclass
from math import sqrt

import numpy as np
import torch
from diffusers.models.attention_processor import Attention, AttnProcessor2_0
from torch.nn import functional as F


EDGE_NAMES = ("top", "right", "bottom", "left")
BLOCK_PREFIXES = ("up_blocks.1.", "up_blocks.2.")
FIRST_STEP = 4
LAST_STEP = 20
QUERY_DEPTH_MM = 12.0
FALLOFF_MM = 8.0
BETA = 0.40


@dataclass(frozen=True)
class _SpatialPlan:
    indices: np.ndarray
    nearest: np.ndarray
    bias: np.ndarray
    keys: np.ndarray
    stride: int


def _spatial_plan(shape, rect, known, box_mm, tokens):
    """Assign each eligible token center its nearest edge in physical cap coordinates."""
    height, width = shape
    x0, y0, x1, y1 = rect
    length, depth = float(box_mm["length"]), float(box_mm["width"])
    if (known.shape != shape or not 0 <= x0 < x1 <= width or not 0 <= y0 < y1 <= height
            or not np.isfinite((length, depth)).all() or min(length, depth) <= 0
            or known[y0:y1, x0:x1].any()):
        raise ValueError("S2 attention needs a physical cap core disjoint from the frozen strips")

    stride = 1
    while height * width > tokens and min(height, width) > 1 and not (height % 2 or width % 2):
        height //= 2
        width //= 2
        stride *= 2
    if height * width != tokens:
        raise ValueError(f"Cannot assign {tokens} S2 attention tokens to cap layout {shape}")

    x = (np.arange(width, dtype=np.float64)[None, :] + 0.5) * stride
    y = (np.arange(height, dtype=np.float64)[:, None] + 0.5) * stride
    x_inside = (x >= x0) & (x < x1)
    y_inside = (y >= y0) & (y < y1)
    cell_x, cell_y = length / (x1 - x0), depth / (y1 - y0)
    distances = np.stack(np.broadcast_arrays(
        (y - y0) * cell_y,
        (x1 - x) * cell_x,
        (y1 - y) * cell_y,
        (x - x0) * cell_x,
    ), axis=-1)
    # As elsewhere in the latent routing, a downsampled token uses the
    # central source cell to determine whether it belongs to a known strip.
    sampled_known = known[stride // 2::stride, stride // 2::stride]
    keys = np.stack((
        (y < y0) & x_inside,
        (x >= x1) & y_inside,
        (y >= y1) & x_inside,
        (x < x0) & y_inside,
    ), axis=-1)
    keys &= sampled_known[..., None]
    if np.any(sampled_known & ~keys.any(axis=-1)):
        raise ValueError("A sampled frozen token is outside its registered S2 edge strip")

    nearest = distances.argmin(axis=-1)  # Physical ties follow top, right, bottom, left order.
    minimum = distances.min(axis=-1)
    active = x_inside & y_inside & ~sampled_known & (minimum <= QUERY_DEPTH_MM)
    active &= keys.reshape(-1, len(EDGE_NAMES)).any(axis=0)[nearest]
    return _SpatialPlan(
        np.flatnonzero(active), nearest[active], BETA * np.exp(-minimum[active] / FALLOFF_MM),
        keys.reshape(-1, len(EDGE_NAMES)), stride,
    )


@dataclass(frozen=True)
class _BiasColumns:
    indices: torch.Tensor
    query: torch.Tensor
    key: torch.Tensor


def _bias_columns(plan, reference, head_dim):
    """Represent B(q,k) as the dot product of four added edge coordinates."""
    width = len(EDGE_NAMES)
    padding = width + (-(head_dim + width) % 8)
    query = np.zeros((plan.indices.size, padding), dtype=np.float32)
    # SDPA will scale the whole augmented dot product by the original scale.
    query[np.arange(plan.indices.size), plan.nearest] = plan.bias * sqrt(head_dim)
    key = np.zeros((plan.keys.shape[0], padding), dtype=np.float32)
    key[:, :width] = plan.keys
    return _BiasColumns(torch.as_tensor(plan.indices, device=reference.device),
                        torch.as_tensor(query, device=reference.device, dtype=reference.dtype),
                        torch.as_tensor(key, device=reference.device, dtype=reference.dtype))


def _apply_bias(query, key, value, bias):
    """Overlay biased rows on native SDPA, without a dense query-by-key allocation."""
    original = F.scaled_dot_product_attention(query, key, value, dropout_p=0.0, is_causal=False)
    if not bias.indices.numel():
        return original

    head_dim = query.shape[-1]
    # Four inner-product coordinates encode the additive bias. All values
    # are unmodified. Zero columns let the fused SDPA kernel see aligned
    # head sizes so it can still compute attention without materializing logits.
    q_extra = bias.query.expand(*query.shape[:2], -1, -1)
    k_extra = bias.key.expand(*key.shape[:2], -1, -1)
    q = torch.cat((query.index_select(-2, bias.indices), q_extra), dim=-1)
    k = torch.cat((key, k_extra), dim=-1)
    v = F.pad(value, (0, bias.key.shape[-1]))
    adjusted = F.scaled_dot_product_attention(q, k, v, dropout_p=0.0, is_causal=False,
                                              scale=1.0 / sqrt(head_dim))
    return original.index_copy_(-2, bias.indices, adjusted[..., :head_dim])


class _CapSeamAttention:
    def __init__(self, layout, box_mm):
        self.step = 0
        self._shape = tuple(layout.latent_shape)
        self._rect = tuple(layout.center_rect)
        self._known = np.asarray(layout.known_mask, dtype=bool)
        self._box_mm = box_mm
        self._plans = {}
        self._columns = {}
        self.layers = []
        self.applied_steps = set()
        self.applied_layers = set()

    def columns(self, query):
        tokens, head_dim = query.shape[-2:]
        if tokens not in self._plans:
            self._plans[tokens] = _spatial_plan(self._shape, self._rect, self._known, self._box_mm, tokens)
        key = (tokens, head_dim, query.device, query.dtype)
        if key not in self._columns:
            self._columns[key] = _bias_columns(self._plans[tokens], query, head_dim)
        return self._columns[key]

    def evidence(self):
        resolutions = {}
        for tokens, plan in sorted(self._plans.items()):
            resolutions[str(tokens)] = {
                "latent_stride": plan.stride,
                "eligible_queries": {name: int((plan.nearest == i).sum()) for i, name in enumerate(EDGE_NAMES)},
                "frozen_keys": {name: int(plan.keys[:, i].sum()) for i, name in enumerate(EDGE_NAMES)},
            }
        return {
            "decoder_up_blocks": [1, 2], "layers": list(self.layers),
            "active_layers": sorted(self.applied_layers), "steps_one_based": sorted(self.applied_steps),
            "requested_steps_one_based": [FIRST_STEP, LAST_STEP], "query_depth_mm": QUERY_DEPTH_MM,
            "falloff_mm": FALLOFF_MM, "beta": BETA, "edge_order_for_ties": list(EDGE_NAMES),
            "resolutions": resolutions,
        }


class _NearestEdgeProcessor:
    def __init__(self, original, state, name):
        self.original = original
        self.state = state
        self.name = name

    def __call__(self, attn, hidden_states, encoder_hidden_states=None,
                 attention_mask=None, temb=None, *args, **kwargs):
        step = self.state.step
        if not FIRST_STEP <= step <= LAST_STEP:
            return self.original(attn, hidden_states, encoder_hidden_states, attention_mask, temb, *args, **kwargs)
        if encoder_hidden_states is not None or attention_mask is not None:
            raise ValueError("S2 requires native unmasked decoder self-attention")

        # Retain the pinned Diffusers AttnProcessor2_0 projections,
        # normalization and output path. Only its selected SDPA rows change.
        residual = hidden_states
        if attn.spatial_norm is not None:
            hidden_states = attn.spatial_norm(hidden_states, temb)
        spatial_shape = hidden_states.shape if hidden_states.ndim == 4 else None
        if spatial_shape is not None:
            hidden_states = hidden_states.flatten(2).transpose(1, 2)
        if attn.group_norm is not None:
            hidden_states = attn.group_norm(hidden_states.transpose(1, 2)).transpose(1, 2)

        batch, tokens, _ = hidden_states.shape
        projected_key = attn.to_k(hidden_states)
        head_dim = projected_key.shape[-1] // attn.heads
        shape = (batch, tokens, attn.heads, head_dim)
        query = attn.to_q(hidden_states).reshape(shape).transpose(1, 2)
        key = projected_key.reshape(shape).transpose(1, 2)
        value = attn.to_v(hidden_states).reshape(shape).transpose(1, 2)
        if attn.norm_q is not None:
            query = attn.norm_q(query)
        if attn.norm_k is not None:
            key = attn.norm_k(key)
        bias = self.state.columns(query)
        hidden_states = _apply_bias(query, key, value, bias)
        if bias.indices.numel():
            self.state.applied_steps.add(step)
            self.state.applied_layers.add(self.name)
        hidden_states = hidden_states.transpose(1, 2).reshape(batch, tokens, attn.heads * head_dim).to(query.dtype)
        hidden_states = attn.to_out[1](attn.to_out[0](hidden_states))
        if spatial_shape is not None:
            hidden_states = hidden_states.transpose(1, 2).reshape(spatial_shape)
        if attn.residual_connection:
            hidden_states = hidden_states + residual
        return hidden_states / attn.rescale_output_factor


@contextmanager
def cap_seam_attention(network, layout, box_mm):
    """Scope S2 to the attention-bearing registered blocks on the current cap."""
    state = _CapSeamAttention(layout, box_mm)
    targets = [(name, layer) for name, layer in network.named_modules()
               if name.startswith(BLOCK_PREFIXES) and name.endswith(".attn1")
               and isinstance(layer, Attention) and not layer.is_cross_attention]
    if not targets or any(type(layer.processor) is not AttnProcessor2_0 for _, layer in targets):
        raise ValueError("S2 requires the registered Diffusers SDXL decoder self-attention processors")
    state.layers = [name for name, _ in targets]

    replaced = []
    try:
        for name, layer in targets:
            original = layer.processor
            layer.set_processor(_NearestEdgeProcessor(original, state, name))
            replaced.append((layer, original))
        yield state
    finally:
        for layer, original in reversed(replaced):
            layer.set_processor(original)
