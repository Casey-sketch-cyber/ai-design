"""Task 45's directional, redline-audited UniFold clean-latent update."""

from dataclasses import dataclass

import numpy as np
import torch

from .v3_joint_cap_guidance import _box_mean
from .v3_ring_unifold import (
    CREASE_MM,
    GUIDE_STEPS,
    PEAK_TRIGGER,
    _Support,
    _as_data,
    _candidate,
    _cell_neighbors,
    _native_edges,
    _rms,
    _support,
    _tile,
)


VALLEY_GAMMAS = (0.25, 0.35, 0.50)
PEAK_GAMMAS = (0.0, 0.20, 0.30)
REFERENCE_MM = (9.0, 12.0)
HIGHPASS_RADIUS = 1
LOCAL_RADIUS = 2
_EPS = 1e-6


def box_mean_1d(values, radius, axis):
    """Apply a replicated box filter along the tangent alone."""
    if axis not in (-2, -1):
        raise ValueError("UniFold tangents must be along one spatial dimension")
    return _box_mean(values, radius if axis == -2 else 0, radius if axis == -1 else 0)


def tangent_highpass_sigma(values, axis, *, highpass_radius=HIGHPASS_RADIUS, local_radius=LOCAL_RADIUS):
    """Return high-pass residual, local mean and local standard deviation."""
    highpass = values - box_mean_1d(values, highpass_radius, axis)
    mean = box_mean_1d(highpass, local_radius, axis)
    second_moment = box_mean_1d(highpass.square(), local_radius, axis)
    return highpass, mean, (second_moment - mean.square()).clamp_min(0).sqrt()


def _median(values, indices):
    return values.flatten(-2).index_select(-1, indices).median(dim=-1).values[..., None, None]


def _indices(mask, device):
    return torch.as_tensor(np.flatnonzero(mask), dtype=torch.long, device=device)


@dataclass(frozen=True)
class _Fold:
    name: str
    edge: str
    band: _Support
    edit: torch.Tensor
    reference: _Support
    partition: torch.Tensor
    band_indices: torch.Tensor
    local_difference_count: torch.Tensor


@dataclass(frozen=True)
class _Direction:
    support: _Support
    inside_indices: torch.Tensor
    folds: tuple[_Fold, ...]


@dataclass(frozen=True)
class _Face:
    rect: tuple[int, int, int, int]
    directions: tuple[_Direction, ...]


def _axis(edge):
    return -2 if edge in ("left", "right") else -1


def _mask(values, device):
    return torch.as_tensor(values, dtype=torch.bool, device=device)[None, None]


def _domains(topology, ring, device):
    """Register valley partitions, crease bands and reference strips by cell center."""
    dimensions = topology["box_mm"]
    domains = {}
    for face, edges in _native_edges(topology).items():
        left, top, right, bottom = map(int, ring.face_rects[face])
        height = float(dimensions["height"])
        width = float(dimensions["width" if face in ("L", "R") else "length"])
        rows, columns = bottom - top, right - left
        dy, dx = height / rows, width / columns
        y, x = (np.arange(rows) + 0.5) * dy, (np.arange(columns) + 0.5) * dx
        distances = {
            "left": x[None, :], "right": width - x[None, :],
            "top": y[:, None], "bottom": height - y[:, None],
        }
        quiet = np.zeros((rows, columns), dtype=bool)
        if face == "B":
            quiet = ((y[:, None] >= 0.10 * height) & (y[:, None] <= 0.90 * height)
                     & (x[None, :] >= 0.20 * width) & (x[None, :] <= 0.80 * width))
        bands = {edge: (distances[edge] <= CREASE_MM) & ~quiet for _, edge in edges}
        occupancy = np.sum(tuple(bands.values()), axis=0)
        inside = (occupancy == 0) & ~quiet
        inside_indices = _indices(inside, device)
        directions = []
        for axis in sorted({_axis(edge) for _, edge in edges}):
            spacing = dy if axis == -2 else dx
            parallel = [(name, edge) for name, edge in edges if _axis(edge) == axis]
            if len(parallel) == 2:
                left_side = distances["left"] <= distances["right"]
                partitions = {"left": inside & left_side, "right": inside & ~left_side}
                if {edge for _, edge in parallel} != set(partitions):
                    raise ValueError("UniFold expects two-fold partitions only along left/right edges")
            else:
                partitions = {edge: inside for _, edge in parallel}
            folds = []
            for name, edge in parallel:
                band = _support(bands[edge], axis, spacing, device)
                edit = _mask(bands[edge] & (occupancy == 1), device)
                depth = distances[edge]
                ref_cells = (depth >= REFERENCE_MM[0]) & (depth < REFERENCE_MM[1]) & ~quiet
                reference = _support(ref_cells, axis, spacing, device)
                before, after = _cell_neighbors(band.links.float(), axis)
                local_count = box_mean_1d(before + after, LOCAL_RADIUS, axis).clamp_min(_EPS)
                folds.append(_Fold(name, edge, band, edit, reference, _mask(partitions[edge], device),
                                   _indices(bands[edge], device), local_count))
            directions.append(_Direction(_support(inside, axis, spacing, device), inside_indices, tuple(folds)))
        domains[face] = _Face((left, top, right, bottom), tuple(directions))
    return domains


