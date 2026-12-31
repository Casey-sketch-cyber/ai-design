# DieLineDiff code and reproduction record

This folder holds the code for *DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging*. This file records what is needed to rerun the experiments: the environment, the pinned models, the reported configuration, the run commands, and where each part is implemented. All results, settings and further variants are listed in the [experiment details](../docs/EXPERIMENT_DETAILS.md), which also map the names in the paper to the short codes used here.

## Environment

- Linux with one NVIDIA RTX 3090 (24 GB). The runtimes and memory figures in the paper were measured on this GPU.
- A CUDA build of PyTorch and a matching torchvision, installed beforehand. The other packages are pinned in [`requirements-e01.txt`](requirements-e01.txt).
- All models, caches and outputs go to a data directory named by `DIELINEDIFF_ROOT`.

```bash
export DIELINEDIFF_ROOT=/path/to/data-disk
bash code/scripts/setup_E01.sh
source code/scripts/e01_env.sh
"$DIELINEDIFF_ROOT/envs/e01/bin/python" code/scripts/prepare_E02_inpainting.py
```

`setup_E01.sh` creates the Python environments, installs the packages, builds the CMYK lookup table, and downloads the SDXL, VAE, ControlNet and metric weights. `prepare_E02_inpainting.py` downloads the SDXL inpainting UNet. `e01_env.sh` sets `HF_ENDPOINT` to a Hugging Face mirror by default; set `HF_ENDPOINT=https://huggingface.co` before sourcing it to download from Hugging Face directly.

## Pinned models

All models are used frozen. Each is pinned to a *revision*, the Git commit of the model repository on Hugging Face. The download scripts compute the SHA-256 checksum of each weight file and stop if it differs from the value below, so a file that passes is byte-for-byte identical to the one used in the paper.

| Model | Used for | Revision | SHA-256 of the weight file |
| --- | --- | --- | --- |
| `stabilityai/stable-diffusion-xl-base-1.0` (`fp16`) | Ring, flat generators | `462165984030d82259a11f4367a4eed129e94a7b` | UNet `83e012a805b84c7ca28e5646747c90a243c65c8ba4f070e2d7ddc9d74661e139` |
| `diffusers/stable-diffusion-xl-1.0-inpainting-0.1` (9-channel UNet, `fp16`) | Caps | `115134f363124c53c7d878647567d04daf26e41e` | UNet `6470840731e98cc16713ddf3ac7ee458c9fdbcb881a98c6727cd4a938f227d3f` |
| `madebyollin/sdxl-vae-fp16-fix` | Image encoding and decoding | `207b116dae70ace3637169f1ddd2434b91b3a8cd` | `1b909373b28f2137098b0fd9dbc6f97f8410854f31f84ddc9fa04b077b0ace2c` |
| `diffusers/controlnet-canny-sdxl-1.0` | Panel outlines for all four flat generators (`B2`, `B2-post`, `B2-regional`, `B2-regional-M`), strength 0.65 | `eb115a19a10d14909256db740ed109532ab1483c` | `b2e7d3921058a442cc80430d1ec8847f42599c705e2451c95e77cf4dcf8d6c25` |
| `facebook/dinov2-small` | Similarity of the panels, `M4` | `ed25f3a31f01632728cabb09d1542f84ab7b0056` | — |
| LPIPS v0.1, AlexNet backbone (`lpips==0.1.4`) | Perceptual distance | — | — |
| ECI `ISOcoated_v2_eci.icc` (FOGRA39) | CMYK lookup table and gamut metrics | — | `128dc02f7246cc3807af0323695379f64151a8f27a587736acc59f8b6ce894b8` |

## Reported configuration and runs

DieLineDiff as reported in the paper is the `full` entry of [`configs/E02_step2_k3.yaml`](configs/E02_step2_k3.yaml). The held-out experiment runs in stages through [`scripts/run_E02_step2.sh`](scripts/run_E02_step2.sh), which calls `dielinediff.e02_step2_k3`:

```bash
bash code/scripts/run_E02_step2.sh dev        # development briefs E01-001 to E01-010, with a byte-identity check
bash code/scripts/run_E02_step2.sh blind      # held-out test briefs for DieLineDiff, B2-regional-M, A9 and A12; stress briefs
bash code/scripts/run_E02_step2.sh ablations  # the other ablations on the held-out test briefs
bash code/scripts/run_E02_step2.sh collect    # scores every output and writes the result table and statistics
```

