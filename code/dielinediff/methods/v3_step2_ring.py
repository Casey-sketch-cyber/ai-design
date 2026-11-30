"""Apply the registered ring and joint-canvas ablations for Step 2."""

from contextlib import contextmanager, nullcontext
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch
import yaml
from PIL import Image

from ..dieline.geometry import REGION_LABELS
from ..e01 import read_json
from .ours_tf_v2 import DieLineDiffV2
from .sdxl import colors
from .v3_attention import region_attention
from .v3_circular import circular_ring_codec, full_vae_canvas
from .v3_geometry import LATENT_SCALE
from .v3_joint_cap_blend import blended_patch, denoise_blended


RING_ABLATIONS = ("a1", "a3", "a4", "a5")
A2_CONFIG = Path("code/configs/E01b.yaml")
A2_PROTOCOL = "e01b-v2-bottom-frame"
_A2_FROZEN = {
    "protocol": A2_PROTOCOL,
    "steps": 30,
    "seeds": [42, 1234, 2026],
    "pixels_per_mm": 6.4,
    "window_stride": 512,
    "transition_mm": 2.0,
    "top_band": 16,
    "guidance": 5.0,
    "projection_strength": 0.20,
    "projection_tail": 0.30,
    "projection_interval": 3,
    "frozen": False,
}
_A2_SHARED = ("steps", "guidance", "projection_strength", "projection_tail", "projection_interval")
_FIXED = ("Outside", "Glue", "Tuck", "Dust")
_FIXED_VALUES = tuple(REGION_LABELS[name] for name in _FIXED)
_FREE = 255


def ring_config(config, method):
    """Select a ring intervention without mutating the shared engine settings."""
    if method not in ("full", *RING_ABLATIONS, *(f"a{i}" for i in range(6, 14))):
        raise ValueError(f"{method!r} is not a sequential Step 2 method")
    mode = method if method in RING_ABLATIONS else "full"
    configured = {**config, "step2_ring_method": mode}
    if mode == "a5":
        configured["projection_strength"] = 0.0
    return configured


def synchronized_config(path=A2_CONFIG):
    """Read the historical v2 window recipe without changing its values."""
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if config != _A2_FROZEN:
        raise ValueError("A2 requires the registered E01b synchronized-window recipe")
    return config


class _SynchronizedStep2(DieLineDiffV2):
    def generate(self, brief, seed):
        image = super().generate(brief, seed, synchronized=True, project=True, anchor_outside=True)
        self.last_run = {
            "architecture": A2_PROTOCOL,
            "synchronized_windows": True,
            "white_wall_anchors": list(_FIXED),
            "coverage": self.last_coverage,
            "steps": self.config["steps"],
            "window_stride_px": self.config["window_stride"],
            "native_fold_transition_mm": self.config["transition_mm"],
            "neighbor_band_latents": self.config["top_band"],
            "projection_strength": self.config["projection_strength"],
        }
        return image


def make_synchronized_engine(models_dir, geometry_dir, config=None, device="cuda", lut_path=None):
    """Build A2's complete historical v2 simultaneous canvas."""
    registered = synchronized_config()
    if config is not None and any(config.get(key) != registered[key] for key in _A2_SHARED):
        raise ValueError("A2 and K3 must share the registered DDIM, CFG and LUT settings")
    if lut_path is None:
        raise ValueError("A2 needs the frozen LUT shared by K3")
    geometry_dir = Path(geometry_dir)
    topology = read_json(geometry_dir / "topology.json")
    if topology["image"]["pixels_per_mm"] != registered["pixels_per_mm"]:
        raise ValueError("A2 requires the original physical v2 pixel grid")
    geometry = {"directory": geometry_dir, "topology": topology}
    return _SynchronizedStep2(models_dir, geometry, registered, device, lut_path)


def _atlas_labels(region_map, native_rect, local_rect, width, height):
    """Project native pixel labels onto a local canvas through its printable rectangle."""
    x0, y0, x1, y1 = native_rect
    left, top, right, bottom = local_rect
    x = np.floor(x0 + (np.arange(width) + 0.5 - left) * (x1 - x0) / (right - left)).astype(int)
    y = np.floor(y0 + (np.arange(height) + 0.5 - top) * (y1 - y0) / (bottom - top)).astype(int)
    native_height, native_width = region_map.shape
    inside = (y[:, None] >= 0) & (y[:, None] < native_height) & (x[None] >= 0) & (x[None] < native_width)
    nominal = region_map[y.clip(0, native_height - 1)[:, None], x.clip(0, native_width - 1)[None]]
    return np.where(inside, nominal, REGION_LABELS["Outside"])


