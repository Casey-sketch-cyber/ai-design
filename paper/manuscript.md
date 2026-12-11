# DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging

Short title: DieLineDiff: Seam and bleed continuity in foldable packaging

Tianhua Zhao^1^, Zhantu Liang^2,3,\*^

^1^ College of Arts and Media, Shenyang Institute of Technology, Fushun 113122, China

^2^ Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China

^3^ Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China

\* Corresponding author. E-mail: liangzhantu@szpu.edu.cn

## Abstract

Foldable paperboard cartons are printed as flat two-dimensional die-lines whose panels must align after three-dimensional folding while extending cleanly into print-bleed margins. Planar diffusion models break artwork across non-adjacent folded seams and truncate bleed borders. Multi-view three-dimensional mesh texturing roughly doubles inference time while introducing heavy near-crease blurring and poor flat-bleed coverage. Here we introduce DieLineDiff, a training-free pipeline built on frozen Stable Diffusion XL that aligns generation directly with carton folding topology. The method generates the four side panels as a continuous ring, leaving space for print bleed. It then extends the ring artwork onto the top and bottom panels in sequence and adjusts colors for printing. Evaluated objectively across forty held-out rural agricultural briefs on a single consumer graphics processor (54.7 s per box), DieLineDiff lowers non-native seven-seam color-step ratio to 1.84 and raises dual-criterion print-bleed fill to 52.0%. It statistically outperforms all six planar and multi-view baselines on all primary seam and bleed metrics, while thirteen controlled ablations isolate how the circular-padding, sequential-cap, and bleed-buffer modules drive these gains. On a one-sided crease strip index, DieLineDiff (1.455) does not meet the non-inferiority margin (1.343), reflecting mild near-crease texture concentration on one side fold—a limitation noted in the Discussion and Supporting Information.

## 1. Introduction

Foldable paperboard cartons—especially reverse-tuck-end (RTE) boxes—are standard primary containers across retail food and rural agricultural supply chains. Packaging graphics strongly shape product differentiation and buyer recognition [@silayoi2007importance; @rundh2009packaging]. Recent studies have therefore explored generative artificial intelligence (AI) to accelerate packaging ideation for regional specialty goods [@gao2025tea; @song2025stingray; @wu2025fuzzy; @liu2026biscuit; @zhao2026kumis]. Commercial offset printing, however, does not consume perspective mockups. Production requires a registered flat two-dimensional (2D) die-line atlas with six printable panels, continuous outer print-bleed margins, a white unprinted glue flap, pattern-free solid-color tuck and dust flaps, flat lighting-free albedo, and colors printable with cyan, magenta, yellow, and black (CMYK) inks. As recent design-auditing work shows, visually plausible generative outputs often violate operational and spatial validity rules when moved toward production [@jung2026twolevel]. Bridging generative artwork and print-ready die-lines therefore requires embedding folding topology and prepress constraints directly into image synthesis.

General 2D diffusion and graphic-layout pipelines cannot meet these folding constraints because they treat the unfolded sheet as an ordinary flat image. Latent diffusion models such as Stable Diffusion XL (SDXL) [@rombach2022ldm; @podell2024sdxl], structural adapters such as ControlNet [@zhang2023controlnet], and layout or text-rendering systems [@hsu2023posterlayout; @tuo2024anytext; @tuo2024anytext2; @zhang2024layerdiffusion; @gao2025postermaker] process each panel boundary as an isolated planar edge. Panels that sit apart on the flat sheet therefore break abruptly once folded into a three-dimensional (3D) carton, especially along the wraparound sleeve seam and the six cap-to-side seams. Multi-region samplers such as MultiDiffusion [@bartal2023multidiffusion], Mixture of Diffusers [@jimenez2023mixture], and DenseDiffusion [@kim2023densediffusion] coordinate regional prompts on flat canvases, yet overlapping window averaging blurs seam zones and leaves 3D adjacency unresolved. Likewise, diffusion inpainting [@lugmayr2022repaint; @avrahami2023blended] and panoramic or tiled diffusion [@feng2023diffusion360; @zhang2024taming360; @frolov2025spotdiffusion; @kalischek2025cubediff; @madar2025tiled; @rodriguezpardo2024textile] target homogeneous spheres or periodic textures rather than asymmetric multi-face cartons with exterior print bleed.

Multi-view 3D mesh texturing pipelines enforce 3D surface adjacency in principle, yet they introduce geometric, runtime, and evaluation mismatches for folding cartons. Representative frameworks—including TEXTure [@richardson2023texture], Text2Tex [@chen2023text2tex], TexFusion [@cao2023texfusion], Paint3D [@zeng2024paint3d], SyncMVD [@liu2024syncmvd], TexPainter [@zhang2024texpainter], and MVPaint [@cheng2025mvpaint]—project surround-view diffusion renders onto a 3D mesh. On orthogonal carton boxes, oblique camera views likely contribute to the severe near-crease texture fading observed in our benchmark evaluations. Furthermore, 3D mesh projections provide no mechanism to synthesize flat outer-cut bleed extensions beyond the folded surface. These multi-view pipelines also run roughly twice as slowly as topology-aligned 2D generation on the same consumer graphics processing unit (GPU), taking about 106–110 s versus 55 s per box on an RTX 3090. Meanwhile, standard visual quality and design-auditing metrics [@zhang2018lpips; @hessel2021clipscore; @wu2023hpsv2; @xu2023imagereward; @wu2026designcritic] do not directly evaluate folded-seam alignment or outer-cut print-bleed continuation, motivating a dedicated physical prepress benchmark.

