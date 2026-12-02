"""Collect Task 41's descriptive cover-side monitor from frozen preflight measurements."""

import csv
from itertools import product
import math
from pathlib import Path
from statistics import median

from .analysis.step2_stats import BRIEFS, SEEDS
from .e01 import read_json
from .e01b import file_hash, stable_hash
from .e02_ring_k1_diagnostic import (
    BRIEFS as DEV_BRIEFS,
    FINITE,
    INFINITE,
    UNDEFINED,
    PhysicalEvaluator,
    describe_energies,
    measure_box,
)


CAP_SIDES = (("F-T", "T"), ("B-Btm", "Btm"))
COHORTS = {
    "test": frozenset(product(BRIEFS, SEEDS)),
    "original_dev": frozenset(product(DEV_BRIEFS, SEEDS)),
    "stress": frozenset((f"S2-{index:03d}", 7777) for index in range(1, 11)),
}
SOURCE_FIELDS = ("atlas_sha256", "run_sha256", "geometry_sha256")


def _csv_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def _case(row):
    return row["brief_id"], int(row["seed"])


def _dev_index(rows):
    observed = {}
    for row in rows:
        key = _case(row)
        if key not in COHORTS["original_dev"] or key in observed:
            raise ValueError(f"Unexpected or duplicate archived K3 DEV case: {key}")
        observed[key] = row
    if observed.keys() != COHORTS["original_dev"]:
        raise ValueError("The frozen K3 archive must contain all 30 DEV cases")
    return observed


def _archived_dev(archive):
    inventory = read_json(archive / "atlas-inventory.json")
    ledger_path = archive / "results-step2.csv"
    identity = read_json(archive / "results-identity.json")
    if (identity["inventory_sha256"] != stable_hash(inventory)
            or identity["csv_sha256"] != file_hash(ledger_path)):
        raise ValueError("The archived K3 inventory or result ledger changed")
    source = _dev_index(row for row in inventory if row["method"] == "full" and row["cohort"] == "dev")
    ledger = _dev_index(row for row in _csv_rows(ledger_path)
                        if row["method"] == "full" and row["cohort"] == "dev" and row["variant"] == "preflight")
    evaluators = {}
    evaluation = archive / "dev" / "evaluation" / "full"
    for brief, seed in sorted(source):
        entry = source[brief, seed]
        frozen = ledger[brief, seed]
        stem = f"{brief}-{seed}"
        score = evaluation / f"{stem}.metrics.json"
        preflight = evaluation / f"{stem}.preflight.png"
        source_fields = {name: entry[name] for name in SOURCE_FIELDS}
        if (file_hash(preflight) != entry["preflight_sha256"]
                or file_hash(score) != entry["score_sha256"]
                or entry["score_sha256"] != frozen["score_sha256"]
                or any(frozen[key] != entry[key] for key in ("atlas_sha256", "run_sha256"))):
            raise ValueError(f"The frozen K3 DEV preflight or score changed: {stem}")
        record = read_json(score)
        if record["input"] != source_fields:
            raise ValueError(f"The frozen K3 DEV score source changed: {stem}")
        geometry = Path(entry["geometry"])
        geometry_key = geometry, entry["geometry_sha256"]
        if geometry_key not in evaluators:
            if file_hash(geometry / "topology.json") != entry["geometry_sha256"]:
                raise ValueError(f"The frozen K3 DEV geometry changed: {geometry}")
            evaluators[geometry_key] = PhysicalEvaluator(geometry)
        values = measure_box(evaluators[geometry_key], preflight)
        expected = (float(frozen["stripe_index"]), record["variants"]["preflight"]["stripe_index"])
        if not all(math.isclose(values["frozen_v1"], value, rel_tol=1e-12, abs_tol=1e-12)
                   for value in expected):
            raise ValueError(f"The frozen K3 DEV stripe v1 differs after measurement: {stem}")
        for side in values["sides"]:
            yield {**side, "cohort": "original_dev", "method": "full", "brief_id": brief, "seed": seed}


def _index(rows, method):
    indexed = {}
    for row in rows:
        cohort = row.get("cohort", row.get("scope"))
        side = row["fold"], row["face"]
        if row["method"] != method or cohort not in COHORTS or side not in CAP_SIDES:
            continue
        case = _case(row)
        key = cohort, side, case
        if case not in COHORTS[cohort] or key in indexed:
            raise ValueError(f"Unexpected or duplicate cover-side measurement: {method}/{key}")
        measured = describe_energies(float(row["near_energy"]), float(row["reference_energy"]))
        state = measured["energy_ratio_state"]
        indexed[key] = math.inf if state == INFINITE else measured["energy_ratio"]
    return indexed


def _summarize(indexed, cohort, method, side):
    values = [indexed[key] for case in sorted(COHORTS[cohort]) if (key := (cohort, side, case)) in indexed]
    missing = len(COHORTS[cohort]) - len(values)
    if missing and method == "full":
        raise ValueError(f"Missing K3 cover-side measurements: {cohort}/{side}")
    observed = [value for value in values if value is not None]
    middle = median(observed) if observed and not missing else None
    state = UNDEFINED if middle is None else INFINITE if math.isinf(middle) else FINITE
    return {
        "cohort": cohort, "method": method, "fold": side[0], "face": side[1],
        "n": len(observed), "missing": missing, "undefined": len(values) - len(observed),
        "p50": middle if state == FINITE else None, "p50_state": state,
        "blur_rate": sum(value < 0.5 for value in observed) / len(observed) if observed and not missing else None,
    }


def cap_monitor(archive, two_sided, run_sides, selected):
    """Describe the same two cover sides in K3 and any nominated ladder recipe."""
    reference = _index(_csv_rows(Path(two_sided)), "full")
    reference.update(_index(_archived_dev(Path(archive)), "full"))
    methods = {"full": reference}
    if selected is not None:
        candidate_path = Path(run_sides) if run_sides is not None else None
        rows = _csv_rows(candidate_path) if candidate_path is not None and candidate_path.is_file() else ()
        methods[selected] = _index(rows, selected)
    return [
        _summarize(indexed, cohort, method, side)
        for cohort in COHORTS
        for method, indexed in methods.items()
        for side in CAP_SIDES
    ]
