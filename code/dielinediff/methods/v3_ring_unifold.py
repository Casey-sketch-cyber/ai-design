"""Face-local UniFold updates and a read-only RGB ring sensor."""

from dataclasses import dataclass

import numpy as np
import torch
from torch.nn import functional as F

from .v3_geometry import LATENT_SCALE, SIDES, _native_fold, _neighbors
from .v3_joint_cap_guidance import LOCAL_STD_RADIUS_MM, _box_mean


GUIDE_STEPS = tuple(range(8, 25, 2))
SENSOR_STEPS = (16, 21, 25)
CREASE_MM = 3.0
PEAK_TRIGGER = 1.10
_VALLEY_GAMMAS = (0.25, 0.35, 0.50)
_PEAK_GAMMAS = (0.0, 0.20, 0.30)
_EPS = 1e-6


def _adjacent(values, axis):
    length = values.shape[axis] - 1
    return values.narrow(axis, 0, length), values.narrow(axis, 1, length)


def _cell_neighbors(links, axis):
    if axis == -1:
        return F.pad(links, (1, 0, 0, 0)), F.pad(links, (0, 1, 0, 0))
    return F.pad(links, (0, 0, 1, 0)), F.pad(links, (0, 0, 0, 1))


@dataclass(frozen=True)
class _Support:
    cells: torch.Tensor
    links: torch.Tensor
    axis: int
    spacing: float
    n_links: int

    def gradient(self, image):
        before, after = _adjacent(image, self.axis)
        return torch.where(self.links, (after - before) / self.spacing, 0.0)


@dataclass(frozen=True)
class _Direction:
    support: _Support
    moments_count: torch.Tensor
    radii: tuple


@dataclass(frozen=True)
class _Fold:
    name: str
    edge: str
    band: _Support
    edit: torch.Tensor


@dataclass(frozen=True)
class _Face:
    rect: tuple
    directions: dict
    folds: tuple


def _support(cells, axis, spacing, device):
    before, after = _adjacent(torch.as_tensor(cells, dtype=torch.bool), axis)
    links = before & after
    count = int(links.sum())
    if not count:
        raise ValueError("UniFold support contains no wholly contained tangent pair")
    return _Support(torch.as_tensor(cells, dtype=torch.bool, device=device)[None, None],
                    links.to(device=device)[None, None], axis, spacing, count)


def _native_edges(topology):
    rectangles = {face: tuple(item["rect"]) for face, item in topology["faces"].items()}
    sides = {face: [] for face in SIDES}
    for (face, edge), (neighbor, neighbor_edge, reverse) in _neighbors(topology).items():
        if face in sides and _native_fold(rectangles[face], edge, rectangles[neighbor], neighbor_edge, reverse):
            sides[face].append(("-".join(sorted((face, neighbor))), edge))
    if sum(map(len, sides.values())) != 8 or any(not edges for edges in sides.values()):
        raise ValueError("UniFold needs all eight ring sides of the physically native folds")
    return sides


def _domains(topology, ring, device, *, scale=1):
    """Use cell centers and physical edge distances in the same registered ring geometry."""
    dimensions = topology["box_mm"]
    domains = {}
    for face, edges in _native_edges(topology).items():
        left, top, right, bottom = (int(value) * scale for value in ring.face_rects[face])
        columns, rows = right - left, bottom - top
        width = float(dimensions["width" if face in ("L", "R") else "length"])
        height = float(dimensions["height"])
        dy, dx = height / rows, width / columns
        y = (np.arange(rows) + 0.5) * dy
        x = (np.arange(columns) + 0.5) * dx
        distances = {"left": x[None, :], "right": width - x[None, :],
                     "top": y[:, None], "bottom": height - y[:, None]}
        quiet = np.zeros((rows, columns), dtype=bool)
        if face == "B":
            quiet = ((y[:, None] >= 0.10 * height) & (y[:, None] <= 0.90 * height)
                     & (x[None, :] >= 0.20 * width) & (x[None, :] <= 0.80 * width))
        bands = {edge: np.broadcast_to(distances[edge] <= CREASE_MM, quiet.shape) & ~quiet
                 for _, edge in edges}
        occupancy = np.sum(tuple(bands.values()), axis=0)
        inside = (occupancy == 0) & ~quiet

        def tangent(edge):
            return -2 if edge in ("left", "right") else -1

        spacings = {-2: dy, -1: dx}
        folds = tuple(_Fold(
            name, edge, _support(bands[edge], tangent(edge), spacings[tangent(edge)], device),
            torch.as_tensor(bands[edge] & (occupancy == 1), device=device)[None, None],
        ) for name, edge in edges)
        directions = {}
        radii = (max(1, round(LOCAL_STD_RADIUS_MM / dy)), max(1, round(LOCAL_STD_RADIUS_MM / dx)))
        for axis in sorted({fold.band.axis for fold in folds}):
            support = _support(inside, axis, spacings[axis], device)
            count = None
            if scale == 1:
                before, after = _cell_neighbors(support.links.float(), axis)
                count = _box_mean(before + after, *radii).clamp_min(_EPS)
            directions[axis] = _Direction(support, count, radii)
        domains[face] = _Face((left, top, right, bottom), directions, folds)
    return domains


