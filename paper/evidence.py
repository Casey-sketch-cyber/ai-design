"""One place that maps the everyday names in the paper to the archived results.

Figures, tables, the experiment-details document and the manuscript tests all read from here.
"""
import csv
import functools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
RESULTS = os.path.join(REPO, "docs", "experiments", "E02")
sys.path.insert(0, os.path.join(REPO, "code"))
from dielinediff.analysis import step2_stats  # noqa: E402

FLAT = "b2_regional_m"              # the flat generator that receives exactly our prompts
METHODS = {                         # column in results-step2.csv -> name in the paper
    "full": "DieLineDiff",
    "b2_regional_m": "Flat, same prompts",
    "b2_regional": "Flat, earlier prompts",
    "b2_post": "Flat, one prompt, corrected",
    "b2": "Flat, one prompt",
    "b4": "Paint3D",
    "b3": "SyncMVD",
}
METRICS = {                         # column -> name in the paper, better direction, decimals
    "non_native_7_sdr": ("Seam break", "lower", 2),
    "non_native_7_lpips": ("Perceptual distance", "lower", 3),
    "wrap_lb_delta_e00": ("Wraparound step", "lower", 2),
    "cap_6_delta_e00": ("Cap step", "lower", 2),
    "bleed_fill_v2_pct": ("Bleed fill (%)", "higher", 1),
    "elapsed_seconds": ("Time (s)", "lower", 1),
}


@functools.lru_cache(None)
def rows():
    with open(os.path.join(RESULTS, "results-step2.csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@functools.lru_cache(None)
def runs(method, metric, cohort="test", variant="preflight"):
    """{(carton, seed): value}; "preflight" is the exported sheet, "raw" the one before export."""
    return {(r["brief_id"], int(r["seed"])): float(r[metric]) for r in rows()
            if (r["cohort"], r["method"], r["variant"]) == (cohort, method, variant) and r[metric]}


@functools.lru_cache(None)
def cartons(method, metric, cohort="test", variant="preflight"):
    """{carton: mean over its runs}, sorted by carton."""
    out = {}
    for (carton, _), value in runs(method, metric, cohort, variant).items():
        out.setdefault(carton, []).append(value)
    return {k: float(np.mean(v)) for k, v in sorted(out.items())}


def values(method, metric, cohort="test", variant="preflight"):
    return np.array(list(cartons(method, metric, cohort, variant).values()))


def mean(method, metric, cohort="test", variant="preflight"):
    return float(values(method, metric, cohort, variant).mean())


@functools.lru_cache(None)
def interval(method, metric, cohort="test"):
    ci = step2_stats.bca_intervals(values(method, metric, cohort), with_hl=False)["mean"]
    return ci["low"], ci["high"]


def better_on(a, b, metric, cohort="test"):
    """Number of cartons on which method a beats method b."""
    x, y = cartons(a, metric, cohort), cartons(b, metric, cohort)
    sign = 1 if METRICS.get(metric, ("", "lower"))[1] == "lower" else -1
    return sum(sign * x[k] < sign * y[k] for k in x)


@functools.lru_cache(None)
def tests():
    with open(os.path.join(RESULTS, "step2-stats.json"), encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(None)
def designs():
    """{carton: True if its artwork is meant to run around the box}"""
    with open(os.path.join(REPO, "data", "briefs", "E01_briefs.jsonl"), encoding="utf-8") as f:
        return {j["id"]: j["continuous"] for j in map(json.loads, f)}