In this study, we introduce **DieLineDiff**, a training-free pipeline built on frozen SDXL that encodes 3D carton folding topology and 2D prepress margins directly in latent space (**Fig 1**). Our key idea is to split carton generation into two topology-aligned stages that avoid both planar boundary breaks and overlapping-window averaging. Stage 1 generates the four vertical panels as a single cylindrical ring. It applies horizontal circular padding to every convolution in the U-shaped denoising network (UNet) and the variational autoencoder (VAE), routes per-face prompts via regional cross-attention, and leaves open vertical bleed buffers beyond the cut lines. Stage 2 freezes that ring as read-only context and outpaints the top and bottom caps sequentially at twice local resolution with zero halo gaps. Each cap combines harmonic-plus-high-pass texture initialization, a margin-sparsity gate, single-sided isotropic latent texture uplift, and late-step CMYK lookup-table (LUT) projection. Unlike planar baselines, DieLineDiff directly registers all seven non-native 3D seams and exterior bleed edges; unlike 3D mesh texturing, it operates natively on flat prepress coordinates at roughly half the runtime.

**Fig 1.** **Die-line folding topology and real failure-mode comparison.** Left: structural schematic of the reverse-tuck-end (RTE) die-line showing the seven non-native three-dimensional seams in orange, the five native planar folds as dashed lines, and the 3 mm outer print-bleed margin in light blue. Center: isometric folded rendering of DieLineDiff's archived `preflight` output on a rule-selected held-out test carton (`E01-012`, seed 42). Right: unretouched crops from the same held-out carton (`E01-012`, seed 42, frozen `preflight` outputs) across two identical physical windows—the `L–B` wraparound seam (left column, orange tick mark) and the 3 mm outer print-bleed edge (right column, blue tick mark)—for the matched planar regional baseline (`B2-regional-M`, top row), multi-view 3D texturing (`Paint3D`, middle row), and DieLineDiff (bottom row), with pass/fail markers. Crops are enlarged strictly by integer nearest-neighbor pixel replication without smoothing interpolation to align physical display scale.

Evaluated objectively across 40 held-out rural agricultural packaging briefs on one RTX 3090 GPU, DieLineDiff substantially reduces non-native seam discontinuities and raises print-bleed fill across all six planar and multi-view baselines. Our paper makes two verifiable contributions:

1. **Training-free topology-aligned pipeline:** We construct DieLineDiff on frozen SDXL without fine-tuning, cutting non-native seven-seam color-step ratio to 1.84 (versus 4.91–17.19 across six baselines). It also lifts dual-criterion print-bleed fill to 52.0% within 55 s per box on one 24 GB GPU.

2. **Physical benchmark and 13-ablation study:** We release a reproducible 60-brief RTE benchmark on a physical 4 px/mm grid, with briefs, code, and archived outputs linked in the Data Availability Statement. Thirteen controlled ablations separate active topology and cap-texture drivers from neutral or counterproductive additions.

## 2. Materials and methods

### 2.1 Reverse-tuck-end die-line geometry and folding topology

We model foldable packaging synthesis on a standardized RTE folding carton with exterior dimensions of 70 mm (length) × 45 mm (width) × 160 mm (height). The board thickness is 0.45 mm, the print-bleed margin is 3.0 mm, glue and tuck flaps extend 12.0 mm, and dust flaps extend 20.0 mm. Unfolding this carton onto a flat press sheet creates six printable panels—left (`L`), front (`F`), right (`R`), back (`B`), top cap (`T`), and bottom cap (`Btm`)—alongside a structural glue flap, tuck flaps, and dust flaps (**S1 Fig**).

In folded 3D form, the six panels meet along 12 two-sided edges. On the flat die-line sheet, however, only **5 native planar folds** (`F–L`, `F–R`, `B–R`, `F–T`, and `B–Btm`) share contiguous pixel borders. The remaining **7 non-native 3D seams** lie apart on the flat atlas. One horizontal wraparound seam (`L–B`) closes the four-panel side sleeve, while six cap-to-side seams join `T` to `L`, `R`, and `B` and join `Btm` to `L`, `R`, and `F`. Production-ready carton artwork must maintain visual continuity across all 12 folded edges while filling the 3.0 mm outer bleed, keeping the glue flap unprinted white, and keeping tuck and dust flaps free of stray patterns.

### 2.2 DieLineDiff training-free architecture

DieLineDiff runs purely at inference time using frozen pretrained weights: SDXL 1.0 base (`fp16`) [@podell2024sdxl], the 9-channel SDXL 1.0 inpainting UNet (`diffusers/stable-diffusion-xl-1.0-inpainting-0.1`), and the `fp16`-safe VAE (`madebyollin/sdxl-vae-fp16-fix`) [@bohan2023sdxlvaefix]. Every denoising stage uses 30 deterministic denoising diffusion implicit model (DDIM) steps [@song2021ddim] with classifier-free guidance scale 5.0. Rather than generating the flat sheet in one pass or averaging overlapping tiles, DieLineDiff executes a two-stage pipeline (**Fig 2**). Complete equations and SHA-256 weight checksums are archived in **S1 Text**.

**Fig 2.** **DieLineDiff training-free pipeline architecture.** Left to right on frozen SDXL (snowflake icons): structured packaging brief (color-coded bars representing face-specific prompts for `F`, `L/R`, and `B`) enters Stage 1 (cylindrical side-ring pass), where per-face regional cross-attention, light-blue open vertical bleed buffers, and horizontal circular padding (bottom blue wraparound arrow connecting the orange `L–B` edges internally across dashed vertical native folds) synthesize the four vertical panels as one sleeve. Stage 2 freezes the side ring as read-only context (padlock icons) and sequentially outpaints each 2× cap core with zero halo gap; the dashed inner rectangle marks the 3.0 mm near-crease protection zone, and the bottom module icons depict harmonic-plus-high-pass texture initialization, the 5.0 mm margin-sparsity gate, and cap texture uplift. Final output is assembled into the flat `preflight` die-line atlas (white glue flap and solid brief-color tuck and dust flaps), with four CMYK dots representing late-step CMYK LUT gamut projection.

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

