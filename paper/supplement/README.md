# Supporting tables and data

The [asset manifest](release-assets.csv) lists file sizes and SHA-256 digests for the four workbooks and `S1_Data.zip`. [S2–S4 Tables](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-supplement-v2) · [S1 Table](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-supplement-v1) · [Supporting Information captions](../supporting-information.md)

## Recompute four statistical tables without downloading images

Use the journal supplement `S1_Data.zip` and the archived `dielinediff-code.zip` (4.78 MB combined). These files let you recompute the two-sided summaries, paired comparisons, fold dominance and band-energy decomposition from the measured values. To check the measurements directly on the original pixels, use `manifest.csv` to select the relevant image volumes by method, brief and seed.

In a fresh directory with both ZIPs, use Python 3.10 or later with NumPy and SciPy installed.

```sh
unzip dielinediff-code.zip 'code/*'
mkdir -p docs/experiments/E02
unzip -j S1_Data.zip metrics/two-sided-test.csv metrics/route-b2-screen.csv metrics/route-b2-screen-quality.csv -d docs/experiments/E02
PYTHONPATH=code python -m dielinediff.paper_evidence
```

Compare the four CSVs in `docs/experiments/E02/paper-evidence/` with the corresponding entries in `S1_Data.zip` under `metrics/paper-evidence/`.

## Build S1 Data

Use the command below to generate the corrected `S1_Data.zip` for submission. The download field in the manifest is empty for this local build. The v1 download predates the correction. The README and field dictionary identify the post-hoc sweep on eight held-out test briefs. The field descriptions now match the archived implementation of [AlexNet LPIPS v0.1](../../code/dielinediff/metrics/learned.py) and the [flap edge percentage](../../code/dielinediff/metrics/__init__.py), which counts adjacent pixel pairs. All 16 files containing data match v1 byte for byte. The journal receives this ZIP separately from the 30 files staged for Zenodo.

Install the workbook dependency in Python 3.10 or later.

```sh
python -m pip install XlsxWriter==3.2.9
```

Generate all five files from the repository root.

```sh
python code/dielinediff/paper_supplement.py --output outputs/paper-supplement
```

| File | Committed sources and aggregation |
| --- | --- |
| `S1_Table.xlsx` | [STEP2 scores](../../docs/experiments/E02/results-step2.csv). Compute per-box means across seeds 42, 1234 and 2026, then average the 40 held-out boxes for each of the 20 methods. Raw scores supply out-of-gamut and round-trip measurements. |
| `S2_Table.xlsx` | [STEP2 scores](../../docs/experiments/E02/results-step2.csv) for S2A preflight means within each method and seed and [STEP2 statistics](../../docs/experiments/E02/step2-stats.json) `strata.paired_seed_variance` and `strata.by_subset` for S2B and S2C. |
| `S3_Table.xlsx` | [STEP2 statistics](../../docs/experiments/E02/step2-stats.json) `ablations.tests` for the 53 reported endpoint contrasts and `cap_ring_texture_ratios` for preflight distributions. Each cap-to-ring distribution uses 120 test box–seeds. |
| `S4_Table.xlsx` | [S4 Overview](../supporting-information.md) followed by [two-sided summaries](../../docs/experiments/E02/paper-evidence/two-sided-summary.csv) for S4A, [exploratory pairs](../../docs/experiments/E02/paper-evidence/two-sided-paired.csv) for S4B, [fold dominance](../../docs/experiments/E02/paper-evidence/fold-dominance.csv) for S4C, [stress fold sides](../../docs/experiments/E02/two-sided-test.csv) for S4D medians, and [post-hoc eight-box band decomposition](../../docs/experiments/E02/paper-evidence/route-b2-band-decomposition.csv) for S4E. |
| `S1_Data.zip` | The enclosed data dictionary identifies each table’s archive source, observation key, variant, units and aggregation. |

Each workbook contains a single worksheet. Intervals, estimates and counts are separate numeric cells. S3A provides signed pair counts for two-sided endpoints. S4B presents exploratory box-level comparisons with unadjusted two-sided p values. S4D and S4E are descriptive.
