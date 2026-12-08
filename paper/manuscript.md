# DieLineDiff: Print-Constrained Diffusion for Foldable Packaging and Two-Sided Crease Evaluation

[AUTHOR: Full author list, institutional affiliations, and corresponding author email address.]

## Abstract

Foldable paperboard cartons are printed as flat two-dimensional die-lines whose panels must align after three-dimensional folding while extending cleanly into print-bleed margins. Planar diffusion models break artwork across non-adjacent folded seams and truncate bleed borders. Multi-view three-dimensional mesh texturing roughly doubles inference time while introducing heavy near-crease blurring and poor flat-bleed coverage. Here we introduce DieLineDiff, a training-free pipeline built on frozen Stable Diffusion XL that aligns generation directly with carton folding topology. A cylindrical side-ring pass patches horizontal circular padding into all UNet and variational autoencoder convolutions alongside per-face regional cross-attention and open vertical bleed buffers. Top and bottom caps are then outpainted sequentially against read-only ring strips using harmonic-plus-high-pass texture initialization, a margin-sparsity gate, isotropic latent texture uplift, and late-step CMYK color projection. Evaluated objectively across forty held-out rural agricultural briefs on a single consumer GPU (54.7 s per box), DieLineDiff lowers non-native seven-seam color-step ratio to 1.84 and raises dual-criterion print-bleed fill to 52.0%. It statistically outperforms all six planar and multi-view baselines, while ablations isolate how the topology and bleed-buffer modules drive these seam and bleed gains. On a one-sided crease strip index, however, DieLineDiff (1.455) fails non-inferiority against the threshold (1.343). Descriptive two-sided crease measurements clarify this divergence: the one-sided index flags mild near-crease density concentration on one side fold while remaining insensitive to near-crease fading in baselines. Among the seven compared methods, DieLineDiff records the lowest near-crease blur rate and smallest mean two-sided log-energy deviation (0.362), indicating that unfolded packaging benchmarks should pair one-sided strip metrics with two-sided symmetry measures.

## 1. Introduction

Foldable paperboard cartons—especially reverse-tuck-end (RTE) boxes—are standard primary containers across retail food and rural agricultural supply chains. Packaging graphics strongly shape product differentiation and buyer recognition [@silayoi2007importance; @rundh2009packaging]. Recent studies have therefore explored generative artificial intelligence (AI) to accelerate packaging ideation for regional specialty goods [@gao2025tea; @song2025stingray; @wu2025fuzzy; @liu2026biscuit; @zhao2026kumis]. Commercial offset printing, however, does not consume perspective mockups. Production requires a registered flat two-dimensional (2D) die-line atlas with six printable panels, continuous outer print-bleed margins, ink-free structural flaps, flat lighting-free albedo, and printable CMYK colors. As recent design-auditing work shows, visually plausible generative outputs often violate operational and spatial validity rules when moved toward production [@jung2026twolevel]. Bridging generative artwork and print-ready die-lines therefore requires embedding folding topology and prepress constraints directly into image synthesis.

General 2D diffusion and graphic-layout pipelines cannot meet these folding constraints because they treat the unfolded sheet as an ordinary flat image. Latent diffusion models such as Stable Diffusion XL (SDXL) [@rombach2022ldm; @podell2024sdxl], structural adapters such as ControlNet [@zhang2023controlnet], and layout or text-rendering systems [@hsu2023posterlayout; @tuo2024anytext; @tuo2024anytext2; @zhang2024layerdiffusion; @gao2025postermaker] process each panel boundary as an isolated planar edge. Panels that sit apart on the flat sheet therefore break abruptly once folded into a three-dimensional (3D) carton, especially along the wraparound sleeve seam and the six cap-to-side seams. Multi-region samplers such as MultiDiffusion [@bartal2023multidiffusion], Mixture of Diffusers [@jimenez2023mixture], and DenseDiffusion [@kim2023densediffusion] coordinate regional prompts on flat canvases, yet overlapping window averaging blurs seam zones and leaves 3D adjacency unresolved. Likewise, diffusion inpainting [@lugmayr2022repaint; @avrahami2023blended] and panoramic or tiled diffusion [@feng2023diffusion360; @zhang2024taming360; @frolov2025spotdiffusion; @kalischek2025cubediff; @madar2025tiled; @rodriguezpardo2024textile] target homogeneous spheres or periodic textures rather than asymmetric multi-face cartons with exterior print bleed.

Multi-view 3D mesh texturing pipelines enforce 3D surface adjacency in principle, yet they introduce geometric, runtime, and evaluation mismatches for folding cartons. Representative frameworks—including TEXTure [@richardson2023texture], Text2Tex [@chen2023text2tex], TexFusion [@cao2023texfusion], Paint3D [@zeng2024paint3d], SyncMVD [@liu2024syncmvd], TexPainter [@zhang2024texpainter], and MVPaint [@cheng2025mvpaint]—project surround-view diffusion renders onto a 3D mesh. On orthogonal carton boxes, oblique camera views likely contribute to the severe near-crease texture fading observed in our benchmark evaluations. Furthermore, 3D mesh projections provide no mechanism to synthesize flat outer-cut bleed extensions beyond the folded surface. These multi-view pipelines also run roughly twice as slowly as topology-aligned 2D generation on the same consumer GPU (about 106–110 s versus 55 s per box on an RTX 3090). Meanwhile, existing visual auditing metrics [@zhang2018lpips; @hessel2021clipscore; @wu2023hpsv2; @xu2023imagereward; @wu2026designcritic] lack a validated two-sided physical measure of fold-line texture fidelity, leaving unclear whether one-sided crease scores distinguish uniform folds from near-crease blurring.

In this study, we introduce **DieLineDiff**, a training-free pipeline built on frozen SDXL that encodes 3D carton folding topology and 2D prepress margins directly in latent space (**Fig 1**). Our key idea is to split carton generation into two topology-aligned stages that avoid both planar boundary breaks and overlapping-window averaging. Stage 1 generates the four vertical panels as a single cylindrical ring. It patches horizontal circular padding into all UNet and variational autoencoder (VAE) convolutions, routes per-face prompts via regional cross-attention, and leaves open vertical bleed buffers beyond the cut lines. Stage 2 freezes that ring as read-only context and outpaints the top and bottom caps sequentially at twice local resolution with zero halo gaps. Each cap combines harmonic-plus-high-pass texture initialization, a margin-sparsity gate, single-sided isotropic latent texture uplift, and late-step CMYK lookup-table (LUT) projection. Unlike planar baselines, DieLineDiff directly registers all seven non-native 3D seams and exterior bleed edges; unlike 3D mesh texturing, it operates natively on flat prepress coordinates at roughly half the runtime.