def _rms(gradient, support):
    return (gradient.square().sum(dim=(-2, -1), keepdim=True) / support.n_links).sqrt()


def _local_rms(gradient, direction):
    before, after = _cell_neighbors(gradient.square(), direction.support.axis)
    return (_box_mean(before + after, *direction.radii) / direction.moments_count).sqrt()


def _detail(gradient, support):
    before, after = _cell_neighbors(gradient, support.axis)
    count_before, count_after = _cell_neighbors(support.links.float(), support.axis)
    return (before - after) * support.spacing / (count_before + count_after).clamp_min(1)


def _interior(image, direction):
    gradient = direction.support.gradient(image)
    local = _local_rms(gradient, direction)
    mask = direction.support.cells
    density = (local * mask).sum(dim=(-2, -1), keepdim=True) / mask.sum()
    return gradient, local, density, _rms(gradient, direction.support)


def _balance(delta):
    """Preserve channel means by scaling down the larger of the signed masses."""
    positive, negative = delta.clamp_min(0), (-delta).clamp_min(0)
    pos_total = positive.sum(dim=(-2, -1), keepdim=True)
    neg_total = negative.sum(dim=(-2, -1), keepdim=True)
    common = torch.minimum(pos_total, neg_total)
    tiny = torch.finfo(delta.dtype).tiny
    return positive * (common / pos_total.clamp_min(tiny)) - negative * (common / neg_total.clamp_min(tiny))


def _candidate(clean, epsilon, delta, eps_scale):
    guided = torch.where(delta != 0, (epsilon.float() - eps_scale * delta).to(epsilon.dtype), epsilon)
    effective = clean + (epsilon.float() - guided.float()) / eps_scale
    return guided, effective


def _tile(image, rect):
    left, top, right, bottom = rect
    return image[..., top:bottom, left:right]


