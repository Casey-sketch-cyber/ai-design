"""Paired Task 46 realization and physical-fold measurements."""

from collections import defaultdict
from itertools import product
from math import inf, isfinite, sqrt
from statistics import fmean, median

import numpy as np
from scipy.ndimage import uniform_filter1d

from .e02_ring_k1_diagnostic import FOLDS, _topology, v1_band_energies
from .e02_unifold_v2_mechanism import ROSTER, SIDES, _fixed_valleys, _physical_inside, _sigma
from .metrics import _oriented_strip
from .metrics.physical import PIXELS_PER_MM, STRIPE_MM, STRIPE_REFERENCE_OFFSET_MM, PhysicalEvaluator, stripe_energy
from .methods.v3_ring_unifold_v2 import _domains


STAGES = ("a", "b", "c", "d")
METHODS = ("c1a", "c3v_v50")
LATENT_KEYS = {"a": "step24", "b": "z0"}
MATCHED_RADIUS = 6
MATCHED_LOCAL_RADIUS = 12
FOLD_BANDS = (
    round(STRIPE_MM * PIXELS_PER_MM),
    round(STRIPE_REFERENCE_OFFSET_MM * PIXELS_PER_MM),
)
DIRECTIONS = tuple(dict.fromkeys((face, axis) for (face, _), (_, axis) in SIDES.items()))


def _mean_filter(image, radius, axis):
    return uniform_filter1d(image, 2 * radius + 1, axis=axis, mode="nearest")


def _matched_residual(image, axis):
    low = _mean_filter(image, MATCHED_RADIUS, axis)
    return low - _mean_filter(low, MATCHED_RADIUS, axis)


def _matched_sigma(residual, axis):
    local_mean = _mean_filter(residual, MATCHED_LOCAL_RADIUS, axis)
    local_variance = _mean_filter(residual ** 2, MATCHED_LOCAL_RADIUS, axis) - local_mean ** 2
    return np.sqrt(np.maximum(local_variance, 0).mean(axis=-1))


def _latent_fields(data, layout, supports):
    values = np.asarray(data)
    if (values.shape != (1, 4, *layout.latent_shape)
            or not np.issubdtype(values.dtype, np.floating) or not np.isfinite(values).all()):
        raise ValueError("Task 46 requires finite registered NCHW four-channel latents")
    fields = {}
    for face, axis in DIRECTIONS:
        left, top, right, bottom = layout.face_rects[face]
        image = values[0, :, top:bottom, left:right].transpose(1, 2, 0).astype(np.float32)
        mask = supports[face, axis]
        if image.shape[:2] != mask.shape:
            raise ValueError(f"Latent crop and support disagree for {face}")
        fields[face, axis] = _sigma(image, axis), mask, None
    return fields


def _rgb_fields(faces, residuals):
    fine, matched = {}, {}
    for face, axis in DIRECTIONS:
        image = faces[face]
        mask = _physical_inside(face, image.shape[:2])
        fine[face, axis] = _sigma(image.astype(np.float32) / 255, axis), mask, None
        matched[face, axis] = _matched_sigma(residuals[face, axis], axis), mask, None
    return {"c": fine, "d": matched}


def _realization(reference, candidate, identity, stage):
    """Use the Task 45 fixed baseline valleys, pooling improvements and gaps by area."""
    total_gain = total_gap = 0.0
    rows = []
    for (face, axis), (mask, count, target, before) in _fixed_valleys(reference).items():
        sigma, inside, _ = candidate[face, axis]
        if sigma.shape != mask.shape or not np.array_equal(reference[face, axis][1], inside):
            raise ValueError(f"Paired masks disagree at {stage}/{face}")
        after = float(sigma[mask].mean(dtype=np.float64)) if count else None
        gain, gap = ((after - before) * count, (target - before) * count) if count else (0.0, 0.0)
        total_gain += gain
        total_gap += gap
        rows.append({
            **identity, "kind": "realization_face", "stage": stage, "face": face,
            "axis": "vertical" if axis == 0 else "horizontal", "valley_pixels": count,
            "i0_sigma": target, "sigma_c1a": before, "sigma_c3v_v50": after,
            "sigma_gain_sum": gain, "sigma_gap_sum": gap,
            "realization": gain / gap if gap > 0 else None,
        })
    return total_gain / total_gap if total_gap > 0 else None, rows


def _matched_band_energies(residual, edge):
    width, offset = FOLD_BANDS
    strip = _oriented_strip(residual, edge, offset + width)
    if strip.shape[0] < 2 or strip.shape[1] < offset + width:
        raise ValueError("Registered physical reference band is incomplete")
    cuts = (strip[:, :width], strip[:, offset:offset + width])
    return tuple(float(np.square(np.diff(cut, axis=0)).mean()) for cut in cuts)


def _fold_rows(faces, residuals, identity, method):
    for fold, sides in FOLDS.items():
        for face, edge in sides:
            axis = 0 if edge in ("left", "right") else 1
            band_pairs = (
                ("c", v1_band_energies(faces[face], edge)),
                ("d", _matched_band_energies(residuals[face, axis], edge)),
            )
            for stage, (near, reference) in band_pairs:
                if not (isfinite(near) and isfinite(reference) and min(near, reference) >= 0):
                    raise ValueError(f"Invalid band energy at {method}/{stage}/{fold}/{face}")
                ratio = near / reference if reference > 0 else None
                state = ("finite" if ratio is not None
                         else "positive_infinity" if near > 0 else "undefined")
                yield {
                    **identity, "kind": "fold_side", "method": method, "stage": stage,
                    "fold": fold, "face": face, "edge": edge, "ring_side": (face, edge) in SIDES,
                    "near_energy": near, "reference_energy": reference,
                    "e_over_r": ratio, "e_over_r_state": state,
                    "e_rms_over_r_rms": sqrt(ratio) if ratio is not None else None,
                }