def _ring_walls(topology, region_map, ring):
    """Reuse the original canvas alignment while assigning all former buffer rows to walls."""
    labels = np.empty((ring.height_px, ring.width_px), dtype=np.uint8)
    for face, bounds in ring.face_rects.items():
        x0, y0, x1, y1 = (index * LATENT_SCALE for index in bounds)
        part = _atlas_labels(region_map, topology["faces"][face]["rect"],
                             (0, y0, x1 - x0, y1), x1 - x0, ring.height_px)
        wall = np.where(np.isin(part, _FIXED_VALUES), part, REGION_LABELS["Outside"])
        wall[y0:y1] = _FREE
        labels[:, x0:x1] = wall
    return labels


def _cap_walls(topology, region_map, layout):
    """Assign fixed labels only where the cap canvas owns neither core nor frozen strips."""
    x0, y0, x1, y1 = (index * LATENT_SCALE for index in layout.center_rect)
    projected = _atlas_labels(region_map, topology["faces"][layout.face]["rect"],
                              (x0, y0, x1, y1), layout.width_px, layout.height_px)
    labels = np.where(np.isin(projected, _FIXED_VALUES), projected, _FREE).astype(np.uint8)
    fixed_ring = layout.known_mask.repeat(LATENT_SCALE, 0).repeat(LATENT_SCALE, 1)
    labels[fixed_ring] = _FREE
    labels[y0:y1, x0:x1] = _FREE
    return labels


def _reference(engine, brief, labels):
    center = LATENT_SCALE // 2
    latent_labels = labels[center::LATENT_SCALE, center::LATENT_SCALE]
    mask = torch.as_tensor(latent_labels != _FREE, dtype=torch.bool, device=engine.device)[None, None]
    if not bool(mask.any()):
        raise ValueError("A4 white-wall layout contains no fixed latent cells")
    rgb = np.full((*labels.shape, 3), 255, dtype=np.uint8)
    filled = np.isin(labels, (REGION_LABELS["Tuck"], REGION_LABELS["Dust"]))
    rgb[filled] = colors(brief)
    pixels = torch.as_tensor(rgb, device=engine.device).permute(2, 0, 1)[None].float().div_(255)
    stencil = {name: int(np.count_nonzero(latent_labels == REGION_LABELS[name])) for name in _FIXED}
    return engine.encode(pixels), mask, rgb, stencil


@contextmanager
def _wall_ddim(scheduler, clean, mask):
    """Clamp the existing cap SDEdit sample at its initial, intermediate and final states."""
    absent = object()
    names = ("add_noise", "step")
    previous = {name: vars(scheduler).get(name, absent) for name in names}
    add_noise, step = scheduler.add_noise, scheduler.step
    noise = None
    next_index = None
    times = None
    evidence = {"clamped_steps": 0}

    def clamp(latent, timestep):
        wall = clean if timestep is None else add_noise(clean, noise, timestep.reshape(1))
        return torch.where(mask, wall, latent)

    def add_cap_noise(initial, sample_noise, timestep):
        nonlocal noise, next_index, times
        if noise is not None or initial.shape != clean.shape or sample_noise.shape != clean.shape:
            raise ValueError("A4 expects the single registered K3 SDEdit noise draw")
        noise = sample_noise
        times = scheduler.timesteps.detach().cpu().tolist()
        next_index = times.index(int(timestep.item()))
        evidence["first_timestep"] = times[next_index]
        return clamp(add_noise(initial, sample_noise, timestep), timestep)

    def advance(epsilon, timestep, latent, *args, **kwargs):
        nonlocal next_index
        if next_index is None or next_index >= len(times) or int(timestep) != times[next_index]:
            raise ValueError("A4 white walls require the original ordered K3 DDIM suffix")
        result = step(epsilon, timestep, latent, *args, **kwargs)
        if not isinstance(result, tuple) or not result:
            raise TypeError("A4 expects a native DDIM step returning a sample tuple")
        next_index += 1
        evidence["clamped_steps"] += 1
        next_timestep = scheduler.timesteps[next_index] if next_index < len(times) else None
        return (clamp(result[0], next_timestep), *result[1:])

    scheduler.add_noise = add_cap_noise
    scheduler.step = advance
    try:
        yield evidence
        if times is None or next_index != len(times):
            raise ValueError("A4 did not apply the white-wall mask through the final cap DDIM step")
    finally:
        for name, original in previous.items():
            if original is absent:
                delattr(scheduler, name)
            else:
                setattr(scheduler, name, original)