**Figure 1.** **Die-line folding topology and real 1:1 failure-mode comparison.** Left: structural schematic of the reverse-tuck-end (RTE) die-line contrasting the five native planar folds with the seven non-native three-dimensional seams (wraparound seam plus six cap-to-side seams) and the 3 mm print-bleed margin. Right: unedited 1:1 original-pixel crops at three identical physical locations (wraparound seam, 3 mm outer bleed edge, and the `B–R` native fold strip) on a rule-selected held-out test carton (`E01-012`, seed 42) comparing the matched planar regional baseline (`B2-regional-M`), multi-view 3D texturing (`Paint3D`), and DieLineDiff after unified `preflight` normalization, with pass/fail markers.

Evaluated objectively across 40 held-out rural agricultural packaging briefs on one RTX 3090 GPU, DieLineDiff cuts non-native seam discontinuities and raises print-bleed fill across six baselines. At the same time, its honest non-inferiority failure on a one-sided crease strip index reveals an evaluation asymmetry clarified by descriptive two-sided crease measurements. Our paper makes three verifiable contributions:

1. **Training-free topology-aligned pipeline:** We construct DieLineDiff on frozen SDXL without fine-tuning, cutting non-native seven-seam color-step ratio to 1.84 (versus 4.91–17.19 across six baselines) within 55 s per box on a single 24 GB GPU.

2. **Physical benchmark and 13-ablation study:** We release a reproducible 60-brief RTE benchmark on a physical 4 px/mm grid, with briefs, code, and archived outputs linked in the Data Availability Statement. Thirteen controlled ablations separate active topology and cap-texture drivers from neutral or counterproductive training-free hooks.

3. **Two-sided crease fidelity analysis:** Pairing an honest report of one-sided strip failure with descriptive two-sided measurements and a controlled sensitivity check, we show that one-sided crease metrics flag near-crease excess density but overlook near-crease fading.

## 2. Materials and Methods

### 2.1 Reverse-tuck-end die-line geometry and folding topology

We model foldable packaging synthesis on a standardized RTE folding carton with exterior dimensions of 70 mm (length) × 45 mm (width) × 160 mm (height). The board thickness is 0.45 mm, the print-bleed margin is 3.0 mm, glue and tuck flaps extend 12.0 mm, and dust flaps extend 20.0 mm. Unfolding this carton onto a flat press sheet creates six printable panels—left (`L`), front (`F`), right (`R`), back (`B`), top cap (`T`), and bottom cap (`Btm`)—alongside non-printing glue, tuck, and dust flaps (**S1 Fig**).

In folded 3D form, the six panels meet along 12 two-sided edges. On the flat die-line sheet, however, only **5 native planar folds** (`F–L`, `F–R`, `B–R`, `F–T`, and `B–Btm`) share contiguous pixel borders. The remaining **7 non-native 3D seams** lie apart on the flat atlas. One horizontal wraparound seam (`L–B`) closes the four-panel side sleeve, while six cap-to-side seams join `T` to `L`, `R`, and `B` and join `Btm` to `L`, `R`, and `F`. Production-ready carton artwork must maintain visual continuity across all 12 folded edges while filling the 3.0 mm outer bleed and keeping structural flaps ink-free.

### 2.2 DieLineDiff training-free architecture

DieLineDiff runs purely at inference time using frozen pretrained weights: SDXL 1.0 base (`fp16`) [@podell2024sdxl], the 9-channel SDXL 1.0 inpainting UNet (`diffusers/stable-diffusion-xl-1.0-inpainting-0.1`), and the `fp16`-safe VAE (`madebyollin/sdxl-vae-fp16-fix`) [@bohan2023sdxlvaefix]. Every denoising stage uses 30 deterministic DDIM steps [@song2021ddim] with classifier-free guidance scale 5.0. Rather than generating the flat sheet in one pass or averaging overlapping tiles, DieLineDiff executes a two-stage pipeline (**Fig 2**). Complete equations and SHA-256 weight checksums are archived in **S1 Text**.

**Figure 2.** **DieLineDiff training-free pipeline architecture.** Stage 1 synthesizes the four vertical panels (`L–F–R–B`) as a single cylindrical ring with horizontal circular UNet and VAE convolutions, per-face regional cross-attention, and open vertical bleed buffers. Stage 2 freezes the ring as read-only context and outpaints the top and bottom caps sequentially at 2× local scale with zero halo gaps, combining harmonic-plus-high-pass initialization, a margin-sparsity gate, single-sided isotropic latent texture uplift, late-step CMYK LUT projection, and direct ring-to-cap bleed transfer.

#### 2.2.1 Cylindrical side-ring pass with horizontal circular padding

Standard 2D convolutions zero-pad left and right canvas edges, severing the cylindrical `L–B` wraparound seam. Meanwhile, white-wall clamping outside the flat cut lines blocks artwork from entering the 3.0 mm bleed zone.

To address these boundary failures, we lay out `L–F–R–B` proportionally on one latent-aligned ring canvas of 1280 × 1024 pixels (160 × 128 latents). Unconstrained vertical bleed buffers of 10–12 mm remain open above and below the body band without white-wall clamping. During this stage, we temporarily patch every `nn.Conv2d` and `Downsample2D` layer in the frozen UNet and VAE (implementation details in **S1 Text**). Each patched layer applies circular padding along the horizontal axis while retaining native zero padding vertically. We also disable VAE tiling so the entire sleeve decodes as a single cylindrical canvas, while spatial regional cross-attention routes face-specific prompts (`F`, shared `L/R`, and `B`) to their respective columns.

This circular ring pass enforces horizontal continuity across the `L–B` wraparound seam at zero parameter cost. At the same time, open vertical buffers allow patterns to flow naturally past the cut edges into the print-bleed region.

#### 2.2.2 Tight frozen-ring cap layout and direct outer-cut bleed transfer

Simultaneous MultiDiffusion window averaging [@bartal2023multidiffusion] synchronizes caps and sides by blending overlapping denoising trajectories. That averaging creates blurred seam bands and adds substantial runtime. Conversely, leaving a 3.0 mm unconditioned bleed halo around each cap detaches cap graphics from adjoining side walls.

Instead, DieLineDiff freezes the Stage 1 ring image and latent tensor as read-only context. For each cap (`T` and `Btm`), we assemble a local 2×-scaled inpainting canvas where the rectangular cap core directly abuts its four rotated 16-latent frozen ring strips with zero halo gap. During final atlas composition, the 3.0 mm outer-cut bleed owned by each non-native cap edge is cropped directly at native physical resolution from the adjacent frozen side panel.

Freezing the side ring prevents mutual overwriting across cap boundaries and removes 3 mm discontinuity halos. Direct ring-to-cap bleed cropping further ensures pixel-exact registration along all six non-native cap edges.

#### 2.2.3 Harmonic-plus-high-pass texture initialization and margin-sparsity routing

