"""Stage-local attention and padding for Task 41 ring frontends."""

from contextlib import contextmanager
from types import MethodType

import numpy as np
import torch
from diffusers.models.attention_processor import Attention, AttnProcessor2_0
from diffusers.models.downsampling import Downsample2D
from torch import nn
from torch.nn import functional as F

from .sdxl import NEGATIVE, STYLE
from .v3_attention import RegionalAttention
from .v3_circular import _padding, _wrap_downsample_input, circular_ring_codec, full_vae_canvas
from .v3_ring_k1_prompts import prompt_token_proof
from .v3_ring_m2 import M2Attention, M2Routing


FRONTENDS = ("c1a-textb", "c1a", "c1b", "c2", "c2-narrow")
_C2 = ("c2", "c2-narrow")
_NATIVE_VERTICAL = (("L", "F"), ("F", "R"), ("R", "B"))
_CENTER_FEATHER_MM = 4.0
_CREASE_FEATHER_MM = 6.0
_GLOBAL, _FRONT, _BACK_BORDER, _SIDE, _BACK_CENTER = range(5)


def _frontend(name):
    name = name.lower()
    if name not in FRONTENDS:
        raise ValueError(f"Unknown ring ladder frontend: {name}")
    return name


def ring_ladder_prompts(brief, frontend):
    """Plan margin-free ring text without changing the shared style or negative context."""
    frontend = _frontend(frontend)
    continuity = ", wraparound artwork" if brief["continuous"] else ""
    style = f"{STYLE}{continuity}"
    color = brief["main_color"]

    def local(description):
        return f"{style}, {description}, color accent {color}"

    positives = {
        "pooled": f"{style}, {color}",
        "F": local(brief["front_prompt"]),
        "B_border": local(brief["side_prompt"]),
    }
    if frontend != "c2-narrow":
        positives["side"] = local(brief["side_prompt"])
    if frontend == "c1a-textb":
        positives["B_border"] = local(
            f"{brief['side_prompt']}, calm central panel area with the pattern continuing at the edges"
        )
    else:
        positives["B_center"] = local(
            f"{brief['side_prompt']}, calm uncluttered background for an information panel"
        )
    return positives


def ring_ladder_conditions(engine, brief, frontend):
    """Encode the ring-only texts and retain K3's shared pooled SDXL condition."""
    frontend = _frontend(frontend)
    planned = ring_ladder_prompts(brief, frontend)
    region_order = tuple(planned)
    positive = [planned[name] for name in region_order]
    pos, neg, pooled, neg_pooled = engine.pipe.encode_prompt(
        prompt=positive, negative_prompt=[NEGATIVE] * len(positive), device=engine.device,
        do_classifier_free_guidance=True,
    )
    contexts = {
        _FRONT: torch.stack((neg[0], pos[region_order.index("F")])),
        _BACK_BORDER: torch.stack((neg[0], pos[region_order.index("B_border")])),
    }
    if "side" in planned:
        contexts[_SIDE] = torch.stack((neg[0], pos[region_order.index("side")]))
    if "B_center" in planned:
        contexts[_BACK_CENTER] = torch.stack((neg[0], pos[region_order.index("B_center")]))
    # The C2 schedule follows the A3 precedent of reusing the real front text in the global steps.
    contexts[_GLOBAL] = contexts[_FRONT] if frontend in _C2 else torch.stack((neg[0], pos[0]))
    proof = {
        "positive": planned, "negative": NEGATIVE, "encoded_regions": list(region_order),
        "global_steps_context": "F" if frontend in _C2 else None, "pooled_context": "pooled",
    }
    proof["tokens"] = prompt_token_proof((engine.pipe.tokenizer, engine.pipe.tokenizer_2), proof)
    return contexts, torch.stack((neg_pooled[0], pooled[0])), proof


def ring_ladder_schedule(frontend, steps=30):
    """Return 1-based steps 1–9 global and 10–30 full regional for either C2 variant."""
    frontend = _frontend(frontend)
    if steps != 30:
        raise ValueError("The registered ring ladder uses the frozen 30-step DDIM schedule")
    return (0.0,) * 9 + (1.0,) * 21 if frontend in _C2 else (1.0,) * steps


