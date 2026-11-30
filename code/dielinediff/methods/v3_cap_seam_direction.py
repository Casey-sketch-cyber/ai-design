"""Directional clean-latent cap guidance for the two fixed Task 32 candidates."""

import torch

from .v3_capfix_geometry import _span, _strip
from .v3_geometry import EDGES
from .v3_joint_cap_guidance import HIGHPASS_RADIUS_MM, LOCAL_STD_RADIUS_MM, _box_mean, cap_interior


NEAR_MM = (0.0, 6.0)
FAR_MM = (9.0, 12.0)
ROLL_IN_MM = (3.0, 7.0)
DISTANCE_OFFSET_MM = 3.0
FIRST_STEP, LAST_STEP, STRIDE = 6, 22, 2
GAMMA = 0.40


def cap_edge_distances(layout, box_mm, device):
    """Return core cell-center distances in EDGES order and the (dy, dx) cell size."""
    x0, y0, x1, y1 = layout.center_rect
    height, width = y1 - y0, x1 - x0
    dy, dx = float(box_mm["width"]) / height, float(box_mm["length"]) / width
    x = (torch.arange(width, dtype=torch.float32, device=device) + 0.5) * dx
    y = (torch.arange(height, dtype=torch.float32, device=device) + 0.5) * dy
    top = y[:, None].expand(height, width)
    left = x[None, :].expand(height, width)
    return torch.stack((top, left.flip(-1), top.flip(-2), left)), (dy, dx)


def raised_cosine(distance):
    """Keep a zero update through 3 mm and reach full strength at 7 mm."""
    start, stop = ROLL_IN_MM
    fraction = ((distance - start) / (stop - start)).clamp(0, 1)
    return 0.5 - 0.5 * torch.cos(torch.pi * fraction)


def _radius(mm, cell_mm):
    return tuple(max(1, round(mm / axis)) for axis in cell_mm)


def _details(clean, radius):
    ry, rx = radius
    return torch.cat((clean - _box_mean(clean, 0, rx), clean - _box_mean(clean, ry, 0)), dim=1)


def _band_values(detail, normal_mm, depth, band, axis):
    centers = (torch.arange(depth, dtype=torch.float32, device=detail.device) + 0.5) * normal_mm
    indices = ((centers >= band[0]) & (centers < band[1])).nonzero().flatten()
    if not indices.numel():
        raise ValueError(f"Registered cap band {band} mm has no latent cells")
    values = detail.index_select(axis, indices).flatten(-2)
    return values.std(dim=-1, unbiased=False), int(indices.numel())


def _edge_statistics(frozen, layout, cell_mm, highpass_radius):
    """Filter each known strip separately in its registered cap-canvas orientation."""
    known = torch.as_tensor(layout.known_mask, device=frozen.device, dtype=torch.bool)
    near, far, cells = [], [], {}
    band = layout.band * layout.scale
    for edge in EDGES:
        span = _span(layout.center_rect, edge)
        yy, xx = _strip(layout.center_rect, edge, span, band, layout.bleed_cells[edge])
        yy = torch.as_tensor(yy, device=frozen.device)
        xx = torch.as_tensor(xx, device=frozen.device)
        if not bool(known[yy, xx].all()):
            raise ValueError(f"The cap reference strip {edge} includes an unfrozen cell")
        strip = frozen[..., yy, xx]
        horizontal = edge in ("top", "bottom")
        if not horizontal:
            strip = strip.transpose(-2, -1)
        axis = -2 if horizontal else -1
        normal_mm = cell_mm[0 if horizontal else 1]
        highpass = _details(strip, highpass_radius)
        near_std, near_depths = _band_values(highpass, normal_mm, band, NEAR_MM, axis)
        far_std, far_depths = _band_values(highpass, normal_mm, band, FAR_MM, axis)
        near.append(near_std)
        far.append(far_std)
        cells[edge] = {"near_cells": near_depths * span, "far_cells": far_depths * span}
    return torch.stack(near), torch.stack(far), cells


def _update(clean, core, target, ramp, *, gamma, highpass_radius, local_radius):
    detail = _details(clean, highpass_radius)
    mean, second = _box_mean(torch.cat((detail, detail.square()), dim=1), *local_radius).chunk(2, dim=1)
    mean, second = mean[core], second[core]
    sigma = (second - mean.square()).clamp_min(0).sqrt()
    active = (ramp > 0) & (sigma > 0) & (sigma < target)
    amplitude = gamma * (target - sigma).clamp_min(0)
    proposed = amplitude * (detail[core] - mean) / sigma.clamp_min(1e-6)

    # Weight the centering by the ramp so it stays smooth at the protected boundary.
    weights = torch.where(active, ramp, 0.0)
    weighted = torch.where(active, weights * proposed, 0.0)
    residual_mean = weighted.sum(dim=(-2, -1), keepdim=True) / weights.sum(
        dim=(-2, -1), keepdim=True
    ).clamp_min(1e-12)
    delta_x, delta_y = (weighted - weights * residual_mean).chunk(2, dim=1)
    active_x, active_y = active.chunk(2, dim=1)
    return 0.5 * (delta_x + delta_y), active_x | active_y


