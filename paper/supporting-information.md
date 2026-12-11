# Supporting information — DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging

---

## S1 Text. Implementation Details, Mathematical Metric Definitions, Pinned Model Checksums, and Workflow Notes

### 1. Pinned Pretrained Checkpoints and Color Profile

All generative and evaluation models are frozen and pinned by exact upstream commit revisions and SHA-256 checksums (`code/scripts/fetch_E01_models.py`, `code/dielinediff/methods/v3_inpainting.py`, `code/configs/E02_metrics.yaml`, `code/dielinediff/color/__init__.py`):

- **SDXL 1.0 Base (`fp16`):** `stabilityai/stable-diffusion-xl-base-1.0`, revision `462165984030d82259a11f4367a4eed129e94a7b` (UNet SHA-256 `83e012a805b84c7ca28e5646747c90a243c65c8ba4f070e2d7ddc9d74661e139`).
- **SDXL 1.0 Inpainting UNet (9-channel `fp16`):** `diffusers/stable-diffusion-xl-1.0-inpainting-0.1`, revision `115134f363124c53c7d878647567d04daf26e41e` (UNet SHA-256 `6470840731e98cc16713ddf3ac7ee458c9fdbcb881a98c6727cd4a938f227d3f`).
- **FP16-Safe VAE:** `madebyollin/sdxl-vae-fp16-fix`, revision `207b116dae70ace3637169f1ddd2434b91b3a8cd` (SHA-256 `1b909373b28f2137098b0fd9dbc6f97f8410854f31f84ddc9fa04b077b0ace2c`).
- **Canny ControlNet (used by planar baselines `B2` / `B2-post`):** `diffusers/controlnet-canny-sdxl-1.0`, revision `eb115a19a10d14909256db740ed109532ab1483c` (SHA-256 `b2e7d3921058a442cc80430d1ec8847f42599c705e2451c95e77cf4dcf8d6c25`).
- **DINOv2 Repetition Encoder (`M4`):** `facebook/dinov2-small`, revision `ed25f3a31f01632728cabb09d1542f84ab7b0056` (224 × 224 input, ImageNet normalization).
- **Perceptual Seam Distance (`LPIPS`):** Frozen AlexNet-backbone LPIPS v0.1 (`lpips.LPIPS(net="alex", version="0.1")`, `code/dielinediff/metrics/learned.py`).
- **CMYK ICC Profile:** European Color Initiative `ISOcoated_v2_eci.icc` (FOGRA39), SHA-256 `128dc02f7246cc3807af0323695379f64151a8f27a587736acc59f8b6ce894b8`.

In the source repository, the final DieLineDiff configuration reported in this paper corresponds to method code `full` (`k3`) in `code/configs/E02_step2_k3.yaml` (full configuration SHA-256 `3b25f9c57ac168213829f0bf385700ee0c0965d839c1ea8dac224b3b6199dd41`).

### 2. Source Module Mapping and Stage 1–2 Formulations

The main manuscript omits repository paths for readability; the exact module and brief file mappings in the released codebase are:

- **RTE die-line geometry & folding topology:** `code/dielinediff/dieline/geometry.py` (`70 × 45 × 160 mm`, `0.45 mm` board, `3.0 mm` bleed, `12.0 mm` glue/tuck, `20.0 mm` dust flaps).
- **Tight frozen-ring 2× cap canvas geometry:** `code/dielinediff/methods/v3_capgeom_geometry.py`.
- **Prompt-matched planar regional baseline (`B2-regional-M`):** `code/dielinediff/methods/v3_matched_baseline.py`.
- **Structured packaging brief files:** `data/briefs/E01_briefs.jsonl` (`E01-001..010` development, `E01-011..050` held-out test) and `data/briefs/S2_stress_briefs.jsonl` (`S2-001..010` out-of-domain stress).

The five algorithmic modules of DieLineDiff are formulated as follows:

1. **Horizontal Circular Padding (`code/dielinediff/methods/v3_circular.py`):** For every `nn.Conv2d` module with non-zero horizontal padding $(p_l, p_r)$ and vertical padding $(p_t, p_b)$, input features $X$ are circularly padded along width via $\text{pad}(X, (p_l, p_r, 0, 0), \text{mode}=\text{circular})$ followed by standard zero padding along height; `Downsample2D` layers with zero explicit padding wrap the rightmost column from column 0 before strided convolution. VAE tiling is disabled throughout Stage 1.
2. **Harmonic + Multi-Scale High-Pass Texture Seeding (`code/dielinediff/methods/v3_ring_midscale_cap.py`):** Given the harmonic fill $H$ across the cap core and the four rotated frozen ring strips $S_e$ ($e \in \{\text{top}, \text{right}, \text{bottom}, \text{left}\}$), each strip's high-pass residual $R_e = S_e - G_\sigma(S_e)$ ($\sigma = 14 \times \text{scale}$ px, i.e., 28 px at 2×) is phase-extended inward and blended across the cap core by inverse-distance weights $w_e(d) = 1 / (d + d_0)$ with squared-norm normalization, coarse-leakage subtraction outside a phase-lock border, and a cosine spatial envelope $E(x, y)$. The resulting RGB prior $P = \text{clip}(H + E \odot R_{\text{blend}}, 0, 1)$ initializes 9-channel SDXL inpainting via SDEdit at strength 0.85.
3. **Margin-Sparsity Gate and Word-Boundary Deduplication (`code/dielinediff/methods/v3_step2_caps.py`):** Margin texture density $\rho_{\text{margin}}$ is computed within 5.0 mm of each cap perimeter on the frozen ring. If $\rho_{\text{margin}} < 0.15$, the cap routes to a sparse-border continuation prompt and disables cap texture uplift ($\gamma = 0$). On regular caps, any negative-prompt layout-removal term colliding with positive brief keywords at word boundaries (triggered on `E01-018` for `"border"` and `E01-047` for `"patchwork"`) is automatically stripped.
4. **Single-Sided Isotropic Latent Cap Texture Uplift (`code/dielinediff/methods/v3_joint_cap_guidance.py`):** On cap denoising steps $t \in \{6, 8, \dots, 22\}$, the clean-latent estimate $\hat{x}_0 = (z_t - \sigma_t \epsilon_\theta) / \sqrt{\bar{\alpha}_t}$ is high-pass filtered with box radius 1.5 mm and evaluated for local standard deviation $\sigma_{\text{loc}}$ over radius 3.0 mm across editable cap interior cells strictly more than 3.0 mm from every cap edge. Comparing against target standard deviation $\tau$ from the 9–12 mm frozen ring band, cells with $\sigma_{\text{loc}} < \tau$ receive a zero-mean update $\Delta \hat{x}_0 = \gamma (\tau - \sigma_{\text{loc}}) (h - \bar{h}) / \max(\sigma_{\text{loc}}, 10^{-6})$ with $\gamma = 0.40$, mapped back via $\tilde{\epsilon} = \epsilon_\theta - (\sqrt{\bar{\alpha}_t} / \sigma_t) \Delta \hat{x}_0$.
5. **Late-Step 33³ CMYK LUT Projection and Unified `preflight` Normalization (`code/dielinediff/color/__init__.py`, `code/dielinediff/metrics/e01b.py`):** A 33 × 33 × 33 RGB grid is transformed sRGB → CMYK (`ISOcoated_v2_eci.icc`) → sRGB via relative colorimetric intent with black-point compensation. During the final 30% of denoising steps (stride 3), decoded clean-latent RGB tensors are trilinearly projected onto this LUT and blended at strength 0.20 before re-encoding. At export, `preflight_atlas` applies identical fixed-region rules to every evaluated method: exterior sheet background (`label = 0`) and glue flap (`label = 7`) are set to pure white `(255, 255, 255)`, tuck flaps (`label = 8`) and dust flaps (`label = 9`) are filled with the solid flat RGB brief primary color (`main_color`, free of pattern), and all six printable panels (`labels 1–6`) plus the 3.0 mm bleed region (`label = 10`) remain completely unchanged.

### 3. Physical Evaluation Metric Definitions (`4.0 px/mm` Grid)

