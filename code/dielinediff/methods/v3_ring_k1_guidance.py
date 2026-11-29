"""One-sided, face-local texture guidance for the RK1J ring."""

from dataclasses import dataclass

import torch

from .v3_geometry import SIDES
from .v3_joint_cap_guidance import HIGHPASS_RADIUS_MM, LOCAL_STD_RADIUS_MM, _box_mean, _radii


EXECUTED_STEPS = tuple(range(6, 23, 2))
GAMMA = 0.20
PROTECTED_MM = 3.0
REFERENCE_MM = 12.0
_EPS = 1e-6


@dataclass(frozen=True)
class _FaceDomain:
    rect: tuple
    editable: tuple
    reference: tuple
    highpass_radius: tuple
    local_radius: tuple


def _interior_slice(cells, length_mm, margin_mm):
    """Use the physical centers of the registered latent cells."""
    cell_mm = length_mm / cells
    interior = [index for index in range(cells)
                if (min(index, cells - index - 1) + 0.5) * cell_mm > margin_mm]
    if not interior:
        raise ValueError(f"Ring face has no latent cell more than {margin_mm:g} mm from its edge")
    return slice(interior[0], interior[-1] + 1)


def _face_domains(topology, ring):
    box = topology["box_mm"]
    domains = {}
    for face in SIDES:
        left, top, right, bottom = ring.face_rects[face]
        width, height = right - left, bottom - top
        width_mm = float(box["width" if face in ("L", "R") else "length"])
        height_mm = float(box["height"])
        cell_mm = (height_mm / height, width_mm / width)
        domains[face] = _FaceDomain(
            (left, top, right, bottom),
            (_interior_slice(height, height_mm, PROTECTED_MM),
             _interior_slice(width, width_mm, PROTECTED_MM)),
            (_interior_slice(height, height_mm, REFERENCE_MM),
             _interior_slice(width, width_mm, REFERENCE_MM)),
            _radii(HIGHPASS_RADIUS_MM, cell_mm, "isotropic"),
            _radii(LOCAL_STD_RADIUS_MM, cell_mm, "isotropic"),
        )
    return domains


def _detail_sigma(clean, highpass_radius, local_radius):
    detail = clean - _box_mean(clean, *highpass_radius)
    moments = _box_mean(torch.cat((detail, detail.square()), dim=1), *local_radius)
    mean, second_moment = moments.chunk(2, dim=1)
    return detail, (second_moment - mean.square()).clamp_min(0).sqrt()


def _balanced_delta(detail, sigma, target, editable):
    # Bound the gain on the existing detail. Dividing by local sigma would turn
    # tiny residuals in smooth regions into a texture signal.
    gain = GAMMA * (1 - sigma / target.clamp_min(_EPS))
    active = editable & (sigma > _EPS) & (sigma < target)
    proposed = torch.where(active, gain * detail, 0.0)

    # Keep the per-face, per-channel mean by only reducing the larger sign
    # total. This cannot enlarge a correction or add detail at a flat cell.
    positive = proposed.clamp_min(0)
    negative = (-proposed).clamp_min(0)
    positive_total = positive.sum(dim=(-2, -1), keepdim=True)
    negative_total = negative.sum(dim=(-2, -1), keepdim=True)
    common = torch.minimum(positive_total, negative_total)
    tiny = torch.finfo(proposed.dtype).tiny
    return (positive * (common / positive_total.clamp_min(tiny))
            - negative * (common / negative_total.clamp_min(tiny)))