Inpainting initialized from random noise or pure harmonic interpolation [@perez2003poisson] matches low-frequency border tones smoothly but leaves an over-smoothed cap interior. Conversely, forcing dense texture continuation into intentionally clean, sparse margins creates spurious patch artifacts.

To handle both regimes, we first compute a harmonic fill across each cap core from its four frozen ring strips. We then inject a distance-weighted multi-scale high-pass texture residual extracted from those same strips ($\sigma = 14$ px at 1×, or 28 px at 2×) [@burt1983spline]. Before denoising, a margin-sparsity gate measures frozen-ring edge texture density within 5.0 mm of the cap perimeter. Caps with margin density below 0.15 route to a sparse-border continuation prompt with texture uplift turned off. All other caps receive a de-bordered continuation prompt—deduplicated at word boundaries against positive brief terms—and run frozen 9-channel SDXL inpainting via SDEdit at strength 0.85 [@meng2022sdedit].

This initialization seeds high-frequency structure across the cap interior while keeping clean-margin packaging styles uncluttered.

#### 2.2.4 Single-sided isotropic latent texture uplift

Even after high-pass initialization, iterative inpainting tends to dampen fine texture energy toward the center of each cap relative to the surrounding side walls.

During regular cap denoising steps 6–22 (stride 2), we apply single-sided isotropic latent texture uplift (referred to below as cap texture uplift; exact formulation in **S1 Text**). At each active step, we estimate the clean latent from the UNet noise prediction and compute its local high-pass standard deviation across the cap interior while masking out a 3.0 mm near-crease protection zone. We compare this local standard deviation against the high-pass standard deviation of the 9–12 mm frozen ring reference band. Wherever cap texture falls below the ring reference, we add a zero-mean uplift scaled by $\gamma = 0.40$ and map the guided latent back to the DDIM noise prediction.

This single-sided guidance restores balanced cap-to-ring interior texture density without altering the frozen ring or directly modifying the protected 3.0 mm fold strip.

#### 2.2.5 Late-step CMYK LUT projection and unified prepress normalization

Unconstrained RGB diffusion can generate colors outside offset CMYK print gamut and leak stray ink onto structural flaps. To encourage printability without distorting early composition, we build a frozen 33³ trilinear RGB-to-in-gamut-RGB lookup table from the standard offset profile `ISOcoated_v2_eci.icc` (FOGRA39, relative colorimetric intent with black-point compensation) [@eci_isocoated_v2]. During the final 30% of denoising steps (stride 3), clean-latent decodes blend gently toward this LUT at strength 0.20 (**S1 Text**).

At export, every evaluated method—DieLineDiff, all six baselines, and all 13 ablations—undergoes the exact same deterministic prepress normalization (`preflight`). This pass clears ink-free glue, tuck, and dust flaps to white and assembles the final flat atlas. Logging both pre-normalization (`raw`) and post-normalization (`preflight`) outputs keeps gamut compliance and flap cleanliness transparent across all methods.

### 2.3 Benchmark datasets, baselines, and ablation suite

We benchmark all methods on structured packaging briefs centered on rural agricultural products (archived in **S1 Data** and the public data repository). Each brief defines a product category, regional visual style, primary hex color, face-specific prompts (`front`, `side`, `top`), and a binary wraparound continuity flag. Ten briefs (`E01-001` through `E01-010`) formed the development set used during pipeline design. Forty independent briefs (`E01-011` through `E01-050`) form the held-out test set. They span 10 rural agricultural categories with four briefs each (tea, millet, rice, honey, shiitake mushroom, dried fruit, mixed grain, peppercorn, buckwheat, and chestnut), evenly split into 20 continuous wraparound and 20 non-continuous briefs. Each test brief is evaluated across three fixed seeds (42, 1234, and 2026), yielding 120 box-seed runs per method. For descriptive out-of-domain stress testing, we also evaluate 10 unseen food-category briefs (`S2-001` through `S2-010`) at seed 7777. These prompts span cold-chain seafood, rice wine, aged vinegar, herbal tonic, soy sauce, camellia oil, fermented tofu, lotus-root starch, cured meat, and dried kelp.

We compare DieLineDiff against six baselines using identical random seeds and unified `preflight` normalization. Three serve as primary planar baselines on the flat die-line. First, `B2-post` pairs flat SDXL + Canny ControlNet [@zhang2023controlnet] with post-hoc CMYK LUT projection. Second, `B2-regional` adds per-face regional cross-attention to flat SDXL. Third, the **matched planar regional baseline (`B2-regional-M`)** receives the exact same deduplicated per-face positive and negative prompts as DieLineDiff, isolating geometry and sampling from prompt wording. Three auxiliary baselines broaden the comparison: flat SDXL + ControlNet without post-hoc LUT (`B2`), synchronized multi-view 3D texturing (`SyncMVD`) [@liu2024syncmvd], and lighting-less 3D texturing (`Paint3D`) [@zeng2024paint3d].

To isolate individual design factors, we run 13 single-factor ablations (`A1–A13`) across all 40 test briefs and three seeds (**Table 2**). Ring and architecture ablations disable circular padding (`A1`), switch to simultaneous MultiDiffusion windows (`A2`), collapse side prompts to one front prompt (`A3`), restore white-wall clamping (`A4`), or disable the late CMYK LUT (`A5`). Cap-stage ablations restore 3.0 mm cap halos (`A7`), remove high-pass texture seeding (`A8`), drop de-bordered cap prompts (`A9`), disable cap texture uplift (`A10`), disable the margin-sparsity gate (`A12`), or apply word-level cleanup to un-gated caps (`A13`). Two additional variants test candidate training-free hooks excluded from DieLineDiff: StyleAligned ring-to-cap attention sharing (`A6`) [@hertz2024stylealigned] and SEGA semantic steering (`A11`) [@brack2023sega].

### 2.4 Objective evaluation metrics

All physical metrics are evaluated on a standardized 4.0 px/mm atlas grid (exact equations and module mappings in **S1 Text**). Evaluation is strictly objective and includes no human observer ratings.

**Seam continuity.** Across the seven non-native 3D seams (and checked across all 12 edges), we compute the Seam Discontinuity Ratio (`SDR`, lower is better). `SDR` divides the mean 0.5 mm cross-seam CIEDE2000 step [@sharma2005ciede2000] by within-face variation (floored at 1.0 $\Delta E_{00}$). We pair `SDR` with 5.0 mm cross-seam perceptual distance (`LPIPS`, lower is better) [@zhang2018lpips]. We also report wraparound (`L–B` $\Delta E_{00}$) and six cap-seam (`cap 6-seam` $\Delta E_{00}$) steps, plus salient cross-seam gradient continuity (`M2`, higher is better, over 4.0 mm).