Unconstrained diffusion in red, green, and blue (RGB) color space can generate colors outside offset CMYK print gamut and leak stray artwork onto structural flaps. To encourage printability without distorting early composition, we build a frozen 33³ trilinear RGB-to-in-gamut-RGB lookup table from the International Color Consortium (ICC) profile for offset printing, `ISOcoated_v2_eci.icc` (FOGRA39, relative colorimetric intent with black-point compensation) [@eci_isocoated_v2]. During the final 30% of denoising steps (stride 3), clean-latent decodes blend gently toward this LUT at strength 0.20 (**S1 Text**).

At export, every evaluated method—DieLineDiff, all six baselines, and all 13 ablations—undergoes the exact same deterministic prepress normalization (`preflight`). This pass resets the exterior background and glue flap to white while filling tuck and dust flaps with the brief's flat primary color, leaving all panels and bleed pixels unchanged. Logging both pre-normalization (`raw`) and post-normalization (`preflight`) outputs keeps gamut compliance and flap cleanliness transparent across all methods.

### 2.3 Benchmark datasets, baselines, and ablation suite

We benchmark all methods on structured packaging briefs centered on rural agricultural products (archived in **S1 Data** and the public data repository). Each brief defines a product category, regional visual style, primary hex color, face-specific prompts (`front`, `side`, `top`), and a binary wraparound continuity flag. Ten briefs (`E01-001` through `E01-010`) formed the development set used during pipeline design. The preregistered split reserved all 40 remaining briefs (`E01-011` through `E01-050`) for testing. This fixed benchmark determined the sample size, with four held-out briefs in each of 10 rural agricultural categories (tea, millet, rice, honey, shiitake mushroom, dried fruit, mixed grain, peppercorn, buckwheat, and chestnut), evenly split into 20 continuous wraparound and 20 non-continuous briefs. Each test brief is evaluated across three fixed seeds (42, 1234, and 2026), yielding 120 box-seed runs per method. For descriptive out-of-domain stress testing, we also evaluate 10 unseen food-category briefs (`S2-001` through `S2-010`) at seed 7777. These prompts span cold-chain seafood, rice wine, aged vinegar, herbal tonic, soy sauce, camellia oil, fermented tofu, lotus-root starch, cured meat, and dried kelp.

We compare DieLineDiff against six baselines using identical random seeds and unified `preflight` normalization. Three serve as primary planar baselines on the flat die-line. First, `B2-post` pairs flat SDXL + Canny ControlNet [@zhang2023controlnet] with post-hoc CMYK LUT projection. Second, `B2-regional` adds per-face regional cross-attention to flat SDXL. Third, the **matched planar regional baseline (`B2-regional-M`)** receives the exact same deduplicated per-face positive and negative prompts as DieLineDiff, isolating geometry and sampling from prompt wording. Three auxiliary baselines broaden the comparison: flat SDXL + ControlNet without post-hoc LUT (`B2`), synchronized multi-view 3D texturing (`SyncMVD`) [@liu2024syncmvd], and lighting-less 3D texturing (`Paint3D`) [@zeng2024paint3d].

To isolate individual design factors, we run 13 single-factor ablations (`A1–A13`) across all 40 test briefs and three seeds. Ring and architecture ablations disable circular padding (`A1`), switch to simultaneous MultiDiffusion windows (`A2`), collapse side prompts to one front prompt (`A3`), restore white-wall clamping (`A4`), or disable the late CMYK LUT (`A5`). Cap-stage ablations restore 3.0 mm cap halos (`A7`), remove high-pass texture seeding (`A8`), drop de-bordered cap prompts (`A9`), disable cap texture uplift (`A10`), disable the margin-sparsity gate (`A12`), or apply word-level cleanup to un-gated caps (`A13`). Two additional variants test candidate training-free modifications excluded from DieLineDiff: StyleAligned ring-to-cap attention sharing (`A6`) [@hertz2024stylealigned] and SEGA semantic steering (`A11`) [@brack2023sega].

### 2.4 Objective evaluation metrics

All physical metrics are evaluated on a standardized 4.0 px/mm atlas grid (exact equations and module mappings in **S1 Text**). Evaluation is strictly objective and involves no human participants, personal data, or animal subjects; institutional ethics review and informed consent are therefore not applicable.

**Seam continuity.** Across the seven non-native 3D seams (and checked across all 12 edges), we compute the Seam Discontinuity Ratio (`SDR`, lower is better). `SDR` divides the mean 0.5 mm cross-seam CIEDE2000 step [@sharma2005ciede2000] by within-face variation (floored at 1.0 $\Delta E_{00}$). We pair `SDR` with Learned Perceptual Image Patch Similarity (`LPIPS` v0.1, AlexNet backbone) on 5.0 mm cross-seam strips [@zhang2018lpips]. Lower distances indicate greater similarity. We also report wraparound (`L–B` $\Delta E_{00}$) and six cap-seam (`cap 6-seam` $\Delta E_{00}$) steps, plus salient cross-seam gradient continuity (`M2`, higher is better, over 4.0 mm).

**Print bleed and printability.** Dual-criterion bleed fill (`M3`, higher is better) measures the share of 3.0 mm outer bleed pixels meeting two checks: color continuity ($\Delta E_{00} \le 9.0$ without white halos) and outward pattern continuation rather than flat-background traps. We also track single-criterion bleed fill, white-halo rate, `raw` CMYK out-of-gamut pixels (`OOG%`), `raw` ICC round-trip $\Delta E_{00}$, and post-preflight flap pattern-edge leakage (adjacent luminance steps exceeding 0.10 inside tuck and dust flaps).

**Crease fidelity (one-sided versus two-sided).** Along each side of the five native folds (10 fold sides per box), let $E$ denote along-fold first-difference texture energy in the near-crease 0–3 mm strip. Let $R$ denote the matching energy in the 9–12 mm interior reference strip. The **one-sided crease strip index (`v1`, lower is better)** evaluates $1 + \max(0, E - R) / (R + (3/255)^2)$ per side, averages both sides of each fold, and takes the maximum over all five folds. Consequently, `v1` penalizes near-crease excess density ($E > R$) but floors every faded side ($E \le R$) to 1.0. To inspect both regimes symmetrically, we compute two **descriptive two-sided crease descriptors** on the same archived `preflight` outputs. These are box-level mean absolute log-energy ratio $d = |\log(E/R)|$ (lower denotes tighter symmetry) and **near-crease blur rate** (share of fold sides with $E/R < 0.5$). For grouped energy ratios (eight side-ring sides, two cap sides, or all 10 sides), we report two aggregations. **Observation-level aggregation (O)** takes medians over all box×seed×side rows, while **box-averaged aggregation (B)** averages the three seeds per box-side first.