- **Seam Discontinuity Ratio (`SDR`):** On each folded edge, extract opposing 0.5 mm strips (2 px at 4 px/mm) and compute mean pixel-wise CIEDE2000 color difference $\Delta E_{00}^{\text{seam}}$. Divide by the mean within-face adjacent-pixel $\Delta E_{00}^{\text{in}}$ floored at 1.0 $\Delta E_{00}$: $\text{SDR} = \Delta E_{00}^{\text{seam}} / \max(\Delta E_{00}^{\text{in}}, 1.0)$. `7-seam SDR` averages over the seven non-native 3D seams (`L–B` plus six cap-to-side seams).
- **Cross-Seam Perceptual Distance (`LPIPS`):** Pair 5.0 mm strips (20 px wide) across each seam and compute AlexNet-backbone LPIPS v0.1 distance (`lpips.LPIPS(net="alex", version="0.1")`; `code/dielinediff/metrics/physical.py`, `code/dielinediff/metrics/learned.py`).
- **Cross-Seam Salient Edge Continuity (`M2`):** Within a 4.0 mm band smoothed at $\sigma = 0.25$ mm, compute Sobel luminance gradients on both sides of each seam (inverting inward normal sign on the opposing strip). At salient locations above the 75th percentile gradient magnitude (minimum 2.0 RGB units), compute $\text{clip}((\mathbf{g}_a \cdot \mathbf{g}_b) / \max(\|\mathbf{g}_a\|, \|\mathbf{g}_b\|)^2, 0, 1)$ (`code/dielinediff/metrics/e02_physical.py`).
- **Dual-Criterion Bleed Fill (`M3`) and Flap Pattern-Edge Leakage (`flap_edge_pct`):** `M3` is the percentage of 3.0 mm exterior bleed pixels passing both (a) color continuity ($\Delta E_{00} \le 9.0$ to nearest boundary pixel and not flagged as white halo, RGB ≥ 250) and (b) outward non-flat continuation (guarding against flat-background traps via normal-versus-tangent gradient checks defined in `code/configs/E02_metrics.yaml`). Flap pattern-edge leakage (`flap_edge_pct`, `code/dielinediff/metrics/__init__.py`) measures the percentage of interior adjacent horizontal and vertical pixel pairs inside tuck (`label = 8`) and dust (`label = 9`) flaps whose luminance difference exceeds `0.10`; because `preflight_atlas` fills tuck and dust flaps with a solid flat color, post-preflight `flap_edge_pct` is `0.00%` for all evaluated methods.
- **One-Sided Crease Strip Index (`v1`):** For each side of each native fold, compute along-fold first-difference squared energy $E$ in 0–3 mm and $R$ in 9–12 mm (`strip` normalized to $[0, 1]$). Side score is $s = 1 + \max(0, E - R) / (R + (3/255)^2)$; fold score averages both sides; box score is the maximum across the five native folds.
- **Descriptive Two-Sided Crease Metrics (`d`, Blur Rate, O vs. B Aggregations):** On the exact same bands $E$ and $R$, each fold side yields $E/R$ and $|\log(E/R)|$. Box-level $d$ averages $|\log(E/R)|$ over all 10 native fold sides, and box-level blur rate measures the fraction of sides with $E/R < 0.5$ (averaged across three seeds per box). For grouped summaries (`Ring 8`, `Cap 2`, `All 10`), **Observation-level aggregation (O)** takes medians and quantiles directly over all box×seed×side rows ($n = 960, 240, 1200$), whereas **Box-averaged aggregation (B)** averages the three seeds per box-side first ($n = 320, 80, 400$) before computing medians and quantiles (**S1 Data**).

### 4. Descriptive Two-Sided Crease Diagnostics and Controlled Eight-Box Development-Set Trade-Off Analysis

To interpret why DieLineDiff does not meet the non-inferiority margin on the one-sided crease strip index `v1` (`1.455` vs. threshold `1.343`), we evaluated descriptive two-sided crease symmetry across all seven compared methods and three audited ablations (`A1`, `A3`, `A10`) on the held-out test set (**S4 Table**, **panel a in S3 Fig**). Across the seven compared methods, DieLineDiff records the lowest overall near-crease blur rate (`9.3%` vs. `15.8%` for `B2-regional-M`, `43.6%` for `B2-post`, `56.3%` for `SyncMVD`, and `67.8%` for `Paint3D`) and smallest mean log-energy deviation ($d = 0.362$ vs. `0.415–2.138`). In exploratory box-level paired comparisons (*exploratory, not pre-specified*, **section B in S4 Table**), DieLineDiff lowers near-crease blur rate relative to `B2-regional-M` by `−6.6` percentage points (BCa 95% CI `[−10.6, −3.7]`, unadjusted Wilcoxon $p = 0.00024$), while the paired mean difference in $d$ is smaller and auxiliary (`−0.053`, BCa CI `[−0.103, +0.007]`; Hodges–Lehmann `−0.073`, $p = 0.022$). Across the eight side-ring fold sides, DieLineDiff stays near unity (median $E/R$ `0.992` under O and `1.020` under B; blur rate `4.3%`), whereas along `B–R` it shows mild near-crease density concentration (per-side medians `1.098` on `B` and `1.137` on `R`, setting the box-maximum `v1` in `41/120` = `34.2%` of box-seed runs, **section C in S4 Table**). Along the two cap-side folds, DieLineDiff displays relative fading (`F–T(T)` `0.615`, `B–Btm(Btm)` `0.804`); removing cap texture uplift (`A10`) reduces blur rate on 17 boxes versus 1 (exploratory $p = 0.00011$) and raises cap-side $E/R$ to `0.796` and `1.034` (**Overview in S4 Table**), consistent with a margin density step outside the 3.0 mm crease protection mask.

To examine whether one-sided `v1` can be pushed down directly on the same frozen SDXL backbone without sacrificing fold symmetry, we ran a controlled sensitivity sweep on an eight-box development subset (8 briefs, seed 42, 64 side-ring fold sides, descriptive only; **panel b in S3 Fig**, **section E in S4 Table**). Applying trajectory-level latent energy guidance across denoising steps 8–29 (eight schedules, with or without a final-step update) lowered eight-box `v1` from `1.474` down to `1.121–1.228`, while an endpoint-only control reached `1.342`. Paired band-energy decomposition (**section E in S4 Table**), however, shows that reference-band RMS (`9–12 mm`) grew by `+13.4%` to `+23.9%` (squared energy `+29.3%` to `+55.7%`), outpacing near-crease RMS growth of `+4.5%` to `+6.5%` (squared energy `+9.3%` to `+13.6%`). Consequently, side-ring median $E/R$ dropped from `0.967` to `0.762–0.853`, mean $|\log(E/R)|$ worsened from `0.227` to `0.253–0.339`, and inter-face repetition `M4` rose by `+0.012` to `+0.023`. Aggressively suppressing one-sided `v1` in frozen latent space therefore tends to trade away fold symmetry and visual diversity for a lower one-sided score.

### 5. AI Tool Usage Disclosure

In accordance with *PLOS ONE* transparency guidelines, AI coding and writing assistants were utilized for software module implementation, automated verification script authoring, and English manuscript drafting and readability editing. All experimental configurations, statistical computations, and quantitative tables were executed deterministically from committed source code and independently audited against archived CSV and JSON logs.

---

## S1 Table. Complete Held-Out Test Summary Across All 20 Evaluated Methods ($N = 40$ Briefs, Three Seeds Averaged per Box)

*Notes:* `pf` denotes unified deterministic `preflight` outputs; `Raw OOG %` and `Raw RT ΔE00` are measured before `preflight`. All values are computed directly from the archived box-level benchmark records in **S1 Data**.