class Step2RingMixin:
    """Keep the K3 engine and install one registered ring ablation."""

    last_ring_ablation = None
    _wall_brief = None

    @property
    def _step2_ring_method(self):
        return self.config.get("step2_ring_method", "full")

    def _ring_layout(self, size):
        ring, routing, caps = super()._ring_layout(size)
        if self._step2_ring_method == "a4":
            ring = replace(ring, buffer_mm=(0.0, 0.0))
        return ring, routing, caps

    def prepare_ring(self, brief, seed, ring_size=(1280, 1024)):
        self._wall_brief = brief if self._step2_ring_method == "a4" else None
        try:
            return super().prepare_ring(brief, seed, ring_size=ring_size)
        finally:
            self._wall_brief = None

    def _prepare_ring(self, contexts, pooled, generator, size):
        method = self._step2_ring_method
        if method not in ("full", *RING_ABLATIONS):
            raise ValueError(f"Unregistered sequential ring mode {method!r}")
        self.last_ring_ablation = {
            "ring_method": method, "horizontal_circular_conv": method != "a1",
            "regional_cross_attention": method != "a3",
            "projection_strength": float(self.config["projection_strength"]),
        }
        if method in ("full", "a5"):
            if method == "a5" and self.config["projection_strength"] != 0.0:
                raise ValueError("A5 must disable the whole-generation LUT projection")
            return super()._prepare_ring(contexts, pooled, generator, size)

        if self._controlnet is not None:
            self._controlnet.to("cpu")
        ring, routing, caps = self._ring_layout(size)
        unet, vae = self.pipe.unet, self.pipe.vae
        codec = full_vae_canvas(vae) if method == "a1" else circular_ring_codec(unet, vae)
        context = nullcontext() if method == "a3" else region_attention((unet,), routing, contexts)
        # Use the existing F token sequence on every ring pixel. The shared pooled SDXL condition stays fixed.
        tokens = contexts[1] if method == "a3" else contexts[0]
        size = (ring.width_px, ring.height_px)
        with codec:
            if method == "a4":
                with context:
                    frozen, labels, wall_rgb = self._denoise_walled_ring(ring, generator, tokens, pooled)
                rendered = np.array(self._rgb(frozen))
                rendered[labels != _FREE] = wall_rgb[labels != _FREE]
                image = Image.fromarray(rendered)
            else:
                with context:
                    frozen = self._denoise(size, generator, tokens, pooled)
                image = self._rgb(frozen)
        return ring, caps, None, frozen, image

    def _denoise_walled_ring(self, ring, generator, tokens, pooled):
        labels = _ring_walls(self.topology, self.region_map, ring)
        clean, mask, rgb, counts = _reference(self, self._wall_brief, labels)
        schedule = self.pipe.scheduler
        schedule.set_timesteps(self.config["steps"], device=self.device)
        noise = torch.randn((1, 4, *ring.latent_shape), device=self.device, dtype=self.dtype, generator=generator)
        latent, proof = denoise_blended(
            self, noise * schedule.init_noise_sigma, schedule.timesteps, tokens, pooled,
            size=(ring.width_px, ring.height_px), known_clean=clean, noise=noise, known_mask=mask, feather_last=0,
        )
        frozen = blended_patch(latent, clean, noise, mask, schedule, None)
        center = LATENT_SCALE // 2
        body = labels[center::LATENT_SCALE, center::LATENT_SCALE]
        y0, y1 = ring.body_rows
        if np.any(body[y0:y1] != _FREE) or np.any(body[:y0] == _FREE) or np.any(body[y1:] == _FREE):
            raise ValueError("A4 must fix the entire former buffer and leave every body cell free")
        self.last_ring_ablation.update(
            free_buffer_mm=list(ring.buffer_mm), free_buffer_cells=0,
            canvas_size_px=[ring.width_px, ring.height_px],
            fixed_padding_rows=[y0, ring.latent_shape[0] - y1],
            wall_latent_counts=counts, steps_with_walls=proof["executed_steps"],
        )
        return frozen, labels, rgb

    def generate_caps(self, brief, prepared, candidate):
        self._wall_brief = brief if self._step2_ring_method == "a4" else None
        try:
            return super().generate_caps(brief, prepared, candidate)
        finally:
            self._wall_brief = None

    def _candidate_cap(self, layout, prepared, generator, network, text, pooled, routing, candidate):
        args = layout, prepared, generator, network, text, pooled, routing, candidate
        if self._step2_ring_method != "a4":
            return super()._candidate_cap(*args)
        labels = _cap_walls(self.topology, self.region_map, layout)
        with full_vae_canvas(self.pipe.vae):
            clean, mask, _, counts = _reference(self, self._wall_brief, labels)
        with _wall_ddim(self.pipe.scheduler, clean, mask) as evidence:
            cap, proof = super()._candidate_cap(*args)
        if evidence["clamped_steps"] != proof["executed_steps"]:
            raise ValueError("A4 must clamp every executed inpainting step")
        proof["white_wall"] = {**evidence, "wall_latent_counts": counts, "frozen_neighbor_cells_overwritten": 0}
        return cap, proof
