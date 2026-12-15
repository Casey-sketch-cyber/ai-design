# DieLineDiff code and reproduction record

This folder holds the code for *DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging* (submitted to PLOS ONE). The paper describes each module and its key settings; this file records what is needed to rerun the experiments: the environment, the pinned models, the reported configuration, the run commands, and where each module and metric is implemented.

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
| `stabilityai/stable-diffusion-xl-base-1.0` (`fp16`) | Stage 1 ring generation | `462165984030d82259a11f4367a4eed129e94a7b` | UNet `83e012a805b84c7ca28e5646747c90a243c65c8ba4f070e2d7ddc9d74661e139` |
| `diffusers/stable-diffusion-xl-1.0-inpainting-0.1` (9-channel UNet, `fp16`) | Stage 2 cap generation | `115134f363124c53c7d878647567d04daf26e41e` | UNet `6470840731e98cc16713ddf3ac7ee458c9fdbcb881a98c6727cd4a938f227d3f` |
| `madebyollin/sdxl-vae-fp16-fix` | Image encoding and decoding | `207b116dae70ace3637169f1ddd2434b91b3a8cd` | `1b909373b28f2137098b0fd9dbc6f97f8410854f31f84ddc9fa04b077b0ace2c` |
| `diffusers/controlnet-canny-sdxl-1.0` | Planar baselines `B2` and `B2-post` only | `eb115a19a10d14909256db740ed109532ab1483c` | `b2e7d3921058a442cc80430d1ec8847f42599c705e2451c95e77cf4dcf8d6c25` |
| `facebook/dinov2-small` | Repetition metric `M4` | `ed25f3a31f01632728cabb09d1542f84ab7b0056` | — |
| LPIPS v0.1, AlexNet backbone (`lpips==0.1.4`) | Cross-seam `LPIPS` | — | — |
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

## Rebuilding the paper tables without a GPU

The committed results are [`docs/experiments/E02/results-step2.csv`](../docs/experiments/E02/results-step2.csv) (per-box scores) and [`docs/experiments/E02/step2-stats.json`](../docs/experiments/E02/step2-stats.json) (paired statistics). From them:

```bash
python -m pip install XlsxWriter==3.2.9
python code/dielinediff/paper_supplement.py --output outputs/paper-supplement   # S1–S4 Table and S1_Data.zip
cd code && python -m dielinediff.paper_evidence                                # crease numbers in docs/experiments/E02/paper-evidence/
```

[`paper/supplement/README.md`](../paper/supplement/README.md) lists the source of every supplementary table, and [`docs/experiments/E02/paper-evidence/README.md`](../docs/experiments/E02/paper-evidence/README.md) defines each derived crease number.

## Where each part is implemented

Section numbers refer to the paper; equation numbers are given where a component has one. Metric thresholds are set in [`configs/E02_metrics.yaml`](configs/E02_metrics.yaml).

| Component | Paper | Source file | Key settings |
| --- | --- | --- | --- |
| Carton geometry and fold topology | 3.1 | `dielinediff/dieline/geometry.py` | RTE carton 70 × 45 × 160 mm; 3.0 mm outer bleed |
| Horizontal circular padding | 3.3, Eq (2) | `dielinediff/methods/v3_circular.py` | Ring canvas 1280 × 1024 px; patches `Conv2d` and `Downsample2D` in the UNet and VAE; VAE tiling off |
| Regional cross-attention | 3.3, Eq (3) | `dielinediff/methods/v3_attention.py`; `dielinediff/methods/sdxl.py` | Each latent cell attends only to the prompt of its face; `B` uses the side prompt plus a calm-background phrase |
| Cap canvas layout | 3.4.1 | `dielinediff/methods/v3_capgeom_geometry.py` | Cap canvas 1408 × 1152 px at 2×; cap core abuts the frozen ring strips |
| Cap texture initialization | 3.4.2, Eqs (4)–(7) | `dielinediff/methods/v3_ring_midscale_cap.py` | Harmonic fill plus high-pass detail (Gaussian σ = 28 px at 2×); SDEdit strength 0.85 |
| Margin-sparsity gate and prompt cleanup | 3.4.2, Eqs (8)–(9) | `dielinediff/methods/v3_step2_caps.py` | Sparse margin when edge-to-ring texture ratio < 0.15; ten negative layout terms |
| Cap texture uplift | 3.4.3, Eqs (10)–(12) | `dielinediff/methods/v3_joint_cap_guidance.py` | Steps 6–22, stride 2; γ = 0.40; 3.0 mm protected band; 9–12 mm ring reference |
| CMYK lookup table and `preflight` | 3.5, Eq (13) | `dielinediff/color/__init__.py`; `dielinediff/metrics/e01b.py` | 33³ LUT from FOGRA39; last 30% of steps, stride 3, strength 0.20 |
| Prompt-matched baseline `B2-regional-M` | 4.1.2 | `dielinediff/methods/v3_matched_baseline.py` | — |
| Seam, bleed and crease metrics | 4.1.3, Eqs (14)–(15) | `dielinediff/metrics/physical.py`; `dielinediff/metrics/e02_physical.py` | 4.0 px/mm evaluation grid |
| Two-sided crease descriptors | 4.1.3, Eq (16) | `dielinediff/e02_ring_k1_diagnostic.py`; `dielinediff/e02_two_sided_report.py` | Near band 0–3 mm; reference band 9–12 mm |
| `LPIPS` and repetition `M4` | 4.1.3 | `dielinediff/metrics/learned.py`; `dielinediff/metrics/e02_repetition.py` | — |
| Paired statistics | 4.1.4 | `dielinediff/analysis/step2_stats.py`; `dielinediff/analysis/step2_k3_stats.py` | BCa bootstrap; Wilcoxon and sign-flip tests with Holm correction |
| Briefs | 4.1.1 | `data/briefs/E01_briefs.jsonl`; `data/briefs/S2_stress_briefs.jsonl` | 10 development, 40 held-out test and 10 stress briefs |