| Method | 7-seam SDR (pf) ↓ | 7-seam LPIPS (pf) ↓ | 12-seam SDR (pf) ↓ | 12-seam LPIPS (pf) ↓ | M3 Bleed % (pf) ↑ | Orig Bleed % (pf) ↑ | White Halo % (pf) ↓ | One-sided v1 (pf) ↓ | M2 Edge (pf) ↑ | M4 Repeat (pf) ↓ | CLIPScore (pf) ↑ | HPS v2 (pf) ↑ | ImageReward (pf) ↑ | Raw OOG % ↓ | Raw RT ΔE00 ↓ | Flap Edge % (pf) ↓ | Time (s) ↓ | Peak VRAM (MiB) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.8413 | 0.3646 | 1.7625 | 0.3361 | 52.03 | 60.61 | 1.57 | 1.4550 | 0.3097 | 0.7980 | 0.6812 | 0.2345 | -1.6158 | 0.0154 | 0.0680 | 0.00 | 54.68 | 10520.3 |
| B2-regional-M | 4.9341 | 0.3906 | 4.3397 | 0.3623 | 33.06 | 45.73 | 0.00 | 1.1189 | 0.0831 | 0.8534 | 0.6389 | 0.2311 | -1.7719 | 0.1201 | 0.0595 | 0.00 | 43.10 | 10455.8 |
| B2-regional | 4.9077 | 0.3947 | 4.3686 | 0.3674 | 32.48 | 45.21 | 0.00 | 1.1362 | 0.0810 | 0.8527 | 0.6449 | 0.2322 | -1.7194 | 0.1147 | 0.0588 | 0.00 | 43.14 | 10453.6 |
| B2-post | 6.7832 | 0.4579 | 5.9136 | 0.4358 | 44.75 | 47.21 | 0.00 | 1.2969 | 0.1150 | 0.7871 | 0.6948 | 0.2394 | -1.4705 | 0.0000 | 0.0760 | 0.00 | 14.24 | 9929.0 |
| B2 | 6.7577 | 0.4577 | 5.8911 | 0.4358 | 44.62 | 46.99 | 0.00 | 1.2980 | 0.1152 | 0.7873 | 0.6949 | 0.2395 | -1.4670 | 1.8051 | 0.1508 | 0.00 | 14.04 | 9929.0 |
| Paint3D | 8.0645 | 0.4301 | 5.2725 | 0.4023 | 33.22 | 42.04 | 0.30 | 1.1886 | 0.0395 | 0.7023 | 0.6904 | 0.2248 | -1.6767 | 2.8974 | 0.2720 | 0.00 | 105.71 | 4223.1 |
| SyncMVD | 17.1909 | 0.4775 | 14.0337 | 0.4528 | 6.54 | 11.52 | 11.53 | 1.3579 | 0.0633 | 0.6860 | 0.6495 | 0.2221 | -1.9334 | 0.0298 | 0.1109 | 0.00 | 110.19 | 5011.4 |
| A1 (no circular pad) | 2.3170 | 0.3516 | 2.0557 | 0.3215 | 44.76 | 52.72 | 1.61 | 1.3526 | 0.2876 | 0.7744 | 0.6742 | 0.2362 | -1.6441 | 0.0068 | 0.0657 | 0.00 | 54.36 | 10520.3 |
| A2 (MultiDiffusion) | 6.5235 | 0.4833 | 4.5635 | 0.4186 | 40.44 | 41.97 | 2.23 | 1.6503 | 0.0883 | 0.7623 | 0.7109 | 0.2414 | -1.2609 | 0.0299 | 0.0744 | 0.00 | 91.70 | 7379.8 |
| A3 (single ring prompt) | 1.8140 | 0.3397 | 1.7371 | 0.3146 | 50.98 | 61.06 | 1.56 | 1.4431 | 0.2924 | 0.7765 | 0.7205 | 0.2433 | -1.1744 | 0.0163 | 0.0665 | 0.00 | 53.97 | 10520.3 |
| A4 (white-wall clamp) | 3.4018 | 0.4951 | 2.6823 | 0.4468 | 29.35 | 32.49 | 31.72 | 1.2639 | 0.1140 | 0.7743 | 0.6812 | 0.2346 | -1.5870 | 0.0781 | 0.0745 | 0.00 | 55.22 | 10520.6 |
| A5 (no late LUT) | 1.8232 | 0.3637 | 1.7477 | 0.3357 | 51.66 | 60.17 | 1.58 | 1.4554 | 0.3093 | 0.7971 | 0.6812 | 0.2348 | -1.6061 | 0.0184 | 0.0683 | 0.00 | 49.28 | 10519.4 |
| A6 (+StyleAligned) | 2.0433 | 0.3712 | 1.9020 | 0.3419 | 51.54 | 60.03 | 1.57 | 1.4618 | 0.2894 | 0.7980 | 0.6804 | 0.2343 | -1.6365 | 0.0167 | 0.0686 | 0.00 | 60.66 | 11519.4 |
| A7 (3 mm cap halos) | 3.6264 | 0.3816 | 2.8062 | 0.3458 | 51.35 | 59.98 | 1.58 | 1.4556 | 0.1510 | 0.7980 | 0.6796 | 0.2345 | -1.6190 | 0.0157 | 0.0687 | 0.00 | 54.98 | 10520.3 |
| A8 (harmonic only) | 2.3516 | 0.3998 | 2.1840 | 0.3622 | 52.08 | 60.52 | 1.57 | 1.8335 | 0.2921 | 0.7980 | 0.6714 | 0.2313 | -1.6783 | 0.0152 | 0.0661 | 0.00 | 50.45 | 10520.3 |
| A9 (no de-bordered cap) | 1.8890 | 0.3672 | 1.7940 | 0.3385 | 51.87 | 60.47 | 1.57 | 1.4501 | 0.2994 | 0.7980 | 0.6840 | 0.2348 | -1.5892 | 0.0163 | 0.0682 | 0.00 | 54.56 | 10520.3 |
| A10 (no cap texture uplift) | 1.8637 | 0.3650 | 1.7880 | 0.3363 | 52.13 | 60.69 | 1.57 | 1.5017 | 0.3105 | 0.7980 | 0.6810 | 0.2341 | -1.6262 | 0.0152 | 0.0678 | 0.00 | 54.81 | 10520.3 |
| A11 (+SEGA) | 1.8407 | 0.3646 | 1.7622 | 0.3361 | 52.01 | 60.60 | 1.57 | 1.4570 | 0.3101 | 0.7980 | 0.6811 | 0.2345 | -1.6146 | 0.0153 | 0.0680 | 0.00 | 56.62 | 10520.7 |
| A12 (no sparsity gate) | 1.8360 | 0.3675 | 1.7573 | 0.3384 | 52.02 | 60.61 | 1.57 | 1.4550 | 0.3097 | 0.7980 | 0.6803 | 0.2344 | -1.6157 | 0.0165 | 0.0680 | 0.00 | 54.32 | 10520.3 |
| A13 (word cleanup regular) | 1.8422 | 0.3646 | 1.7643 | 0.3360 | 52.03 | 60.64 | 1.57 | 1.4619 | 0.3112 | 0.7980 | 0.6833 | 0.2347 | -1.6206 | 0.0154 | 0.0680 | 0.00 | 55.00 | 10520.3 |

---

## S2 Table. Seed-Level Breakdown, Continuity Stratification, and Variance Decomposition ($N = 40$ Held-Out Test Briefs)

### S2A. Seed-Level Means Across All Seven Compared Methods (`preflight`)

| Method | Seed | N | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | One-sided v1 ↓ | CLIPScore ↑ | HPS v2 ↑ | ImageReward ↑ | Time (s) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 42 | 40 | 1.4965 | 0.3672 | 54.45 | 1.5599 | 0.6743 | 0.2349 | -1.6434 | 54.69 |
| DieLineDiff | 1234 | 40 | 2.0949 | 0.3803 | 49.39 | 1.4359 | 0.6873 | 0.2363 | -1.5204 | 54.49 |
| DieLineDiff | 2026 | 40 | 1.9324 | 0.3462 | 52.24 | 1.3691 | 0.6819 | 0.2322 | -1.6837 | 54.85 |
| B2-regional-M | 42 | 40 | 4.2058 | 0.3679 | 31.24 | 1.0632 | 0.6541 | 0.2303 | -1.7891 | 43.09 |
| B2-regional-M | 1234 | 40 | 4.5245 | 0.3747 | 43.30 | 1.1766 | 0.6355 | 0.2298 | -1.8158 | 43.10 |
| B2-regional-M | 2026 | 40 | 6.0719 | 0.4293 | 24.63 | 1.1169 | 0.6270 | 0.2332 | -1.7107 | 43.10 |
| B2-regional | 42 | 40 | 4.1422 | 0.3718 | 31.33 | 1.0895 | 0.6574 | 0.2310 | -1.7641 | 43.15 |
| B2-regional | 1234 | 40 | 4.6053 | 0.3835 | 41.39 | 1.1979 | 0.6443 | 0.2316 | -1.7195 | 43.14 |
| B2-regional | 2026 | 40 | 5.9758 | 0.4287 | 24.72 | 1.1210 | 0.6328 | 0.2341 | -1.6745 | 43.13 |
| B2-post | 42 | 40 | 4.4967 | 0.4063 | 47.25 | 1.1168 | 0.6904 | 0.2408 | -1.5620 | 14.24 |
| B2-post | 1234 | 40 | 6.4258 | 0.4587 | 46.38 | 1.0949 | 0.7000 | 0.2406 | -1.4271 | 14.24 |
| B2-post | 2026 | 40 | 9.4270 | 0.5085 | 40.60 | 1.6788 | 0.6939 | 0.2368 | -1.4222 | 14.24 |
| B2 | 42 | 40 | 4.4932 | 0.4061 | 47.13 | 1.1170 | 0.6912 | 0.2410 | -1.5570 | 14.04 |
| B2 | 1234 | 40 | 6.3666 | 0.4584 | 46.16 | 1.0974 | 0.6993 | 0.2407 | -1.4227 | 14.04 |
| B2 | 2026 | 40 | 9.4132 | 0.5087 | 40.56 | 1.6796 | 0.6943 | 0.2368 | -1.4211 | 14.04 |
| Paint3D | 42 | 40 | 6.1689 | 0.3813 | 32.12 | 1.0197 | 0.6943 | 0.2239 | -1.7273 | 105.86 |
| Paint3D | 1234 | 40 | 9.1508 | 0.4569 | 41.88 | 1.1233 | 0.6863 | 0.2263 | -1.6208 | 105.39 |
| Paint3D | 2026 | 40 | 8.8739 | 0.4521 | 25.64 | 1.4227 | 0.6905 | 0.2242 | -1.6818 | 105.87 |
| SyncMVD | 42 | 40 | 19.7007 | 0.4857 | 7.63 | 1.2554 | 0.6558 | 0.2238 | -1.8704 | 110.17 |
| SyncMVD | 1234 | 40 | 11.8608 | 0.4489 | 7.40 | 1.2365 | 0.6457 | 0.2222 | -1.9340 | 110.21 |
| SyncMVD | 2026 | 40 | 20.0111 | 0.4979 | 4.59 | 1.5818 | 0.6469 | 0.2204 | -1.9960 | 110.20 |

### S2B. Variance Decomposition of Paired Box-Seed Differences (Between-Box vs. Within-Box Seed Variance)