**Print bleed and printability.** Dual-criterion bleed fill (`M3`, higher is better) measures the share of 3.0 mm outer bleed pixels meeting two checks: color continuity ($\Delta E_{00} \le 9.0$ without white halos) and outward pattern continuation rather than flat-background traps. We also track single-criterion bleed fill, white-halo rate, `raw` CMYK out-of-gamut pixels (`OOG%`), `raw` ICC round-trip $\Delta E_{00}$, and post-preflight flap edge leakage.

**Crease fidelity (one-sided versus two-sided).** Along each side of the five native folds (10 fold sides per box), let $E$ denote along-fold first-difference texture energy in the near-crease 0–3 mm strip. Let $R$ denote the matching energy in the 9–12 mm interior reference strip. The **one-sided crease strip index (`v1`, lower is better)** evaluates $1 + \max(0, E - R) / (R + (3/255)^2)$ per side, averages both sides of each fold, and takes the maximum over all five folds. Consequently, `v1` penalizes near-crease excess density ($E > R$) but floors every faded side ($E \le R$) to 1.0. To inspect both regimes symmetrically, we compute two **descriptive two-sided crease descriptors** on the same archived `preflight` outputs. These are box-level mean absolute log-energy ratio $d = |\log(E/R)|$ (lower denotes tighter symmetry) and **near-crease blur rate** (share of fold sides with $E/R < 0.5$). For grouped energy ratios (eight side-ring sides, two cap sides, or all 10 sides), we report two aggregations. **Observation-level aggregation (O)** takes medians over all box×seed×side rows, while **box-averaged aggregation (B)** averages the three seeds per box-side first.

**Guardrail and compute metrics.** Prompt adherence is measured by `CLIPScore` (higher is better, non-inferiority margin −0.05) [@hessel2021clipscore]. Learned aesthetic proxies are logged via `HPS v2` [@wu2023hpsv2] and `ImageReward` [@xu2023imagereward], treated strictly as automated model scores rather than human preferences. Inter-face visual repetition (`M4`, lower is better) computes DINOv2-small cosine similarity across panels [@oquab2023dinov2]. Wall-clock runtime (seconds per box) and peak GPU memory (GiB) are recorded per box on one NVIDIA RTX 3090 (24 GB).

### 2.5 Statistical analysis and reproducibility

Each independent held-out brief ($N = 40$ boxes) is the unit of inference. The three random seeds are averaged within each box before testing to avoid seed-level pseudo-replication. Variance decomposition confirms that 84.3%–100.0% of variance in paired seam, bleed, and strip differences lies within boxes across seeds (**S2 Table**).

Primary seam, bleed, ablation, and `CLIPScore` tests use paired Wilcoxon signed-rank tests [@wilcoxon1945individual] with Holm step-down multiplicity correction [@holm1979simple], corroborated by 10,000-draw paired sign-flip permutation tests [@phipson2010permutation; @dror2018hitchhiker]. Effect sizes are summarized as paired mean differences and Hodges–Lehmann median shifts [@hodges1963estimates] with box-level BCa 95% bootstrap confidence intervals [@efron1987bca]. Non-inferiority on `v1` tests against 1.2 times the lowest baseline mean (threshold 1.343 versus `B2-regional-M` at 1.119). Two-sided crease metrics (`d`, blur rate, $E/R$, and fold-dominance shares) are reported descriptively. Supplemental box-level paired comparisons on `d` and blur rate (**S4 Table**, **S1 Data**) are explicitly marked **exploratory, not pre-specified** with unadjusted two-sided Wilcoxon $p$-values. All weights, briefs, and code revisions are pinned by SHA-256 hashes (**S1 Text**).

## 3. Results

### 3.1 DieLineDiff reduces non-native seam discontinuities and improves print-bleed fill across all six baselines

Across the 40 held-out rural agricultural briefs, DieLineDiff outperforms all three primary planar baselines (`B2-regional-M`, `B2-regional`, and `B2-post`) on every primary seam and bleed comparison (**Table 1**, **Fig 3**). Non-native seven-seam `SDR` drops to 1.84 for DieLineDiff versus 4.93 for the matched planar baseline `B2-regional-M`, winning on every test box (mean difference −3.09, BCa 95% CI [−3.37, −2.84], Holm $p = 1.1 \times 10^{-11}$). Cross-seam perceptual distance (`7-seam LPIPS`) falls from 0.391 for `B2-regional-M` and 0.458 for `B2-post` down to 0.365 (Holm $p \le 0.0016$). Dual-criterion print-bleed fill (`M3`) increases to 52.0%, surpassing `B2-regional-M` by nearly 19 percentage points and `B2-post` by over 7 points (Holm $p \le 2.4 \times 10^{-5}$). All nine comparisons remain significant under the original 12-seam and single-criterion bleed definitions (**S1 Table**). Aligning latent topology with carton folding geometry therefore delivers consistent continuity gains even when prompts are matched identically across methods.

**Table 1. Held-out test benchmark comparing DieLineDiff against six 2D planar and 3D multi-view baselines ($N = 40$ independent briefs, three seeds averaged per box, `preflight` primary except `raw OOG%`).**

| Method | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | M2 Edge ↑ | L–B ΔE00 ↓ | Cap 6 ΔE00 ↓ | One-sided v1 ↓ | CLIPScore ↑ | HPS v2 ↑ | ImageReward ↑ | M4 Repeat ↓ | Raw OOG (%) ↓ | Time (s) ↓ | VRAM (GiB) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **DieLineDiff** | **1.84** | **0.365** | **52.0** | **0.310** | **4.35** | **5.29** | 1.455 | 0.681 | 0.234 | −1.616 | 0.798 | 0.015 | 54.7 | 10.27 |
| B2-regional-M | 4.93\* | 0.391\* | 33.1\* | 0.083 | 15.06 | 14.28 | **1.119** | 0.639 | 0.231 | −1.772 | 0.853 | 0.120 | 43.1 | 10.21 |
| B2-regional | 4.91\* | 0.395\* | 32.5\* | 0.081\* | 14.85\* | 14.02\* | 1.136 | 0.645 | 0.232 | −1.719 | 0.853\* | 0.115 | 43.1 | 10.21 |
| B2-post | 6.78\* | 0.458\* | 44.7\* | 0.115\* | 14.78\* | 14.67\* | 1.297 | 0.695 | **0.239** | −1.470 | 0.787 | **0.000** | 14.2 | 9.70 |
| B2 | 6.76\* | 0.458\* | 44.6\* | 0.115\* | 14.83\* | 14.72\* | 1.298 | **0.695** | **0.239** | **−1.467** | 0.787 | 1.805\* | **14.0** | 9.70 |
| Paint3D | 8.06\* | 0.430\* | 33.2\* | 0.040\* | 12.94\* | 11.74\* | 1.189 | 0.690 | 0.225 | −1.677 | 0.702 | 2.897\* | 105.7\* | **4.12** |
| SyncMVD | 17.19\* | 0.478\* | 6.5\* | 0.063\* | 35.24\* | 18.02\* | 1.358 | 0.649\* | 0.222\* | −1.933\* | **0.686** | 0.030 | 110.2\* | 4.89 |

