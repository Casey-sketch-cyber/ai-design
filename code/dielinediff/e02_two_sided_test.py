"""Recompute the frozen dual-sided fold diagnostics from the Step 2 archive."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from math import isclose
from pathlib import Path

from .e02_ring_k1_diagnostic import FOLDS, PhysicalEvaluator, measure_box

METHODS = ("full", "b2", "b2_post", "b2_regional", "b2_regional_m", "b3", "b4", "a1", "a3", "a10")
STRESS_METHODS = ("full", "b2_post", "b2_regional", "b2_regional_m")
PHASE0_METHODS = {"b2", "b2_post", "b2_regional", "b3", "b4"}
IDENTITY_FIELDS = ("atlas_sha256", "run_sha256", "geometry_sha256")
EVALUATORS = {}


def _hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _json(path):
    return json.loads(path.read_bytes())


def _roster():
    for method in METHODS:
        for index in range(11, 51):
            for seed in (42, 1234, 2026):
                yield "test", method, f"E01-{index:03d}", seed
    for method in STRESS_METHODS:
        for index in range(1, 11):
            yield "stress", method, f"S2-{index:03d}", 7777


def _identity(row):
    return row["cohort"], row["method"], row["brief_id"], int(row["seed"])


def _measure(item):
    key, row, archived, phase0, k3 = item
    scope, method, brief_id, seed = key
    run = phase0 if scope == "test" and method in PHASE0_METHODS else k3 / scope
    parent = run / "evaluation" / method
    stem = f"{brief_id}-{seed}"
    image = parent / f"{stem}.preflight.png"
    score = parent / f"{stem}.metrics.json"
    geometry = Path(row["geometry"])
    identity = {name: row[name] for name in IDENTITY_FIELDS}
    if (any(archived[name] != identity[name] for name in ("atlas_sha256", "run_sha256"))
            or archived["score_sha256"] != row["score_sha256"]
            or _hash(score) != row["score_sha256"]
            or _hash(image) != row["preflight_sha256"]):
        raise ValueError(f"Unverified archived preflight or provenance: {key}")
    record = _json(score)
    if record["input"] != identity:
        raise ValueError(f"Archive score source identity changed: {key}")
    if geometry not in EVALUATORS:
        if _hash(geometry / "topology.json") != identity["geometry_sha256"]:
            raise ValueError(f"Archived geometry changed: {geometry}")
        EVALUATORS[geometry] = PhysicalEvaluator(geometry)
    values = measure_box(EVALUATORS[geometry], image)
    expected = float(archived["stripe_index"])
    if not all(isclose(values["frozen_v1"], candidate, abs_tol=1e-12, rel_tol=1e-12)
               for candidate in (expected, record["variants"]["preflight"]["stripe_index"])):
        raise ValueError(f"Frozen stripe parity failed: {key}")
    context = {"scope": scope, "method": method, "brief_id": brief_id, "seed": seed}
    provenance = {"preflight_sha256": row["preflight_sha256"], "score_sha256": row["score_sha256"],
                  "geometry_sha256": identity["geometry_sha256"]}
    sides = [{**context, **side, **provenance} for side in values.pop("sides")]
    return sides, {**context, **values}


def _indexed(rows, wanted):
    result = {}
    for row in rows:
        key = _identity(row)
        if key in wanted:
            if key in result:
                raise ValueError(f"Duplicate archived source: {key}")
            result[key] = row
    if result.keys() != wanted:
        raise ValueError(f"Missing archived sources: {sorted(wanted - result.keys())}")
    return result


def measure(phase0, k3, workers):
    roster = tuple(_roster())
    wanted = set(roster)
    inventory = _indexed(_json(k3 / "atlas-inventory.json"), wanted)
    with (k3 / "results-step2.csv").open(encoding="utf-8", newline="") as stream:
        ledger = _indexed((row for row in csv.DictReader(stream) if row["variant"] == "preflight"), wanted)
    jobs = ((key, inventory[key], ledger[key], phase0, k3) for key in roster)
    sides, boxes = [], []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for number, (rows, box) in enumerate(pool.map(_measure, jobs, chunksize=4), 1):
            sides.extend(rows)
            boxes.append(box)
            if number % 120 == 0 or number == len(roster):
                print(f"Verified {number}/{len(roster)} archived preflight atlases", flush=True)
    if len(sides) != len(roster) * 2 * len(FOLDS):
        raise ValueError("Dual-sided fold coverage differs from the registered topology")
    return {"sides": sides, "boxes": boxes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase0", type=Path, required=True)
    parser.add_argument("--k3", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--measure-only", action="store_true")
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()
    if args.measure_only and args.render_only:
        parser.error("Select at most one stage")
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / "measurement-checkpoint.json"
    if args.render_only:
        data = _json(checkpoint)
    else:
        data = measure(args.phase0, args.k3, args.workers)
        temporary = checkpoint.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        temporary.replace(checkpoint)
    if not args.measure_only:
        from .e02_two_sided_report import write_report

        with (args.output / "two-sided-test.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data["sides"][0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data["sides"])
        write_report(data["sides"], data["boxes"], args.output)


if __name__ == "__main__":
    main()