| Baseline Reference | Metric | Between-Box Variance | Within-Box Seed Variance | Within-Box Share |
| --- | --- | ---: | ---: | ---: |
| B2-regional | 7-seam SDR | 0.1892 | 1.3495 | 0.8770 |
| B2-regional | 7-seam LPIPS | 0.0007 | 0.0042 | 0.8474 |
| B2-regional | M3 Bleed (%) | 3.6453 | 272.9242 | 0.9868 |
| B2-regional | One-sided v1 | 0.0000 | 0.6155 | 1.0000 |
| B2-regional | CLIPScore | 0.0012 | 0.0016 | 0.5865 |
| B2-regional | ImageReward | 0.0433 | 0.0916 | 0.6789 |
| B2-post | 7-seam SDR | 0.5543 | 8.4381 | 0.9384 |
| B2-post | 7-seam LPIPS | 0.0004 | 0.0066 | 0.9438 |
| B2-post | M3 Bleed (%) | 6.7607 | 221.1683 | 0.9703 |
| B2-post | One-sided v1 | 0.0000 | 1.0300 | 1.0000 |
| B2-post | CLIPScore | 0.0013 | 0.0014 | 0.5279 |
| B2-post | ImageReward | 0.1032 | 0.1213 | 0.5403 |
| B2-regional-M | 7-seam SDR | 0.2718 | 1.4581 | 0.8429 |
| B2-regional-M | 7-seam LPIPS | 0.0007 | 0.0046 | 0.8723 |
| B2-regional-M | M3 Bleed (%) | 0.0000 | 310.2120 | 1.0000 |
| B2-regional-M | One-sided v1 | 0.0000 | 0.6147 | 1.0000 |
| B2-regional-M | CLIPScore | 0.0011 | 0.0016 | 0.5937 |
| B2-regional-M | ImageReward | 0.0366 | 0.0934 | 0.7184 |

### S2C. Continuity-Stratum Paired Mean Shifts (`DieLineDiff − Baseline`, `preflight`)

| Stratum | Boxes | Reference | Δ 7-seam SDR ↓ | Δ 7-seam LPIPS ↓ | Δ M3 Bleed (pp) ↑ | Δ One-sided v1 ↓ | Δ CLIPScore ↑ | Δ ImageReward ↑ |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Continuous wraparound | 20 | B2-regional | -3.2643 | -0.0485 | 22.7384 | 0.4032 | 0.0386 | 0.1350 |
| Continuous wraparound | 20 | B2-post | -4.7395 | -0.1050 | 8.8892 | 0.2890 | 0.0012 | -0.1633 |
| Continuous wraparound | 20 | B2-regional-M | -3.2786 | -0.0448 | 22.0907 | 0.4290 | 0.0450 | 0.1799 |
| Non-continuous | 20 | B2-regional | -2.8686 | -0.0118 | 16.3524 | 0.2344 | 0.0340 | 0.0720 |
| Non-continuous | 20 | B2-post | -5.1443 | -0.0816 | 5.6748 | 0.0272 | -0.0284 | -0.1274 |
| Non-continuous | 20 | B2-regional-M | -2.9070 | -0.0073 | 15.8492 | 0.2432 | 0.0395 | 0.1322 |

---

## S3 Table. Complete Single-Factor Ablation Statistics (`A1–A13`) and Cap-to-Ring Texture Ratios ($N = 40$ Held-Out Briefs)

### S3A. Complete Paired Ablation Comparisons (`Ablation − DieLineDiff`)

| Ablation | Metric | Variant | Ablation Mean | DieLineDiff Mean | Mean Diff [BCa 95% CI] | HL Shift | Win/Tie/Loss | Wilcoxon Holm $p$ | Perm Holm $p$ |
| --- | --- | --- | ---: | ---: | --- | ---: | --- | ---: | ---: |
| A1 | L–B ΔE00 | preflight | 14.7812 | 4.3523 | 10.4290 [9.1145, 11.5781] | 10.4639 | 39/0/1 | 1.2e-10 | 0.0056 |
| A1 | Wrap L–B SDR | preflight | 5.2246 | 1.5556 | 3.6690 [3.2450, 4.0095] | 3.7183 | 39/0/1 | 1.2e-10 | 0.0056 |
| A1 | Wrap L–B LPIPS | preflight | 0.3195 | 0.2398 | 0.0797 [0.0567, 0.1077] | 0.0684 | 36/0/4 | 4.1e-07 | 0.0056 |
| A1 | 7-seam SDR | preflight | 2.3170 | 1.8413 | 0.4757 [0.3970, 0.5458] | 0.4770 | 39/0/1 | 2.9e-09 | 0.0056 |
| A1 | 7-seam LPIPS | preflight | 0.3516 | 0.3646 | -0.0130 [-0.0245, -0.0037] | -0.0078 | 16/0/24 | 1.0000 | 0.3312 |
| A2 | One-sided v1 | preflight | 1.6503 | 1.4550 | 0.1953 [-0.0324, 0.3335] | 0.2344 | 30/0/10 | 0.0637 | 0.5065 |
| A2 | 7-seam SDR | preflight | 6.5235 | 1.8413 | 4.6822 [4.4412, 4.9625] | 4.6168 | 40/0/0 | 1e-10 | 0.0056 |
| A2 | 7-seam LPIPS | preflight | 0.4833 | 0.3646 | 0.1188 [0.1074, 0.1320] | 0.1147 | 40/0/0 | 1e-10 | 0.0056 |
| A2 | Time (s/box) | preflight | 91.7043 | 54.6776 | 37.0267 [36.9804, 37.0720] | 37.0297 | 40/0/0 | 1e-10 | 0.0056 |
| A3 | Side CLIPScore | preflight | 0.7059 | 0.6952 | 0.0107 [-0.0007, 0.0229] | 0.0088 | 14/0/26 | 1.0000 | 1.0000 |
| A3 | M4 Repeat | preflight | 0.7765 | 0.7980 | -0.0215 [-0.0422, -0.0027] | -0.0170 | 16/0/24 | 1.0000 | 0.5729 |
| A4 | Orig Bleed (%) | preflight | 32.4866 | 60.6052 | -28.1186 [-29.6833, -26.8067] | -27.9032 | 40/0/0 | 1e-10 | 0.0056 |
| A4 | M3 Bleed (%) | preflight | 29.3524 | 52.0271 | -22.6747 [-23.9342, -21.4738] | -22.6392 | 40/0/0 | 1e-10 | 0.0056 |
| A4 | White Halo (%) | preflight | 31.7199 | 1.5743 | 30.1457 [30.1063, 30.1751] | 30.1473 | 40/0/0 | 1e-10 | 0.0056 |
| A4 | Color Jump (%) | preflight | 33.1107 | 31.0809 | 2.0298 [0.4205, 3.9854] | 1.6662 | 26/0/14 | 0.7667 | 0.5065 |
| A5 | Raw OOG (%) | raw | 0.0184 | 0.0154 | 0.0030 [9.2e-05, 0.0101] | 8e-06 | 16/10/14 | 1.0000 | 1.0000 |
| A5 | Raw RT ΔE00 | raw | 0.0683 | 0.0680 | 0.0004 [0.0002, 0.0008] | 0.0002 | 26/0/14 | 0.1653 | 0.0456 |
| A5 | CLIPScore | preflight | 0.6812 | 0.6812 | 2.8e-05 [-0.0013, 0.0014] | 2.9e-05 | +19/0/−21 | 1.0000 | 1.0000 |
| A5 | ImageReward | preflight | -1.6061 | -1.6158 | 0.0097 [0.0047, 0.0159] | 0.0090 | +26/0/−14 | 0.0546 | 0.0483 |
| A6 | Cap 6-seam ΔE00 | preflight | 5.9911 | 5.2861 | 0.7050 [0.6052, 0.8090] | 0.6960 | +40/0/−0 | 1e-10 | 0.0056 |
| A6 | Cap 6-seam LPIPS | preflight | 0.3931 | 0.3854 | 0.0077 [0.0052, 0.0101] | 0.0080 | +35/0/−5 | 2.9e-05 | 0.0056 |
| A6 | Time (s/box) | preflight | 60.6614 | 54.6776 | 5.9838 [5.8985, 6.0637] | 5.9806 | 40/0/0 | 1e-10 | 0.0056 |
| A6 | Peak VRAM (MiB) | preflight | 11519.3760 | 10520.3448 | 999.0313 [999.0313, 999.0313] | 999.0313 | 40/0/0 | 1e-10 | 0.0056 |
| A7 | Cap 6-seam ΔE00 | preflight | 11.1731 | 5.2861 | 5.8870 [5.3575, 6.4262] | 5.8607 | 40/0/0 | 1e-10 | 0.0056 |
| A7 | Cap 6-seam LPIPS | preflight | 0.4052 | 0.3854 | 0.0199 [0.0172, 0.0224] | 0.0199 | 40/0/0 | 1e-10 | 0.0056 |
| A7 | 7-seam SDR | preflight | 3.6264 | 1.8413 | 1.7852 [1.6374, 1.9426] | 1.7622 | 40/0/0 | 1e-10 | 0.0056 |
| A7 | 7-seam LPIPS | preflight | 0.3816 | 0.3646 | 0.0170 [0.0147, 0.0192] | 0.0170 | 40/0/0 | 1e-10 | 0.0056 |
| A7 | Cap Bleed (%) | preflight | 57.5240 | 59.2606 | -1.7366 [-3.7558, 0.0806] | -1.5682 | 28/0/12 | 0.9344 | 1.0000 |
| A8 | Top Interior Texture Energy | preflight | 0.0006 | 0.0029 | -0.0023 [-0.0027, -0.0021] | -0.0023 | 40/0/0 | 1e-10 | 0.0056 |
| A8 | Bottom Interior Texture Energy | preflight | 0.0005 | 0.0027 | -0.0022 [-0.0025, -0.0020] | -0.0022 | 40/0/0 | 1e-10 | 0.0056 |
| A8 | Cap 6-seam ΔE00 | preflight | 6.2695 | 5.2861 | 0.9834 [0.9077, 1.0629] | 0.9805 | 40/0/0 | 1e-10 | 0.0056 |
| A8 | Cap 6-seam LPIPS | preflight | 0.4264 | 0.3854 | 0.0411 [0.0337, 0.0482] | 0.0413 | 38/0/2 | 1e-09 | 0.0056 |
| A8 | One-sided v1 | preflight | 1.8335 | 1.4550 | 0.3785 [0.2968, 0.4787] | 0.3656 | 39/1/0 | 1.2e-10 | 0.0056 |
| A8 | F–T v1 | preflight | 1.3539 | 1.1575 | 0.1964 [0.1486, 0.2642] | 0.1720 | 38/2/0 | 2.3e-10 | 0.0056 |
| A8 | B–Btm v1 | preflight | 1.6174 | 1.1494 | 0.4680 [0.3811, 0.5728] | 0.4418 | 40/0/0 | 1e-10 | 0.0056 |
| A9 | One-sided v1 | preflight | 1.4501 | 1.4550 | -0.0049 [-0.0120, -0.0004] | 0.0000 | 5/24/11 | 1.0000 | 1.0000 |
| A9 | Cap 6-seam ΔE00 | preflight | 5.4585 | 5.2861 | 0.1723 [0.1400, 0.2045] | 0.1749 | 37/0/3 | 2.9e-09 | 0.0056 |
| A9 | Cap 6-seam LPIPS | preflight | 0.3885 | 0.3854 | 0.0031 [0.0014, 0.0058] | 0.0019 | 27/0/13 | 0.0891 | 0.0704 |
| A10 | Top 9–12 mm Ref Energy | preflight | 0.0019 | 0.0027 | -0.0008 [-0.0009, -0.0007] | -0.0008 | 40/0/0 | 1e-10 | 0.0056 |
| A10 | Bottom 9–12 mm Ref Energy | preflight | 0.0017 | 0.0025 | -0.0008 [-0.0008, -0.0007] | -0.0008 | 40/0/0 | 1e-10 | 0.0056 |
| A10 | One-sided v1 | preflight | 1.5017 | 1.4550 | 0.0468 [0.0323, 0.0656] | 0.0430 | 28/12/0 | 2e-07 | 0.0056 |
| A10 | Top Cap-to-Ring Texture Ratio | preflight | 0.7398 | 1.0497 | -0.3099 [-0.3331, -0.2884] | -0.3070 | +0/0/−40 | 1e-10 | 0.0056 |
| A10 | Bottom Cap-to-Ring Texture Ratio | preflight | 0.6748 | 0.9735 | -0.2987 [-0.3258, -0.2729] | -0.2959 | +0/0/−40 | 1e-10 | 0.0056 |
| A11 | Top 0–3 mm Edge Energy | preflight | 0.0016 | 0.0016 | 5.5e-06 [5.7e-07, 1.2e-05] | 2.3e-06 | +22/0/−18 | 1.0000 | 1.0000 |
| A11 | Bottom 0–3 mm Edge Energy | preflight | 0.0019 | 0.0019 | -6.8e-06 [-1.6e-05, -1.6e-06] | -2.2e-06 | +20/0/−20 | 1.0000 | 0.7349 |
| A11 | Time (s/box) | preflight | 56.6157 | 54.6776 | 1.9381 [1.8900, 1.9926] | 1.9330 | 40/0/0 | 1e-10 | 0.0056 |
| A12 | 7-seam LPIPS | preflight | 0.3675 | 0.3646 | 0.0029 [0.0010, 0.0068] | 0.0000 | 7/33/0 | 0.2969 | 0.3100 |
| A12 | Cap 6-seam LPIPS | preflight | 0.3887 | 0.3854 | 0.0034 [0.0012, 0.0080] | 0.0000 | 7/33/0 | 0.2969 | 0.3100 |
| A12 | One-sided v1 | preflight | 1.4550 | 1.4550 | 0.0000 [0.0000, 0.0000] | 0.0000 | +0/40/−0 | 1.0000 | 1.0000 |
| A13 | One-sided v1 | preflight | 1.4619 | 1.4550 | 0.0070 [6.2e-05, 0.0322] | 0.0000 | 3/36/1 | 1.0000 | 1.0000 |
| A13 | B–Btm v1 | preflight | 1.1542 | 1.1494 | 0.0048 [0.0016, 0.0132] | 0.0000 | 8/32/0 | 0.1641 | 0.1680 |
| A13 | F–T v1 | preflight | 1.1639 | 1.1575 | 0.0065 [0.0000, 0.0330] | 0.0000 | 2/38/0 | 1.0000 | 1.0000 |
| A13 | Cap 6-seam LPIPS | preflight | 0.3854 | 0.3854 | 5.6e-05 [-0.0010, 0.0005] | 0.0000 | +6/30/−4 | 1.0000 | 1.0000 |