**Guardrail and compute metrics.** Prompt adherence is measured by `CLIPScore` (higher is better, non-inferiority margin −0.05) [@hessel2021clipscore]. Learned aesthetic proxies are logged via Human Preference Score v2 (`HPS v2`) [@wu2023hpsv2] and `ImageReward` [@xu2023imagereward], treated strictly as automated model scores rather than human preferences. Inter-face visual repetition (`M4`, lower is better) computes DINOv2-small cosine similarity across panels [@oquab2023dinov2]. Wall-clock runtime (seconds per box) and peak video random-access memory (VRAM, GiB) are recorded per box on one NVIDIA RTX 3090 (24 GB).

### 2.5 Statistical analysis and reproducibility

The unit of inference was the brief ($N = 40$ boxes). We averaged the three seed measurements within each box and paired methods on the same brief. Each of the 20 methods contributed all 120 registered box–seed combinations to the numerical analyses. No boxes or seeds were excluded; no outlier removal was applied. Variance decomposition confirms that 84.3%–100.0% of variance in paired seam, bleed, and strip differences lies within boxes across seeds (**S2 Table**).

We analyzed the data with Python 3.12.3, NumPy 2.1.3, and SciPy 1.17.1 using the preregistered [`code/dielinediff/analysis/step2_k3_stats.py`](https://github.com/Casey-sketch-cyber/ai-design/blob/c90327c98be6a73d16955a8bc23dd82086066288/code/dielinediff/analysis/step2_k3_stats.py) script. We used paired Wilcoxon signed-rank tests [@wilcoxon1945individual] with Holm correction within prespecified families at $\alpha = 0.05$ [@holm1979simple]. For the three primary baselines (`B2-regional`, `B2-post`, and `B2-regional-M`), the 12-comparison family included one-sided tests for lower seven-seam SDR and LPIPS and higher bleed fill, and two-sided tests for differences in `v1`. The three original-window metrics formed a separate nine-comparison family. Across the three auxiliary baselines (`B2`, `SyncMVD`, and `Paint3D`), the four primary and 13 additional endpoints formed one 51-comparison family. For `CLIPScore` non-inferiority, we used one-sided tests of paired differences against −0.05 for `B2-regional`, `B2-post`, and `B2` (one three-test family). The prespecified decision required the lower 95% confidence bound to exceed −0.05. Ablation contrasts were two-sided. Their Holm family retained all 56 registered comparisons, including three unavailable patch-label contrasts (53 assessable).

We excluded zero paired differences from rank sums and averaged ranks for ties. We corroborated the signed-rank tests with 10,000 paired sign flips [@phipson2010permutation; @dror2018hitchhiker]. We report paired mean differences and Hodges–Lehmann shifts [@hodges1963estimates] with box-level bias-corrected and accelerated (BCa) 95% confidence intervals (CIs) [@efron1987bca]. The `v1` non-inferiority criterion required both the DieLineDiff mean and its upper 95% confidence bound to be at or below 1.2 times the lowest baseline mean (threshold 1.343 versus `B2-regional-M` at 1.119). Two-sided crease metrics (`d`, blur rate, $E/R$, and fold-dominance shares) are reported descriptively. Supplemental box-level paired comparisons on `d` and blur rate (**S4 Table**, **S1 Data**) are explicitly marked **exploratory, not pre-specified** with unadjusted two-sided Wilcoxon $p$-values. **S1 Data** gives the signed-rank statistics (`w_plus`, `w_minus`) and full-precision adjusted $p$-values in `metrics/step2-stats.json`. All weights, briefs, and code revisions are pinned by SHA-256 hashes (**S1 Text**).

## 3. Results

### 3.1 DieLineDiff reduces non-native seam discontinuities and improves print-bleed fill across all six baselines

Across the 40 held-out rural agricultural briefs, DieLineDiff outperforms all three primary planar baselines (`B2-regional-M`, `B2-regional`, and `B2-post`) on every primary seam and bleed comparison (**Table 1**).

**Table 1. Held-out test benchmark comparing DieLineDiff against six 2D planar and 3D multi-view baselines ($N = 40$ independent briefs, three seeds averaged per box, `preflight` primary except `raw OOG%`).**

| Metric | DieLineDiff | B2-regional-M | B2-regional | B2-post | B2 | Paint3D | SyncMVD |
| ------------------ | -------------: | -----------: | -----------: | ---------: | ---------: | -----------: | ------------: |
| 7-seam SDR ↓ | **1.84** | 4.93\* | 4.91\* | 6.78\* | 6.76\* | 8.06\* | 17.19\* |
| 7-seam LPIPS ↓ | **0.365** | 0.391\* | 0.395\* | 0.458\* | 0.458\* | 0.430\* | 0.478\* |
| M3 Bleed (%) ↑ | **52.0** | 33.1\* | 32.5\* | 44.7\* | 44.6\* | 33.2\* | 6.5\* |
| M2 Edge ↑ | **0.310** | 0.083 | 0.081\* | 0.115\* | 0.115\* | 0.040\* | 0.063\* |
| L–B ΔE00 ↓ | **4.35** | 15.06 | 14.85\* | 14.78\* | 14.83\* | 12.94\* | 35.24\* |
| Cap 6 ΔE00 ↓ | **5.29** | 14.28 | 14.02\* | 14.67\* | 14.72\* | 11.74\* | 18.02\* |
| One-sided v1 ↓ | 1.455 | **1.119** | 1.136 | 1.297 | 1.298 | 1.189 | 1.358 |
| CLIPScore ↑ | 0.681 | 0.639 | 0.645 | 0.695 | **0.695** | 0.690 | 0.649\* |
| HPS v2 ↑ | 0.234 | 0.231 | 0.232 | **0.239** | **0.239** | 0.225 | 0.222\* |
| ImageReward ↑ | −1.616 | −1.772 | −1.719 | −1.470 | **−1.467** | −1.677 | −1.933\* |
| M4 Repeat ↓ | 0.798 | 0.853 | 0.853\* | 0.787 | 0.787 | 0.702 | **0.686** |
| Raw OOG (%) ↓ | 0.015 | 0.120 | 0.115 | **0.000** | 1.805\* | 2.897\* | 0.030 |
| Time (s) ↓ | 54.7 | 43.1 | 43.1 | 14.2 | **14.0** | 105.7\* | 110.2\* |
| VRAM (GiB) ↓ | 10.27 | 10.21 | 10.21 | 9.70 | 9.70 | **4.12** | 4.89 |

*Notes:* Bold highlights the best numerical value per row. Asterisks (\*) mark baselines significantly worse than DieLineDiff under Holm-adjusted paired Wilcoxon signed-rank tests ($p < 0.05$, $N = 40$). Secondary metrics for `B2-regional-M` are descriptive. All methods show 0.0% post-preflight flap pattern-edge leakage (**S1 Table**). Underlying box-level records are archived in **S1 Data** and the public data repository.

Non-native seven-seam `SDR` drops to 1.84 for DieLineDiff versus 4.93 for the matched planar baseline `B2-regional-M`, winning on every test box (mean difference −3.09, BCa 95% CI [−3.37, −2.84], Holm $p = 1.1 \times 10^{-11}$) (**Fig 3**). Cross-seam perceptual distance (`7-seam LPIPS`) was 0.365 for DieLineDiff, versus 0.391 for `B2-regional-M` (Holm $p = 0.001597$), 0.395 for `B2-regional` ($p = 0.0003959$), and 0.458 for `B2-post` ($p = 4.457 \times 10^{-11}$). Dual-criterion print-bleed fill (`M3`) increases to 52.0%, surpassing `B2-regional-M` by nearly 19 percentage points and `B2-post` by over 7 points (Holm $p \le 2.4 \times 10^{-5}$). All nine comparisons remain significant under the original 12-seam and single-criterion bleed definitions (**S1 Table**). Aligning latent topology with carton folding geometry therefore delivers consistent continuity gains even when prompts are matched identically across methods.

**Fig 3.** **Main held-out benchmark comparison across seven methods ($N = 40$ independent briefs).** Panels compare (A) non-native seven-seam color-step ratio (`SDR`, lower is better), (B) seven-seam perceptual distance (`LPIPS`, lower is better), (C) dual-criterion 3 mm print-bleed fill (`M3`, higher is better), and (D) per-box RTX 3090 runtime versus seven-seam `SDR`. Points show 40-box means (three seeds averaged per box) with box-level BCa 95% confidence intervals; asterisks in A–C mark Holm-adjusted Wilcoxon $p < 0.05$ relative to DieLineDiff.

DieLineDiff also surpasses the three auxiliary baselines (`B2`, `SyncMVD`, and `Paint3D`) on all nine seam and bleed tests (Holm $p \le 1.0 \times 10^{-4}$; **Table 1**, **Fig 4**, **S2 Fig**). Multi-view 3D mesh texturing pipelines exhibit severe discontinuities along orthogonal carton seams, with seven-seam `SDR` more than four times higher for `Paint3D` and nine times higher for `SyncMVD`. Cross-seam edge continuity (`M2`) reaches 0.310 for DieLineDiff—winning every test box against every baseline—while falling below 0.07 for both 3D baselines. Because 3D projections lack flat outer-cut bleed support, bleed fill collapses to 6.5% for `SyncMVD` and 33.2% for `Paint3D`. Synthesizing directly on topology-aligned 2D die-line coordinates thus avoids both the seam steps and bleed losses of multi-view 3D projection.

**Fig 4.** **Qualitative original-pixel comparison across four physical inspection windows.** Unretouched crops from four rule-selected held-out test briefs (`E01-012` and `E01-014`, continuous wraparound; `E01-011` and `E01-013`, non-continuous; seed 42, archived `preflight` outputs) compare DieLineDiff, `B2-regional-M`, `B2-post`, `Paint3D`, and `SyncMVD` across four 18 mm windows: the `L–B` wraparound seam, `R–T` cap-to-side seam, 3 mm outer bleed edge, and `B–R` native fold. To align physical display scale without smoothing interpolation, native pixels are enlarged strictly by integer nearest-neighbor replication: 2× for 6.4 px/mm grids (DieLineDiff, `B2-regional-M`) and 3× for 128/31 px/mm grids (`B2-post`, `Paint3D`, `SyncMVD`). Exterior tick marks indicate seam, fold, or trim-line locations without occluding pixels.

We next examine whether these structural gains generalize across brief types and satisfy semantic, gamut, and compute guardrails (**Table 1**, **S1–S2 Tables**). Stratifying the test briefs confirms clear seam and bleed advantages on both continuous wraparound designs ($n = 20$) and panel-independent designs ($n = 20$), with stronger `LPIPS` gains when artwork must wrap continuously across folds (**S2 Table**). DieLineDiff passes all three `CLIPScore` non-inferiority checks (0.681), reduces inter-face repetition (`M4`) below planar regional baselines (Holm $p = 4.6 \times 10^{-6}$ versus `B2-regional`), and keeps `raw` out-of-gamut pixels at 0.015% versus over 1.8% for `B2` and `Paint3D`. On learned preference proxies (`HPS v2` and `ImageReward`), DieLineDiff outscores `B2-regional-M`, `Paint3D`, and `SyncMVD` while trailing unconstrained single-canvas `B2-post`. Finally, DieLineDiff runs in 54.7 s per box (peak 10.27 GiB VRAM on RTX 3090), roughly twice as fast as `SyncMVD` and `Paint3D`. Together, these checks confirm that seam and bleed gains respect semantic, printability, and single-GPU compute constraints.

### 3.2 Thirteen controlled ablations isolate the architectural drivers of seam, bleed, and cap-texture gains

Which modules inside DieLineDiff actually drive these improvements? Single-factor ablations across all 40 test briefs show that three topology and buffer choices govern the main seam and bleed gains (**Table 2**, **S3 Table**).

**Table 2. Single-factor component ablations relative to DieLineDiff on the held-out test set ($N = 40$ independent briefs; positive shifts mean higher metric value in the ablated variant).**

| Ablation | Intervened Component | Primary Diagnostic Metric | Ablation Mean | DieLineDiff Mean | Mean Shift [BCa 95% CI] | Holm $p$ | Outcome |
| --------- | ------------------ | --------------- | --------: | -----------: | ----------------- | -----------: | ---------- |
| A1 | Remove circular X-padding | L–B ΔE00 ↓ | 14.78 | 4.35 | +10.43 [+9.11, +11.58] | $1.2 \times 10^{-10}$ | Retained |
| A2 | MultiDiffusion overlapping windows | 7-seam SDR ↓ | 6.52 | 1.84 | +4.68 [+4.44, +4.96] | $1.0 \times 10^{-10}$ | Retained |
| A3 | Single front prompt on side ring | Side CLIPScore ↑ | 0.706 | 0.695 | +0.011 [−0.001, +0.023] | 1.000 | Neutral |
| A4 | Restore white-wall clamping | M3 Bleed (%) ↑ | 29.4 | 52.0 | −22.7 [−23.9, −21.5] | $1.0 \times 10^{-10}$ | Retained |
| A5 | Disable late CMYK LUT projection | Raw OOG (%) ↓ | 0.018 | 0.015 | +0.003 [+0.000, +0.010] | 1.000 | Neutral |
| A6 | Add StyleAligned K/V sharing | Cap 6 ΔE00 ↓ | 5.99 | 5.29 | +0.70 [+0.61, +0.81] | $1.0 \times 10^{-10}$ | Excluded |
| A7 | Restore 3 mm cap halo gaps | Cap 6 ΔE00 ↓ | 11.17 | 5.29 | +5.89 [+5.36, +6.43] | $1.0 \times 10^{-10}$ | Retained |
| A8 | Harmonic fill only (no high-pass) | One-sided v1 ↓ | 1.834 | 1.455 | +0.379 [+0.297, +0.479] | $1.2 \times 10^{-10}$ | Retained |
| A9 | Remove de-bordered cap prompts | Cap 6 ΔE00 ↓ | 5.46 | 5.29 | +0.17 [+0.14, +0.20] | $2.9 \times 10^{-9}$ | Retained |
| A10 | Disable cap texture uplift | Top cap/ring ratio | 0.740 | 1.050 | −0.310 [−0.333, −0.288] | $1.0 \times 10^{-10}$ | Retained |
| A11 | Add SEGA semantic guidance | Time (s/box) ↓ | 56.6 | 54.7 | +1.9 [+1.9, +2.0] | $1.0 \times 10^{-10}$ | Excluded |
| A12 | Disable 5 mm margin-sparsity gate | 7-seam LPIPS ↓ | 0.367 | 0.365 | +0.003 [+0.001, +0.007] | 0.297 | Localized |
| A13 | Word cleanup on un-gated caps | One-sided v1 ↓ | 1.462 | 1.455 | +0.007 [+0.000, +0.032] | 1.000 | Neutral |

*Notes:* Full multi-metric ablation statistics (including win/tie/loss counts, permutation $p$-values, and bottom-cap ratios) appear in **S3 Table**. `A6` and `A11` test candidate additions excluded from DieLineDiff; `A11` produces no significant cap-edge energy change (Holm $p = 1.000$). Underlying box-level records are archived in **S1 Data** and the public data repository.

Removing horizontal circular padding (`A1`) severs the wraparound seam, raising `L–B` $\Delta E_{00}$ by +10.43 (39/40 boxes, Holm $p = 1.2 \times 10^{-10}$) (**Fig 5**). Replacing sequential frozen-ring cap outpainting with simultaneous MultiDiffusion window averaging (`A2`) worsens seven-seam `SDR` by +4.68, degrades `LPIPS` by +0.119, and adds 37.0 s per box (all 40 boxes, Holm $p = 1.0 \times 10^{-10}$). Restoring white-wall clamping (`A4`) drops `M3` bleed fill by 22.7 percentage points and expands white-halo artifacts by over 30 points (all 40 boxes, Holm $p = 1.0 \times 10^{-10}$). Circular wraparound, read-only sequential caps, and open vertical bleed buffers therefore form the structural backbone of DieLineDiff.

**Fig 5.** **Paired effect sizes across 13 single-factor component ablations ($N = 40$ held-out briefs).** Horizontal coordinates show paired rank-biserial correlations ($r \in [-1, 1]$). Circles denote directional endpoints aligned so positive values indicate degradation when ablated; diamonds denote the four two-sided endpoints without a preset direction (`A6` cap 6-seam $\Delta E_{00}$, `A10` top and bottom cap-to-ring ratios, and `A11` top near-fold energy) plotted with the raw `Ablation − DieLineDiff` sign. For both marker types, filled symbols indicate Holm-adjusted Wilcoxon $p < 0.05$ and open symbols indicate $p \ge 0.05$. Right-hand text columns report raw paired mean shifts (`Ablation − DieLineDiff`) and box-level BCa 95% confidence intervals (`raw` for `A5` out-of-gamut percentage; `preflight` for all remaining endpoints).

Within the sequential cap pass, tight strip abutment, high-pass seeding, and cap texture uplift each produce substantial gains (**Table 2**, **S3 Table**). Restoring 3.0 mm halo gaps around caps (`A7`) more than doubles cap six-seam $\Delta E_{00}$ (mean shift +5.89 across all 40 boxes). Removing multi-scale high-pass texture injection (`A8`, harmonic fill only) collapses cap interior texture energy by roughly four-fifths and inflates one-sided `v1` by +0.379 (Holm $p = 1.2 \times 10^{-10}$). Disabling cap texture uplift (`A10`) drops both top and bottom cap-to-ring texture ratios by roughly 0.30 across every test box while raising `v1` by +0.047 (Holm $p = 2.0 \times 10^{-7}$). Removing de-bordered cap prompts (`A9`) yields a smaller but consistent cap-seam degradation (+0.17 $\Delta E_{00}$, Holm $p = 2.9 \times 10^{-9}$). Cap visual fidelity thus requires combining halo-free abutment with explicit texture initialization and interior uplift.

The ablation suite also identifies candidate additions that are counterproductive, neutral, or narrowly localized on frozen SDXL (**Table 2**, **S3 Table**). Adding StyleAligned key/value sharing (`A6`) worsens cap six-seam $\Delta E_{00}$ across every box while adding 6.0 s and nearly 1 GiB of VRAM. Adding SEGA steering (`A11`) produces no edge-energy benefit (Holm $p = 1.000$) while adding 1.9 s per box, empirically justifying excluding both additions. Disabling late CMYK LUT projection (`A5`) causes a negligible, non-significant shift in `raw OOG%` because our agricultural briefs specify printable palettes. Disabling the margin-sparsity gate (`A12`) degrades `LPIPS` only on the seven sparse-margin boxes where the gate triggers (Holm $p = 0.297$), and single-prompt ring conditioning (`A3`) and un-gated word cleanup (`A13`) remain statistically neutral. Separating active drivers from null variants clarifies exactly which modules carry the method's empirical gains.

### 3.3 Native-fold strip index check

On the one-sided native-fold crease strip index `v1`, DieLineDiff averages 1.455 (BCa 95% CI [1.376, 1.701]), which does not meet the non-inferiority margin of 1.343 set relative to `B2-regional-M` (1.119; paired shift +0.336, Holm $p = 2.1 \times 10^{-10}$; **Table 1**, **S2 Table**). The `B–R` fold most frequently attained the highest fold score, with mild near-crease texture concentration in 41 of 120 box-seed runs (34.2%, **S4 Table**). Because `v1` floors every faded fold side ($E \le R$) to 1.0, it does not capture near-crease texture attenuation in baselines. Full descriptive two-sided crease symmetry distributions, audited ablations, and controlled development-set sensitivity checks are archived in **S4 Table**, **S3 Fig**, and **S1 Text**.

### 3.4 Out-of-domain stress testing preserves seam and bleed advantages while revealing cap-side damping under high-contrast prompts

To probe behavior outside the agricultural test domain descriptively, we evaluated DieLineDiff against the three primary planar baselines on 10 unseen food-category briefs featuring darker, higher-contrast graphics (seed 7777; **Table 3**, **S4 Table**, **S2 Fig**). DieLineDiff preserves its structural seam and bleed advantages, keeping seven-seam `SDR` at 1.54 versus over 6.0 for planar baselines and `M3` bleed fill at 51.2%, at an unchanged runtime of 54.6 s per box. Under these high-contrast prompts, however, crease asymmetry worsens markedly: DieLineDiff's `v1` reaches 1.690, two-sided $d$ rises to 1.028 (versus 0.566 for `B2-regional-M`), and cap-side blur reaches 90.0% on `F–T(T)` and 70.0% on `B–Btm(Btm)` (**S4 Table**). High-contrast cap transitions therefore stand out as the main out-of-domain vulnerability of the current pipeline.

**Table 3. Descriptive out-of-domain stress test across 10 unseen food-category briefs (`S2-001` through `S2-010`, single seed 7777, `preflight`).**

| Method | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | One-sided v1 ↓ | Mean $d$ ↓ | Blur Rate (%) ↓ | CLIPScore ↑ | Time (s) ↓ |
| ---------------- | ----------: | ----------: | ---------: | ----------: | -------: | --------: | ----------: | -------: |
| DieLineDiff | 1.54 | 0.408 | 51.2 | 1.690 | 1.028 | 31.0 | 0.641 | 54.6 |
| B2-regional-M | 6.07 | 0.423 | 9.8 | 1.024 | 0.566 | 30.0 | 0.582 | 43.1 |
| B2-regional | 6.07 | 0.433 | 9.0 | 1.040 | 0.621 | 31.0 | 0.586 | 43.1 |
| B2-post | 6.63 | 0.466 | 45.1 | 1.097 | 1.324 | 58.0 | 0.683 | 14.1 |

*Notes:* Results are descriptive ($n = 10$, single seed; no inferential tests performed). Per-fold stress medians appear in **S4 Table**. Underlying stress-test records are archived in **S1 Data** and the public data repository.

## 4. Discussion

### 4.1 Relation to prior work and practical implications

DieLineDiff occupies a practical middle ground between panoramic 2D diffusion and multi-view 3D mesh texturing. Panoramic and tileable diffusion methods [@feng2023diffusion360; @zhang2024taming360; @kalischek2025cubediff; @madar2025tiled] solve circular or periodic continuity on homogeneous scenes. Folding cartons, by contrast, pair a four-panel cylindrical sleeve with two orthogonal caps, distinct face semantics, and exterior 3.0 mm print bleed. Multi-view 3D texturing frameworks [@zeng2024paint3d; @liu2024syncmvd; @cheng2025mvpaint] enforce 3D adjacency via surround rendering, yet exhibit severe near-crease fading (likely under oblique views), omit flat outer bleed, and take roughly twice as long per box. Operating directly on topology-aligned 2D die-line coordinates cuts runtime roughly in half while raising cross-seam gradient continuity five- to eight-fold over `SyncMVD` and `Paint3D`.

For rural agricultural cooperatives and small studios, training-free generation in under one minute and 10.3 GiB VRAM on a single RTX 3090 brings registered die-line drafting onto desktop hardware. This extends earlier packaging AIGC studies [@gao2025tea; @song2025stingray; @liu2026biscuit] from isolated concept mockups toward print-registered flat atlases. Moreover, our negative ablations yield actionable engineering lessons. Adding StyleAligned cross-stage attention (`A6`) degraded cap seams at higher latency and memory, while SEGA steering (`A11`) added overhead with zero edge gain, underscoring the value of testing every candidate guidance module empirically.

### 4.2 Limitations and scope

We separate genuine methodological limitations of DieLineDiff from deliberate scope boundaries of this study:

1. **One-sided `v1` failure and `B–R` near-crease concentration (method limitation):** DieLineDiff fails non-inferiority on the one-sided strip index `v1`, with box maxima most often set on the `B–R` fold where mild near-crease texture concentration occurs. Because `v1` flags excess density while overlooking near-crease fading, supplementary two-sided and development-set checks (**S4 Table**, **S3 Fig**, **S1 Text**) indicate that suppressing `v1` in frozen latent space trades away fold symmetry and diversity. Future work should test gentle ring-phase regularization that reduces `B–R` concentration without inducing near-crease fading.

2. **Cap-side near-crease damping associated with the cap texture uplift protection band (method limitation):** DieLineDiff exhibits relative near-crease fading along cap folds, particularly under high-contrast stress prompts. Exploratory ablation comparisons (**S4 Table**) are consistent with a margin density step introduced when cap interiors are boosted outside a hard crease protection mask. Softening the uplift mask's spatial transition is a clear target for future work.

3. **Limited marginal LUT gain on printable palettes (method limitation):** Because our agricultural briefs specify muted, printable hues, late-step CMYK LUT projection (`A5`) changed `raw OOG%` by only 0.003 percentage points. Validating gamut projection on neon or wide-gamut briefs remains open.

4. **Single structural die-line geometry (scope boundary):** All experiments use a standardized 70 × 45 × 160 mm RTE folding carton. Extending DieLineDiff to auto-bottom, gable-top, or extreme aspect ratios requires re-parameterizing the ring and cap latent grids.

5. **Artwork-only raster track (scope boundary):** Typography, barcodes, and mandatory food-labeling layouts are intentionally deferred to a deterministic vector overlay stage rather than raster diffusion.

6. **Purely objective evaluation without human study (scope boundary):** All conclusions rest on objective physical and model-based proxy metrics; we make no claims about human perceptual preference or consumer behavior.

7. **Single hardware platform (scope boundary):** Runtime and VRAM budgets were benchmarked solely on one NVIDIA RTX 3090 (24 GB) GPU.

## Data availability

Zenodo has reserved DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557) for the benchmark data and reproduction code. The record will be made public upon publication. The [archived source code](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff) identifies the exact revision used for the archive.