*Notes:* Bold highlights the best numerical value per column. Asterisks (\*) mark baselines significantly worse than DieLineDiff under Holm-adjusted paired Wilcoxon signed-rank tests ($p < 0.05$, $N = 40$). Secondary metrics for `B2-regional-M` are descriptive. All methods show 0.0% post-preflight flap ink leakage (**S1 Table**). Underlying box-level records are archived in **S1 Data** and the public data repository.

**Figure 3.** **Main held-out benchmark comparison across seven methods ($N = 40$ independent briefs).** Panels compare (a) non-native seven-seam color-step ratio (`SDR`, lower is better), (b) seven-seam perceptual distance (`LPIPS`, lower is better), (c) dual-criterion 3 mm print-bleed fill (`M3`, higher is better), and (d) per-box RTX 3090 runtime versus seven-seam `SDR`. Error bars show box-level BCa 95% confidence intervals.

DieLineDiff also surpasses the three auxiliary baselines (`B2`, `SyncMVD`, and `Paint3D`) on all nine seam and bleed tests (Holm $p \le 1.0 \times 10^{-4}$; **Table 1**, **Fig 4**). Multi-view 3D mesh texturing pipelines exhibit severe discontinuities along orthogonal carton seams, with seven-seam `SDR` more than four times higher for `Paint3D` and nine times higher for `SyncMVD`. Cross-seam edge continuity (`M2`) reaches 0.310 for DieLineDiff—winning every test box against every baseline—while falling below 0.07 for both 3D baselines. Because 3D projections lack flat outer-cut bleed support, bleed fill collapses to 6.5% for `SyncMVD` and 33.2% for `Paint3D`. Synthesizing directly on topology-aligned 2D die-line coordinates thus avoids both the seam steps and bleed losses of multi-view 3D projection.

**Figure 4.** **Qualitative original-pixel comparison across four physical inspection windows.** Native-pixel crops from four rule-selected held-out test briefs (`E01-012` and `E01-014` continuous wraparound; `E01-011` and `E01-013` non-continuous; seed 42) compare DieLineDiff against `B2-regional-M`, `B2-post`, `Paint3D`, and `SyncMVD` at the `L–B` wraparound seam, `R–T` cap-to-side seam, 3 mm outer bleed edge, and `B–R` native fold. Crops are displayed at matched physical scale using integer nearest-neighbor upscaling without interpolation where native grid resolutions differ, with exterior tick marks indicating seam and fold positions without occluding pixels.

We next examine whether these structural gains generalize across brief types and satisfy semantic, gamut, and compute guardrails (**Table 1**, **S1–S2 Tables**). Stratifying the test briefs confirms clear seam and bleed advantages on both continuous wraparound designs ($n = 20$) and panel-independent designs ($n = 20$), with stronger `LPIPS` gains when artwork must wrap continuously across folds (**S2 Table**). DieLineDiff passes all three `CLIPScore` non-inferiority checks (0.681), reduces inter-face repetition (`M4`) below planar regional baselines (Holm $p = 4.6 \times 10^{-6}$ versus `B2-regional`), and keeps `raw` out-of-gamut pixels at 0.015% versus over 1.8% for `B2` and `Paint3D`. On learned preference proxies (`HPS v2` and `ImageReward`), DieLineDiff outscores `B2-regional-M`, `Paint3D`, and `SyncMVD` while trailing unconstrained single-canvas `B2-post`. Finally, DieLineDiff runs in 54.7 s per box (peak 10.27 GiB VRAM on RTX 3090), roughly twice as fast as `SyncMVD` and `Paint3D`. Together, these checks confirm that seam and bleed gains respect semantic, printability, and single-GPU compute constraints.

### 3.2 Thirteen controlled ablations isolate the architectural drivers of seam, bleed, and cap-texture gains

Which modules inside DieLineDiff actually drive these improvements? Single-factor ablations across all 40 test briefs show that three topology and buffer choices govern the main seam and bleed gains (**Table 2**, **Fig 5**, **S3 Table**). Removing horizontal circular padding (`A1`) severs the wraparound seam, raising `L–B` $\Delta E_{00}$ by +10.43 (39/40 boxes, Holm $p = 1.2 \times 10^{-10}$). Replacing sequential frozen-ring cap outpainting with simultaneous MultiDiffusion window averaging (`A2`) worsens seven-seam `SDR` by +4.68, degrades `LPIPS` by +0.119, and adds 37.0 s per box (all 40 boxes, Holm $p = 1.0 \times 10^{-10}$). Restoring white-wall clamping (`A4`) drops `M3` bleed fill by 22.7 percentage points and expands white-halo artifacts by over 30 points (all 40 boxes, Holm $p = 1.0 \times 10^{-10}$). Circular wraparound, read-only sequential caps, and open vertical bleed buffers therefore form the structural backbone of DieLineDiff.

**Table 2. Single-factor component ablations relative to DieLineDiff on the held-out test set ($N = 40$ independent briefs; positive shifts mean higher metric value in the ablated variant).**

| Ablation | Intervened Component | Primary Diagnostic Metric | Ablation Mean | DieLineDiff Mean | Mean Shift [BCa 95% CI] | Holm $p$ | Outcome |
| --- | --- | --- | ---: | ---: | --- | ---: | --- |
| A1 | Remove circular X-padding | L–B ΔE00 ↓ | 14.78 | 4.35 | +10.43 [+9.11, +11.58] | $1.2 \times 10^{-10}$ | Retained |
| A2 | MultiDiffusion overlapping windows | 7-seam SDR ↓ | 6.52 | 1.84 | +4.68 [+4.44, +4.96] | $1.0 \times 10^{-10}$ | Retained |
| A3 | Single front prompt on side ring | Side CLIPScore ↑ | 0.706 | 0.695 | +0.011 [−0.001, +0.023] | 1.000 | Neutral |
| A4 | Restore white-wall clamping | M3 Bleed (%) ↑ | 29.4 | 52.0 | −22.7 [−23.9, −21.5] | $1.0 \times 10^{-10}$ | Retained |
| A5 | Disable late CMYK LUT projection | Raw OOG (%) ↓ | 0.018 | 0.015 | +0.003 [+0.000, +0.010] | 1.000 | Neutral |
| A6 | Add StyleAligned K/V sharing | Cap 6 ΔE00 ↓ | 5.99 | 5.29 | +0.71 [+0.61, +0.81] | $1.0 \times 10^{-10}$ | Excluded |
| A7 | Restore 3 mm cap halo gaps | Cap 6 ΔE00 ↓ | 11.17 | 5.29 | +5.89 [+5.36, +6.43] | $1.0 \times 10^{-10}$ | Retained |
| A8 | Harmonic fill only (no high-pass) | One-sided v1 ↓ | 1.834 | 1.455 | +0.379 [+0.297, +0.479] | $1.2 \times 10^{-10}$ | Retained |
| A9 | Remove de-bordered cap prompts | Cap 6 ΔE00 ↓ | 5.46 | 5.29 | +0.17 [+0.14, +0.20] | $2.9 \times 10^{-9}$ | Retained |
| A10 | Disable cap texture uplift | Top cap/ring ratio | 0.740 | 1.050 | −0.310 [−0.333, −0.288] | $1.0 \times 10^{-10}$ | Retained |
| A11 | Add SEGA semantic guidance | Time (s/box) ↓ | 56.6 | 54.7 | +1.9 [+1.9, +2.0] | $1.0 \times 10^{-10}$ | Excluded |
| A12 | Disable 5 mm margin-sparsity gate | 7-seam LPIPS ↓ | 0.368 | 0.365 | +0.003 [+0.001, +0.007] | 0.297 | Localized |
| A13 | Word cleanup on un-gated caps | One-sided v1 ↓ | 1.462 | 1.455 | +0.007 [+0.000, +0.032] | 1.000 | Neutral |