### S3B. Cap-to-Ring Interior Texture Energy Ratios Across All 20 Evaluated Methods (`preflight`)

| Method | Cap Face | Mean Ratio | P25 | Median (P50) | P75 | P90 | Max |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | Top (T) | 1.0497 | 0.7683 | 1.0203 | 1.2965 | 1.6049 | 2.2061 |
| DieLineDiff | Bottom (Btm) | 0.9735 | 0.6875 | 0.8998 | 1.2020 | 1.4421 | 2.8809 |
| B2 | Top (T) | 0.8324 | 0.6699 | 0.8161 | 0.9943 | 1.1105 | 1.4303 |
| B2 | Bottom (Btm) | 0.9310 | 0.7389 | 0.8940 | 1.0326 | 1.2584 | 3.2241 |
| B2-post | Top (T) | 0.8330 | 0.6694 | 0.8145 | 0.9994 | 1.1103 | 1.4266 |
| B2-post | Bottom (Btm) | 0.9307 | 0.7298 | 0.9069 | 1.0331 | 1.2532 | 3.2243 |
| B2-regional | Top (T) | 1.2161 | 0.8897 | 1.0611 | 1.5469 | 1.8404 | 2.7894 |
| B2-regional | Bottom (Btm) | 1.0321 | 0.8050 | 0.9652 | 1.2661 | 1.4950 | 1.9282 |
| SyncMVD | Top (T) | 0.2920 | 0.0006 | 0.0072 | 0.1941 | 0.6793 | 11.5246 |
| SyncMVD | Bottom (Btm) | 0.8841 | 0.0016 | 0.1988 | 0.7237 | 2.5913 | 20.9005 |
| Paint3D | Top (T) | 0.0650 | 0.0040 | 0.0079 | 0.0194 | 0.1521 | 1.2493 |
| Paint3D | Bottom (Btm) | 0.4160 | 0.0114 | 0.3122 | 0.6091 | 0.9791 | 2.2697 |
| B2-regional-M | Top (T) | 1.1143 | 0.8315 | 0.9697 | 1.3860 | 1.6915 | 2.0766 |
| B2-regional-M | Bottom (Btm) | 0.9880 | 0.7874 | 0.9587 | 1.1891 | 1.3266 | 2.1089 |
| A1 | Top (T) | 0.9597 | 0.6962 | 0.9205 | 1.1440 | 1.5631 | 2.3184 |
| A1 | Bottom (Btm) | 0.8366 | 0.6802 | 0.8335 | 1.0552 | 1.2046 | 1.5262 |
| A2 | Top (T) | 1.1008 | 0.6947 | 0.9654 | 1.3628 | 1.9643 | 2.6598 |
| A2 | Bottom (Btm) | 1.0088 | 0.7108 | 0.9699 | 1.2357 | 1.4295 | 3.1325 |
| A3 | Top (T) | 0.9750 | 0.7262 | 0.9495 | 1.2357 | 1.4853 | 2.1316 |
| A3 | Bottom (Btm) | 0.9099 | 0.7495 | 0.8736 | 1.0740 | 1.3836 | 1.9458 |
| A4 | Top (T) | 1.6464 | 0.7236 | 1.2393 | 2.1406 | 3.4372 | 6.5214 |
| A4 | Bottom (Btm) | 1.3267 | 0.5466 | 1.0893 | 1.8682 | 2.6313 | 4.1875 |
| A5 | Top (T) | 1.0665 | 0.8270 | 1.0234 | 1.3113 | 1.6181 | 2.2643 |
| A5 | Bottom (Btm) | 0.9785 | 0.7009 | 0.9299 | 1.1822 | 1.4935 | 2.9036 |
| A6 | Top (T) | 1.1498 | 0.8957 | 1.1510 | 1.4158 | 1.7087 | 1.9589 |
| A6 | Bottom (Btm) | 1.1269 | 0.8501 | 1.0719 | 1.3671 | 1.6125 | 2.9539 |
| A7 | Top (T) | 1.0041 | 0.7798 | 0.9787 | 1.1572 | 1.5336 | 2.0445 |
| A7 | Bottom (Btm) | 0.9144 | 0.6645 | 0.8339 | 1.1002 | 1.4528 | 2.7461 |
| A8 | Top (T) | 0.1963 | 0.0786 | 0.2057 | 0.2849 | 0.3590 | 0.7026 |
| A8 | Bottom (Btm) | 0.1684 | 0.0428 | 0.1388 | 0.2400 | 0.3746 | 1.0040 |
| A9 | Top (T) | 1.1389 | 0.8771 | 1.0571 | 1.3956 | 1.7479 | 2.2431 |
| A9 | Bottom (Btm) | 1.0316 | 0.7781 | 0.9582 | 1.2440 | 1.5769 | 2.2720 |
| A10 | Top (T) | 0.7398 | 0.5501 | 0.6972 | 0.9055 | 1.2004 | 1.9725 |
| A10 | Bottom (Btm) | 0.6748 | 0.4377 | 0.6150 | 0.7886 | 1.0362 | 2.3123 |
| A11 | Top (T) | 1.0466 | 0.7748 | 1.0217 | 1.2784 | 1.5882 | 2.2593 |
| A11 | Bottom (Btm) | 0.9734 | 0.6796 | 0.9140 | 1.2073 | 1.4453 | 2.9236 |
| A12 | Top (T) | 1.1267 | 0.8241 | 1.0373 | 1.3629 | 1.6340 | 4.8598 |
| A12 | Bottom (Btm) | 1.0046 | 0.7011 | 0.9118 | 1.2041 | 1.4664 | 2.8809 |
| A13 | Top (T) | 1.0062 | 0.7537 | 0.9618 | 1.2235 | 1.5607 | 2.2061 |
| A13 | Bottom (Btm) | 0.9487 | 0.6752 | 0.8847 | 1.1674 | 1.3936 | 2.8809 |

