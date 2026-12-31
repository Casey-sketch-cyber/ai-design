# Experiment details for the DieLineDiff paper

This document holds what the paper leaves out: the settings, all test results, the further variants of the method and the additional measures, also where they do not favor the method. The tables are computed from the archived result files by [`paper/make_details.py`](../paper/make_details.py). Unless stated otherwise, values are means over 40 test designs, each averaged over three runs, and square brackets show 95% confidence intervals.

[Names](#1-names-in-the-paper-and-in-the-code) · [Settings](#2-settings-of-dielinediff) · [Compared methods](#3-compared-methods) · [Designs](#4-designs-and-runs) · [Measures](#5-measures) · [Results](#6-results-for-the-test-designs) · [Limits fixed before the tests](#7-what-was-fixed-before-the-tests-and-what-came-out) · [Further variants](#8-further-variants-of-the-method) · [Folds](#9-folds) · [New products](#10-new-product-categories) · [Tests](#11-statistical-tests) · [Figures](#12-how-the-pictures-were-chosen) · [Rebuild](#13-rebuilding-this-document)

## 1 Names in the paper and in the code

The paper uses everyday names. The code and the result files use short codes.

| Paper | Code | What it is |
| --- | --- | --- |
| DieLineDiff | `full`, `K3`, `DieLineDiff` | The method |
| Flat generator with the same prompts | `b2_regional_m`, `B2-regional-M` | SDXL on the whole sheet, with our prompt for every panel |
| Flat, earlier prompts | `b2_regional`, `B2-regional` | The same, with the earlier wording of the cap prompts |
| Flat, one prompt | `b2`, `B2` | SDXL on the whole sheet, with one prompt |
| Flat, one prompt, corrected | `b2_post`, `B2-post` | The same, followed by the color correction for print |
| SyncMVD, Paint3D | `b3`, `b4` | Published methods that paint a 3D model |
| Seam break | `non_native_7_sdr` | Eq. (8) |
| Wraparound step, cap step | `wrap_lb_delta_e00`, `cap_6_delta_e00` | Color steps at the seams |
| Perceptual distance | `non_native_7_lpips` | LPIPS across the seams |
| Bleed fill | `bleed_fill_v2_pct` | Eq. (9) |
| Texture near the folds | `stripe_index`, `v1` | Fold score, Section 9 |
| Left, front, right, back, top, bottom | `L`, `F`, `R`, `B`, `T`, `Btm` | Panels |
| Test designs, new product categories | `test` (E01-011 to E01-050), `stress` (S2-001 to S2-010) | Design sets |
| As exported, before export | `preflight`, `raw` | All results use the exported sheets unless stated otherwise |

## 2 Settings of DieLineDiff

The paper was run with the entry `full` in [`code/configs/E02_step2_k3.yaml`](../code/configs/E02_step2_k3.yaml).

| Step | Setting |
| --- | --- |
| Image models | SDXL base 1.0 for the ring, SDXL inpainting 0.1 for the caps, both with 16-bit weights and unchanged |
| Noise removal | DDIM, 30 steps, guidance 5.0 |
| Ring, Eqs. (2)–(3) | Canvas 1280 × 1024 pixels, about 5.6 pixels per millimeter; 11.4 mm open above and below; wrapped borders in every convolution of the image model and the decoder; each place reads only the prompt of its panel |
| Prompts | Front: front prompt. Left and right: side prompt. Back: side prompt with “calm background for an information panel”. Caps: motif of the side prompt as a pattern over the whole surface. Words that a brief asks for are removed from the negative prompt |
| Caps | Canvas 1408 × 1152 pixels at twice the scale of the ring; strips of the four side panels, 22.9 mm deep, touch the empty cap without a gap |
| Start picture, Eqs. (4)–(6) | Blur for the detail: Gaussian, σ = 28 pixels on the cap canvas; coarse remainders of the mixed detail are removed again further than 8 pixels (ring scale) from the edge; the detail of each edge is shifted sideways by 18–32% of its length, so that it does not mirror the side panel; factor *a* falls from 1 to 0.6 as a squared cosine |
| Noise added to the start picture | Strength 0.85 |
| Restored detail, Eq. (7) | Steps 6, 8, …, 22; γ = 0.4; outer 3 mm left out; fine detail over 1.5 mm, local strength over 3 mm; target measured in the side panels 9–12 mm from the cap |
| Plain margins | A cap counts as next to a plain margin if the outer 5 mm of a side panel hold less than 15% of the fine detail of the ring |
| Colors | Last 30% of the steps, every third step, strength 0.2, table with 33³ entries from the ISO Coated v2 profile |
| Sheet | 1592 × 1792 pixels, 6.4 pixels per millimeter, 3 mm bleed; glue flap white, other flaps in the main color |

## 3 Compared methods

| Method | Image model | Picture size | Other settings |
| --- | --- | --- | --- |
| Flat, same prompts; flat, earlier prompts | SDXL with ControlNet (panel outlines, strength 0.65) | Whole sheet, 1592 × 1792 | DDIM, 30 steps, guidance 5.0, one prompt per panel, color steps as in Section 2 |
| Flat, one prompt; flat, one prompt, corrected | SDXL with ControlNet (panel outlines, strength 0.65) | Whole sheet, 1024 × 1160, enlarged for the comparison | DDIM, 30 steps, guidance 5.0 |
| SyncMVD | Stable Diffusion 1.5 with depth ControlNet | Texture of the box | Published code and settings, 30 steps, views of 1536 pixels |
| Paint3D | Stable Diffusion 1.5 with the published ControlNets | Texture of the box | Published code and settings, both stages, 30 steps |

The 3D methods paint a model of the carton whose texture is the print sheet. All methods get the same export: flaps in one color, colors within the printing profile. Every method ran on the same NVIDIA RTX 3090.

## 4 Designs and runs

| Set | Designs | Runs per design (seeds) | Use |
| --- | --- | --- | --- |
| Development | E01-001 to E01-010, one design per product | 3 (42, 1234, 2026) | Choosing all settings; not part of any result in the paper |
| Test | E01-011 to E01-050, four designs for each of 10 products: tea, millet, rice, honey, shiitake, dried fruit, mixed grain, peppercorn, buckwheat, chestnut | 3 (42, 1234, 2026) | Main comparison and all variants |
| New product categories | S2-001 to S2-010, one design each: cold chain seafood, craft rice wine, aged vinegar, herbal tonic, artisanal soy sauce, camellia oil, fermented tofu, lotus root starch, cured meat, dried kelp | 1 (7777) | Section 4.4 of the paper |

Two earlier versions of the method had been measured on the test designs before ([E01](experiments/E01/REPORT.md), [E01b](experiments/E01b)), and their weak results led to the present design. The settings of DieLineDiff were then chosen on the development designs only. No version had seen the new product categories.

The briefs are in [`data/briefs`](../data/briefs). They carry a prompt for the top that DieLineDiff does not use, because its caps repeat the motif of the side panels.

## 5 Measures

The paper defines the seam break, the color steps, the perceptual distance and the bleed fill. All are taken on a common grid of 4 pixels per millimeter. The texture condition of Eq. (9) holds if the panel edge is flat, or if the color changes by at least 0.8 ΔE00 across the cut line and the pattern of the bleed is not a copy or a stretched copy of the edge. The following measures are additional.

| Measure | Column | Better | Meaning |
| --- | --- | --- | --- |
| Perceptual distance, wraparound seam | `wrap_lb_lpips` | lower | As in the paper, for the wraparound seam only |
| Perceptual distance, cap seams | `cap_6_lpips` | lower | As in the paper, for the six cap seams |
| Lines that continue | `cross_seam_edge_cont` | higher | Agreement of strong image edges in direction and strength across the seven seams, 4 mm on each side; 1 is perfect |
| Break over all 12 edges | `seam_sdr` | lower | Seam break over the seven seams and the five folds |
| Perceptual distance over all 12 edges | `seam_lpips` | lower | Perceptual distance over the seven seams and the five folds |
| Bleed fill without the texture condition (%) | `bleed_fill_pct` | higher | A pixel counts if it is not white and close in color to the panel edge |
| Bleed left white (%) | `d2_white_halo_pct` | lower | Share of the bleed that is white |
| Bleed with a color jump (%) | `d2_color_jump_pct` | lower | Share of the bleed whose color is too far from the panel edge |
| Bleed flat beside texture (%) | `d2_flat_bg_trap_pct` | lower | Share of the bleed that is flat although the panel is textured |
| Fold score | `stripe_index` | lower | Texture energy within 3 mm of a fold, relative to the band 9–12 mm from it; mean of both sides, highest of the five folds; 1 is even |
| Similarity of the panels | `m4_repeat_score` | lower | DINOv2 similarity between the four side panels and between the two halves of the front |
| Agreement with the prompts | `clip_score` | higher | CLIPScore, OpenAI ViT-B/32 |
| Preference score HPS v2 | `hps_v2` | higher | Learned model of human preference |
| Preference score ImageReward | `image_reward` | higher | Learned model of human preference |
| Unprintable pixels before export (%) | `oog_pct` | lower | Share of pixels outside the range of the printing profile |
| Graphics memory (GiB) | `peak_memory_mib` | lower | Peak use during drawing |

## 6 Results for the test designs

### 6.1 Measures of the paper, with 95% confidence intervals

| Method | Seam break | Perceptual distance | Wraparound step | Cap step | Bleed fill (%) | Time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.84 [1.80, 1.89] | 0.365 [0.351, 0.377] | 4.35 [4.11, 4.77] | 5.29 [5.02, 5.55] | 52.0 [50.5, 53.7] | 54.7 [54.6, 54.7] |
| Flat, same prompts | 4.93 [4.66, 5.22] | 0.391 [0.379, 0.402] | 15.06 [13.97, 16.27] | 14.28 [13.35, 15.28] | 33.1 [30.3, 35.7] | 43.1 [43.1, 43.1] |
| Flat, earlier prompts | 4.91 [4.65, 5.17] | 0.395 [0.384, 0.406] | 14.85 [13.77, 16.08] | 14.02 [13.14, 15.05] | 32.5 [29.7, 35.1] | 43.1 [43.1, 43.2] |
| Flat, one prompt, corrected | 6.78 [6.26, 7.39] | 0.458 [0.442, 0.474] | 14.78 [13.61, 16.35] | 14.67 [13.71, 15.77] | 44.7 [42.1, 47.5] | 14.2 [14.2, 14.2] |
| Flat, one prompt | 6.76 [6.24, 7.36] | 0.458 [0.442, 0.474] | 14.83 [13.67, 16.38] | 14.72 [13.75, 15.81] | 44.6 [42.0, 47.4] | 14.0 [14.0, 14.0] |
| Paint3D | 8.06 [6.98, 9.42] | 0.430 [0.413, 0.447] | 12.94 [11.23, 14.92] | 11.74 [10.59, 12.98] | 33.2 [28.9, 38.3] | 105.7 [105.2, 106.2] |
| SyncMVD | 17.19 [15.29, 19.14] | 0.478 [0.462, 0.494] | 35.24 [33.13, 37.62] | 18.02 [16.38, 19.60] | 6.5 [4.3, 9.3] | 110.2 [110.1, 110.3] |

### 6.2 On how many of the 40 designs is DieLineDiff better?

| Compared with | Seam break | Perceptual distance | Wraparound step | Cap step | Bleed fill (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flat, same prompts | 40 | 30 | 40 | 40 | 38 |
| Flat, earlier prompts | 40 | 29 | 40 | 40 | 39 |
| Flat, one prompt, corrected | 40 | 38 | 40 | 40 | 33 |
| Flat, one prompt | 40 | 38 | 40 | 40 | 33 |
| Paint3D | 39 | 31 | 37 | 38 | 34 |
| SyncMVD | 40 | 39 | 40 | 40 | 40 |

### 6.3 Additional measures

| Method | Perceptual distance, wraparound seam | Perceptual distance, cap seams | Lines that continue | Break over all 12 edges | Perceptual distance over all 12 edges | Bleed fill without the texture condition (%) | Bleed left white (%) | Bleed with a color jump (%) | Bleed flat beside texture (%) | Fold score | Similarity of the panels | Agreement with the prompts | Preference score HPS v2 | Preference score ImageReward | Unprintable pixels before export (%) | Graphics memory (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 0.240 | 0.385 | 0.310 | 1.76 | 0.336 | 60.6 | 1.6 | 31.1 | 6.7 | 1.455 | 0.798 | 0.681 | 0.234 | −1.62 | 0.02 | 10.3 |
| Flat, same prompts | 0.318 | 0.403 | 0.083 | 4.34 | 0.362 | 45.7 | 0.0 | 52.7 | 1.6 | 1.119 | 0.853 | 0.639 | 0.231 | −1.77 | 0.12 | 10.2 |
| Flat, earlier prompts | 0.322 | 0.407 | 0.081 | 4.37 | 0.367 | 45.2 | 0.0 | 53.2 | 1.6 | 1.136 | 0.853 | 0.645 | 0.232 | −1.72 | 0.11 | 10.2 |
| Flat, one prompt, corrected | 0.432 | 0.462 | 0.115 | 5.91 | 0.436 | 47.2 | 0.0 | 51.8 | 1.0 | 1.297 | 0.787 | 0.695 | 0.239 | −1.47 | 0.00 | 9.7 |
| Flat, one prompt | 0.432 | 0.462 | 0.115 | 5.89 | 0.436 | 47.0 | 0.0 | 52.1 | 0.9 | 1.298 | 0.787 | 0.695 | 0.239 | −1.47 | 1.81 | 9.7 |
| Paint3D | 0.560 | 0.408 | 0.040 | 5.27 | 0.402 | 42.0 | 0.3 | 46.3 | 11.4 | 1.189 | 0.702 | 0.690 | 0.225 | −1.68 | 2.90 | 4.1 |
| SyncMVD | 0.585 | 0.460 | 0.063 | 14.03 | 0.453 | 11.5 | 11.5 | 7.4 | 69.5 | 1.358 | 0.686 | 0.649 | 0.222 | −1.93 | 0.03 | 4.9 |

DieLineDiff leads on every measure of the seams and on the bleed fill. The three shares below the bleed fill tell why a pixel fails and have to be read together: SyncMVD, for example, shows few color jumps because most of its bleed is flat. DieLineDiff does not lead on the fold score (Section 9), on graphics memory, on the similarity of the panels, on the agreement with the prompts and on the learned preference scores. There, the flat generators with one prompt or the 3D methods are ahead.

### 6.4 By run

| Method | Seed | Seam break | Perceptual distance | Wraparound step | Cap step | Bleed fill (%) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 42 | 1.50 | 0.367 | 4.77 | 4.56 | 54.4 |
| DieLineDiff | 1234 | 2.09 | 0.380 | 4.07 | 5.57 | 49.4 |
| DieLineDiff | 2026 | 1.93 | 0.346 | 4.22 | 5.73 | 52.2 |
| Flat, same prompts | 42 | 4.21 | 0.368 | 12.03 | 10.48 | 31.2 |
| Flat, same prompts | 1234 | 4.52 | 0.375 | 14.02 | 13.46 | 43.3 |
| Flat, same prompts | 2026 | 6.07 | 0.429 | 19.12 | 18.89 | 24.6 |
| Flat, earlier prompts | 42 | 4.14 | 0.372 | 11.77 | 10.10 | 31.3 |
| Flat, earlier prompts | 1234 | 4.61 | 0.384 | 14.26 | 13.80 | 41.4 |
| Flat, earlier prompts | 2026 | 5.98 | 0.429 | 18.51 | 18.17 | 24.7 |
| Flat, one prompt, corrected | 42 | 4.50 | 0.406 | 15.01 | 14.08 | 47.3 |
| Flat, one prompt, corrected | 1234 | 6.43 | 0.459 | 11.09 | 11.86 | 46.4 |
| Flat, one prompt, corrected | 2026 | 9.43 | 0.509 | 18.22 | 18.07 | 40.6 |
| Flat, one prompt | 42 | 4.49 | 0.406 | 15.09 | 14.13 | 47.1 |
| Flat, one prompt | 1234 | 6.37 | 0.458 | 11.15 | 11.91 | 46.2 |
| Flat, one prompt | 2026 | 9.41 | 0.509 | 18.23 | 18.10 | 40.6 |
| Paint3D | 42 | 6.17 | 0.381 | 13.31 | 8.46 | 32.1 |
| Paint3D | 1234 | 9.15 | 0.457 | 10.33 | 15.14 | 41.9 |
| Paint3D | 2026 | 8.87 | 0.452 | 15.17 | 11.63 | 25.6 |
| SyncMVD | 42 | 19.70 | 0.486 | 63.56 | 17.30 | 7.6 |
| SyncMVD | 1234 | 11.86 | 0.449 | 15.50 | 14.29 | 7.4 |
| SyncMVD | 2026 | 20.01 | 0.498 | 26.65 | 22.49 | 4.6 |

### 6.5 By kind of design

| Method | Sides | Seam break | Perceptual distance | Wraparound step | Cap step | Bleed fill (%) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | panorama (20 designs) | 1.85 | 0.352 | 4.46 | 5.29 | 52.5 |
| DieLineDiff | quiet pattern (20 designs) | 1.83 | 0.377 | 4.24 | 5.29 | 51.5 |
| Flat, same prompts | panorama (20 designs) | 5.13 | 0.397 | 15.97 | 14.97 | 30.4 |
| Flat, same prompts | quiet pattern (20 designs) | 4.74 | 0.385 | 14.14 | 13.58 | 35.7 |
| Flat, earlier prompts | panorama (20 designs) | 5.11 | 0.400 | 15.72 | 14.65 | 29.8 |
| Flat, earlier prompts | quiet pattern (20 designs) | 4.70 | 0.389 | 13.98 | 13.39 | 35.2 |
| Flat, one prompt, corrected | panorama (20 designs) | 6.59 | 0.457 | 15.05 | 14.87 | 43.6 |
| Flat, one prompt, corrected | quiet pattern (20 designs) | 6.98 | 0.459 | 14.50 | 14.47 | 45.9 |
| Flat, one prompt | panorama (20 designs) | 6.56 | 0.457 | 15.11 | 14.91 | 43.5 |
| Flat, one prompt | quiet pattern (20 designs) | 6.95 | 0.459 | 14.54 | 14.52 | 45.7 |
| Paint3D | panorama (20 designs) | 8.83 | 0.420 | 14.33 | 12.25 | 33.3 |
| Paint3D | quiet pattern (20 designs) | 7.30 | 0.440 | 11.54 | 11.23 | 33.1 |
| SyncMVD | panorama (20 designs) | 17.27 | 0.484 | 35.50 | 18.22 | 5.8 |
| SyncMVD | quiet pattern (20 designs) | 17.11 | 0.471 | 34.97 | 17.82 | 7.3 |

## 7 What was fixed before the tests, and what came out

The plan was committed before DieLineDiff drew its first test design ([plan](STEP2_PREREG_K3.md), commit `c90327c`; [statistics](STEP2_K3_STATS_PREREG.md); settings of the method frozen in commit `8f752f9`). Its main comparison is with the three flat generators *same prompts*, *earlier prompts* and *one prompt, corrected*.

| Fixed in advance | Result | Met |
| --- | --- | --- |
| Seam break, perceptual distance and bleed fill better than each of the three flat generators | all nine tests at *p* ≤ 0.0016 after Holm correction (Section 11) | yes |
| The same with the earlier versions of the three measures (over all 12 edges, without the texture condition) | all nine tests at *p* ≤ 0.00062 | yes |
| Agreement with the prompts at most 0.05 lower than for the flat generators | largest loss 0.014, lower end of its interval −0.027 | yes |
| Fold score at most 1.2 times the best of the six other methods (limit 1.343) | 1.455 [1.376, 1.701] | **no** |

Two consequences and one deviation:

- According to the plan, the method counts as fully successful only if every line is met. The missed fold limit is therefore reported in the paper (Section 4.4).
- An extension to four carton types was planned for the case that all limits were met. It was not run, so all results are for one carton: a reverse-tuck carton of 70 mm × 45 mm × 160 mm.
- A visual check of the caps and folds by several readers was planned as an additional measure. It was not carried out. Three comparisons of variants that depend on it have no result (Section 8.2).

## 8 Further variants of the method

Each variant changes one thing and keeps the designs, the prompts and the noise. *Overlapping windows* is the exception: it is the complete earlier version of the method. The paper discusses the variants in bold.

### 8.1 Results

| Variant | Code | Change | Seam break | Perceptual distance | Wraparound step | Cap step | Bleed fill (%) | Time (s) | Fold score |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | `full` | – | 1.84 | 0.365 | 4.35 | 5.29 | 52.0 | 54.7 | 1.455 |
| **Ring left open** | `a1` | The two ends of the ring see zeros instead of each other | 2.32 | 0.352 | 14.78 | 5.26 | 44.8 | 54.4 | 1.353 |
| **Overlapping windows** | `a2` | The whole earlier method: windows folded across the seams, averaged in every step | 6.52 | 0.483 | 19.31 | 20.68 | 40.4 | 91.7 | 1.650 |
| One prompt for the ring | `a3` | All four side panels read the front prompt | 1.81 | 0.340 | 4.53 | 5.01 | 51.0 | 54.0 | 1.443 |
| **Bleed closed** | `a4` | The area beyond the cut lines is kept blank during drawing | 3.40 | 0.495 | 4.29 | 8.42 | 29.4 | 55.2 | 1.264 |
| No steps toward printable colors | `a5` | The color steps during drawing are left out; the export stays | 1.82 | 0.364 | 4.47 | 5.36 | 51.7 | 49.3 | 1.455 |
| Attention shared with the ring | `a6` | The caps also attend to the features of the ring (StyleAligned) | 2.04 | 0.371 | 4.35 | 5.99 | 51.5 | 60.7 | 1.462 |
| **3 mm gap around the caps** | `a7` | A narrow open gap lies between the cap and the strips around it | 3.63 | 0.382 | 4.35 | 11.17 | 51.3 | 55.0 | 1.456 |
| **No detail in the start picture** | `a8` | The start picture holds only the smooth colors *H* | 2.35 | 0.400 | 4.35 | 6.27 | 52.1 | 50.5 | 1.834 |
| Earlier wording for the caps | `a9` | Cap prompt with layout words, without the added negative words | 1.89 | 0.367 | 4.35 | 5.46 | 51.9 | 54.6 | 1.450 |
| **No restored detail** | `a10` | Eq. (7) is left out | 1.86 | 0.365 | 4.35 | 5.23 | 52.1 | 54.8 | 1.502 |
| Guidance against framed caps | `a11` | Early steps also steer away from a picture with a frame (SEGA, weight 3) | 1.84 | 0.365 | 4.35 | 5.28 | 52.0 | 56.6 | 1.457 |
| No special case for plain margins | `a12` | Caps next to a plain margin are treated like all others | 1.84 | 0.367 | 4.35 | 5.28 | 52.0 | 54.3 | 1.455 |
| Single words removed for all caps | `a13` | Scenery words are removed one by one for every cap, not only next to plain margins | 1.84 | 0.365 | 4.35 | 5.28 | 52.0 | 55.0 | 1.462 |

What the variants outside the paper show:

- **One prompt for the ring** does not harm the seams. Separate prompts give each panel its own content; they do not close seams.
- **No steps toward printable colors** changes almost nothing. With and without them, 0.02% of the pixels lie outside the range of the printing profile.
- **Attention shared with the ring** makes the cap seams slightly worse and costs time and memory.
- The variants of the **cap prompts** and the **guidance against framed caps** have small effects or none.
- When the **ring is left open**, the perceptual distance over all seven seams does not rise, although it does rise at the wraparound seam itself (0.240 to 0.319).

### 8.2 Tests against the expectation written down before the runs

*Expected* is the direction of the measure for the variant, compared with DieLineDiff. *Seen* means that the difference has this direction and is significant after Holm correction over all 56 tests. Energies are mean squared differences between neighboring pixels.

| Variant | Measure | Variant value | DieLineDiff | Expected | Seen | *p* (Holm) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ring left open | Wraparound step | 14.8 | 4.352 | higher | yes | < 0.001 |
| Ring left open | Seam break, wraparound seam | 5.225 | 1.556 | higher | yes | < 0.001 |
| Ring left open | Perceptual distance, wraparound seam | 0.3195 | 0.2398 | higher | yes | < 0.001 |
| Ring left open | Seam break | 2.317 | 1.841 | higher | yes | < 0.001 |
| Ring left open | Perceptual distance | 0.3516 | 0.3646 | higher | no | 1 |
| Overlapping windows | Fold score | 1.650 | 1.455 | higher | no | 0.064 |
| Overlapping windows | Seam break | 6.524 | 1.841 | higher | yes | < 0.001 |
| Overlapping windows | Perceptual distance | 0.4833 | 0.3646 | higher | yes | < 0.001 |
| Overlapping windows | Time (s) | 91.7 | 54.7 | higher | yes | < 0.001 |
| One prompt for the ring | Agreement of the side panels with their prompt | 0.7059 | 0.6952 | lower | no | 1 |
| One prompt for the ring | Similarity of the panels | 0.7765 | 0.7980 | higher | no | 1 |
| Bleed closed | Bleed fill without the texture condition (%) | 32.5 | 60.6 | lower | yes | < 0.001 |
| Bleed closed | Bleed fill (%) | 29.4 | 52.0 | lower | yes | < 0.001 |
| Bleed closed | Bleed left white (%) | 31.7 | 1.574 | higher | yes | < 0.001 |
| Bleed closed | Bleed with a color jump (%) | 33.1 | 31.1 | higher | no | 0.77 |
| No steps toward printable colors | Unprintable pixels before export (%) | 0.0184 | 0.0154 | higher | no | 1 |
| No steps toward printable colors | Color change by the printing profile (ΔE00) | 0.0683 | 0.0680 | higher | no | 0.17 |
| No steps toward printable colors | Agreement with the prompts | 0.6812 | 0.6812 | open | – | 1 |
| No steps toward printable colors | Preference score ImageReward | −1.606 | −1.616 | open | – | 0.055 |
| Attention shared with the ring | Cap step | 5.991 | 5.286 | open | – | < 0.001 |
| Attention shared with the ring | Perceptual distance, cap seams | 0.3931 | 0.3854 | open | – | < 0.001 |
| Attention shared with the ring | Time (s) | 60.7 | 54.7 | higher | yes | < 0.001 |
| Attention shared with the ring | Graphics memory (GiB) | 11.2 | 10.3 | higher | yes | < 0.001 |
| 3 mm gap around the caps | Cap step | 11.2 | 5.286 | higher | yes | < 0.001 |
| 3 mm gap around the caps | Perceptual distance, cap seams | 0.4052 | 0.3854 | higher | yes | < 0.001 |
| 3 mm gap around the caps | Seam break | 3.626 | 1.841 | higher | yes | < 0.001 |
| 3 mm gap around the caps | Perceptual distance | 0.3816 | 0.3646 | higher | yes | < 0.001 |
| 3 mm gap around the caps | Bleed fill of the caps (%) | 57.5 | 59.3 | lower | no | 0.93 |
| No detail in the start picture | Fine detail inside the top | 0.00056 | 0.00289 | lower | yes | < 0.001 |
| No detail in the start picture | Fine detail inside the bottom | 0.00047 | 0.00269 | lower | yes | < 0.001 |
| No detail in the start picture | Cap step | 6.270 | 5.286 | higher | yes | < 0.001 |
| No detail in the start picture | Perceptual distance, cap seams | 0.4264 | 0.3854 | higher | yes | < 0.001 |
| No detail in the start picture | Fold score | 1.834 | 1.455 | higher | yes | < 0.001 |
| No detail in the start picture | Fold score, top–front fold | 1.354 | 1.157 | higher | yes | < 0.001 |
| No detail in the start picture | Fold score, bottom–back fold | 1.617 | 1.149 | higher | yes | < 0.001 |
| Earlier wording for the caps | Caps that look pasted on (visual check) | – | – | higher | not run | – |
| Earlier wording for the caps | Fold score | 1.450 | 1.455 | higher | no | 1 |
| Earlier wording for the caps | Cap step | 5.458 | 5.286 | higher | yes | < 0.001 |
| Earlier wording for the caps | Perceptual distance, cap seams | 0.3885 | 0.3854 | higher | no | 0.089 |
| No restored detail | Fine detail of the top, 9–12 mm from the fold | 0.00194 | 0.00273 | lower | yes | < 0.001 |
| No restored detail | Fine detail of the bottom, 9–12 mm from the fold | 0.00172 | 0.00248 | lower | yes | < 0.001 |
| No restored detail | Fold score | 1.502 | 1.455 | higher | yes | < 0.001 |
| No restored detail | Fine detail of the top relative to the sides | 0.7398 | 1.050 | open | – | < 0.001 |
| No restored detail | Fine detail of the bottom relative to the sides | 0.6748 | 0.9735 | open | – | < 0.001 |
| Guidance against framed caps | Caps that look pasted on (visual check) | – | – | lower | not run | – |
| Guidance against framed caps | Fine detail of the top, 0–3 mm from the fold | 0.00157 | 0.00157 | open | – | 1 |
| Guidance against framed caps | Fine detail of the bottom, 0–3 mm from the fold | 0.00189 | 0.00190 | open | – | 1 |
| Guidance against framed caps | Time (s) | 56.6 | 54.7 | higher | yes | < 0.001 |
| No special case for plain margins | Perceptual distance | 0.3675 | 0.3646 | higher | no | 0.3 |
| No special case for plain margins | Perceptual distance, cap seams | 0.3887 | 0.3854 | higher | no | 0.3 |
| No special case for plain margins | Fold score | 1.455 | 1.455 | open | – | 1 |
| No special case for plain margins | Caps that look pasted on (visual check) | – | – | open | not run | – |
| Single words removed for all caps | Fold score | 1.462 | 1.455 | higher | no | 1 |
| Single words removed for all caps | Fold score, bottom–back fold | 1.154 | 1.149 | higher | no | 0.16 |
| Single words removed for all caps | Fold score, top–front fold | 1.164 | 1.157 | higher | no | 1 |
| Single words removed for all caps | Perceptual distance, cap seams | 0.3854 | 0.3854 | open | – | 1 |

## 9 Folds

The fold score compares the texture energy within 3 mm of a fold with the band 9–12 mm away from it. A score of 1.45 means 45% more energy near the fold. It is the only limit that the method missed. The score sees only surplus texture. A side whose texture fades toward the fold gets the best value, so the table also lists the ratio itself and the share of sides on which less than half of the texture is left.

| Method | Fold score | Ratio, side panels (median) | Ratio, top (median) | Ratio, bottom (median) | Faded sides (%) | Faded sides on the caps (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.455 | 0.99 | 0.62 | 0.80 | 9.2 | 29.2 |
| Flat, same prompts | 1.119 | 0.75 | 0.66 | 0.70 | 15.8 | 20.0 |
| Flat, earlier prompts | 1.136 | 0.74 | 0.68 | 0.61 | 18.0 | 28.7 |
| Flat, one prompt, corrected | 1.297 | 0.55 | 0.62 | 0.47 | 43.6 | 40.4 |
| Flat, one prompt | 1.298 | 0.55 | 0.61 | 0.47 | 43.6 | 40.8 |
| Paint3D | 1.189 | 0.15 | 0.96 | 0.54 | 67.8 | 35.0 |
| SyncMVD | 1.358 | 0.12 | 1.11 | 1.00 | 56.2 | 7.9 |

Fold by fold, the score of DieLineDiff and of the flat generator with the same prompts:

| Method | left–front | front–right | right–back | top–front | bottom–back |
| --- | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.084 | 1.094 | 1.229 | 1.157 | 1.149 |
| Flat, same prompts | 1.047 | 1.005 | 1.020 | 1.014 | 1.061 |

**Can the score be lowered directly?** After the settings had been fixed, we tried 8 ways to steer the texture at the folds, on eight test designs with one run each. None was adopted. All lowered the score, from 1.47 to values between 1.12 and 1.23. They did so mainly by adding texture further inside the panels, and the typical fold side became less even (ratio 0.97 before, 0.76 to 0.85 after). Report: [ROUTE-B2.md](experiments/E02/ROUTE-B2.md).

## 10 New product categories

Ten designs, one run each, with 95% confidence intervals.

| Method | Seam break | Perceptual distance | Wraparound step | Cap step | Bleed fill (%) | Time (s) | Fold score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.54 [1.34, 1.71] | 0.408 [0.372, 0.440] | 4.90 [3.96, 5.75] | 4.69 [4.19, 5.27] | 51.2 [46.5, 56.3] | 54.6 [54.5, 54.8] | 1.690 |
| Flat, same prompts | 6.07 [4.96, 7.62] | 0.423 [0.407, 0.445] | 18.35 [13.95, 22.09] | 20.91 [16.78, 24.26] | 9.8 [7.4, 12.8] | 43.1 [43.0, 43.2] | 1.024 |
| Flat, earlier prompts | 6.07 [4.85, 7.53] | 0.433 [0.413, 0.455] | 15.83 [12.75, 19.57] | 21.03 [17.00, 24.31] | 9.0 [6.7, 12.1] | 43.1 [43.0, 43.1] | 1.040 |
| Flat, one prompt, corrected | 6.63 [4.70, 8.43] | 0.466 [0.428, 0.503] | 11.79 [8.07, 15.57] | 13.40 [9.68, 17.78] | 45.1 [32.5, 59.9] | 14.1 [14.1, 14.1] | 1.097 |

Faded fold sides on these designs:

| Method | Top side of the top–front fold (%) | Bottom side of the bottom–back fold (%) | All fold sides (%) |
| --- | ---: | ---: | ---: |
| DieLineDiff | 90 | 70 | 31 |
| Flat, same prompts | 0 | 10 | 30 |
| Flat, earlier prompts | 0 | 10 | 31 |
| Flat, one prompt, corrected | 30 | 30 | 58 |

On this dark artwork, the caps of DieLineDiff lose texture toward the fold on most designs. The paper names this price in Section 4.4.

## 11 Statistical tests

The unit is the design. The three runs of a design are averaged first, which leaves 40 pairs. We use the exact paired Wilcoxon test at the 0.05 level and check it with 10,000 random sign changes. Intervals are BCa bootstrap intervals over designs with 10,000 samples. Holm's correction is applied within each group of tests. Groups with a direction fixed in advance are tested in this direction.

**Main comparison** (with the fold score, a group of 12 tests):

| Measure | DieLineDiff against | DieLineDiff | Other method | Designs on which DieLineDiff is better | *p* (Holm) |
| --- | --- | ---: | ---: | ---: | ---: |
| Seam break | Flat, earlier prompts | 1.841 | 4.908 | 40 of 40 | < 0.001 |
| Seam break | Flat, one prompt, corrected | 1.841 | 6.783 | 40 of 40 | < 0.001 |
| Seam break | Flat, same prompts | 1.841 | 4.934 | 40 of 40 | < 0.001 |
| Perceptual distance | Flat, earlier prompts | 0.365 | 0.395 | 29 of 40 | < 0.001 |
| Perceptual distance | Flat, one prompt, corrected | 0.365 | 0.458 | 38 of 40 | < 0.001 |
| Perceptual distance | Flat, same prompts | 0.365 | 0.391 | 30 of 40 | 0.0016 |
| Bleed fill (%) | Flat, earlier prompts | 52.0 | 32.5 | 39 of 40 | < 0.001 |
| Bleed fill (%) | Flat, one prompt, corrected | 52.0 | 44.7 | 33 of 40 | < 0.001 |
| Bleed fill (%) | Flat, same prompts | 52.0 | 33.1 | 38 of 40 | < 0.001 |

**All other methods** (part of a group of 51 tests):

| Measure | DieLineDiff against | DieLineDiff | Other method | Designs on which DieLineDiff is better | *p* (Holm) |
| --- | --- | ---: | ---: | ---: | ---: |
| Seam break | Flat, one prompt | 1.841 | 6.758 | 40 of 40 | < 0.001 |
| Seam break | SyncMVD | 1.841 | 17.191 | 40 of 40 | < 0.001 |
| Seam break | Paint3D | 1.841 | 8.065 | 39 of 40 | < 0.001 |
| Perceptual distance | Flat, one prompt | 0.365 | 0.458 | 38 of 40 | < 0.001 |
| Perceptual distance | SyncMVD | 0.365 | 0.478 | 39 of 40 | < 0.001 |
| Perceptual distance | Paint3D | 0.365 | 0.430 | 31 of 40 | < 0.001 |
| Bleed fill (%) | Flat, one prompt | 52.0 | 44.6 | 33 of 40 | < 0.001 |
| Bleed fill (%) | SyncMVD | 52.0 | 6.5 | 40 of 40 | < 0.001 |
| Bleed fill (%) | Paint3D | 52.0 | 33.2 | 34 of 40 | < 0.001 |
| Cap step | Flat, one prompt | 5.286 | 14.716 | 40 of 40 | < 0.001 |
| Cap step | SyncMVD | 5.286 | 18.024 | 40 of 40 | < 0.001 |
| Cap step | Paint3D | 5.286 | 11.744 | 38 of 40 | < 0.001 |
| Wraparound step | Flat, one prompt | 4.352 | 14.826 | 40 of 40 | < 0.001 |
| Wraparound step | SyncMVD | 4.352 | 35.238 | 40 of 40 | < 0.001 |
| Wraparound step | Paint3D | 4.352 | 12.939 | 37 of 40 | < 0.001 |

**Earlier versions of the measures** (a group of 9 tests):

| Measure | DieLineDiff against | DieLineDiff | Other method | Designs on which DieLineDiff is better | *p* (Holm) |
| --- | --- | ---: | ---: | ---: | ---: |
| Break over all 12 edges | Flat, earlier prompts | 1.762 | 4.369 | 40 of 40 | < 0.001 |
| Break over all 12 edges | Flat, one prompt, corrected | 1.762 | 5.914 | 40 of 40 | < 0.001 |
| Break over all 12 edges | Flat, same prompts | 1.762 | 4.340 | 40 of 40 | < 0.001 |
| Perceptual distance over all 12 edges | Flat, earlier prompts | 0.336 | 0.367 | 30 of 40 | < 0.001 |
| Perceptual distance over all 12 edges | Flat, one prompt, corrected | 0.336 | 0.436 | 40 of 40 | < 0.001 |
| Perceptual distance over all 12 edges | Flat, same prompts | 0.336 | 0.362 | 28 of 40 | < 0.001 |
| Bleed fill without the texture condition (%) | Flat, earlier prompts | 60.6 | 45.2 | 35 of 40 | < 0.001 |
| Bleed fill without the texture condition (%) | Flat, one prompt, corrected | 60.6 | 47.2 | 37 of 40 | < 0.001 |
| Bleed fill without the texture condition (%) | Flat, same prompts | 60.6 | 45.7 | 34 of 40 | < 0.001 |

**Agreement with the prompts** (tested against a loss of 0.05, a group of 3 tests):

| Measure | DieLineDiff against | DieLineDiff | Other method | Designs on which DieLineDiff is better | *p* (Holm) |
| --- | --- | ---: | ---: | ---: | ---: |
| Agreement with the prompts | Flat, earlier prompts | 0.681 | 0.645 | 33 of 40 | < 0.001 |
| Agreement with the prompts | Flat, one prompt, corrected | 0.681 | 0.695 | 17 of 40 | < 0.001 |
| Agreement with the prompts | Flat, one prompt | 0.681 | 0.695 | 16 of 40 | < 0.001 |

Every test, with effect sizes, both corrections and all intervals, is in [`step2-stats.json`](experiments/E02/step2-stats.json). The [results directory](experiments/E02) contains the per-run scores in `results-step2.csv`.

## 12 How the pictures were chosen

The rules were applied to the result files, not to the pictures. The pictures are orthographic views of the folded sheet and are not retouched.

| Figure | Rule | Run |
| --- | --- | --- |
| Figs. 1 and 2 | First test design with a panorama, first run | E01-012, seed 42 |
| Fig. 4 | Runs at the 25th, 50th and 75th percentile of the gain in seam break over the flat generator with the same prompts | E01-013, seed 1234; E01-015, seed 42; E01-041, seed 1234 |
| Fig. 5 | Run closest to the median of the three changes shown in the charts | E01-040, seed 1234 |

## 13 Rebuilding this document

No graphics card is needed:

```bash
python -m pip install numpy scipy
python paper/make_details.py
```

Redrawing the cartons is described in [`code/README.md`](../code/README.md). All sheets are in the [data set on Zenodo](https://doi.org/10.5281/zenodo.25077557).