class DirectionalTextureGuidance:
    """Use a four-edge reference in the original DDIM epsilon hook."""

    def __init__(self, engine, layout, frozen_ring, gamma, settings, *, editable_mask=None):
        schedule = (settings["first_step"], settings["last_step"], settings["stride"])
        if (float(gamma) != GAMMA or schedule != (FIRST_STEP, LAST_STEP, STRIDE)
                or settings["protected_mm"] != ROLL_IN_MM[0]
                or tuple(settings["reference_mm"]) != FAR_MM):
            raise ValueError("Task 32 directional texture guidance uses the frozen schedule and bands")
        scheduler = engine.pipe.scheduler
        if scheduler.config.prediction_type != "epsilon":
            raise ValueError("Directional texture guidance expects epsilon prediction")

        box_mm = engine.topology["box_mm"]
        x0, y0, x1, y1 = layout.center_rect
        self.core = (..., slice(y0, y1), slice(x0, x1))
        self.shape = tuple(layout.latent_shape)
        support, _ = cap_interior(layout, box_mm, ROLL_IN_MM[0], editable_mask)
        distances, cell_mm = cap_edge_distances(layout, box_mm, engine.device)
        nearest = distances.amin(dim=0)
        self.ramp = (raised_cosine(nearest) * torch.as_tensor(support[y0:y1, x0:x1], device=engine.device))[None, None]
        self.editable_cells = int(support.sum())
        self.highpass = _radius(HIGHPASS_RADIUS_MM, cell_mm)
        self.local = _radius(LOCAL_STD_RADIUS_MM, cell_mm)
        self.alphas = scheduler.alphas_cumprod.to(device=engine.device, dtype=torch.float32)
        self.trace = []

        frozen = layout.read_frozen_ring(frozen_ring.detach().to(device=engine.device, dtype=torch.float32))
        if frozen.ndim != 4 or tuple(frozen.shape[-2:]) != self.shape:
            raise ValueError("Expected a batch of aligned frozen cap latents")
        near, far, self.band_cells = _edge_statistics(frozen, layout, cell_mm, self.highpass)
        self.near, self.far = near, far
        self.edge_targets = torch.minimum(near, far)
        weights = (distances + DISTANCE_OFFSET_MM).square().reciprocal()
        weights /= weights.sum(dim=0, keepdim=True)
        self.target = torch.einsum("enc,ehw->nchw", self.edge_targets, weights)

    def __call__(self, index, timestep, latent, epsilon):
        if not (FIRST_STEP <= index <= LAST_STEP and (index - FIRST_STEP) % STRIDE == 0):
            return epsilon
        if latent.shape != epsilon.shape or tuple(latent.shape[-2:]) != self.shape:
            raise ValueError("The denoised latent and the registered cap canvas must align")
        alpha = self.alphas.index_select(0, timestep.to(device=latent.device).reshape(1))[0]
        a, sigma = alpha.sqrt(), (1 - alpha).sqrt()
        clean = (latent.float() - sigma * epsilon.float()) / a
        change, active = _update(
            clean, self.core, self.target, self.ramp, gamma=GAMMA,
            highpass_radius=self.highpass, local_radius=self.local,
        )
        drift = change.mean(dim=(-2, -1)).abs().max()
        self.trace.append((index, active.sum(), drift))
        core_epsilon = epsilon[self.core]
        modified = (core_epsilon.float() - (a / sigma.clamp_min(1e-6)) * change).to(dtype=epsilon.dtype)
        result = epsilon.clone()
        result[self.core] = torch.where(active, modified, core_epsilon)
        return result

    def evidence(self):
        edge_proofs = {}
        for index, edge in enumerate(EDGES):
            entry = dict(self.band_cells[edge])
            for label, values in (("near_std", self.near), ("far_std", self.far), ("target_std", self.edge_targets)):
                dx, dy = values[index].chunk(2, dim=-1)
                entry[label] = {"x": dx.tolist(), "y": dy.tolist()}
            edge_proofs[edge] = entry
        return {
            "mode": "directional_edge_local", "gamma": GAMMA, "protected_mm": ROLL_IN_MM[0],
            "ramp_mm": list(ROLL_IN_MM), "near_mm": list(NEAR_MM), "reference_mm": list(FAR_MM),
            "distance_offset_mm": DISTANCE_OFFSET_MM, "distance_power": -2,
            "highpass_radius_mm": HIGHPASS_RADIUS_MM, "local_std_radius_mm": LOCAL_STD_RADIUS_MM,
            "highpass_radius_latents": list(self.highpass), "local_std_radius_latents": list(self.local),
            "eligible_latent_cells": self.editable_cells, "edge_latent_std": edge_proofs,
            "executed_steps": [index for index, _, _ in self.trace],
            "updated_channels_or_cells": [int(count) for _, count, _ in self.trace],
            "max_abs_guarded_mean_change_float32": max((float(drift) for _, _, drift in self.trace), default=0.0),
            "mean_preservation": "per_direction_and_channel",
        }


def directional_texture_guidance(engine, layout, frozen_ring, gamma, settings, *, editable_mask=None):
    return DirectionalTextureGuidance(engine, layout, frozen_ring, gamma, settings, editable_mask=editable_mask)