---

## S4 Table. Complete Two-Sided Crease Symmetry, Exploratory Paired Comparisons, Fold Dominance, Stress Medians, and Eight-Box Trade-Off Decomposition

### S4 Overview. Consolidated One-Sided `v1` and Descriptive Two-Sided Crease Symmetry Summary ($N = 40$ Held-Out Briefs; **S1 Data**)

| Method | One-sided v1 ↓ | Mean $d$ ↓ | Blur Rate (%) ↓ | Exploratory ΔBlur vs. Method (pp) [BCa CI], $p$ | Exploratory Δ$d$ vs. Method [BCa CI], $p$ | Ring-8 Median $E/R$ (O / B) | B–R Medians B / R (O) | Cap Medians F–T(T) / B–Btm(Btm) (O) |
| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- |
| **Compared methods (7)** | | | | | | | | |
| DieLineDiff | 1.455 | 0.362 | **9.3** | — | — | 0.992 / 1.020 | 1.098 / 1.137 | 0.615 / 0.804 |
| B2-regional-M | **1.119** | 0.415 | 15.8 | −6.6 [−10.6, −3.7], 0.00024 | −0.053 [−0.103, +0.007], 0.022 | 0.749 / 0.790 | 0.712 / 0.785 | 0.663 / 0.704 |
| B2-regional | 1.136 | 0.436 | 18.0 | −8.8 [−12.7, −5.4], $1.8 \times 10^{-5}$ | −0.074 [−0.124, −0.013], 0.0022 | 0.739 / 0.789 | 0.693 / 0.797 | 0.681 / 0.610 |
| B2-post | 1.297 | 0.804 | 43.6 | −34.3 [−40.4, −28.8], $1.8 \times 10^{-12}$ | −0.442 [−0.551, −0.350], $5.5 \times 10^{-12}$ | 0.552 / 0.623 | 0.420 / 0.660 | 0.617 / 0.475 |
| B2 | 1.298 | 0.806 | 43.6 | −34.3 [−40.4, −28.8], $1.8 \times 10^{-12}$ | −0.444 [−0.552, −0.352], $5.5 \times 10^{-12}$ | 0.551 / 0.622 | 0.419 / 0.660 | 0.614 / 0.472 |
| Paint3D | 1.189 | 2.093 | 67.8 | −58.6 [−63.5, −53.8], $1.8 \times 10^{-12}$ | −1.731 [−1.989, −1.494], $1.8 \times 10^{-12}$ | 0.148 / 0.248 | 0.035 / 0.301 | 0.960 / 0.540 |
| SyncMVD | 1.358 | 2.138 | 56.3 | −47.0 [−52.6, −39.7], $1.8 \times 10^{-11}$ | −1.776 [−2.071, −1.443], $9.1 \times 10^{-12}$ | 0.124 / 0.213 | 0.020 / 0.184 | 1.107 / 1.000 |
| **Ablations audited (3)** | | | | | | | | |
| A1 (no circular pad) | 1.353 | 0.311 | 7.4 | +1.8 [+0.2, +3.7], 0.055 | +0.050 [+0.014, +0.097], 0.042 | 1.001 / 1.027 | 1.122 / 1.078 | 0.658 / 0.842 |
| A3 (single ring prompt) | 1.443 | 0.406 | 11.8 | −2.5 [−4.9, −0.1], 0.059 | −0.044 [−0.096, +0.012], 0.132 | 1.002 / 1.024 | 1.115 / 1.137 | 0.589 / 0.808 |
| A10 (no cap texture uplift) | 1.502 | 0.348 | 7.3 | +2.0 [+1.2, +3.2], 0.00011 | +0.014 [+0.007, +0.021], 0.00068 | 0.992 / 1.020 | 1.098 / 1.137 | 0.796 / 1.034 |

*Notes:* Paired differences are `DieLineDiff − Reference` (negative values favor DieLineDiff) and are explicitly **exploratory, not pre-specified** (unadjusted two-sided Wilcoxon $p$). For `B2-regional-M`, Hodges–Lehmann shift on $d$ is −0.073 (BCa 95% CI [−0.118, −0.013]). Aggregation **O** takes medians over all box×seed×side observations ($n = 960$ for Ring-8, $n = 120$ per fold side); aggregation **B** averages three seeds per box-side first ($n = 320$ for Ring-8).

### S4A. Grouped Two-Sided Energy Ratios Under Observation-Level (O) and Box-Averaged (B) Aggregations (**S1 Data**)