def _back_signed_distance(topology, layout):
    """Measure each B query center's distance to the physical information-area boundary."""
    physical = topology["box_mm"]
    width, height = float(physical["length"]), float(physical["height"])
    left, top, right, bottom = layout.face_rects["B"]
    x = (np.arange(left, right, dtype=np.float64) + 0.5 - left) * width / (right - left)
    y = (np.arange(layout.latent_shape[0], dtype=np.float64) + 0.5 - top) * height / (bottom - top)
    horizontal = np.minimum(x, width - x) - 0.20 * width
    vertical = np.minimum(y, height - y) - 0.10 * height
    dx, dy = horizontal[None, :], vertical[:, None]
    return np.where((dx >= 0) & (dy >= 0), np.minimum(dx, dy),
                    -np.hypot(np.minimum(dx, 0), np.minimum(dy, 0)))


def back_center_mask(topology, layout):
    """Return the unfeathered B_center mask for mechanisms which must protect its artwork."""
    left, _, right, _ = layout.face_rects["B"]
    mask = np.zeros(layout.latent_shape, dtype=bool)
    mask[:, left:right] = _back_signed_distance(topology, layout) >= 0
    return mask


def ring_ladder_weights(topology, layout, frontend):
    """Build the fixed physical B and native-crease routing map on the original canvas."""
    frontend = _frontend(frontend)
    latent_height, latent_width = layout.latent_shape
    weights = np.zeros((5, latent_height, latent_width), dtype=np.float32)
    face_labels = {"F": _FRONT, "B": _BACK_BORDER, "L": _SIDE, "R": _SIDE}
    for face, label in face_labels.items():
        left, _, right, _ = layout.face_rects[face]
        weights[label, :, left:right] = 1.0
    if frontend != "c1a-textb":
        left, _, right, _ = layout.face_rects["B"]
        center = np.clip(0.5 + _back_signed_distance(topology, layout) / (2 * _CENTER_FEATHER_MM), 0, 1)
        weights[_BACK_CENTER, :, left:right] = center
        weights[_BACK_BORDER, :, left:right] = 1 - center
    if frontend in _C2:
        dims = topology["box_mm"]
        widths = {"F": dims["length"], "B": dims["length"], "L": dims["width"], "R": dims["width"]}
        for left_face, right_face in _NATIVE_VERTICAL:
            left, _, seam, _ = layout.face_rects[left_face]
            adjacent, _, right, _ = layout.face_rects[right_face]
            if seam != adjacent or _CREASE_FEATHER_MM >= min(widths[left_face], widths[right_face]) / 2:
                raise ValueError(f"Unregistered ring native crease: {left_face}/{right_face}")
            columns = np.arange(left, right)
            centers = columns.astype(np.float64) + 0.5
            signed = (centers - seam) * np.where(columns < seam, widths[left_face] / (seam - left),
                                                widths[right_face] / (right - seam))
            inside = np.abs(signed) < _CREASE_FEATHER_MM
            column = columns[inside]
            right_share = 0.5 + signed[inside] / (2 * _CREASE_FEATHER_MM)
            weights[:, :, column] = 0.0
            weights[face_labels[left_face]][:, column] = 1.0 - right_share
            weights[face_labels[right_face]][:, column] = right_share
    return weights


def _front_fraction(layout):
    """Use F at each narrow face's front endpoint and B_border at its back endpoint."""
    width = layout.latent_shape[1]
    l0, _, l1, _ = layout.face_rects["L"]
    r0, _, r1, _ = layout.face_rects["R"]
    _, _, f1, _ = layout.face_rects["F"]
    x = np.arange(width, dtype=np.float64) + 0.5
    from_left = np.clip((x - l0) / (l1 - l0), 0, 1)
    from_right = np.clip((r1 - x) / (r1 - r0), 0, 1)
    return np.where(x < f1, from_left, from_right)