*Notes:* Full multi-metric ablation statistics (including win/tie/loss counts, permutation $p$-values, and bottom-cap ratios) appear in **S3 Table**. `A6` and `A11` test candidate additions excluded from DieLineDiff; `A11` produces no significant cap-edge energy change (Holm $p = 1.000$). Underlying box-level records are archived in **S1 Data** and the public data repository.

**Figure 5.** **Paired effect sizes across 13 single-factor component ablations ($N = 40$ held-out briefs).** Horizontal coordinates show direction-aligned rank-biserial correlations ($r \in [-1, 1]$, positive values indicating degradation when ablated across each endpoint's target direction), with marker styling distinguishing Holm-significant from non-significant endpoints and right-hand text columns reporting raw paired mean shifts (`Ablation − DieLineDiff`) and box-level BCa 95% confidence intervals.

Within the sequential cap pass, tight strip abutment, high-pass seeding, and cap texture uplift each produce substantial gains (**Table 2**, **S3 Table**). Restoring 3.0 mm halo gaps around caps (`A7`) more than doubles cap six-seam $\Delta E_{00}$ (mean shift +5.89 across all 40 boxes). Removing multi-scale high-pass texture injection (`A8`, harmonic fill only) collapses cap interior texture energy by roughly four-fifths and inflates one-sided `v1` by +0.379 (Holm $p = 1.2 \times 10^{-10}$). Disabling cap texture uplift (`A10`) drops both top and bottom cap-to-ring texture ratios by roughly 0.30 across every test box while raising `v1` by +0.047 (Holm $p = 2.0 \times 10^{-7}$). Removing de-bordered cap prompts (`A9`) yields a smaller but consistent cap-seam degradation (+0.17 $\Delta E_{00}$, Holm $p = 2.9 \times 10^{-9}$). Cap visual fidelity thus requires combining halo-free abutment with explicit texture initialization and interior uplift.

The ablation suite also identifies hooks that are counterproductive, neutral, or narrowly localized on frozen SDXL (**Table 2**, **S3 Table**). Adding StyleAligned key/value sharing (`A6`) worsens cap six-seam $\Delta E_{00}$ across every box while adding 6.0 s and nearly 1 GiB of VRAM. Adding SEGA steering (`A11`) produces no edge-energy benefit (Holm $p = 1.000$) while adding 1.9 s per box, empirically justifying excluding both hooks. Disabling late CMYK LUT projection (`A5`) causes a negligible, non-significant shift in `raw OOG%` because our agricultural briefs specify printable palettes. Disabling the margin-sparsity gate (`A12`) degrades `LPIPS` only on the seven sparse-margin boxes where the gate triggers (Holm $p = 0.297$), and single-prompt ring conditioning (`A3`) and un-gated word cleanup (`A13`) remain statistically neutral. Separating active drivers from null variants clarifies exactly which modules carry the method's empirical gains.

### 3.3 One-sided crease strip index fails non-inferiority, while descriptive two-sided measurements indicate lower near-crease fading among the seven compared methods

Despite strong seam and bleed performance, DieLineDiff fails non-inferiority on the one-sided crease strip index `v1` (**Table 1**, **Table 3**). Across the 40 test briefs, DieLineDiff averages `v1` of 1.455 (BCa 95% CI [1.376, 1.701]), exceeding the 1.343 non-inferiority threshold relative to `B2-regional-M` (1.119; paired shift +0.336, Holm $p = 2.1 \times 10^{-10}$). DieLineDiff also scores higher on `v1` than `B2-regional`, `Paint3D`, and `B2-post` across all three seeds (**S2 Table**). Fold-dominance decomposition shows that the `B–R` side fold alone sets DieLineDiff's box-maximum `v1` in 41 of 120 box-seed runs (34.2%), the largest share among all five folds (**S4 Table**). Along `B–R`, DieLineDiff displays mild near-crease density concentration, with observation-level median energy ratios of 1.098 on `B` and 1.137 on `R` (**Table 3**). This failure therefore reflects mild near-crease density concentration along the `B–R` fold.

**Table 3. One-sided crease strip index (`v1`) alongside descriptive two-sided crease symmetry ($d = |\log(E/R)|$, near-crease blur rate $E/R < 0.5$, and grouped energy ratios) on the held-out test set ($N = 40$ briefs).**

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

*Notes:* Paired differences are `DieLineDiff − Reference` (negative values favor DieLineDiff) and are explicitly **exploratory, not pre-specified** (unadjusted two-sided Wilcoxon $p$). For `B2-regional-M`, Hodges–Lehmann shift on $d$ is −0.073 (BCa 95% CI [−0.118, −0.013]). Aggregation **O** takes medians over all box×seed×side observations ($n = 960$ for Ring-8, $n = 120$ per fold side); aggregation **B** averages three seeds per box-side first ($n = 320$ for Ring-8). Complete quantiles appear in **S4 Table**. Underlying per-fold records are archived in **S1 Data** and the public data repository.

Why do baselines score much lower on `v1`? Descriptive two-sided measurements across the **seven compared methods** show that every baseline loses substantial texture near creases (**Table 3**, **Fig 6a**). Overall near-crease blur rate ($E/R < 0.5$) is lowest for DieLineDiff at 9.3%, compared with 15.8% for `B2-regional-M`, 43.6% for `B2-post`, and over 56% for both 3D methods. In exploratory paired comparisons (*exploratory, not pre-specified*), DieLineDiff's clearest edge over `B2-regional-M` is in near-crease blur rate (−6.6 percentage points, BCa 95% CI [−10.6, −3.7], unadjusted $p = 0.00024$). By contrast, the exploratory paired mean difference in two-sided $d$ against `B2-regional-M` is smaller and auxiliary (−0.053, with BCa CI crossing zero; Hodges–Lehmann −0.073, $p = 0.022$). Differences against `B2-post`, `Paint3D`, and `SyncMVD` are much larger on both blur rate and $d$ (**Table 3**). Because `v1` floors every faded fold side ($E \le R$) to 1.0, heavy near-crease attenuation explains why baselines obtain low one-sided scores.

**Figure 6.** **Descriptive two-sided crease symmetry and controlled development-set trade-off analysis.** (a) Natural-log energy ratios $\log(E/R)$ across the five native folds ($N = 40$ held-out test briefs, 120 box-seed observations per side; dashed line denotes equal near-crease and interior energy), displayed with a legible core vertical range near unity (extreme attenuated tails summarized separately) to contrast DieLineDiff's mild positive shift on `B–R` against baselines' negative near-crease fading. (b) Descriptive eight-box development-set sensitivity sweep (8 boxes, seed 42, descriptive) plotting one-sided `v1` against side-ring median $E/R$ colored by inter-face repetition drift ($\Delta\text{M4}$).

Separating side-ring folds from cap folds—and inspecting audited ablations—reveals a subtle internal trade-off (**Table 3**, **S4 Table**). Across the eight side-ring sides, DieLineDiff stays closely balanced near unity under both observation-level aggregation O (median $E/R$ 0.992) and box-averaged aggregation B (1.020), with a 4.3% blur rate. By contrast, `B2-regional-M` drops to 0.749 (O) and 0.790 (B), while both 3D baselines fall below 0.25. On the two cap sides, however, DieLineDiff exhibits noticeable relative fading, with median $E/R$ dropping to 0.615 on `F–T(T)` and 0.804 on `B–Btm(Btm)` (O). Moreover, two audited ablations—`A1` ($d = 0.311$, blur 7.4%) and `A10` ($d = 0.348$, blur 7.3%)—score lower than full DieLineDiff on both $d$ and blur rate (**Table 3**). Removing cap texture uplift (`A10`) lowers blur rate on 17 boxes while worsening only 1 box (exploratory $p = 0.00011$), lifting `F–T(T)` median $E/R$ to 0.796 and `B–Btm(Btm)` to 1.034 (O). This exploratory contrast is consistent with cap-side relative fading when cap interior texture is boosted outside a masked 3.0 mm crease zone.

### 3.4 Out-of-domain stress testing preserves seam and bleed advantages while revealing cap-side damping under high-contrast prompts

To probe behavior outside the agricultural test domain descriptively, we evaluated DieLineDiff against the three primary planar baselines on 10 unseen food-category briefs featuring darker, higher-contrast graphics (seed 7777; **Table 4**, **S4 Table**, **S2 Fig**). DieLineDiff preserves its structural seam and bleed advantages, keeping seven-seam `SDR` at 1.54 versus over 6.0 for planar baselines and `M3` bleed fill at 51.2%, at an unchanged runtime of 54.6 s per box. Under these high-contrast prompts, however, crease asymmetry worsens markedly: DieLineDiff's `v1` reaches 1.690, two-sided $d$ rises to 1.028 (versus 0.566 for `B2-regional-M`), and cap-side blur reaches 90.0% on `F–T(T)` and 70.0% on `B–Btm(Btm)` (**S4 Table**). High-contrast cap transitions therefore stand out as the main out-of-domain vulnerability of the current pipeline.

**Table 4. Descriptive out-of-domain stress test across 10 unseen food-category briefs (`S2-001` through `S2-010`, single seed 7777, `preflight`).**

| Method | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | One-sided v1 ↓ | Mean $d$ ↓ | Blur Rate (%) ↓ | CLIPScore ↑ | Time (s) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.54 | 0.408 | 51.2 | 1.690 | 1.028 | 31.0 | 0.641 | 54.6 |
| B2-regional-M | 6.07 | 0.423 | 9.8 | 1.024 | 0.566 | 30.0 | 0.582 | 43.1 |
| B2-regional | 6.07 | 0.433 | 9.0 | 1.040 | 0.621 | 31.0 | 0.586 | 43.1 |
| B2-post | 6.63 | 0.466 | 45.1 | 1.097 | 1.324 | 58.0 | 0.683 | 14.1 |

*Notes:* Results are descriptive ($n = 10$, single seed; no inferential tests performed). Per-fold stress medians appear in **S4 Table**. Underlying stress-test records are archived in **S1 Data** and the public data repository.

## 4. Discussion

### 4.1 Why one-sided crease metrics require pairing with two-sided symmetry

Our findings show that fold-line texture fidelity on unfolded packaging die-lines is inherently two-sided. A crease band can deviate from adjacent panel interiors either by concentrating excess edge energy ($E > R$) or by fading texture toward the fold ($E < R$). A uniform fold ($E \approx R$) incurs virtually no penalty under the one-sided strip index `v1` ($\text{v1} \approx 1.0$). Instead, `v1` flags genuine excess concentration—including DieLineDiff's mild concentration on `B–R`—while remaining insensitive to near-crease attenuation ($E < R$). Baselines with heavy boundary fading therefore obtain low `v1` scores without preserving uniform fold texture. This diagnostic echoes broader cautions against one-sided proxy metrics in machine learning [@lipton2019troubling] and multi-level operational auditing in generative design [@jung2026twolevel]. Benchmarks for unfolded packaging should consequently pair one-sided strip scores with near-crease blur rate and two-sided log-energy deviation so neither failure regime goes undetected.

### 4.2 Controlled development-set trade-off between one-sided strip score and fold symmetry

Can one-sided `v1` be pushed down directly on the same frozen SDXL backbone without sacrificing fold symmetry? We examined this question through a controlled sensitivity analysis on an eight-box development subset (seed 42, 64 side-ring fold sides, descriptive only; **Fig 6b**, **S4 Table**). Applying trajectory-level latent energy guidance across denoising steps 8–29 (eight schedules, with or without a final-step update) lowered eight-box `v1` from 1.474 down to 1.121–1.228, while an endpoint-only control reached 1.342. Band-energy decomposition, however, exposes the underlying cost. Paired mean reference-band RMS (9–12 mm) grew by +13.4% to +23.9% (squared energy +29.3% to +55.7%), far outpacing near-crease RMS growth of +4.5% to +6.5% (squared energy +9.3% to +13.6%). As a result, side-ring median $E/R$ fell from 0.967 to 0.762–0.853, two-sided mean $|\log(E/R)|$ worsened from 0.227 to 0.253–0.339, and inter-face repetition `M4` rose by +0.012 to +0.023 (**S4 Table**). Aggressively suppressing one-sided `v1` in frozen latent space thus tends to trade away fold symmetry and visual diversity for a lower one-sided score.

### 4.3 Relation to prior work and practical implications

DieLineDiff occupies a practical middle ground between panoramic 2D diffusion and multi-view 3D mesh texturing. Panoramic and tileable diffusion methods [@feng2023diffusion360; @zhang2024taming360; @kalischek2025cubediff; @madar2025tiled] solve circular or periodic continuity on homogeneous scenes. Folding cartons, by contrast, pair a four-panel cylindrical sleeve with two orthogonal caps, distinct face semantics, and exterior 3.0 mm print bleed. Multi-view 3D texturing frameworks [@zeng2024paint3d; @liu2024syncmvd; @cheng2025mvpaint] enforce 3D adjacency via surround rendering, yet exhibit severe near-crease fading (likely under oblique views), omit flat outer bleed, and take roughly twice as long per box. Operating directly on topology-aligned 2D die-line coordinates cuts runtime roughly in half while raising cross-seam gradient continuity five- to eight-fold over `SyncMVD` and `Paint3D`.

For rural agricultural cooperatives and small studios, training-free generation in under one minute and 10.3 GiB VRAM on a single RTX 3090 brings registered die-line drafting onto desktop hardware. This extends earlier packaging AIGC studies [@gao2025tea; @song2025stingray; @liu2026biscuit] from isolated concept mockups toward print-registered flat atlases. Moreover, our negative ablations yield actionable engineering lessons. Adding StyleAligned cross-stage attention (`A6`) degraded cap seams at higher latency and memory, while SEGA steering (`A11`) added overhead with zero edge gain, underscoring the value of testing every training-free hook empirically.

### 4.4 Limitations and scope

We separate genuine methodological limitations of DieLineDiff from deliberate scope boundaries of this study:

1. **One-sided `v1` failure driven by `B–R` near-crease concentration (method limitation):** DieLineDiff fails non-inferiority on `v1` (1.455 versus 1.343). This penalty stems from mild near-crease density concentration on the `B–R` fold (sole maximum in 34.2% of test runs; per-side medians 1.098 and 1.137). Future work should test whether gentle ring-phase regularization can reduce `B–R` concentration without inducing near-crease fading.

2. **Cap-side near-crease damping associated with the cap texture uplift protection band (method limitation):** DieLineDiff shows cap-side relative fading (`F–T(T)` blur 39.2% on test and 90.0% on stress briefs). Likewise, ablations `A10` and `A1` record lower descriptive $d$ and blur rate than DieLineDiff. In exploratory comparisons, disabling cap texture uplift (`A10`) lowers blur rate on 17 boxes versus 1 and raises cap-side $E/R$ from 0.615 to 0.796 on `F–T(T)` and from 0.804 to 1.034 on `B–Btm(Btm)`. This exploratory pattern is consistent with a step in cap-margin density when cap interiors are boosted outside a hard 3.0 mm crease mask. Softening the uplift mask's spatial transition is a clear target for future work.

3. **Limited marginal LUT gain on printable palettes (method limitation):** Because our agricultural briefs specify muted, printable hues, late-step CMYK LUT projection (`A5`) changed `raw OOG%` by only 0.003 percentage points. Validating gamut projection on neon or wide-gamut briefs remains open.

4. **Single structural die-line geometry (scope boundary):** All experiments use a standardized 70 × 45 × 160 mm RTE folding carton. Extending DieLineDiff to auto-bottom, gable-top, or extreme aspect ratios requires re-parameterizing the ring and cap latent grids.

5. **Artwork-only raster track (scope boundary):** Typography, barcodes, and mandatory food-labeling layouts are intentionally deferred to a deterministic vector overlay stage rather than raster diffusion.

6. **Purely objective evaluation without human study (scope boundary):** All conclusions rest on objective physical and model-based proxy metrics; we make no claims about human perceptual preference or consumer behavior.

7. **Single hardware platform (scope boundary):** Runtime and VRAM budgets were benchmarked solely on one NVIDIA RTX 3090 (24 GB) GPU.

## Acknowledgments

[AUTHOR: Add non-funding acknowledgments here. Do not include funding sources or grant numbers in Acknowledgments per PLOS ONE policy; funding belongs exclusively in the submission portal Funding Statement.]

**AI tool disclosure:** Large language model coding and writing assistants were used during software engineering, automated statistical verification, and manuscript drafting; all quantitative results derive directly from reproducible execution scripts and archived experiment logs verified by the authors.

## Supporting Information

**S1 Text. Detailed implementation specifications, mathematical metric definitions, pinned model checksums, and AI-assisted workflow notes.**

**S1 Table. Full `raw` versus `preflight` metric summary across all 20 evaluated methods (`DieLineDiff`, six baselines, and `A1–A13`) on the held-out test set ($N = 40$ briefs).**

**S2 Table. Seed-level (`42`, `1234`, `2026`), continuity-stratum (20 continuous versus 20 non-continuous briefs), and variance-decomposition breakdowns on the held-out test set.**

**S3 Table. Complete 13-ablation (`A1–A13`) statistical comparisons and cap-to-ring texture energy ratios on the held-out test set.**

**S4 Table. Complete two-sided crease symmetry tables under observation-level (O) and box-averaged (B) aggregations, exploratory box-level paired intervals, fold-dominance counts, stress-test per-fold medians, and the controlled eight-box development-set band-energy decomposition.**

**S1 Data. Minimal underlying dataset comprising the 60 structured packaging briefs, per-box and per-fold-side CSV/JSON evaluation tables, paired statistical outputs, and development-set band-energy decomposition tables archived in the public repository.**

**S1 Fig. Coordinate registration schematic mapping the 70 × 45 × 160 mm RTE die-line onto the 1280 × 1024 cylindrical side-ring canvas and tight 2× frozen-ring cap canvas.**

**S2 Fig. Additional original-pixel qualitative comparison boards covering continuous wraparound, non-continuous, sparse-margin, and out-of-domain stress briefs (`S2-001` through `S2-010`), displayed at matched physical scale with integer nearest-neighbor upscaling and exterior seam/fold tick marks.**

---

## Submission Portal Declarations (PLOS ONE — to be entered in submission form)

- **Data Availability Statement:** [AUTHOR: Insert final GitHub repository release tag and Zenodo DOI upon publication, confirming unrestricted public release of all source code, the 60 packaging briefs, metric CSV/JSON tables (**S1 Data**), and archived image datasets.]
- **Funding Statement:** [AUTHOR: Enter funding sources or state "The authors received no specific funding for this work." in the PLOS ONE submission portal only.]
- **Competing Interests:** [AUTHOR: State competing interests or "The authors have declared that no competing interests exist."]
- **Author Contributions (CRediT):** [AUTHOR: Assign Conceptualization, Data Curation, Formal Analysis, Investigation, Methodology, Software, Validation, Visualization, Writing – Original Draft, and Writing – Review & Editing.]

## References

All 56 references cited in the text are compiled with DOI and verification metadata in the accompanying BibTeX file (`references.bib`, zero unverified or fabricated entries).