def _center_on_active(proposal, active):
    """Remove the channel mean only within the active part of one partition."""
    total = torch.where(active, proposal, 0.0).sum(dim=(-2, -1), keepdim=True)
    count = active.sum(dim=(-2, -1), keepdim=True).clamp_min(1)
    return torch.where(active, proposal - total / count, 0.0)


def _valley(image, direction, gamma):
    axis = direction.support.axis
    detail, mean, sigma = tangent_highpass_sigma(image, axis)
    interior_median = _median(sigma, direction.inside_indices)
    target = interior_median
    for fold in direction.folds:
        cap = torch.minimum(interior_median, _median(sigma, fold.band_indices))
        target = torch.where(fold.partition, cap, target)
    active = direction.support.cells & (sigma > _EPS) & (sigma < 0.90 * target)
    gap = (target - sigma).clamp_min(0)
    amplitude = torch.minimum(torch.minimum(gamma * gap, gap), sigma)
    proposal = amplitude * (detail - mean) / sigma.clamp_min(_EPS)
    delta = torch.zeros_like(image)
    for fold in direction.folds:
        delta += _center_on_active(proposal, active & fold.partition)
    return delta, active


def _local_difference_rms(gradient, fold):
    axis = fold.band.axis
    before, after = _cell_neighbors(gradient.square(), axis)
    moments = box_mean_1d(before + after, LOCAL_RADIUS, axis)
    return (moments / fold.local_difference_count).clamp_min(0).sqrt()


def _project_peak(proposal, gradient, energy, floor, band):
    """Project the proposed step onto the decreasing, floor-safe quadratic interval."""
    change = band.gradient(proposal)
    a = change.square().sum(dim=(-2, -1), keepdim=True) / band.n_links
    b = (gradient * change).sum(dim=(-2, -1), keepdim=True) / band.n_links
    c = energy.square()
    lower = (1.01 * floor).square()
    full = a + 2 * b + c
    disc = (b.square() - a * (c - lower).clamp_min(0)).clamp_min(0)
    root = (-b - disc.sqrt()) / a.clamp_min(1e-12)
    scale = torch.where((full >= lower) & (full < c), 1.0,
                        torch.where((b < 0) & (c > lower), root.clamp(0, 1), 0.0))
    return proposal * scale


def _peak(clean, epsilon, scale, valley, fold, floor, audit_floor, gamma):
    band = fold.band
    image = clean + valley
    gradient = band.gradient(image)
    energy = _rms(gradient, band)
    triggered = energy > PEAK_TRIGGER * floor
    local = _local_difference_rms(gradient, fold)
    hp, mean, _ = tangent_highpass_sigma(image, band.axis)
    active = triggered & fold.edit & (local > floor)
    max_contract = (1 - floor / local.clamp_min(_EPS)).clamp(0, 1)
    proposal = -torch.minimum(gamma * max_contract, max_contract) * (hp - mean)
    delta = _project_peak(_center_on_active(proposal, active), gradient, energy, floor, band)
    backoffs = torch.zeros((), dtype=torch.long, device=clean.device)
    for attempt in range(4):
        # Valley edits are disjoint from this band and other peaks cannot write into it.
        _, effective = _candidate(clean, epsilon, clean + delta - clean, scale)
        measured = _rms(band.gradient(effective), band)
        violated = triggered & (measured < audit_floor)
        if attempt < 3:
            backoffs += violated.sum()
            delta = torch.where(violated, 0.9 * delta, delta)
        else:
            zeroed = violated.sum()
            delta = torch.where(violated, 0.0, delta)
    return delta, active, energy, triggered, backoffs, zeroed