| Method | Group | O: N | O: Median E/R | O: P10 | O: P90 | O: Blur (%) | B: N | B: Median E/R | B: P10 | B: P90 | B: Box-Mean Blur (%) | B: Mean<0.5 Share (%) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | Ring (8 sides) | 960 | 0.9921 | 0.6465 | 1.4784 | 4.27 | 320 | 1.0201 | 0.8497 | 1.3254 | 4.27 | 1.25 |
| DieLineDiff | Cap (2 sides) | 240 | 0.7269 | 0.2380 | 1.0831 | 29.17 | 80 | 0.6918 | 0.4073 | 0.9585 | 29.17 | 16.25 |
| DieLineDiff | All (10 sides) | 1200 | 0.9512 | 0.5193 | 1.4273 | 9.25 | 400 | 0.9815 | 0.6691 | 1.2729 | 9.25 | 4.25 |
| B2 | Ring (8 sides) | 960 | 0.5513 | 0.1858 | 1.1799 | 44.27 | 320 | 0.6218 | 0.3112 | 1.0654 | 44.27 | 33.13 |
| B2 | Cap (2 sides) | 240 | 0.5624 | 0.1913 | 0.9193 | 40.83 | 80 | 0.5657 | 0.3332 | 0.7655 | 40.83 | 26.25 |
| B2 | All (10 sides) | 1200 | 0.5569 | 0.1871 | 1.1290 | 43.58 | 400 | 0.6096 | 0.3157 | 1.0282 | 43.58 | 31.75 |
| B2-post | Ring (8 sides) | 960 | 0.5520 | 0.1866 | 1.1794 | 44.38 | 320 | 0.6231 | 0.3128 | 1.0608 | 44.38 | 32.81 |
| B2-post | Cap (2 sides) | 240 | 0.5619 | 0.1917 | 0.9230 | 40.42 | 80 | 0.5663 | 0.3366 | 0.7653 | 40.42 | 26.25 |
| B2-post | All (10 sides) | 1200 | 0.5574 | 0.1873 | 1.1332 | 43.58 | 400 | 0.6103 | 0.3160 | 1.0285 | 43.58 | 31.50 |
| B2-regional | Ring (8 sides) | 960 | 0.7386 | 0.4357 | 1.1079 | 15.31 | 320 | 0.7886 | 0.5076 | 0.9514 | 15.31 | 9.38 |
| B2-regional | Cap (2 sides) | 240 | 0.6409 | 0.3848 | 1.0475 | 28.75 | 80 | 0.6950 | 0.4949 | 0.8745 | 28.75 | 11.25 |
| B2-regional | All (10 sides) | 1200 | 0.7190 | 0.4227 | 1.0997 | 18.00 | 400 | 0.7544 | 0.5031 | 0.9475 | 18.00 | 9.75 |
| B2-regional-M | Ring (8 sides) | 960 | 0.7490 | 0.4496 | 1.1032 | 14.79 | 320 | 0.7902 | 0.5107 | 0.9636 | 14.79 | 9.38 |
| B2-regional-M | Cap (2 sides) | 240 | 0.6929 | 0.4185 | 1.0091 | 20.00 | 80 | 0.6878 | 0.5769 | 0.8936 | 20.00 | 1.25 |
| B2-regional-M | All (10 sides) | 1200 | 0.7342 | 0.4410 | 1.0849 | 15.83 | 400 | 0.7638 | 0.5439 | 0.9521 | 15.83 | 7.75 |
| SyncMVD | Ring (8 sides) | 960 | 0.1244 | 0.0028 | 1.1626 | 68.33 | 320 | 0.2131 | 0.0069 | 1.1501 | 68.33 | 66.25 |
| SyncMVD | Cap (2 sides) | 240 | 1.0000 | 0.5577 | 1.5047 | 7.92 | 80 | 1.0000 | 0.8952 | 1.5484 | 7.92 | 0.00 |
| SyncMVD | All (10 sides) | 1200 | 0.3039 | 0.0035 | 1.2374 | 56.25 | 400 | 0.4147 | 0.0085 | 1.2140 | 56.25 | 53.00 |
| Paint3D | Ring (8 sides) | 960 | 0.1484 | 0.0056 | 0.8789 | 76.04 | 320 | 0.2477 | 0.0218 | 0.6711 | 76.04 | 80.00 |
| Paint3D | Cap (2 sides) | 240 | 0.6894 | 0.0436 | 2.0452 | 35.00 | 80 | 0.7749 | 0.4102 | 1.7304 | 35.00 | 26.25 |
| Paint3D | All (10 sides) | 1200 | 0.2260 | 0.0071 | 1.0277 | 67.83 | 400 | 0.3189 | 0.0281 | 0.9202 | 67.83 | 69.25 |
| A1 | Ring (8 sides) | 960 | 1.0006 | 0.6834 | 1.4433 | 4.17 | 320 | 1.0271 | 0.8372 | 1.2973 | 4.17 | 0.94 |
| A1 | Cap (2 sides) | 240 | 0.7731 | 0.3709 | 1.1845 | 20.42 | 80 | 0.8003 | 0.4689 | 1.0619 | 20.42 | 12.50 |
| A1 | All (10 sides) | 1200 | 0.9696 | 0.5759 | 1.3994 | 7.42 | 400 | 0.9948 | 0.7285 | 1.2643 | 7.42 | 3.25 |
| A3 | Ring (8 sides) | 960 | 1.0018 | 0.5931 | 1.5254 | 6.98 | 320 | 1.0240 | 0.7562 | 1.3830 | 6.98 | 0.94 |
| A3 | Cap (2 sides) | 240 | 0.6762 | 0.2065 | 1.1578 | 30.83 | 80 | 0.7147 | 0.3870 | 1.0535 | 30.83 | 23.75 |
| A3 | All (10 sides) | 1200 | 0.9534 | 0.4345 | 1.4415 | 11.75 | 400 | 0.9854 | 0.6188 | 1.3349 | 11.75 | 5.50 |
| A10 | Ring (8 sides) | 960 | 0.9921 | 0.6465 | 1.4784 | 4.27 | 320 | 1.0201 | 0.8497 | 1.3254 | 4.27 | 1.25 |
| A10 | Cap (2 sides) | 240 | 0.9214 | 0.2752 | 1.5749 | 19.17 | 80 | 0.9153 | 0.5742 | 1.3257 | 19.17 | 7.50 |
| A10 | All (10 sides) | 1200 | 0.9872 | 0.5785 | 1.4938 | 7.25 | 400 | 1.0089 | 0.7853 | 1.3254 | 7.25 | 2.50 |

### S4B. Exploratory Box-Level Paired Comparisons on $d$ and Near-Crease Blur Rate (**S1 Data**; *exploratory, not pre-specified*)

| Metric | Reference | DieLineDiff Mean | Reference Mean | Mean Diff [BCa 95% CI] | HL Shift [BCa 95% CI] | Win/Tie/Loss | Unadjusted Wilcoxon $p$ |
| --- | --- | ---: | ---: | --- | --- | --- | ---: |
| Mean d | B2 | 0.3618 | 0.8056 | -0.4438 [-0.5524, -0.3518] | -0.4078 [-0.5440, -0.3021] | 39/0/1 | 5.457e-12 |
| Blur Rate (%) | B2 | 9.25 | 43.58 | -34.33 [-40.42, -28.83] | -33.33 [-38.33, -26.67] | 40/0/0 | 1.819e-12 |
| Mean d | B2-post | 0.3618 | 0.8038 | -0.4420 [-0.5508, -0.3502] | -0.4072 [-0.5445, -0.3009] | 39/0/1 | 5.457e-12 |
| Blur Rate (%) | B2-post | 9.25 | 43.58 | -34.33 [-40.42, -28.83] | -33.33 [-38.33, -26.67] | 40/0/0 | 1.819e-12 |
| Mean d | B2-regional | 0.3618 | 0.4355 | -0.0737 [-0.1243, -0.0127] | -0.0892 [-0.1295, -0.0345] | 30/0/10 | 0.002166 |
| Blur Rate (%) | B2-regional | 9.25 | 18.00 | -8.75 [-12.67, -5.42] | -8.33 [-13.33, -5.83] | 30/6/4 | 1.789e-05 |
| Mean d | B2-regional-M | 0.3618 | 0.4151 | -0.0533 [-0.1034, 0.0068] | -0.0728 [-0.1182, -0.0134] | 28/0/12 | 0.02155 |
| Blur Rate (%) | B2-regional-M | 9.25 | 15.83 | -6.58 [-10.58, -3.67] | -5.00 [-8.33, -1.67] | 27/4/9 | 0.0002443 |
| Mean d | SyncMVD | 0.3618 | 2.1376 | -1.7758 [-2.0710, -1.4428] | -1.7988 [-2.1647, -1.4341] | 38/0/2 | 9.095e-12 |
| Blur Rate (%) | SyncMVD | 9.25 | 56.25 | -47.00 [-52.58, -39.67] | -50.00 [-55.00, -41.67] | 37/1/2 | 1.819e-11 |
| Mean d | Paint3D | 0.3618 | 2.0927 | -1.7308 [-1.9890, -1.4936] | -1.7014 [-1.9674, -1.4405] | 40/0/0 | 1.819e-12 |
| Blur Rate (%) | Paint3D | 9.25 | 67.83 | -58.58 [-63.46, -53.83] | -58.33 [-61.67, -51.67] | 40/0/0 | 1.819e-12 |
| Mean d | A1 | 0.3618 | 0.3114 | 0.0504 [0.0142, 0.0973] | 0.0342 [0.0016, 0.0780] | 15/0/25 | 0.04219 |
| Blur Rate (%) | A1 | 9.25 | 7.42 | 1.83 [0.17, 3.67] | 1.67 [0.00, 3.33] | 12/8/20 | 0.05474 |
| Mean d | A3 | 0.3618 | 0.4057 | -0.0439 [-0.0956, 0.0119] | -0.0377 [-0.0998, 0.0084] | 21/0/19 | 0.1316 |
| Blur Rate (%) | A3 | 9.25 | 11.75 | -2.50 [-4.92, -0.08] | -2.50 [-5.00, 0.00] | 21/5/14 | 0.05917 |
| Mean d | A10 | 0.3618 | 0.3482 | 0.0136 [0.0066, 0.0209] | 0.0130 [0.0060, 0.0204] | 13/0/27 | 0.0006755 |
| Blur Rate (%) | A10 | 9.25 | 7.25 | 2.00 [1.17, 3.17] | 1.67 [0.00, 3.33] | 1/22/17 | 0.0001068 |

*Note:* Differences are DieLineDiff − Reference; negative values favor DieLineDiff. Win/Tie/Loss counts boxes where DieLineDiff is lower / equal / higher than the reference ($N = 40$).

### S4C. Per-Fold `v1` Dominance Counts and `B–R` Quantiles (**S1 Data**, 120 Box-Seeds)