class RingLadderRouting(M2Routing):
    """Use footprint averages during C2 to remove center-sampling bias at odd boundaries."""

    def __init__(self, topology, layout, frontend):
        self.frontend = _frontend(frontend)
        super().__init__(ring_ladder_weights(topology, layout, self.frontend))
        self.front_fraction = _front_fraction(layout) if self.frontend == "c2-narrow" else None
        self.resolutions = {}
        self.narrow_indices = {}

    def set_shift(self, shift):
        if shift:
            raise ValueError("Task 41 frontends retain the original ring phase")

    def weights_at_stride(self, stride):
        if self.frontend not in _C2:
            return super().weights_at_stride(stride)
        if stride not in self.resolutions:
            channels, height, width = self.weights.shape
            if height % stride or width % stride:
                raise ValueError(f"Stride {stride} does not tile the original ring grid")
            self.resolutions[stride] = self.weights.reshape(
                channels, height // stride, stride, width // stride, stride,
            ).mean(axis=(2, 4))
        return self.resolutions[stride]

    def narrow_queries(self, queries, device, dtype):
        """Package column-wise narrow queries together and carry fixed footprint-average weights."""
        lookup = (queries, device, dtype)
        if lookup not in self.narrow_indices:
            _, height, width = self.weights.shape
            stride = 1
            while height * width > queries * stride**2:
                stride *= 2
            if height * width != queries * stride**2 or height % stride or width % stride:
                raise ValueError(f"Cannot place {queries} narrow queries on the original ring grid")
            coarse = self.weights_at_stride(stride)
            side = coarse[_SIDE][0]
            columns = np.flatnonzero(side > 0)
            original_side = self.weights[_SIDE, 0].astype(np.float64)
            numerator = (original_side * self.front_fraction).reshape(-1, stride).mean(axis=1)
            fraction = numerator[columns] / side[columns]
            downsampled_height, downsampled_width = coarse.shape[1:]
            indices = (columns[:, None] + downsampled_width * np.arange(downsampled_height)[None, :])
            self.narrow_indices[lookup] = (
                torch.as_tensor(indices, device=device),
                torch.as_tensor(np.clip(fraction, 0, 1), device=device, dtype=dtype),
                torch.as_tensor(side[columns], device=device, dtype=dtype),
            )
        return self.narrow_indices[lookup]


def _narrow_attention(attn, query, contexts, indices, fraction, spatial_weight):
    """Interpolate side token K/V contexts before attention, batching columns as independent groups."""
    heads = RegionalAttention._heads
    front, back = contexts[_FRONT], contexts[_BACK_BORDER]
    columns, height = indices.shape
    batch, head_count, _, depth = query.shape
    weights = fraction[:, None, None, None, None]

    if attn.norm_cross:
        tokens = back[None].lerp(front[None], fraction[:, None, None, None]).flatten(0, 1)
        tokens = attn.norm_encoder_hidden_states(tokens)
        key, value = heads(attn.to_k(tokens), attn.heads), heads(attn.to_v(tokens), attn.heads)
    else:
        # SDXL's affine K/V projections commute with the token interpolation.
        key = heads(attn.to_k(back), attn.heads)[None].lerp(
            heads(attn.to_k(front), attn.heads)[None], weights).flatten(0, 1)
        value = heads(attn.to_v(back), attn.heads)[None].lerp(
            heads(attn.to_v(front), attn.heads)[None], weights).flatten(0, 1)
    if attn.norm_k is not None:
        key = attn.norm_k(key)

    gather = indices.flatten()
    selected = query.index_select(2, gather).reshape(batch, head_count, columns, height, depth)
    selected = selected.permute(2, 0, 1, 3, 4).flatten(0, 1)
    attended = F.scaled_dot_product_attention(selected, key, value)
    attended = attended.unflatten(0, (columns, batch)) * spatial_weight[:, None, None, None, None]
    return gather, attended.permute(1, 2, 0, 3, 4).flatten(2, 3)


class _LadderAttention(M2Attention):
    """Switch directly between global tokens and full-strength regional tokens."""

    def set_phase(self, index, shift=0):
        self.routing.set_shift(shift)
        self.weight = self.schedule[index]
        if self.weight not in (0.0, 1.0):
            raise ValueError("The ring ladder uses an exact zero-to-one regional schedule")
        self.conditioned = self.contexts


