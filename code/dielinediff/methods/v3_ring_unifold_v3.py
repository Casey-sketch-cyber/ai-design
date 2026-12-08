"""Route B2 directional guidance and the single final clean-latent correction."""

from math import sqrt

import torch

from .v3_ring_unifold import _as_data, _candidate, _rms, _tile
from .v3_ring_unifold_v2 import (
    HIGHPASS_RADIUS,
    LOCAL_RADIUS,
    _EPS,
    _center_on_active,
    _domains,
    _local_difference_rms,
    _project_peak,
    _valley,
    box_mean_1d,
    tangent_highpass_sigma,
)


GUIDE_STEPS = tuple(range(8, 30))
ENDPOINT_STEP = 30
PEAK_TRIGGER_ENERGY_RATIO = 1.10
PEAK_TRIGGER = sqrt(PEAK_TRIGGER_ENERGY_RATIO)
COUNTERS = ("active_pixels", "rewritten_pixels", "abs_delta_sum",
            "peak_backoffs", "peak_zeroed", "peak_violations")


def _ramp(bounds, step):
    low, high = bounds
    return low + (high - low) * (step - GUIDE_STEPS[0]) / (len(GUIDE_STEPS) - 1)


def _write(clean, sampler, delta, eps_scale):
    """Return the actual sampler value and corresponding effective FP32 clean value."""
    if eps_scale is not None:
        return _candidate(clean, sampler, delta, eps_scale)
    written = torch.where(delta != 0, (clean + delta).to(sampler.dtype), sampler)
    return written, written.float()


def _peak(clean, sampler, eps_scale, image, detail, fold, floor, audit_floor, gamma):
    band = fold.band
    gradient = band.gradient(image)
    energy = _rms(gradient, band)
    triggered = energy > PEAK_TRIGGER * floor
    local = _local_difference_rms(gradient, fold)
    active = triggered & fold.edit & (local > floor)
    max_contract = (1 - floor / local.clamp_min(_EPS)).clamp(0, 1)
    proposal = -torch.minimum(gamma * max_contract, max_contract) * detail
    delta = _project_peak(_center_on_active(proposal, active), gradient, energy, floor, band)
    backoffs = torch.zeros((), dtype=torch.long, device=clean.device)
    # The peak band has no valley edits and shares no edited site with other bands.
    for attempt in range(4):
        _, effective = _write(clean, sampler, clean + delta - clean, eps_scale)
        measured = _rms(band.gradient(effective), band)
        violated = triggered & (measured < audit_floor)
        if attempt < 3:
            backoffs += violated.sum()
            delta = torch.where(violated, 0.9 * delta, delta)
        else:
            zeroed = violated.sum()
            delta = torch.where(violated, 0.0, delta)
    return delta, active, energy, triggered, backoffs, zeroed


def _face_update(face, domain, clean, sampler, eps_scale, gamma_valley, gamma_peak):
    x = clean
    active = torch.zeros_like(sampler, dtype=torch.bool)
    interior_before = {}
    for direction in domain.directions:
        support = direction.support
        interior_before[support.axis] = _rms(support.gradient(x), support)
        if eps_scale is None:
            # For gamma <= 0.5, halving the v2 proposal at 2*gamma applies the
            # 0.5*sigma cap. Active-mask centering is linear in the proposal.
            valley_delta, edited = _valley(x, direction, 2 * gamma_valley)
            valley_delta = 0.5 * valley_delta
        else:
            valley_delta, edited = _valley(x, direction, gamma_valley)
        x = x + valley_delta
        active |= edited & (gamma_valley != 0.0)
    _, effective_valley = _write(clean, sampler, x - clean, eps_scale)

    peak_delta = torch.zeros_like(clean)
    folds = []
    backoffs = torch.zeros((), dtype=torch.long, device=clean.device)
    zeroed = torch.zeros_like(backoffs)
    for direction in domain.directions:
        support = direction.support
        interior_after = _rms(support.gradient(x), support)
        interior_written = _rms(support.gradient(effective_valley), support)
        interior_floor = torch.maximum(interior_before[support.axis], interior_after)
        hp = x - box_mean_1d(x, HIGHPASS_RADIUS, support.axis)
        detail = hp - box_mean_1d(hp, LOCAL_RADIUS, support.axis)
        for fold in direction.folds:
            reference_after = _rms(fold.reference.gradient(x), fold.reference)
            reference_written = _rms(fold.reference.gradient(effective_valley), fold.reference)
            floor = torch.maximum(reference_after, interior_floor)
            audit_floor = torch.maximum(floor, torch.maximum(reference_written, interior_written))
            delta, edited, energy, triggered, retries, discarded = _peak(
                clean, sampler, eps_scale, x, detail, fold, floor, audit_floor, gamma_peak,
            )
            peak_delta += delta
            active |= edited & (gamma_peak != 0.0)
            backoffs += retries
            zeroed += discarded
            folds.append((fold, energy, reference_after, interior_after, floor, audit_floor, triggered))

    guided, effective = _write(clean, sampler, x + peak_delta - clean, eps_scale)
    actual_delta = (effective - clean if eps_scale is None
                    else (sampler.float() - guided.float()) / eps_scale)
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
        "rewritten_pixels": (guided != sampler).sum(),
        "abs_delta_sum": (actual_delta.abs() * active).sum(),
        "peak_backoffs": backoffs,
        "peak_zeroed": zeroed,
        "peak_violations": violations,
        "folds": diagnostics,
    }