The held-out test set is `E01-011` to `E01-050` with seeds 42, 1234 and 2026; the stress set is `S2-001` to `S2-010` with seed 7777. The baselines `B2`, `B2-post`, `B2-regional`, `B3` and `B4` are scored from their archived outputs rather than regenerated. The archived `raw` and `preflight` images of every method are in the Zenodo data record cited in the paper.

## Rebuilding tables, figures and checks without a GPU

The committed results are [`docs/experiments/E02/results-step2.csv`](../docs/experiments/E02/results-step2.csv) (one row per sheet) and [`docs/experiments/E02/step2-stats.json`](../docs/experiments/E02/step2-stats.json) (paired tests). [`paper/evidence.py`](../paper/evidence.py) reads both for the paper. Run these commands from the repository root:

```bash
python -m pip install numpy scipy shapely pillow pytest
python paper/latex/make_sources.py             # tables and reference list in paper/latex/main.tex
python paper/make_details.py                   # docs/EXPERIMENT_DETAILS.md
python -m pytest -q paper/test_manuscript.py   # checks every number in the paper against the results
```

The figures are described in [`paper/figures/claude/README.md`](../paper/figures/claude/README.md). `dielinediff/paper_supplement.py` and `dielinediff/paper_evidence.py` rebuild the workbooks and fold tables that are part of the [Zenodo record](https://doi.org/10.5281/zenodo.25077557).

## Where each part is implemented

Section and equation numbers refer to the paper. The thresholds of the measures are set in [`configs/E02_metrics.yaml`](configs/E02_metrics.yaml).

| Part | Paper | Source file | Key settings |
| --- | --- | --- | --- |
| Carton, edges and folds | 3.1, Eq. (1) | `dielinediff/dieline/geometry.py` | Reverse-tuck carton of 70 × 45 × 160 mm; 3 mm bleed |
| Ring with joined ends | 3.3, Eq. (2) | `dielinediff/methods/v3_circular.py` | Canvas 1280 × 1024 px; patches `Conv2d` and `Downsample2D` in the UNet and VAE; VAE tiling off |
| One prompt per panel | 3.3, Eq. (3) | `dielinediff/methods/v3_attention.py`; `dielinediff/methods/sdxl.py` | Each latent cell attends only to the prompt of its panel |
| Cap canvas with the strips of the ring | 3.4 | `dielinediff/methods/v3_capgeom_geometry.py` | Canvas 1408 × 1152 px at 2×; the strips touch the cap |
| Start picture | 3.4, Eqs. (4)–(6) | `dielinediff/methods/v3_capgeom_init.py`; `dielinediff/methods/v3_ring_midscale_cap.py` | Gaussian σ = 28 px at 2×; SDEdit strength 0.85 |
| Restored detail | 3.4, Eq. (7) | `dielinediff/methods/v3_joint_cap_guidance.py` | Steps 6–22, every second one; γ = 0.40; outer 3 mm left out; reference 9–12 mm |
| Cap prompts and plain margins | 3.4 | `dielinediff/methods/v3_step2_caps.py` | Plain margin if edge-to-ring texture ratio < 0.15 |
| Steps toward printable colors, export | 3.5 | `dielinediff/color/__init__.py`; `dielinediff/metrics/e01b.py` | 33³ table from ISO Coated v2 (FOGRA39); last 30% of the steps, every third one, strength 0.20 |
| Flat generator with the same prompts | 4.1 | `dielinediff/methods/v3_matched_baseline.py` | — |
| Seam break, bleed fill, fold score | 4.1, Eqs. (8)–(9) | `dielinediff/metrics/physical.py`; `dielinediff/metrics/e02_physical.py`; `dielinediff/stripe_diag.py` | Common grid of 4 px/mm |
| Texture on both sides of a fold | Experiment details, Section 9 | `dielinediff/e02_ring_k1_diagnostic.py`; `dielinediff/e02_two_sided_report.py` | 0–3 mm against 9–12 mm |
| Perceptual distance, prompt agreement, panel similarity | 4.1 | `dielinediff/metrics/learned.py`; `dielinediff/metrics/e02_repetition.py` | — |
| Paired statistics | 4.1 | `dielinediff/analysis/step2_stats.py`; `dielinediff/analysis/step2_k3_stats.py` | BCa intervals; Wilcoxon and sign-flip tests with Holm correction |
| Design briefs | 4.1 | `data/briefs/E01_briefs.jsonl`; `data/briefs/S2_stress_briefs.jsonl` | 10 for development, 40 for the test, 10 for new product categories |