class _NarrowAttention(_LadderAttention):
    """Preserve the C2 feather while replacing all narrow-face text with two-context interpolation."""

    def __call__(self, attn, hidden_states, encoder_hidden_states=None,
                 attention_mask=None, temb=None, *args, **kwargs):
        if encoder_hidden_states is None or not self.weight:
            return AttnProcessor2_0.__call__(self, attn, hidden_states, encoder_hidden_states, attention_mask, temb)
        if attention_mask is not None:
            raise ValueError("Ring ladder SDXL cross-attention expects unmasked text tokens")
        residual = hidden_states
        if attn.spatial_norm is not None:
            hidden_states = attn.spatial_norm(hidden_states, temb)
        spatial_shape = hidden_states.shape if hidden_states.ndim == 4 else None
        if spatial_shape is not None:
            hidden_states = hidden_states.flatten(2).transpose(1, 2)
        if attn.group_norm is not None:
            hidden_states = attn.group_norm(hidden_states.transpose(1, 2)).transpose(1, 2)

        heads = RegionalAttention._heads
        query = heads(attn.to_q(hidden_states), attn.heads)
        if attn.norm_q is not None:
            query = attn.norm_q(query)
        output = torch.zeros_like(query)
        for label, index, weight in self.routing.groups(query.shape[-2], query.device, query.dtype):
            if label == _SIDE:
                narrow = self.routing.narrow_queries(query.shape[-2], query.device, query.dtype)
                index, attended = _narrow_attention(attn, query, self.conditioned, *narrow)
            else:
                context = self.conditioned[label]
                if attn.norm_cross:
                    context = attn.norm_encoder_hidden_states(context)
                key = heads(attn.to_k(context), attn.heads)
                value = heads(attn.to_v(context), attn.heads)
                if attn.norm_k is not None:
                    key = attn.norm_k(key)
                attended = F.scaled_dot_product_attention(query.index_select(2, index), key, value)
                if weight is not None:
                    attended = attended * weight[None, None, :, None]
            output.index_add_(2, index, attended)
        output = output.transpose(1, 2).flatten(2).to(query.dtype)
        output = attn.to_out[1](attn.to_out[0](output))
        if spatial_shape is not None:
            output = output.transpose(1, 2).reshape(spatial_shape)
        if attn.residual_connection:
            output = output + residual
        return output / attn.rescale_output_factor


@contextmanager
def ring_ladder_attention(models, routing, contexts, schedule):
    """Apply only to ring cross-attention and restore all model processors after the ring."""
    processor_type = _NarrowAttention if routing.frontend == "c2-narrow" else _LadderAttention
    processor = processor_type(routing, contexts, schedule)
    replaced = []
    try:
        for model in models:
            for layer in model.modules():
                if isinstance(layer, Attention) and layer.is_cross_attention:
                    replaced.append((layer, layer.processor))
                    layer.set_processor(processor)
        yield processor
    finally:
        for layer, original in reversed(replaced):
            layer.set_processor(original)


def _reflected_conv2d(layer, inputs):
    left, right, top, bottom = _padding(layer)
    if left or right:
        inputs = F.pad(inputs, (left, right, 0, 0), mode="circular")
    if top or bottom:
        inputs = F.pad(inputs, (0, 0, top, bottom), mode="reflect")
    return F.conv2d(inputs, layer.weight, layer.bias, layer.stride, 0, layer.dilation, layer.groups)


def _reflect_downsample_input(layer, args):
    padded, *remaining = _wrap_downsample_input(layer, args)
    # Diffusers supplies a synthetic bottom row for the stride-2 padding-zero convolution.
    reflected = torch.cat((padded[..., :-1, :], padded[..., -3:-2, :]), dim=-2)
    return (reflected, *remaining)


@contextmanager
def ring_ladder_codec(unet, vae, *, reflect_y=False):
    """Use the frozen circular codec unless the selected frontend adds Y reflection."""
    if not reflect_y:
        with circular_ring_codec(unet, vae):
            yield
        return

    patched, hooks = [], []
    absent = object()
    with full_vae_canvas(vae):
        try:
            for model in (unet, vae):
                for layer in model.modules():
                    if isinstance(layer, nn.Conv2d) and any(_padding(layer)):
                        if layer.padding_mode != "zeros":
                            raise ValueError("Task 41 expects the original zero-padded SDXL convolution")
                        patched.append((layer, layer.__dict__.get("forward", absent)))
                        layer.forward = MethodType(_reflected_conv2d, layer)
                    if isinstance(layer, Downsample2D) and layer.use_conv and layer.padding == 0:
                        hooks.append(layer.conv.register_forward_pre_hook(_reflect_downsample_input))
            yield
        finally:
            for hook in hooks:
                hook.remove()
            for layer, previous in reversed(patched):
                if previous is absent:
                    del layer.forward
                else:
                    layer.forward = previous