def _as_data(value):
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().tolist()
    if isinstance(value, dict):
        return {key: _as_data(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_as_data(item) for item in value]
    return value


class UniFoldGuidance:
    """Bound directional clean-latent updates before the original LUT and DDIM step."""

    def __init__(self, engine, ring, *, gamma_valley=0.35, gamma_peak=0.30, sensor=False):
        if gamma_valley not in _VALLEY_GAMMAS or gamma_peak not in _PEAK_GAMMAS:
            raise ValueError("Use one of the registered UniFold strength pairs")
        scheduler = engine.pipe.scheduler
        if scheduler.config.prediction_type != "epsilon":
            raise ValueError("UniFold requires epsilon prediction")
        self.alphas = scheduler.alphas_cumprod.to(device=engine.device, dtype=torch.float32)
        self.shape = tuple(ring.latent_shape)
        self.domains = _domains(engine.topology, ring, engine.device)
        self.rgb_domains = _domains(engine.topology, ring, engine.device, scale=LATENT_SCALE) if sensor else None
        self.decode = engine.decode if sensor else None
        self.gamma_valley, self.gamma_peak = gamma_valley, gamma_peak
        self.valley_weight, self.peak_weight = {}, {}
        self.trace, self.sensor_trace = [], []

    def _valley(self, face, domain, clean, epsilon, eps_scale, interior, edge_energy):
        proposals, active = [], {}
        for axis, direction in domain.directions.items():
            gradient, local, density, _ = interior[axis]
            mask = direction.support.cells & (local > _EPS) & (local < density)
            gain = self.gamma_valley * self.valley_weight.get((face, axis), 1.0)
            gain = gain * (1 - local / density.clamp_min(_EPS)).clamp(0, 1)
            proposal = torch.where(mask, gain * _detail(gradient, direction.support), 0.0)
            proposals.append(_balance(proposal))
            active[axis] = mask
        delta = torch.stack(proposals).mean(dim=0)

        # Triangle-inequality bounds prevent local overshoot and retain an already
        # compliant crease/reference ratio if the interior reference rises.
        scale = torch.ones_like(eps_scale * next(iter(interior.values()))[2])
        for axis, direction in domain.directions.items():
            _, local, density, reference = interior[axis]
            gradient = direction.support.gradient(delta)
            local_delta = _local_rms(gradient, direction)
            local_limit = (density - local).clamp_min(0) / local_delta.clamp_min(_EPS)
            bound = torch.where(active[axis] & (local_delta > 0), local_limit, 1.0).amin(
                dim=(-2, -1), keepdim=True,
            )
            scale = torch.minimum(scale, bound)
            reference_delta = _rms(gradient, direction.support)
            for fold in domain.folds:
                if fold.band.axis == axis:
                    energy = edge_energy[fold.edge]
                    ratio_limit = (energy - reference).clamp_min(0) / reference_delta.clamp_min(_EPS)
                    scale = torch.minimum(scale, torch.where((energy >= reference) & (reference_delta > 0),
                                                            ratio_limit, 1.0))
        delta = delta * scale.clamp(0, 1)
        candidate, effective = _candidate(clean, epsilon, delta, eps_scale)

        # The fp16 conversion is part of what the sampler actually receives.
        accept = torch.ones_like(scale, dtype=torch.bool)
        proposed = {axis: _interior(effective, direction) for axis, direction in domain.directions.items()}
        for axis, (_, after_local, _, after_reference) in proposed.items():
            _, _, density, reference = interior[axis]
            accept &= ~(active[axis] & (after_local > density)).any(dim=(-2, -1), keepdim=True)
            for fold in domain.folds:
                if fold.band.axis == axis:
                    energy = edge_energy[fold.edge]
                    accept &= (energy < reference) | (after_reference <= energy)
        after = {axis: (torch.where(accept, proposed[axis][2], values[2]),
                        torch.where(accept, proposed[axis][3], values[3]))
                 for axis, values in interior.items()}
        return torch.where(accept, candidate, epsilon), torch.where(accept, effective, clean), \
            torch.where(accept, delta, 0.0), after

    def _update_face(self, face, domain, clean, epsilon, eps_scale):
        interior = {axis: _interior(clean, direction) for axis, direction in domain.directions.items()}
        edges = {fold.edge: _rms(fold.band.gradient(clean), fold.band) for fold in domain.folds}
        guided, effective, total, after = self._valley(face, domain, clean, epsilon, eps_scale, interior, edges)
        proof = {}
        for fold in domain.folds:
            axis = fold.band.axis
            _, _, density, reference = interior[axis]
            density_after, reference_after = after[axis]
            energy = edges[fold.edge]
            floor = torch.maximum(torch.maximum(density, density_after), torch.maximum(reference, reference_after))
            trigger = (energy > PEAK_TRIGGER * density) & (energy > PEAK_TRIGGER * reference) & (energy > floor)
            observed = energy
            if self.gamma_peak:
                gradient = fold.band.gradient(effective)
                gain = self.gamma_peak * self.peak_weight.get((face, fold.edge), 1.0)
                gain = gain * (1 - floor / energy.clamp_min(_EPS)).clamp(0, 1)
                delta = _balance(torch.where(trigger & fold.edit, -gain * _detail(gradient, fold.band), 0.0))
                change = _rms(fold.band.gradient(delta), fold.band)
                bound = (energy - floor).clamp_min(0) / change.clamp_min(_EPS)
                delta = delta * torch.where(change > 0, bound.clamp(0, 1), 0.0)
                candidate, next_clean = _candidate(effective, guided, delta, eps_scale)
                measured = _rms(fold.band.gradient(next_clean), fold.band)
                accept = trigger & (measured >= floor) & (measured < energy)
                guided = torch.where(accept, candidate, guided)
                effective = torch.where(accept, next_clean, effective)
                total = total + torch.where(accept, delta, 0.0)
                observed = torch.where(accept, measured, energy)
            proof[fold.name] = {
                "edge": fold.edge, "direction": "x" if axis == -1 else "y",
                "crease_rms_before": energy.flatten(), "crease_rms_after": observed.flatten(),
                "interior_local_density_before": density.flatten(),
                "interior_reference_rms_before": reference.flatten(),
                "interior_reference_rms_after": reference_after.flatten(),
                "peak_floor": floor.flatten(),
            }
        proof["updated_elements"] = (guided != epsilon).sum()
        proof["max_abs_mean_clean_delta_before_cast"] = total.mean(dim=(-2, -1)).abs().max()
        proof["max_abs_mean_clean_delta_effective"] = (effective - clean).mean(dim=(-2, -1)).abs().max()
        return guided, proof

    def _sense(self, step, clean):
        rgb = self.decode(clean.detach().to(dtype=torch.float16))
        expected = tuple(size * LATENT_SCALE for size in self.shape)
        if rgb.ndim != 4 or rgb.shape[1] != 3 or tuple(rgb.shape[-2:]) != expected or not torch.isfinite(rgb).all():
            raise ValueError("C5 needs one finite native RGB ring decode at the registered resolution")
        measurements = {}
        for face, domain in self.rgb_domains.items():
            tile = _tile(rgb.float(), domain.rect)
            observations = {}
            valley = {axis: [] for axis in domain.directions}
            interior = {}
            for axis, direction in domain.directions.items():
                support = direction.support
                interior[axis] = _rms(support.gradient(tile), support).square().mean(dim=1, keepdim=True)
            for fold in domain.folds:
                axis = fold.band.axis
                energy = _rms(fold.band.gradient(tile), fold.band).square().mean(dim=1, keepdim=True)
                base = interior[axis]
                normalizer = torch.maximum(energy, base).clamp_min(torch.finfo(energy.dtype).tiny)
                peak_weight = ((energy - base) / normalizer).clamp(0, 1)
                valley_weight = (torch.minimum(energy, base) / normalizer).clamp(0, 1)
                self.peak_weight[face, fold.edge] = peak_weight
                valley[axis].append(valley_weight)
                observations[fold.name] = {
                    "crease_energy_rgb": energy.flatten(), "interior_energy_rgb": base.flatten(),
                    "peak_multiplier": peak_weight.flatten(), "valley_multiplier": valley_weight.flatten(),
                }
            for axis, weights in valley.items():
                self.valley_weight[face, axis] = torch.stack(weights).mean(dim=0)
            measurements[face] = observations
        self.sensor_trace.append({"step": step, "faces": measurements})

    @torch.no_grad()
    def __call__(self, index, timestep, latent, epsilon):
        step = index + 1
        sense = self.decode is not None and step in SENSOR_STEPS
        if step not in GUIDE_STEPS and not sense:
            return epsilon
        if latent.ndim != 4 or latent.shape != epsilon.shape or tuple(latent.shape[-2:]) != self.shape:
            raise ValueError("UniFold expects aligned ring latent and epsilon")
        alpha = self.alphas.index_select(0, torch.as_tensor(timestep, device=latent.device, dtype=torch.long).reshape(1))[0]
        a, noise = alpha.sqrt(), (1 - alpha).sqrt()
        clean = (latent.float() - noise * epsilon.float()) / a
        guided = epsilon
        if step in GUIDE_STEPS:
            guided = epsilon.clone()
            proof = {}
            for face, domain in self.domains.items():
                section, record = self._update_face(face, domain, _tile(clean, domain.rect),
                                                    _tile(epsilon, domain.rect), a / noise.clamp_min(_EPS))
                _tile(guided, domain.rect).copy_(section)
                proof[face] = record
            self.trace.append({"step": step, "faces": proof})
        if sense:
            # The newly observed gains are only consumed by subsequent sampler steps.
            self._sense(step, clean)
        return guided

    def evidence(self):
        return _as_data({
            "step_index_origin": 1, "guide_steps": list(GUIDE_STEPS),
            "executed_steps": [step["step"] for step in self.trace],
            "gamma_valley": self.gamma_valley, "gamma_peak": self.gamma_peak,
            "crease_width_mm": CREASE_MM, "peak_trigger_ratio": PEAK_TRIGGER,
            "interior": "all physical points farther than 3 mm from native folds, excluding B_center",
            "detail": "one-sided, wholly in-support physical tangent differences",
            "interior_density": "mean local tangent RMS",
            "interior_reference": "global tangent RMS on the same complete patterned support",
            "peak_edited_corners": False,
            "steps": self.trace, "sensor_steps": self.sensor_trace,
        })