def _endpoint_valley(before, after, domains):
    """Pool tangent-RMS gains over the fixed valleys of the pre-correction z0."""
    gap = before.new_zeros((), dtype=torch.float32)
    gain = torch.zeros_like(gap)
    for domain in domains.values():
        original = _tile(before, domain.rect).float()
        corrected = _tile(after, domain.rect).float()
        for direction in domain.directions:
            axis = direction.support.axis
            _, _, original_sigma = tangent_highpass_sigma(original, axis)
            _, _, corrected_sigma = tangent_highpass_sigma(corrected, axis)
            reference = original_sigma.square().mean(dim=1, keepdim=True).sqrt()
            result = corrected_sigma.square().mean(dim=1, keepdim=True).sqrt()
            interior = reference.flatten(-2).index_select(-1, direction.inside_indices)
            target = torch.quantile(interior, 0.5, dim=-1, keepdim=True)[..., None]
            valley = direction.support.cells & (reference < 0.90 * target)
            gap += torch.where(valley, target - reference, 0.0).sum()
            gain += torch.where(valley, result - reference, 0.0).sum()
    return gap, gain


class UniFoldGuidanceV3:
    """Guide the existing DDIM ring trajectory, then correct its final z0 once."""

    def __init__(self, engine, ring, *, gamma_valley, gamma_peak, gamma_end):
        gamma_valley, gamma_peak, gamma_end = map(tuple, (gamma_valley, gamma_peak, gamma_end))
        if (len(gamma_valley) != 2 or len(gamma_peak) != 2 or len(gamma_end) != 2
                or not 0 <= gamma_valley[0] <= gamma_valley[1] <= 1
                or not 0 <= gamma_peak[0] <= gamma_peak[1] <= 1
                or not 0 <= gamma_end[0] <= 0.5 or not 0 <= gamma_end[1] <= 1):
            raise ValueError("Invalid UniFold v3 strength bounds")
        scheduler = engine.pipe.scheduler
        if scheduler.config.prediction_type != "epsilon":
            raise ValueError("UniFold v3 requires epsilon prediction")
        self.alphas = scheduler.alphas_cumprod.to(device=engine.device, dtype=torch.float32)
        self.shape = tuple(ring.latent_shape)
        self.domains = _domains(engine.topology, ring, engine.device)
        self.gamma_valley, self.gamma_peak, self.gamma_end = gamma_valley, gamma_peak, gamma_end
        self.trace = []
        self.last_step = 0
        self.endpoint = None
        self.z0_before = None

    def _update(self, step, clean, sampler, eps_scale, gamma_valley, gamma_peak):
        guided = sampler.clone()
        evidence = dict.fromkeys(COUNTERS, 0)
        evidence.update(step=step, gamma_valley=gamma_valley, gamma_peak=gamma_peak, folds={})
        for face, domain in self.domains.items():
            update, stats = _face_update(face, domain, _tile(clean, domain.rect),
                                         _tile(sampler, domain.rect), eps_scale, gamma_valley, gamma_peak)
            _tile(guided, domain.rect).copy_(update)
            for field in COUNTERS:
                evidence[field] = evidence[field] + stats[field]
            evidence["folds"].update(stats["folds"])
        evidence["mean_abs_delta"] = evidence["abs_delta_sum"] / evidence["active_pixels"].clamp_min(1)
        return guided, evidence

    def _check_tensor(self, latent):
        if latent.ndim != 4 or tuple(latent.shape[-2:]) != self.shape or latent.dtype != torch.float16:
            raise ValueError("UniFold v3 requires aligned NCHW FP16 ring tensors")

    @torch.no_grad()
    def __call__(self, index, timestep, latent, epsilon):
        step = index + 1
        if step != self.last_step + 1 or step > ENDPOINT_STEP:
            raise ValueError("UniFold v3 requires the original 30-step ring schedule")
        self.last_step = step
        if step not in GUIDE_STEPS:
            return epsilon
        self._check_tensor(epsilon)
        if latent.shape != epsilon.shape:
            raise ValueError("UniFold v3 requires matching latent and epsilon shapes")
        time_index = torch.as_tensor(timestep, device=latent.device, dtype=torch.long).reshape(1)
        alpha = self.alphas.index_select(0, time_index)[0]
        signal, noise = alpha.sqrt(), (1 - alpha).sqrt()
        clean = (latent.float() - noise * epsilon.float()) / signal
        guided, evidence = self._update(step, clean, epsilon, signal / noise.clamp_min(_EPS),
                                        _ramp(self.gamma_valley, step), _ramp(self.gamma_peak, step))
        self.trace.append(evidence)
        return guided

    @torch.no_grad()
    def correct_endpoint(self, z0):
        if self.last_step != ENDPOINT_STEP or self.endpoint is not None:
            raise RuntimeError("Correct z0 once, after the original 30-step ring denoising pass")
        self._check_tensor(z0)
        self.z0_before = z0.detach()
        guided, evidence = self._update(ENDPOINT_STEP, z0.float(), z0, None, *self.gamma_end)
        gap, gain = _endpoint_valley(z0, guided, self.domains)
        evidence.update(stage="z0_after_step_30", valley_gap_before=gap, valley_gain_after=gain)
        self.endpoint = evidence
        return guided

    def evidence(self):
        endpoint = _as_data(self.endpoint)
        if endpoint is not None:
            gap = endpoint["valley_gap_before"]
            endpoint["valley_realization_before"] = 0.0 if gap > 0 else None
            endpoint["valley_realization_after"] = endpoint["valley_gain_after"] / gap if gap > 0 else None
        return _as_data({
            "step_index_origin": 1,
            "guide_steps": list(GUIDE_STEPS),
            "executed_steps": [item["step"] for item in self.trace],
            "gamma_valley": list(self.gamma_valley),
            "gamma_peak": list(self.gamma_peak),
            "gamma_end": list(self.gamma_end),
            "peak_trigger_energy_ratio": PEAK_TRIGGER_ENERGY_RATIO,
            "steps": self.trace,
            "endpoint": endpoint,
        })