class UniFoldGuidanceV2:
    """Apply the frozen nine-step UniFold v2 hook before the LUT and DDIM update."""

    def __init__(self, engine, ring, *, gamma_valley, gamma_peak):
        if (gamma_valley not in (0.0, *VALLEY_GAMMAS) or gamma_peak not in PEAK_GAMMAS
                or (gamma_valley == 0.0 and gamma_peak != 0.0)):
            raise ValueError("Use a registered UniFold v2 pair or its zero-strength control")
        schedule = engine.pipe.scheduler
        if schedule.config.prediction_type != "epsilon":
            raise ValueError("UniFold v2 requires epsilon prediction")
        self.alphas = schedule.alphas_cumprod.to(device=engine.device, dtype=torch.float32)
        self.shape = tuple(ring.latent_shape)
        self.domains = _domains(engine.topology, ring, engine.device)
        self.gamma_valley, self.gamma_peak = gamma_valley, gamma_peak
        self.trace = []

    def _face(self, face, domain, clean, epsilon, eps_scale):
        # Axis ordering is preserved and every axis observes the previous axis's update.
        x = clean
        active = torch.zeros_like(epsilon, dtype=torch.bool)
        interior_before = {}
        for direction in domain.directions:
            support = direction.support
            interior_before[support.axis] = _rms(support.gradient(x), support)
            valley_delta, edited = _valley(x, direction, self.gamma_valley)
            x = x + valley_delta
            active |= edited & (self.gamma_valley != 0.0)
        valley = x - clean
        _, effective_valley = _candidate(clean, epsilon, valley, eps_scale)

        peak_delta = torch.zeros_like(clean)
        folds = []
        backoffs = torch.zeros((), dtype=torch.long, device=clean.device)
        zeroed = torch.zeros_like(backoffs)
        for direction in domain.directions:
            support = direction.support
            interior_after = _rms(support.gradient(x), support)
            interior_written = _rms(support.gradient(effective_valley), support)
            interior_floor = torch.maximum(interior_before[support.axis], interior_after)
            for fold in direction.folds:
                reference_after = _rms(fold.reference.gradient(x), fold.reference)
                reference_written = _rms(fold.reference.gradient(effective_valley), fold.reference)
                floor = torch.maximum(reference_after, interior_floor)
                # Simulate the final FP16 valley values only for the safety check.
                audit_floor = torch.maximum(floor, torch.maximum(reference_written, interior_written))
                delta, edited, energy, triggered, retries, discarded = _peak(
                    clean, epsilon, eps_scale, valley, fold, floor, audit_floor, self.gamma_peak,
                )
                peak_delta += delta
                active |= edited & (self.gamma_peak != 0.0)
                backoffs += retries
                zeroed += discarded
                folds.append((fold, energy, reference_after, interior_after, floor, audit_floor, triggered))

        # Keep the sampler input bit-identical at every site with zero total delta.
        total_delta = x + peak_delta - clean
        guided, effective = _candidate(clean, epsilon, total_delta, eps_scale)
        actual_delta = (epsilon.float() - guided.float()) / eps_scale
        violations = torch.zeros_like(backoffs)
        diagnostics = {}
        for fold, energy, reference, interior, floor, audit_floor, triggered in folds:
            final = _rms(fold.band.gradient(effective), fold.band)
            violations += (triggered & (final < audit_floor)).sum()
            diagnostics[f"{face}:{fold.name}"] = {
                "face": face,
                "edge": fold.edge,
                "E_before": energy.flatten(),
                "E_final": final.flatten(),
                "R_after": reference.flatten(),
                "I_rms_after": interior.flatten(),
                "floor": floor.flatten(),
                "fp16_audit_floor": audit_floor.flatten(),
                "triggered": triggered.flatten(),
            }
        return guided, {
            "active_pixels": active.sum(),
            "rewritten_pixels": (guided != epsilon).sum(),
            "abs_delta_sum": (actual_delta.abs() * active).sum(),
            "peak_backoffs": backoffs,
            "peak_zeroed": zeroed,
            "peak_violations": violations,
            "folds": diagnostics,
        }

    @torch.no_grad()
    def __call__(self, index, timestep, latent, epsilon):
        step = index + 1
        if step not in GUIDE_STEPS:
            return epsilon
        if (latent.ndim != 4 or latent.shape != epsilon.shape
                or tuple(latent.shape[-2:]) != self.shape or epsilon.dtype != torch.float16):
            raise ValueError("UniFold v2 expects aligned NCHW ring tensors with FP16 sampler epsilon")
        time_index = torch.as_tensor(timestep, device=latent.device, dtype=torch.long).reshape(1)
        alpha = self.alphas.index_select(0, time_index)[0]
        signal, noise = alpha.sqrt(), (1 - alpha).sqrt()
        clean = (latent.float() - noise * epsilon.float()) / signal
        eps_scale = signal / noise.clamp_min(_EPS)
        guided = epsilon.clone()
        fields = ("active_pixels", "rewritten_pixels", "abs_delta_sum",
                  "peak_backoffs", "peak_zeroed", "peak_violations")
        trace = dict.fromkeys(fields, 0)
        trace["step"], trace["folds"] = step, {}
        for face, domain in self.domains.items():
            update, stats = self._face(face, domain, _tile(clean, domain.rect),
                                       _tile(epsilon, domain.rect), eps_scale)
            _tile(guided, domain.rect).copy_(update)
            for field in fields:
                trace[field] = trace[field] + stats[field]
            trace["folds"].update(stats["folds"])
        trace["mean_abs_delta"] = trace["abs_delta_sum"] / trace["active_pixels"].clamp_min(1)
        self.trace.append(trace)
        return guided

    def evidence(self):
        return _as_data({
            "step_index_origin": 1,
            "guide_steps": list(GUIDE_STEPS),
            "executed_steps": [item["step"] for item in self.trace],
            "gamma_valley": self.gamma_valley,
            "gamma_peak": self.gamma_peak,
            "steps": self.trace,
        })