## Acknowledgments

**AI tool disclosure:** The authors used three AI assistants: Claude (Anthropic) for study design review, code review, and figure drawing; Codex (OpenAI) for experiment code, statistical scripts, data archiving, and submission formatting; and Gemini (Google) for manuscript drafting and translation. All experiments were executed by scripts in the public repository, and every reported number was regenerated from archived outputs and checked against the experiment logs. The authors reviewed and edited all text and figures and take full responsibility for the content.

## References

<div id="refs"></div>

## Supporting information

**S1 Text. Detailed implementation specifications, mathematical metric definitions, pinned model checksums, controlled development-set crease trade-off analysis, and AI-assisted workflow notes.**

**S1 Table. Full `raw` versus `preflight` metric summary across all 20 evaluated methods (`DieLineDiff`, six baselines, and `A1–A13`) on the held-out test set ($N = 40$ briefs).**

**S2 Table. Seed-level (`42`, `1234`, `2026`), continuity-stratum (20 continuous versus 20 non-continuous briefs), and variance-decomposition breakdowns on the held-out test set.**

**S3 Table. Complete 13-ablation (`A1–A13`) statistical comparisons and cap-to-ring texture energy ratios on the held-out test set.**

**S4 Table. Consolidated one-sided `v1` and descriptive two-sided crease symmetry summary across the seven compared methods and three audited ablations, observation-level (O) and box-averaged (B) grouped energy ratios, exploratory box-level paired intervals, fold-dominance counts, stress-test per-fold medians, and eight-box development-set band-energy decomposition.**