def _trimmed_metrics(values):
    numbers = [x for x in values if x is not None]
    return {
        "n": len(numbers), "mean": fmean(numbers) if numbers else None,
        "median": median(numbers) if numbers else None,
        "min": min(numbers) if numbers else None, "max": max(numbers) if numbers else None,
    }


def _fold_summary(rows):
    counts = {key: 0 for key in ("undefined", "positive_infinity")}
    values = []
    for row in rows:
        state = row["e_over_r_state"]
        if state == "undefined":
            counts[state] += 1
        elif state == "positive_infinity":
            counts[state] += 1
            values.append(inf)
        else:
            values.append(row["e_over_r"])
    result = _trimmed_metrics(values)
    for field in ("mean", "median", "min", "max"):
        number = result[field]
        result[field + "_state"] = ("undefined" if number is None
                                     else "positive_infinity" if not isfinite(number)
                                     else "finite")
        if number is not None and not isfinite(number):
            result[field] = None
    return {**result, "n_undefined": counts["undefined"], "n_infinite": counts["positive_infinity"]}


def _difference(first, second):
    return first - second if first is not None and second is not None else None


def _frequency_test(values):
    """One-sided paired mean sign-flip comparison, with all sign assignments enumerated."""
    differences = tuple(x for x in values if x is not None)
    observed = fmean(differences) if differences else None
    p_value = None
    if differences:
        assignments = 2 ** len(differences)
        extremes = sum(
            fmean(sign * diff for sign, diff in zip(signs, differences, strict=True)) >= observed
            for signs in product((-1, 1), repeat=len(differences))
        )
        p_value = extremes / assignments
    return {
        "method": "exact paired mean sign flip, one sided d > c",
        "n": len(differences), "statistic": observed, "p_value": p_value,
        "higher_at_0_05": observed is not None and observed > 0 and p_value <= 0.05,
    }


def measure_pairs(geometry, pairs):
    """Measure exactly the five Task 45 atlas pairs on independently anchored supports."""
    pairs = list(pairs)
    if len(pairs) != len(ROSTER) or {(item["brief_id"], item["seed"]) for item in pairs} != ROSTER:
        raise ValueError("Use the five registered Step 0 cases at seed 42 exactly once")
    evaluator = PhysicalEvaluator(geometry, learned=False)
    _topology(evaluator.creases)
    reference_layout = pairs[0]["ring_layout"]
    domains = _domains(evaluator.native_topology, reference_layout, "cpu")
    supports = {
        (face, direction.support.axis + 2): direction.support.cells[0, 0].numpy()
        for face, domain in domains.items() for direction in domain.directions
    }
    rows, boxes = [], []
    fold_index = defaultdict(list)
    for pair in sorted(pairs, key=lambda item: (item["brief_id"], item["seed"])):
        identity = {key: pair[key] for key in ("brief_id", "seed")}
        layout = pair["ring_layout"]
        if layout.latent_shape != reference_layout.latent_shape or layout.face_rects != reference_layout.face_rects:
            raise ValueError("Task 46 requires identical registered ring geometry in all pairs")
        fields, v1 = {}, {}
        for method in METHODS:
            record = pair[method]
            faces = evaluator._physical_faces(evaluator._native_atlas(record["atlas"]))
            residuals = {
                (face, axis): _matched_residual(faces[face].astype(np.float32) / 255, axis)
                for edges in FOLDS.values() for face, edge in edges
                for axis in (0 if edge in ("left", "right") else 1,)
            }
            fields[method] = _rgb_fields(faces, residuals)
            fields[method].update({
                stage: _latent_fields(record[key], layout, supports) for stage, key in LATENT_KEYS.items()
            })
            v1[method] = stripe_energy(faces, evaluator.creases)[0]
            for row in _fold_rows(faces, residuals, identity, method):
                fold_index[method, row["stage"]].append(row)
                rows.append(row)
        box = {**identity, "kind": "box", **{method + "_v1": value for method, value in v1.items()}}
        for stage in STAGES:
            box[stage], stage_rows = _realization(fields[METHODS[0]][stage], fields[METHODS[1]][stage], identity, stage)
            rows.extend(stage_rows)
        for first, second in (("a", "b"), ("b", "c"), ("d", "c")):
            box[f"{first}_minus_{second}"] = _difference(box[first], box[second])
        rows.append(box)
        boxes.append(box)
    return rows, {
        "boxes": boxes,
        "stages": {stage: _trimmed_metrics(box[stage] for box in boxes) for stage in STAGES},
        "paired": {
            key: _trimmed_metrics(box[key] for box in boxes) for key in ("a_minus_b", "b_minus_c", "d_minus_c")
        },
        "frequency_test": _frequency_test(box["d_minus_c"] for box in boxes),
        "rgb": {
            method: {
                "v1": _trimmed_metrics(box[method + "_v1"] for box in boxes),
                "bands": {
                    stage: {
                        "all": _fold_summary(fold_index[method, stage]),
                        "ring": _fold_summary(row for row in fold_index[method, stage] if row["ring_side"]),
                    }
                    for stage in ("c", "d")
                },
            }
            for method in METHODS
        },
    }