class RingTextureGuidance:
    """Guide CFG epsilon ahead of the original ring LUT and DDIM step."""

    def __init__(self, engine, ring):
        scheduler = engine.pipe.scheduler
        if scheduler.config.prediction_type != "epsilon":
            raise ValueError("Ring texture guidance requires epsilon prediction")
        self.alphas = scheduler.alphas_cumprod.to(device=engine.device, dtype=torch.float32)
        self.shape = tuple(ring.latent_shape)
        self.domains = _face_domains(engine.topology, ring)
        self.editable = {}
        for face, domain in self.domains.items():
            left, top, right, bottom = domain.rect
            mask = torch.zeros((1, 1, bottom - top, right - left), dtype=torch.bool, device=engine.device)
            mask[..., domain.editable[0], domain.editable[1]] = True
            self.editable[face] = mask
        self.trace = []

    @torch.no_grad()
    def __call__(self, index, timestep, latent, epsilon):
        """Take the zero-based sampler index. Published execution steps are one-based."""
        step = index + 1
        if step not in EXECUTED_STEPS:
            return epsilon
        if latent.ndim != 4 or epsilon.shape != latent.shape or tuple(latent.shape[-2:]) != self.shape:
            raise ValueError("Ring texture guidance requires aligned NCHW ring latent and epsilon")

        time_index = torch.as_tensor(timestep, device=latent.device, dtype=torch.long).reshape(1)
        alpha = self.alphas.index_select(0, time_index)[0]
        a, noise_sigma = alpha.sqrt(), (1 - alpha).sqrt()
        clean = (latent.float() - noise_sigma * epsilon.float()) / a
        eps_scale = a / noise_sigma.clamp_min(_EPS)
        guided = epsilon.clone()
        step_proof = {}
        for face, domain in self.domains.items():
            left, top, right, bottom = domain.rect
            section = (..., slice(top, bottom), slice(left, right))
            face_clean = clean[section]
            detail, sigma = _detail_sigma(face_clean, domain.highpass_radius, domain.local_radius)
            center = face_clean[..., domain.reference[0], domain.reference[1]]
            _, reference_sigma = _detail_sigma(center, domain.highpass_radius, domain.local_radius)
            target = reference_sigma.mean(dim=(-2, -1), keepdim=True)
            delta = _balanced_delta(detail, sigma, target, self.editable[face])
            source = epsilon[section]
            face_guided = (source.float() - eps_scale * delta).to(source.dtype)
            guided[section] = torch.where(delta != 0, face_guided, source)
            step_proof[face] = (target[..., 0, 0], (face_guided != source).sum(),
                                delta.mean(dim=(-2, -1)).abs().max())
        self.trace.append((step, step_proof))
        return guided

    def evidence(self):
        faces = {}
        for face, domain in self.domains.items():
            left, top, _, _ = domain.rect
            edit_y, edit_x = domain.editable
            ref_y, ref_x = domain.reference
            faces[face] = {
                "face_rect_latent": list(domain.rect),
                "edit_rect_latent": [left + edit_x.start, top + edit_y.start,
                                     left + edit_x.stop, top + edit_y.stop],
                "reference_rect_latent": [left + ref_x.start, top + ref_y.start,
                                          left + ref_x.stop, top + ref_y.stop],
                "highpass_radius_latent": list(domain.highpass_radius),
                "local_sigma_radius_latent": list(domain.local_radius),
                "reference_std_per_sample_channel": [proof[face][0].tolist() for _, proof in self.trace],
                "updated_elements": [int(proof[face][1]) for _, proof in self.trace],
                "max_abs_mean_clean_delta_before_cast": max(
                    (float(proof[face][2]) for _, proof in self.trace), default=0.0),
            }
        return {"first_step": EXECUTED_STEPS[0], "last_step": EXECUTED_STEPS[-1], "stride": 2,
                "step_index_origin": 1, "executed_steps": [step for step, _ in self.trace],
                "gamma": GAMMA, "protected_mm": PROTECTED_MM, "reference_inner_mm": REFERENCE_MM,
                "reference_scope": "same_step_same_face_cropped_center_mean_local_sigma_per_channel",
                "max_relative_detail_gain": GAMMA, "faces": faces}


def ring_texture_guidance(engine, ring_layout):
    return RingTextureGuidance(engine, ring_layout)