| Method | Fold | Box-Seeds | Mean Box v1 | Mean Fold v1 | Sole-Max Count | Share (%) | B-Side E/R Med / P90 (O) | R-Side E/R Med / P90 (O) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| DieLineDiff | F-L | 120 | 1.4550 | 1.0838 | 15 | 12.50 | — | — |
| DieLineDiff | F-R | 120 | 1.4550 | 1.0944 | 18 | 15.00 | — | — |
| DieLineDiff | B-R | 120 | 1.4550 | 1.2292 | 41 | 34.17 | 1.0981 / 1.6932 | 1.1370 / 1.4995 |
| DieLineDiff | F-T | 120 | 1.4550 | 1.1575 | 18 | 15.00 | — | — |
| DieLineDiff | B-Btm | 120 | 1.4550 | 1.1494 | 28 | 23.33 | — | — |
| DieLineDiff | tied_max | 120 | 1.4550 | — | 0 | 0.00 | — | — |
| B2-regional-M | F-L | 120 | 1.1189 | 1.0467 | 45 | 37.50 | — | — |
| B2-regional-M | F-R | 120 | 1.1189 | 1.0046 | 4 | 3.33 | — | — |
| B2-regional-M | B-R | 120 | 1.1189 | 1.0197 | 9 | 7.50 | 0.7116 / 0.9444 | 0.7854 / 1.1878 |
| B2-regional-M | F-T | 120 | 1.1189 | 1.0136 | 12 | 10.00 | — | — |
| B2-regional-M | B-Btm | 120 | 1.1189 | 1.0605 | 36 | 30.00 | — | — |
| B2-regional-M | tied_max | 120 | 1.1189 | — | 14 | 11.67 | — | — |

### S4D. Out-of-Domain Stress Test Per-Fold Median Energy Ratios (`S2-001` through `S2-010`, Seed 7777, Descriptive; **S1 Data**)

| Method | F–T (F / T) | B–Btm (B / Btm) | F–L (F / L) | F–R (F / R) | B–R (B / R) |
| --- | --- | --- | --- | --- | --- |
| DieLineDiff | 0.3871 / 0.1977 | 0.1754 / 0.0570 | 0.9641 / 0.9527 | 1.5921 / 1.1625 | 2.1519 / 0.7938 |
| B2-post | 0.3658 / 0.7194 | 0.0773 / 0.8641 | 0.3571 / 0.6152 | 0.4757 / 0.2006 | 0.1118 / 0.5868 |
| B2-regional | 0.4052 / 0.9754 | 0.8644 / 0.6789 | 0.5950 / 0.6244 | 0.3999 / 0.5980 | 0.8487 / 0.4073 |
| B2-regional-M | 0.4558 / 0.9939 | 0.9262 / 0.7256 | 0.5982 / 0.6815 | 0.4094 / 0.6068 | 0.7944 / 0.4476 |

### S4E. Controlled Eight-Box Development-Set Band-Energy Decomposition (8 Briefs, Seed 42, 64 Side-Ring Fold Sides, Descriptive Only; **S1 Data**)

| Configuration | 8-Box v1 ↓ | Ring E/R Med [P10, P90] | Mean \|log(E/R)\| ↓ | ΔE RMS Mean / Med (%) | ΔR RMS Mean / Med (%) | ΔE Energy Mean / Med (%) | ΔR Energy Mean / Med (%) | M4 Mean | ΔM4 |
| --- | ---: | --- | ---: | --- | --- | --- | --- | ---: | ---: |
| Unguided control (`zero`) | 1.4736 | 0.9667 [0.7133, 1.4721] | 0.2273 | +0.00 / +0.00 | +0.00 / +0.00 | +0.00 / +0.00 | +0.00 / +0.00 | 0.8095 | +0.0000 |
| Guided schedule 1 (`L1_c50_p30`) | 1.2281 | 0.8531 [0.6469, 1.1818] | 0.2533 | +4.61 / +4.62 | +13.42 / +11.94 | +9.50 / +9.44 | +29.26 / +25.32 | 0.8301 | +0.0206 |
| Guided schedule 2 (`L1_r35_75_p40`) | 1.1723 | 0.8198 [0.5990, 1.1202] | 0.2875 | +5.10 / +5.47 | +17.78 / +15.46 | +10.53 / +11.24 | +39.92 / +33.31 | 0.8320 | +0.0226 |
| Guided schedule 3 (`L1_r35_100_p50`) | 1.1209 | 0.7619 [0.5544, 1.0502] | 0.3322 | +6.52 / +6.52 | +23.93 / +21.21 | +13.56 / +13.46 | +55.69 / +46.91 | 0.8271 | +0.0177 |
| Guided schedule 4 (`L3_c50_e25`) | 1.1890 | 0.8285 [0.6207, 1.1233] | 0.2791 | +4.52 / +4.56 | +16.10 / +14.24 | +9.32 / +9.33 | +35.72 / +30.50 | 0.8315 | +0.0220 |
| Guided schedule 5 (`L3_c50_e35`) | 1.1725 | 0.8088 [0.6065, 1.1062] | 0.2903 | +4.55 / +4.60 | +17.36 / +14.94 | +9.38 / +9.41 | +38.81 / +32.11 | 0.8316 | +0.0221 |
| Guided schedule 6 (`L3_r75_e25`) | 1.1463 | 0.7916 [0.5776, 1.0817] | 0.3124 | +5.22 / +5.69 | +20.25 / +17.23 | +10.80 / +11.71 | +46.22 / +37.43 | 0.8253 | +0.0158 |
| Guided schedule 7 (`L3_r75_e50`) | 1.1211 | 0.7683 [0.5580, 1.0484] | 0.3393 | +5.43 / +5.58 | +23.02 / +19.54 | +11.25 / +11.47 | +53.43 / +42.89 | 0.8219 | +0.0124 |
| Guided schedule 8 (`L1_r75_vonly`) | 1.1666 | 0.8159 [0.5937, 1.1381] | 0.2863 | +5.44 / +5.45 | +18.05 / +14.80 | +11.25 / +11.20 | +40.58 / +31.80 | 0.8312 | +0.0218 |
| Endpoint-only control (`L2_only_e50`) | 1.3423 | 0.8830 [0.6864, 1.2730] | 0.2403 | -1.16 / -0.85 | +4.27 / +3.30 | -2.27 / -1.70 | +8.85 / +6.71 | 0.8183 | +0.0089 |

*Notes:* Configuration identifiers in parentheses match rows of the archived development-set band-decomposition table in **S1 Data** verbatim for audit traceability. All relative changes (`ΔE`, `ΔR`) are paired against `zero` per box and fold side before averaging/median aggregation across the 64 ring fold sides.

---

## S1 Data. Minimal Underlying Dataset

Zenodo has reserved DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557) for the benchmark data and reproduction code. The record will be made public upon publication. The [archived source code](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff) identifies the exact revision used for the archive. The archive comprises the underlying data needed to reproduce every table, statistical test, and figure: (1) the 60 structured packaging briefs (10 development, 40 held-out test, and 10 out-of-domain stress briefs), (2) per-box `raw` and `preflight` metric CSV tables and paired Wilcoxon/permutation/BCa JSON statistical logs, (3) per-fold-side two-sided energy ratio tables (`O` and `B` summaries, exploratory paired intervals, fold-dominance counts, and eight-box development-set band-energy decomposition tables), (4) pinned die-line topology and model SHA-256 manifests, and (5) archived `raw` and `preflight` atlas PNG datasets.

---

## S1 Fig. Coordinate Registration Schematic

**S1 Fig.** **Physical-to-latent coordinate registration for the 70 × 45 × 160 mm RTE carton.** Left: full flat die-line showing the six printable faces (`L`, `F`, `R`, `B`, `T`, `Btm`), 3.0 mm bleed boundary, and structural flaps. Center: 1280 × 1024 cylindrical side-ring latent layout with 10–12 mm open vertical bleed buffers. Right: 2× local cap canvas showing direct 16-latent frozen ring strip abutment (`0` halo cells) and native-resolution ring-to-cap bleed mapping.

---

## S2 Fig. Additional Qualitative Original-Pixel Comparison Boards

**S2 Fig.** **Supplementary original-pixel comparisons across additional held-out test briefs (`E01-015`, `E01-016`, and sparse-margin `E01-047`, seed 42) and out-of-domain stress briefs (`S2-001` and `S2-002`, seed 7777; frozen `preflight` outputs).** Crops are displayed at matched physical scale using integer nearest-neighbor pixel replication without smoothing interpolation (2× for 6.4 px/mm grids: DieLineDiff, `B2-regional-M`, `B2-regional`; 3× for 128/31 px/mm grids: `B2-post`, `Paint3D`, `SyncMVD`), with exterior tick marks marking seam, fold, and trim positions without occluding pixels, illustrating both seam/bleed continuity and high-contrast cap-side damping failure modes.

---

## S3 Fig. Descriptive Two-Sided Crease Symmetry and Controlled Development-Set Trade-Off Analysis

**S3 Fig.** **Descriptive two-sided crease symmetry and controlled development-set trade-off analysis.** (a) Natural-log energy ratios $\ln(E/R)$ across the five native folds for all seven compared methods ($N = 40$ held-out test briefs, 120 box-seed observations per fold side; dashed line marks $E/R = 1$). Boxplots and whiskers are computed over all observations, while the vertical display range is truncated to $[-4, 3]$ so differences between DieLineDiff and `B2-regional-M` remain legible; marginal arrows annotate the total number of out-of-range observations per fold side across the seven methods (508 below $-4$ and 3 above $3$ overall). (b) Descriptive eight-box development-set sensitivity sweep (8 boxes, seed 42, descriptive) plotting one-sided `v1` against side-ring median $E/R$, colored by inter-face repetition drift ($\Delta\text{M4}$).