**S1 Data. Minimal underlying dataset comprising the 60 structured packaging briefs, per-box and per-fold-side CSV/JSON evaluation tables, paired statistical outputs, and development-set band-energy decomposition tables.** The reserved dataset DOI is [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557).

**S1 Fig. Coordinate registration schematic mapping the 70 × 45 × 160 mm RTE die-line onto the 1280 × 1024 cylindrical side-ring canvas and tight 2× frozen-ring cap canvas.**

**S2 Fig. Additional original-pixel qualitative comparison boards covering additional held-out test briefs (`E01-015`, `E01-016`, and sparse-margin `E01-047`, seed 42) and out-of-domain stress briefs (`S2-001` and `S2-002`, seed 7777; frozen `preflight` outputs), enlarged strictly by integer nearest-neighbor replication (2× for 6.4 px/mm grids; 3× for 128/31 px/mm grids) with exterior seam, fold, and trim tick marks.**

**S3 Fig. Descriptive two-sided crease symmetry and controlled development-set trade-off analysis.** (a) Natural-log energy ratios $\ln(E/R)$ across the five native folds for all seven compared methods ($N = 40$ held-out test briefs, 120 box-seed observations per fold side; dashed line marks $E/R = 1$), with vertical display range truncated to $[-4, 3]$ and marginal arrows annotating total out-of-range observations per fold side (508 below $-4$ and 3 above $3$ overall). (b) Descriptive eight-box development-set sensitivity sweep (8 boxes, seed 42, descriptive) plotting one-sided `v1` against side-ring median $E/R$, colored by inter-face repetition drift ($\Delta\text{M4}$).
