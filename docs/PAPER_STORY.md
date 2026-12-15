# Paper story and outline: DieLineDiff (Finalized)

> 本文档为论文写作第 1 阶段**定稿**（已按任务 52 证据文件 `docs/experiments/E02/paper-evidence/`、PR #48 与 PR #49 审查意见、以及作者 2026-12-08 确认的 **PLOS ONE** 目标期刊与 Fig 1 方案完成全部数字回填与修正），记录了初稿的论证与数据依据。现行正文以 [paper/latex/main.tex](../paper/latex/main.tex) 为准，文献库见 [paper/latex/references.bib](../paper/latex/references.bib)，补充材料见 [paper/supporting-information.md](../paper/supporting-information.md)。下文的早期大纲和待办保留作写作记录。
>
> **Evidence rule:** every number in the paper comes from a committed result file listed in §8. Remaining non-numerical author/figure items are explicitly tracked in §9.

---

## 0. Target Journal Confirmation（目标期刊定案）

- **已确认目标期刊：***PLOS ONE***（ISSN `1932-6203`, PLOS, SCIE）** — 作者已于 2026-12-08 正式拍板（见 `docs/DECISIONS.md`）。
- **期刊格式约束**：
  - **结构**：IMRaD（Title → Abstract ≤ 300 词、正文无 Keywords → Introduction → Materials and Methods → Results → Discussion → Acknowledgments → References → Supporting Information 标题与图注）。
  - **图表**：正文中在首次引用后放置图注与占位符；表题置于表上方，无底色阴影，粗体慎用并在表注说明。
  - **声明与合规**：Data Availability、Funding、Competing Interests、Author Contributions 统一由投稿系统收集（初稿文末设 `[AUTHOR: …]` 占位，**切勿将经费信息写入 Acknowledgments**）；需披露研究中使用的 AI 工具（含编程与写作协助）；数据与代码须无限制公开（归档清单由 Codex 任务 54 草拟 `docs/DATA_RELEASE_PLAN.md`）。
- *历史备选记注*：若投稿后需转投，备选为 *IEEE Access*（待单位口径）或 *Scientific Reports*（见 `docs/JOURNALS.md`）。

---

## 1. The story in five sentences

1. **Context and stakes:** Foldable paperboard packaging—widely used for retail and rural agricultural goods—must be authored as a flat two-dimensional (2D) die-line atlas whose panels fold into three-dimensional (3D) adjacency while obeying print-production rules including 3 mm bleed margins, flat lighting-free albedo, a white unprinted glue flap, solid-color pattern-free tuck and dust flaps, and CMYK gamut bounds.
2. **Gap, and why current approaches cannot close it:** General 2D text-to-image diffusion models treat the unfolded die-line as a planar image and therefore break artwork across edges that only meet after 3D folding, whereas multi-view 3D mesh texturing pipelines run roughly twice as slowly on the same GPU (105.7–110.2 s vs. 54.7 s per box) while suffering heavy near-crease blurring and poor print-bleed coverage because their projections ignore flat die-line bleed geometry.
3. **Our approach and its key idea:** We introduce **DieLineDiff**, a training-free inference pipeline built on frozen Stable Diffusion XL (SDXL) that decouples folding-carton generation into a horizontally circular side-ring pass (enforcing wraparound continuity through circular UNet and VAE convolutions with regional cross-attention and unconstrained vertical bleed buffers) followed by sequential frozen-ring cap outpainting at 2× local scale (combining harmonic-plus-high-pass texture initialization, a margin-sparsity gate, isotropic latent texture uplift, and late-step CMYK LUT projection).
4. **Main findings (2–3 numbers):** Across 40 held-out rural agricultural packaging briefs (3 random seeds each, evaluated at box level on a single RTX 3090 GPU in 54.7 s per box), DieLineDiff lowers non-native 7-seam color-step ratio (`SDR`) to **1.84** versus **4.91–17.19** for six 2D and 3D baselines (all Holm-adjusted Wilcoxon $p \le 4.6 \times 10^{-11}$) and lifts dual-criterion print-bleed fill to **52.0%** versus **6.5%–44.7%** ($p \le 1.0 \times 10^{-4}$), while failing non-inferiority on a one-sided crease strip index (**1.455** vs. threshold **1.343** against the lowest-scoring baseline at **1.119**).
5. **Implication / new understanding:** Descriptive two-sided crease measurements indicate that the one-sided strip index flags real near-crease excess density—capturing mild density concentration along DieLineDiff's `B–R` fold (per-side medians **1.098 / 1.137**, sole `v1` maximum in **41/120** runs, **34.2%**) —while remaining insensitive to near-crease fading ($E < R$), which accounts for baselines' low one-sided scores; among the seven compared methods, DieLineDiff records the lowest near-crease blur rate (**9.25%** vs. **15.83%–67.83%**, exploratory paired shift vs. `B2-regional-M` **−6.58 percentage points**, unadjusted $p = 0.00024$) and smallest mean two-sided log-energy deviation ($d = \mathbf{0.362}$ vs. **0.415–2.138**), suggesting that unfolded packaging benchmarks should pair one-sided strip indices with two-sided symmetry metrics.

**New understanding (core message):**
> Enforcing 3D folding topology and print-bleed buffers directly inside frozen 2D diffusion—via circular side-ring convolutions and read-only sequential cap outpainting—substantially improves cross-seam alignment and bleed continuity on a single consumer GPU without model training. At the same time, evaluating crease artifacts with a one-sided excess-energy index alone is incomplete: it flags near-crease density concentration (including mild concentration on one of our side folds) but cannot detect near-crease texture fading, so unfolded packaging evaluation should report two-sided energy symmetry and near-crease blur rate alongside one-sided indices.

---

## 2. Key content map

| Key content | This paper |
|---|---|
| **Task / question** | How to generate print-ready 2D unfolded die-line artwork for reverse-tuck-end (RTE) folding cartons from structured text briefs on a single consumer GPU (RTX 3090, 24 GB) without model training—satisfying both 3D folded cross-seam continuity and 2D prepress constraints—and how to measure fold-line texture fidelity without overlooking near-crease fading? |
| **Target quantity** | Three print-structural outcomes on a physical 4 px/mm evaluation grid: (1) cross-seam continuity across the 7 non-native 3D seams (`7-seam SDR` ↓, `7-seam LPIPS` ↓, plus `L–B ΔE00` ↓, `cap 6-seam ΔE00` ↓, and cross-seam gradient continuity `M2` ↑); (2) dual-criterion 3 mm print-bleed continuation (`M3 bleed fill %` ↑); and (3) fold-line texture fidelity measured both by the one-sided crease strip index (`v1` ↓) and by descriptive two-sided crease symmetry ($d = |\log(E/R)|$ ↓ and near-crease blur rate $E/R < 0.5$ ↓). Guardrails: semantic alignment (`CLIPScore`), learned preference proxies (`HPS v2`, `ImageReward`), inter-face repetition (`M4`), raw CMYK out-of-gamut rate (`OOG%`), and per-box wall-clock time / VRAM. |
| **Surface failure of current approaches** | Planar 2D die-line diffusion baselines produce visible color/pattern breaks across the 7 edges that are separated on the flat sheet (`7-seam SDR = 4.91–6.78`, `L–B ΔE00 = 14.78–15.06`), low cross-seam gradient alignment (`M2 = 0.081–0.115`), and frequent white halos or truncated bleed (`M3 = 32.5%–44.7%`). Multi-view 3D mesh texturing baselines (`SyncMVD`, `Paint3D`) exhibit even larger seam steps (`SDR = 8.06–17.19`), poor bleed fill (`6.5%–33.2%`), severe cap-to-ring texture collapse (`0.065–0.292` on top cap), heavy near-crease fading (blur rate `56.25%–67.83%`), and roughly double the runtime (`105.7–110.2 s` vs. `54.7 s` per box on RTX 3090). |
| **Root cause** | Two coupled mismatches: **(a) Topological–representational mismatch**—standard 2D convolutions use zero padding at canvas boundaries (breaking the cylindrical L–B wraparound) and treat caps and bleed zones as isolated flat regions or hard white-wall masks; meanwhile, overlapping window-averaging synchronization (MultiDiffusion) blends conflicting denoising predictions across seam zones, and 3D multi-view projection bakes view-dependent grazing blur onto folds while ignoring flat outer-cut bleed extensions. **(b) Metric asymmetry**—a one-sided crease-strip index $\max(1, E/R)$ penalizes near-crease excess density ($E > R$, such as mild concentration on DieLineDiff's `B–R` fold) while assigning the floor score ($1.0$) to any near-crease fading ($E \le R$), leaving boundary attenuation invisible. |
| **Our solution** | **DieLineDiff** (training-free on frozen SDXL 1.0 fp16 + SDXL 0.1 inpainting UNet + `sdxl-vae-fp16-fix`, 30 DDIM steps, CFG 5.0): **(1) Cylindrical side-ring pass** (`1280 × 1024`) with horizontal circular padding patched into every UNet and VAE `Conv2d` / `Downsample2D` layer (vertical zero padding, unpartitioned full-canvas VAE decoding), regional cross-attention per face (`F`, `L/R`, `B`), and unconstrained top/bottom vertical bleed buffers (`10–12 mm`); **(2) Sequential read-only cap outpainting** (`2×` local scale, SDXL 9-channel inpainting SDEdit at strength 0.85) where each cap core directly abuts its four rotated frozen ring strips (`0` halo gap; outer-cut bleed cropped directly from adjacent ring strips), initialized by harmonic interpolation + multi-scale high-pass texture injection ($\sigma = 14$ px at 1× / `28` px at 2×), routed by a `5.0 mm` margin-sparsity gate ($\rho < 0.15$) with de-bordered continuation prompts and single-sided isotropic latent texture uplift (`γ = 0.40`, steps `6–22` stride `2`, `3.0 mm` crease protection, `9–12 mm` ring reference); **(3) Late-step 33³ CMYK LUT projection** (`ISOcoated_v2_eci.icc`, final `30%` steps, stride `3`, strength `0.20`) and unified deterministic prepress normalization (`preflight`). |
| **Why it works** | Horizontal circular convolution enforces spatial continuity across the `L–B` wraparound boundary in both UNet receptive fields and VAE decoding (`A1` worsens `L–B ΔE00` by `+10.43`). Freezing the ring as read-only context avoids MultiDiffusion averaging bands (`A2` worsens `7-seam SDR` by `+4.68` and adds `+37.0 s`). Removing white-wall clamping preserves natural bleed continuation (`A4` drops `M3 bleed` by `−22.67 pp` and raises white-halo rate `+30.15 pp`). Tight cap-strip abutment removes `3 mm` discontinuity halos (`A7` worsens `cap 6-seam ΔE00` by `+5.89`). High-pass texture injection + isotropic latent uplift counteract the low-frequency collapse of pure harmonic inpainting (`A8` drops cap interior texture energy from `0.0029→0.0006` top and `0.0027→0.0005` bottom; `A10` lowers cap-to-ring texture ratio by `−0.31 / −0.30` and worsens `v1` by `+0.0468`). |
| **Extra contributions** | (1) An open, reproducible folding-carton generation and prepress-evaluation benchmark (`50` structured rural agricultural briefs across 10 categories—10 development + 40 held-out test—plus `10` unseen food-category stress briefs, all evaluated on a physical `4 px/mm` grid with non-native 7-seam, dual-criterion bleed, cross-seam gradient continuity, DINOv2 repetition, and two-sided crease symmetry metrics). (2) A 13-ablation empirical dissection quantifying both active structural drivers (`A1, A2, A4, A7, A8, A9, A10`) and neutral or counterproductive additions (`A6` StyleAligned degrades cap seams; `A11` SEGA adds latency without edge gain; `A3, A5, A12, A13` are statistically neutral on the test set). (3) Descriptive two-sided crease analysis on `N = 40` test boxes (with exploratory box-level paired comparisons in `two-sided-paired.csv`) and a controlled 8-box development-set sensitivity analysis (`seed 42`, descriptive, `route-b2-band-decomposition.csv`) indicating that pushing down one-sided `v1` (`1.4736 → 1.1209–1.2281`) on the same frozen backbone shifts side-ring median `E/R` down (`0.9667 → 0.7619–0.8531`), increases two-sided `d` (`0.2273 → 0.2533–0.3393`), and raises repetition (`ΔM4 = +0.0124 to +0.0226`). |
| **Evidence** | §8 (every number traced directly to committed files under `docs/experiments/E02/`, including `STEP2.md`, `results-step2.csv`, `step2-stats.json`, `TWO-SIDED-TEST.md`, `two-sided-test.csv`, `ROUTE-B2.md`, and `docs/experiments/E02/paper-evidence/{two-sided-summary.csv, two-sided-paired.csv, route-b2-band-decomposition.csv, fold-dominance.csv, README.md}`). |

---

## 3. Title, Summary/Abstract, Highlights

### Title options (English, 2 focused candidates ≤ 12 words per Task 61 — Candidate 1 preferred & adopted for draft)
1. **Candidate 1 (Preferred & adopted — 11 words / 12 splitting hyphen; highlights method + seam & bleed breakthroughs + foldable packaging):**
   *DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging*
2. **Candidate 2 (Alternative — 11 words / 12 splitting hyphen; emphasizes training-free design + seam continuity & print bleed):**
   *DieLineDiff: Training-Free Diffusion for Seam Continuity and Print Bleed in Packaging*

### Keywords
*(Not included in the **PLOS ONE** manuscript body; entered only in the submission portal.)*
- `Foldable packaging design`, `die-line atlas`, `training-free diffusion`, `circular padding`, `outpainting`, `prepress bleed`, `crease fidelity`, `rural agricultural packaging`

### Summary / Abstract structure (*PLOS ONE* limit ≤ 300 words; strictly **5 headline result numbers**: `54.7 s`, `1.84`, `52.0%`, `1.455`, `1.343`; Task 61 breakthrough focus)

1. **Context (~22 words):** Foldable paperboard cartons are printed as flat two-dimensional die-lines whose panels must align after three-dimensional folding while extending cleanly into print-bleed margins.
2. **Gap (~30 words):** Planar diffusion models break artwork across non-adjacent folded seams and truncate bleed borders, whereas multi-view three-dimensional mesh texturing roughly doubles inference time while introducing heavy near-crease blurring and poor flat-bleed coverage.
3. **Insight & Method (~64 words):** Here we introduce **DieLineDiff**, a training-free pipeline built on frozen Stable Diffusion XL that aligns generation directly with carton folding topology. A cylindrical side-ring pass patches horizontal circular padding into all UNet and variational autoencoder convolutions alongside per-face regional cross-attention and open vertical bleed buffers. Top and bottom caps are then outpainted sequentially against read-only ring strips using harmonic-plus-high-pass texture initialization, a margin-sparsity gate, isotropic latent texture uplift, and late-step CMYK color projection.
4. **Main Findings & Bounded Limitation (~78 words):** Evaluated objectively across forty held-out rural agricultural briefs on a single consumer GPU (**54.7 s** per box), DieLineDiff lowers non-native seven-seam color-step ratio to **1.84** and raises dual-criterion print-bleed fill to **52.0%**. It statistically outperforms all six planar and multi-view baselines on all primary seam and bleed metrics, while thirteen controlled ablations isolate how the circular-padding, sequential-cap, and bleed-buffer modules drive these gains. On a one-sided crease strip index, DieLineDiff (**1.455**) exceeds the non-inferiority threshold (**1.343**), reflecting mild near-crease texture concentration on one side fold—a limitation noted in the Discussion and Supporting Information.

---

## 4. Original section outline

The current [manuscript](../paper/latex/main.tex) uses five sections (Introduction, Related work, Method, Experiments and Conclusion).

### Introduction (P1–P5, one message each)

- **P1 — Context & real-world stakes:** Reverse-tuck-end (RTE) folding cartons dominate retail and rural agricultural packaging, where small producers need fast, low-cost artwork generation that outputs a print-ready flat 2D die-line rather than an unprintable perspective mockup (Silayoi & Speece 2007; Rundh 2009; Gao & Li 2025; Song & Bai 2025; Liu et al. 2026; Zhao et al. 2026; Jung 2026).
- **P2 — Failure of 2D planar diffusion & graphic-layout pipelines:** Existing 2D latent diffusion, conditional layout, and panoramic/tiled methods either ignore the non-planar 3D folding adjacency of a carton die-line or introduce seam-averaging artifacts when stitching overlapping tiles (Rombach et al. 2022; Podell et al. 2024; Zhang et al. 2023; Hsu et al. 2023; Tuo et al. 2024; Zhang & Agrawala 2024; Gao et al. 2025; Bar-Tal et al. 2023; Jiménez 2023; Kim et al. 2023; Feng et al. 2023; Zhang et al. 2024; Frolov et al. 2025; Kalischek et al. 2025; Madar & Fried 2025).
- **P3 — Failure of 3D mesh texturing & gap in crease evaluation:** Multi-view 3D mesh texturing pipelines solve 3D adjacency in principle, but project poorly onto flat die-lines with print bleed, suffer heavy grazing-angle blurring near sharp 90° folds, and run roughly twice as slowly on the same GPU (~106–110 s vs. ~55 s per box on an RTX 3090); meanwhile, evaluating fold-line artifacts lacks a validated two-sided physical criterion (Richardson et al. 2023; Chen et al. 2023; Cao et al. 2023; Zeng et al. 2024; Liu et al. 2024; Zhang et al. 2024; Cheng et al. 2025; Hessel et al. 2021; Zhang et al. 2018; Wu et al. 2023; Xu et al. 2023; Wu & Song 2026).
- **P4 — Our key idea (DieLineDiff):** We bridge flat prepress geometry and 3D folding topology directly inside frozen SDXL without training by decomposing carton synthesis into a horizontally circular side-ring pass and read-only sequential cap outpainting (referencing **Fig 1**).
- **P5 — Summary of contributions & preview of the honest empirical twist:** On 40 held-out rural agricultural briefs, DieLineDiff achieves large, consistent gains in non-native seam continuity and print-bleed fill within 55 s on one RTX 3090, while its honest non-inferiority failure on a one-sided crease strip index highlights an evaluation asymmetry illuminated by descriptive two-sided crease symmetry analysis. List 3 verifiable contributions (at most one quantitative fact per item, not repeating the Abstract).

---

### Materials and Methods

#### 1. Reverse-tuck-end (RTE) die-line geometry and folding topology
- Formalize the physical RTE carton die-line ($70 \times 45 \times 160\text{ mm}$, $0.45\text{ mm}$ board thickness, $3\text{ mm}$ bleed, $12\text{ mm}$ glue/tuck flaps, $20\text{ mm}$ dust flaps) and partition its 12 folded 3D edges into **5 native planar folds** (`F–L`, `F–R`, `B–R`, `F–T`, `B–Btm`) and **7 non-native 3D seams** (horizontal `L–B` wraparound seam + 6 cap-to-side seams).

#### 2. DieLineDiff architecture (Training-free on frozen SDXL; referencing **Fig 2**)
*(Overview + 5 modules, each structured strictly as **Motivation → Design → Technical advantage**; implementation equations and exact SHA-256 weight pins placed in **S1 Text**.)*
- **Module 2.1 — Cylindrical side-ring pass with horizontal circular convolution (`1280 × 1024`):** Circular X-padding (`zeros` along Y) patched into every UNet and VAE `Conv2d` / `Downsample2D` layer, untiled full-canvas VAE decoding, regional per-face cross-attention (`F`, `L/R`, `B`), and unconstrained `10–12 mm` vertical bleed buffers (`30` DDIM steps, Song et al. 2021; CFG `5.0`).
- **Module 2.2 — Tight frozen-ring cap layout and direct outer-cut bleed transfer:** Read-only frozen ring feeding rotated 16-latent strips directly abutting the `2×`-scaled cap core (`0` halo cells); outer-cut `3 mm` cap bleed cropped directly from adjacent frozen side panels during atlas composition.
- **Module 2.3 — Harmonic-plus-high-pass texture initialization and margin-sparsity routing:** Harmonic interpolation (Pérez et al. 2003) + multi-scale high-pass residual injection (`σ = 14 px` at 1× / `28 px` at 2×) + `5.0 mm` margin-sparsity gate (`ρ < 0.15`) + word-boundary prompt deduplication + frozen `sdxl-1.0-inpainting-0.1` SDEdit at strength `0.85` (Meng et al. 2022).
- **Module 2.4 — Single-sided isotropic latent texture uplift (J3):** Steps `6–22` (stride `2`), `γ = 0.40`, comparing cap interior latent high-pass standard deviation against the `9–12 mm` frozen ring reference while masking out a `3.0 mm` near-crease protection zone.
- **Module 2.5 — Late-step 33³ CMYK LUT projection and unified prepress normalization:** `33³` trilinear RGB LUT from `ISOcoated_v2_eci.icc` (FOGRA39, relative colorimetric with black-point compensation), applied during the final `30%` steps (stride `3`, strength `0.20`), followed by unified deterministic `preflight` across all methods (logging both `raw` and `preflight` outputs).

#### 3. Benchmark datasets, baselines, and ablation suite
- `E01-001..010` development (10 briefs), `E01-011..050` held-out test (`N = 40` briefs across 10 rural agricultural categories × 4, `20` continuous / `20` non-continuous, seeds `42, 1234, 2026` → `120` box-seed runs/method), `S2-001..010` out-of-domain food stress briefs (`N = 10`, seed `7777`, descriptive).
- 6 baselines (`B2-regional-M`, `B2-regional`, `B2-post`, `B2`, `SyncMVD`, `Paint3D`) and 13 controlled ablations (`A1–A13`).

#### 4. Objective evaluation metrics (`4 px/mm` physical grid)
- Seam metrics: `7-seam SDR` (CIEDE2000, Sharma et al. 2005), `7-seam LPIPS` (Zhang et al. 2018), `L–B ΔE00`, `cap 6-seam ΔE00`, `M2` cross-seam edge continuity, plus original 12-seam metrics.
- Bleed & printability: `M3` dual-criterion `3 mm` bleed fill %, original single-criterion bleed fill %, white-halo rate, raw `OOG%`, raw ICC round-trip `ΔE00`, post-preflight flap edge rate.
- Crease fidelity: one-sided `v1` ($\max$ across 5 native folds of mean-side $1 + \max(0, E - R)/(R + (3/255)^2)$) vs. descriptive two-sided $d = |\log(E/R)|$, per-side median $E/R$, and near-crease blur rate ($E/R < 0.5$), explicitly documenting **observation-level aggregation (O: median across all box×seed×side observations)** and **box-averaged aggregation (B: 3-seed arithmetic mean per box-side prior to median)**.
- Guardrails: `CLIPScore` (Hessel et al. 2021), learned preference proxies `HPS v2` (Wu et al. 2023) and `ImageReward` (Xu et al. 2023), `M4` DINOv2-small cosine repetition (Oquab et al. 2023), RTX 3090 wall-clock time and peak VRAM.

#### 5. Statistical analysis and reproducibility
- Box-level unit of inference (`N = 40`, averaging 3 seeds per box; within-box seed variance accounts for `84.3%–100.0%` of paired difference variance).
- Confirmatory tests: paired Wilcoxon signed-rank tests (Wilcoxon 1945) with Holm step-down multiplicity adjustment (Holm 1979), 10,000-draw paired sign-flip permutation checks (Phipson & Smyth 2010), Hodges–Lehmann shifts (Hodges & Lehmann 1963), rank-biserial correlations, and box-level BCa 95% CIs (Efron 1987). Non-inferiority margins: `1.2×` lowest baseline (`1.3427`) on `v1`, `−0.05` on `CLIPScore`.
- Descriptive & exploratory separation: two-sided crease metrics (`d`, blur rate, `E/R`, fold dominance) are descriptive; box-level paired comparisons in `two-sided-paired.csv` are explicitly labelled **exploratory, not pre-specified** with unadjusted two-sided Wilcoxon $p$-values and BCa 95% CIs.
- Hardware & weight pins (RTX 3090 24 GB; SHA-256 hashes in **S1 Text**).

---

### Results (Claim-style headings; prose stays readable under readability budget, tables hold exact secondary values)

#### Result 3.1 — DieLineDiff reduces non-native seam discontinuities and improves print-bleed fill across all six baselines on a single RTX 3090
- **P1 (Primary comparison vs. planar baselines — Table 1, Fig 3):** `9/9` Holm-significant wins vs. `B2-regional-M`, `B2-regional`, `B2-post` on `7-seam SDR` (`1.841` vs. `4.934 / 4.908 / 6.783`, `40/40`, $p = 1.1\times 10^{-11}$), `7-seam LPIPS` (`0.3646` vs. `0.3906 / 0.3947 / 0.4579`, $p \le 0.0016$), and `M3` bleed fill (`52.03%` vs. `33.06% / 32.48% / 44.75%`, $p \le 2.4\times 10^{-5}$); also `9/9` on original 12-seam and single-criterion bleed metrics ($p \le 0.0006$).
- **P2 (Auxiliary 2D & 3D mesh baselines — Table 1, Fig 3, Fig 4):** `9/9` Holm-significant wins vs. `B2`, `SyncMVD`, and `Paint3D` ($p \le 1.0\times 10^{-4}$); 3D baselines suffer severe seam steps (`SDR 17.191 / 8.065`), low edge continuity (`M2 0.0633 / 0.0395` vs. `0.3097`, `40/40` vs. all 6 baselines), and low bleed fill (`6.54% / 33.22%`).
- **P3 (Consistency across continuity strata — S2 Table):** Gains hold across both continuous (`n = 20`: `ΔSDR −3.28`, `ΔLPIPS −0.0448`, `ΔM3 +22.09 pp` vs. `B2-regional-M`) and non-continuous (`n = 20`: `−2.91`, `−0.0073`, `+15.85 pp`) briefs.
- **P4 (Semantic, repetition, printability, preference-proxy, and compute guardrails — Table 1, S1 Table):** Passes `3/3` `CLIPScore` non-inferiority (`0.6812`), lowers repetition `M4` vs. planar regional baselines (`0.7980` vs. `0.8534`), keeps raw CMYK `OOG%` at `0.0154%` (vs. `1.8051%` `B2` / `2.8974%` `Paint3D`), and runs in `54.68 s` (`10.27 GiB` VRAM)—roughly twice as fast as `SyncMVD` (`110.19 s`) and `Paint3D` (`105.71 s`). Learned preference proxies (`HPS v2 0.2345`, `ImageReward −1.6158`) exceed `B2-regional-M`, `Paint3D`, and `SyncMVD` while trailing unconstrained `B2-post` (`0.2394`, `−1.4705`).

#### Result 3.2 — Thirteen ablations isolate the architectural drivers of seam continuity, bleed continuation, and cap texture density
- **P1 (Topology & bleed-buffer drivers — Table 2, Fig 5):** `A1` (no circular padding: `L–B ΔE00 +10.43`, $p = 1.2\times 10^{-10}$), `A2` (MultiDiffusion overlapping windows: `7-seam SDR +4.68`, `LPIPS +0.1188`, `+37.0 s`, $p = 1.0\times 10^{-10}$), `A4` (white-wall clamping: `M3 −22.67 pp`, white halo `+30.15 pp`, $p = 1.0\times 10^{-10}$).
- **P2 (Cap geometry, initialization, prompt, and uplift drivers — Table 2, Fig 5):** `A7` (3 mm cap halos: `cap 6-seam ΔE00 +5.89`, `SDR +1.79`, $p = 1.0\times 10^{-10}$), `A8` (harmonic only, no high-pass seeding: cap interior texture collapses `0.0029→0.0006` top and `0.0027→0.0005` bottom, `v1 +0.3785`, $p = 1.2\times 10^{-10}$), `A10` (no cap texture uplift: cap-to-ring ratio drops `−0.31 / −0.30` and `v1 +0.0468`, $p = 2.0\times 10^{-7}$), `A9` (no de-bordered cap prompts: `cap 6-seam ΔE00 +0.1723`, $p = 2.9\times 10^{-9}$).
- **P3 (Neutral and counterproductive additions — Table 2, S3 Table):** `A6` (StyleAligned K/V sharing degrades `cap 6-seam ΔE00` by `+0.7050` at `+5.98 s` and `+999 MiB`), `A11` (SEGA yields zero edge gain, $p = 1.0$, `+1.94 s`), `A5` (LUT removal changes raw `OOG%` by only `+0.0030 pp`, n.s., on printable brief palettes), `A12` (margin gate affects `7/40` sparse-margin boxes, Holm $p = 0.30$), and `A3` / `A13` (neutral after Holm correction).

#### Result 3.3 — Native-fold strip index check *(compressed to 1 paragraph per Task 61; detailed two-sided data moved to S4 Table & S3 Fig)*
- **P1 (Compact report — Table 1, S2 Table, S4 Table, S3 Fig, S1 Text):** Report `v1 = 1.455` (BCa `[1.376, 1.701]`) exceeding the `1.343` non-inferiority threshold vs. `B2-regional-M` (`1.119`, `+0.336`, Holm $p = 2.1\times 10^{-10}$), most often set by mild near-crease concentration on `B–R` (`34.2%` of box-seed runs); note `v1` does not capture near-crease fading ($E \le R$) in baselines and point to **S4 Table**, **S3 Fig**, and **S1 Text**.

#### Result 3.4 — Out-of-domain stress testing preserves cross-seam and bleed advantages while revealing cap-side damping under high-contrast prompts
- **P1 (Descriptive stress test on 10 unseen food categories, seed 7777 — Table 3, S4 Table, S2 Fig):** DieLineDiff retains strong `7-seam SDR` (`1.538` vs. `6.068–6.632`) and `M3` bleed (`51.18%` vs. `8.99%–45.09%`) at `54.58 s`, while `v1` (`1.6905`), `d` (`1.0278`), and cap-side blur (`F–T(T) 90.00%`, `B–Btm(Btm) 70.00%`) degrade markedly relative to `B2-regional-M` (`d = 0.5663`, overall blur `30.00%`).

---

### Discussion *(focused on breakthrough & concise limitations per Task 61; former 4.1 & 4.2 moved to S1 Text §4 & S3 Fig)*

- **4.1 — Relation to prior work and practical implications:** Contrast with 2D panoramic/tiled diffusion, 3D mesh texturing (`SyncMVD`, `Paint3D`, `MVPaint`), and packaging AIGC studies; highlight single-GPU accessibility (`54.7 s`, `10.3 GiB` VRAM) and empirical negative-ablation lessons (`A6`, `A11`).
- **4.2 — Limitations and scope (method limitations 1–3 concise without number dumps; scope boundaries 4–7):**
  - *Method limitations:* (1) One-sided `v1` failure & `B–R` concentration (3 concise sentences, merging the one-sentence two-sided/sensitivity insight pointing to **S4 Table**, **S3 Fig**, **S1 Text**); (2) Cap-side near-crease damping associated with the cap texture uplift protection band (3 concise sentences pointing to **S4 Table**); (3) Limited marginal LUT gain on printable palettes (`A5`).
  - *Scope boundaries:* (4) Single `70 × 45 × 160 mm` RTE structural die-line; (5) Raster artwork track only; (6) Purely objective physical and learned proxy evaluation (no human perceptual study); (7) Single GPU model tested (RTX 3090 24 GB).

---

### Supporting Information (`paper/supporting-information.md`)

- **S1 Text:** Pinned model SHA-256 hashes, source module mappings, algorithmic equations, physical metric definitions (including AlexNet LPIPS v0.1, `preflight_atlas`, `flap_edge_pct`), descriptive two-sided crease diagnostics & controlled 8-box development-set trade-off analysis, and AI tool usage disclosure.
- **S1 Table:** Full `raw` vs. `preflight` summary across all 20 evaluated methods (`DieLineDiff`, 6 baselines, `A1–A13`) on `N = 40` held-out test briefs.
- **S2 Table:** Seed-level (`42, 1234, 2026`), continuity-stratum (`20` continuous vs. `20` non-continuous), and variance-decomposition breakdowns on held-out test briefs.
- **S3 Table:** Complete 13-ablation (`A1–A13`) statistical table and cap-to-ring texture ratios.
- **S4 Table:** Consolidated overview table (former main Table 3) plus `S4A–S4E` (`two-sided-summary.csv` O & B aggregations, exploratory `two-sided-paired.csv`, `fold-dominance.csv`, stress-test per-fold medians, and `route-b2-band-decomposition.csv` 8-box trade-off table).
- **S1 Data:** Minimal underlying dataset (`S1_Data.zip`, `paper-supplement-v1`).
- **S1 Fig:** Coordinate registration schematic (`S1_Fig.tif`, `paper-figures-v2`).
- **S2 Fig:** Additional original-pixel qualitative comparison boards (`S2_Fig_TEST.tif`, `S2_Fig_Stress.tif`, `paper-figures-v2`).
- **S3 Fig:** Side-panel and cap blur rates on 40 held-out briefs, plus post-hoc guidance sensitivity and paired band amplitude changes on eight of those briefs at seed 42 (`S3_Fig.tif`, `paper-figures-v5`).

---

## 5. Figures and Tables

> **分工规则**：**Fig 1 与 Fig 2 由 Claude 用 PowerPoint 绘制**；**Fig 3–Fig 5 与 S1–S3 Fig 由 Codex 用脚本从归档数据与原图生成**。按任务 61 调整为 **5 张正文图（Fig 1–5）+ 3 张正文表（Table 1–3）+ 3 张补充图（S1–S3 Fig）+ 4 张补充表（S1–S4 Table）**。

### Main figures

See [the manuscript](../paper/latex/main.tex) for the current captions and [the figure manifest](../paper/figures/release-assets.csv) for the released files.

| Figure | Role & Producer | Content | Source |
|---|---|---|---|
| **Fig 1** | **Teaser: Die-Line Topology Schematic + Real Failure-Mode Crops** (*Claude — PowerPoint; `paper-figures-claude-v1` / Task 62 `v2`*) | Left: RTE die-line structural schematic (orange: 7 non-native 3D seams; dashed: 5 native folds; light blue: 3 mm bleed). Center: DieLineDiff isometric folded rendering (`E01-012`, seed 42, frozen `preflight`). Right: 2-column × 3-row unretouched crops (`L–B` wraparound seam + `3 mm` outer bleed; rows top-to-bottom: `B2-regional-M`, `Paint3D`, `DieLineDiff`, integer nearest-neighbor physical alignment, pass/fail markers). | `paper/figures/claude/fig1/` (`fig1.pptx`, `fig1.svg`, `fig1-preview.png`) |
| **Fig 2** | **DieLineDiff Pipeline & Topology Architecture** (*Claude — PowerPoint; `paper-figures-claude-v1` / Task 62 `v2`*) | Left-to-right frozen SDXL pipeline (snowflake icons): color-coded input brief → Stage 1 cylindrical side-ring (`L–F–R–B`, per-face cross-attention bars, light-blue open vertical bleed buffers, bottom blue horizontal circular-padding wraparound arrow) → Stage 2 read-only frozen ring strips (padlocks) abutting 2× cap core with dashed 3.0 mm crease protection box and bottom module icons (harmonic+high-pass init, margin-sparsity gate, cap texture uplift) → flat `preflight` die-line atlas + 4 CMYK dots. | `paper/figures/claude/fig2/` (`fig2.pptx`, `fig2.svg`, `fig2-preview.png`) |
| **Fig 3** | **Held-out comparisons** (*Codex — `paper-figures-v5`*) | Bars show 40-box means for seven-seam SDR and LPIPS, dual-criterion bleed fill and runtime. Whiskers show box-level BCa 95% CIs. Only panels A–C mark significantly worse baselines. | `docs/experiments/E02/results-step2.csv`, `step2-stats.json`, `STEP2.md` |
| **Fig 4** | **Qualitative Original-Pixel Comparison Board** (*Codex — `paper-figures-v2`*) | Unretouched crops on four rule-selected held-out test briefs (`E01-012`, `E01-014` continuous; `E01-011`, `E01-013` non-continuous; seed 42, frozen `preflight`) across four 18 mm windows (`L–B` wrap seam, `R–T` cap seam, `3 mm` outer bleed, `B–R` native fold) comparing `DieLineDiff`, `B2-regional-M`, `B2-post`, `Paint3D`, and `SyncMVD`, aligned via integer nearest-neighbor replication (2× for 6.4 px/mm; 3× for 128/31 px/mm) with exterior seam/fold/trim tick marks. | Archived hold-out `preflight` PNGs (`paper/figures/native-figures-manifest.json`) |
| **Fig 5** | **Single-factor ablations** (*Codex — `paper-figures-v5`*) | Mean seven-seam SDR, dual-criterion bleed fill and cap six-seam ΔE00 for DieLineDiff and A1–A13. Dashed lines mark the full method. Stars identify significant prespecified contrasts after Holm correction. | `docs/experiments/E02/results-step2.csv`, `step2-stats.json`, `STEP2.md` |

### Main Tables *(3 main tables per Task 61; former Table 3 merged into S4 Table)*

| Table | Content | Source |
|---|---|---|
| **Table 1** | Held-out test benchmark (`N = 40` briefs × 3 seeds, `preflight` primary + raw `OOG%`): DieLineDiff vs. 6 baselines across `7-seam SDR`, `7-seam LPIPS`, `M3 bleed %`, `M2`, `L–B ΔE00`, `cap 6-seam ΔE00`, `v1`, `CLIPScore`, `HPS v2`, `ImageReward`, `M4`, raw `OOG%`, runtime, and VRAM. | `docs/experiments/E02/STEP2.md`, `results-step2.csv`, `step2-stats.json` |
| **Table 2** | Key ablation outcomes (`A1–A13` vs. DieLineDiff on `N = 40` test briefs): intervened module, target diagnostic metric, paired mean difference with BCa 95% CI, Holm $p$-value, and outcome. | `docs/experiments/E02/STEP2.md`, `step2-stats.json` |
| **Table 3** | *(Renumbered from Table 4)* Descriptive out-of-domain stress test (`S2-001..010`, 10 unseen food categories, seed `7777`): DieLineDiff vs. `B2-regional-M`, `B2-regional`, and `B2-post`. | `STEP2.md` (lines 493–502), `TWO-SIDED-TEST.md` (lines 45–61) |

---

## 6. Terminology (use exactly)

| Term | Use | Never |
|---|---|---|
| Proposed method | `DieLineDiff` (or `our method`) | `K3`, `Full`, `Full (K3)`, `v3`, `S3a` (map internal `k3`/`full` code IDs only once in S1 Text for repository reproducibility) |
| Matched planar baseline | `matched planar regional baseline (B2-regional-M)` | bare undefined `B2-regional-M` in Abstract; `weak baseline` |
| Planar & 3D baselines | `flat ControlNet baseline (B2)`, `LUT-postprocessed flat baseline (B2-post)`, `planar regional baseline (B2-regional)`, `SyncMVD`, `Paint3D` | `b3`, `b4`, `legacy baseline` |
| Folding edge partition | `5 native planar folds` and `7 non-native 3D seams` (`L–B wraparound seam` + `6 cap-to-side seams`) | `7 seams` without defining non-native vs. native; `cut lines` confused with `folds` |
| Ring padding mechanism | `horizontal circular padding` / `cylindrical side-ring pass` | `wrap hack`, `seamless convolution` |
| Cap generation stage | `sequential frozen-ring cap outpainting` (`2×` local scale) | `cap repair`, `post-hoc patch`, `MultiDiffusion caps` |
| Cap initialization | `harmonic-plus-high-pass texture initialization` | bare `U1`; `Laplace blur fill` |
| Cap texture uplift | `single-sided isotropic latent texture uplift` | bare `J3`; `sharpening filter` |
| Sparse-margin branch | `margin-sparsity gate` (`5.0 mm` band, density `< 0.15`) | `white-cap switch`, `blank detector` |
| Print bleed metric | `dual-criterion bleed fill (M3)` and `single-criterion bleed fill` | `bleed accuracy`, `100% bleed` |
| Crease strip metric | `one-sided crease strip index (v1)` | `crease quality`, `fold fidelity` (alone); never claim `v1` "penalizes uniform folds" |
| Two-sided crease metrics | `descriptive two-sided crease symmetry` ($d = |\log(E/R)|$) and `near-crease blur rate` ($E/R < 0.5$); paired intervals tagged `exploratory, not pre-specified` | `proof`, `demonstrates`, `reverses the diagnosis`, `confirms two-sided superiority`, `human-perceived crease quality` |
| Learned aesthetic scores | `learned preference proxy scores (HPS v2, ImageReward)` | `human preference`, `aesthetic quality`, `user satisfaction`, `visual appeal to consumers` |
| Prepress export stage | `unified deterministic prepress normalization (preflight)` | `post-hoc cleanup` |
| Task 49 sensitivity check | `controlled development-set sensitivity analysis (8 briefs, seed 42, descriptive)` | `Route B2`, `UniFold`, `C1a`, `Step 0`, `RK1J`, `K4`, `pruned candidates` |
| Prohibited process / hype words | Neutral empirical phrasing (`reduces`, `improves`, `outperforms`, `mitigates`, `indicates`, `suggests`, `training-free`) | **NEVER write:** `blind review` / `盲评`, `preregistered` / `preregistration` / `预先登记`, `first` / `首次`, `novel`, `unprecedented` / `前所未有`, `perfect` / `完美`, `eliminates` / `根治` / `彻底`, `100%` (as rhetorical hype), `crushes` / `碾压`, `ironclad proof` / `铁证` |

---

## 7. Claims to avoid or bound

1. **No claim of victory or non-inferiority on one-sided `v1`, and never claim `v1` penalizes uniform folds:** Explicitly report DieLineDiff (`1.4550`, BCa CI `[1.3759, 1.7013]`) fails the `1.2×` non-inferiority bound (`1.3427`) against `B2-regional-M` (`1.1189`) due to mild near-crease concentration on `B–R` (`41/120` = `34.17%` sole max, medians `1.0981 / 1.1370`) plus outlier boxes, while baselines' lower `v1` reflects near-crease fading.
2. **Treat all two-sided crease metrics strictly as descriptive (and paired intervals as exploratory):** Never use `proof`, `proves`, `demonstrates`, or `reverses the diagnosis`. Against `B2-regional-M`, lead with **near-crease blur rate** (`−6.58 pp`, $p = 0.00024$) and treat `d` (`−0.0533`, BCa CI `[−0.1034, +0.0068]` crossing zero; HL `−0.0728`, $p = 0.0215$) as auxiliary.
3. **Scope "lowest near-crease blur rate / smallest `d`" strictly to the 7 compared methods and report `A1` / `A10` honestly:** Report in Result 3.3, Table 3, and Limitations that `A1` (`d = 0.3114`, blur `7.42%`) and `A10` (`d = 0.3482`, blur `7.25%`, `17` boxes better vs. `1` worse on blur) outperform DieLineDiff on both `d` and blur rate, and explicitly link J3's `3.0 mm` protected band to cap-side relative fading (`F–T(T)` `0.6153 → 0.7965`, `B–Btm(Btm)` `0.8039 → 1.0344` when J3 is removed).
4. **No over-claiming on ablations:** Never say "ablations confirm every structural module" (`A3, A5, A12, A13` are statistically neutral on the test set). State accurately that ablations isolate how the topology (`A1, A2, A7`), bleed-buffer (`A4`), and cap-texture (`A8, A10`) modules drive seam, bleed, and cap-density gains.
5. **No human perception or user-study claims:** Bound all findings strictly to objective physical and learned proxy measurements (`HPS v2`, `ImageReward`), noting that unconstrained `B2-post` scores higher on those two proxies.
6. **Never mention blind evaluation or preregistration:** Omit all references to blind review, anonymous judge packets, or preregistration.
7. **Never include abandoned routes in the main text:** Exclude `RK1J`, `UniFold v1/v2`, `C1a`, and `H2`. Keep only Task 49's 8-box sensitivity analysis as one Discussion paragraph, strictly labelled descriptive (`8 briefs, seed 42`).
8. **Bound structural, typography, LUT (`A5`), hardware, and stress-test scope:** Results are scoped to `70 × 45 × 160 mm` RTE cartons, raster artwork without vector typography/GB 7718 labeling, printable agricultural palettes, RTX 3090 timing, and descriptive `S2-001..010` stress testing.

---

## 8. Evidence map (claim → committed file)

### 8.1 Quantitative & Code Evidence Map

| Claim | Exact Numbers / Specification | Committed File |
|---|---|---|
| RTE carton geometry (`70 × 45 × 160 mm`, `0.45 mm` board, `3 mm` bleed, `12 mm` glue/tuck, `20 mm` dust; 5 native folds + 7 non-native seams) | `BoxSpec` & `_adjacencies` | `code/dielinediff/dieline/geometry.py`, `code/dielinediff/metrics/e02_physical.py` |
| Pinned frozen models (`SDXL 1.0`, `SDXL inpaint 0.1`, `sdxl-vae-fp16-fix`, `controlnet-canny-sdxl-1.0`, `dinov2-small`) & `ISOcoated_v2_eci.icc` 33³ LUT | Exact Hugging Face revisions & SHA-256 hashes | `code/scripts/fetch_E01_models.py`, `code/dielinediff/methods/v3_inpainting.py`, `code/configs/E02_metrics.yaml`, `code/dielinediff/color/__init__.py` |
| DieLineDiff pipeline parameters (`1280 × 1024` ring, `10–12 mm` buffer, circular X-conv, untiled VAE, `2×` cap, `0`-halo abutment, SDEdit `0.85`, U1 `σ = 14 px` at 1×, margin gate `5.0 mm / 0.15`, J3 `γ = 0.40`, steps `6–22` stride `2`, `3 mm` protected / `9–12 mm` ref, LUT tail `0.30` / stride `3` / strength `0.20`, `30` DDIM steps, CFG `5.0`) | All constants verified in code | `code/dielinediff/methods/v3_circular.py`, `v3_geometry.py`, `v3_capgeom_geometry.py`, `v3_step2_ring.py`, `v3_step2_caps.py`, `v3_joint_cap_guidance.py`, `v3_ring_midscale_cap.py`, `code/configs/E02_step2_k3.yaml` |
| Benchmark datasets (`E01-001..010` DEV; `E01-011..050` TEST across 10 categories × 4, `20/20` continuous/non-continuous; `S2-001..010` stress) | `N = 10` DEV, `N = 40` TEST (seeds `42, 1234, 2026`), `N = 10` stress (seed `7777`) | `data/briefs/E01_briefs.jsonl`, `data/briefs/S2_stress_briefs.jsonl`, `code/configs/E02_step2_k3.yaml` |
| Primary & auxiliary seam/bleed comparisons (`18/18` significant vs. all 6 baselines + `9/9` on original 12-seam/bleed) | `7-seam SDR`: `1.8413` vs. `4.9341` (`B2-regional-M`), `4.9077` (`B2-regional`), `6.7832` (`B2-post`), `6.7577` (`B2`), `8.0645` (`Paint3D`), `17.1909` (`SyncMVD`); `7-seam LPIPS`: `0.3646` vs. `0.3906–0.4775`; `M3 bleed`: `52.03%` vs. `6.54%–44.75%`; orig 12-seam `SDR 1.7625`, `LPIPS 0.3361`, orig bleed `60.61%` | `docs/experiments/E02/STEP2.md` (lines 69–100, 206–218), `results-step2.csv`, `step2-stats.json` |
| Decomposed seams, `M2`, `M4`, `CLIPScore` guardrails, preference proxies, raw `OOG%`, runtime & VRAM | `L–B ΔE00 4.35` vs. `12.94–35.24`; `cap 6-seam ΔE00 5.29` vs. `11.74–18.02`; `M2 0.3097` vs. `0.0395–0.1152` (`40/40` vs. all 6); `M4 0.7980` vs. `0.8534`; `CLIPScore 0.6812` (`3/3` non-inferiority); `HPS v2 0.2345`; `ImageReward −1.6158`; raw `OOG% 0.0154%`; `54.68 s` (`max 55.80 s`, `10.27 GiB`) vs. `SyncMVD 110.19 s`, `Paint3D 105.71 s` | `docs/experiments/E02/STEP2.md` (lines 108–260, 518–541), `results-step2.csv`, `step2-stats.json` |
| Continuity strata (`20/20`) & within-box seed variance decomposition | Continuous `ΔSDR −3.28`, `ΔLPIPS −0.0448`, `ΔM3 +22.09 pp`; non-continuous `−2.91`, `−0.0073`, `+15.85 pp`; seed variance share `84.3%–100.0%` | `docs/experiments/E02/STEP2.md` (lines 386–440), `step2-stats.json` |
| Thirteen ablations (`A1–A13`) & cap-to-ring texture ratios | `A1` `L–B ΔE00 +10.43`; `A2` `SDR +4.68`, `LPIPS +0.1188`, `+37.0 s`; `A4` `M3 −22.67 pp`, white halo `+30.15 pp`; `A5` raw `OOG% +0.0030 pp` (n.s.); `A6` `cap ΔE00 +0.7050`, `+5.98 s`, `+999 MiB`; `A7` `cap ΔE00 +5.89`, `SDR +1.79`; `A8` interior energy `0.0029→0.0006` / `0.0027→0.0005`, `v1 +0.3785`; `A9` `cap ΔE00 +0.1723`; `A10` cap/ring ratio `−0.3099 / −0.2987`, `v1 +0.0468`; `A11` n.s. (`+1.94 s`); `A12` `7/40` LPIPS worsen (Holm `p = 0.30`); `A3`/`A13` n.s. | `docs/experiments/E02/STEP2.md` (lines 135–142, 262–323, 442–483), `results-step2.csv`, `step2-stats.json` |
| One-sided `v1` non-inferiority failure & `B–R` fold dominance | DieLineDiff `1.4550` (BCa `[1.3759, 1.7013]`) vs. `B2-regional-M 1.1189` (threshold `1.3427`, diff `+0.3361`, Holm $p = 2.1\times 10^{-10}$). `B–R` sole max `41/120` (`34.17%`), fold mean `v1 = 1.2292`, `B` median/P90 `1.0981 / 1.6932`, `R` `1.1370 / 1.4995` (O) vs. `B2-regional-M` `9/120` (`7.50%`), `0.7116 / 0.9444`, `0.7854 / 1.1878`. | `docs/experiments/E02/STEP2.md` (lines 84–86, 102–107), `docs/experiments/E02/paper-evidence/fold-dominance.csv` |
| Descriptive two-sided crease symmetry (O & B aggregations) + exploratory box-level paired comparisons (`N = 40`, `exploratory, not pre-specified`) | 7 methods: DieLineDiff `d = 0.3618`, blur `9.25%`; ring-8 median `E/R = 0.9921` (O) / `1.0201` (B), blur `4.27%`; cap-2 `0.7269` (O) / `0.6918` (B), blur `29.17%`. Vs. `B2-regional-M`: blur diff `−6.58 pp` (`[−10.58, −3.67] pp`, `27/4/9`, $p = 0.00024$); `d` mean diff `−0.0533` (`[−0.1034, +0.0068]` crosses 0), HL `−0.0728` (`[−0.1182, −0.0134]`, $p = 0.0215$); ring-8 `0.7490` (O) / `0.7902` (B). Ablations: `A1` `d = 0.3114` (`+0.0504`, $p = 0.0422$), blur `7.42%` (`+1.83 pp`, $p = 0.0547$); `A10` `d = 0.3482` (`+0.0136`, $p = 0.00068$), blur `7.25%` (`+2.00 pp`, `1/22/17`, $p = 0.00011$), `F–T(T)` `0.6153 → 0.7965` (O), `B–Btm(Btm)` `0.8039 → 1.0344` (O). | `docs/experiments/E02/TWO-SIDED-TEST.md`, `docs/experiments/E02/paper-evidence/two-sided-summary.csv`, `docs/experiments/E02/paper-evidence/two-sided-paired.csv`, `docs/experiments/E02/paper-evidence/README.md` |
| Stress test generalization (`S2-001..010`, seed `7777`, descriptive) | DieLineDiff `SDR 1.5382`, `M3 51.18%`, `v1 1.6905`, `d 1.0278`, blur `31.00%` (`F–T(T) 90.00%`, `B–Btm(Btm) 70.00%`), `54.58 s` vs. `B2-regional-M` `SDR 6.0747`, `M3 9.82%`, `v1 1.0242`, `d 0.5663`, blur `30.00%` | `docs/experiments/E02/STEP2.md` (lines 493–502), `TWO-SIDED-TEST.md` (lines 45–61), `ROUTE-B2.md` (Table 6) |
| Controlled development-set trade-off analysis (`8` briefs, `seed 42`, `64` ring sides, descriptive only) | `zero`: `v1 1.4736`, ring median `E/R 0.9667`, `d 0.2273`, `M4 0.8095`. 8 guided schedules: `v1 1.1209–1.2281`, `ΔR_rms` mean `+13.42%–+23.93%` (median `+11.94%–+21.21%`; energy mean `+29.26%–+55.69%`, median `+25.32%–+46.91%`) vs. `ΔE_rms` mean `+4.52%–+6.52%` (energy mean `+9.32%–+13.56%`), ring median `E/R 0.7619–0.8531`, `d 0.2533–0.3393`, `ΔM4 +0.0124–+0.0226`. Endpoint-only (`L2_only_e50`): `v1 1.3423`, `E/R 0.8830`, `d 0.2403`, `ΔR_rms +4.27%`, `ΔE_rms −1.16%`, `ΔM4 +0.0089`. | `docs/experiments/E02/ROUTE-B2.md`, `docs/experiments/E02/paper-evidence/route-b2-band-decomposition.csv`, `docs/experiments/E02/paper-evidence/README.md` |

### 8.2 Verified References Map (`paper/latex/references.bib` — 100% DOI / Official-Page Verified, Zero `[CITE: …]` Remaining)

- **50 core papers verified in `literature/papers.csv` (`verified=yes`)** covering Packaging AI (`#20, #22, #23, #30, #33, #59, #80, #81`), 2D Diffusion/Layout/Inpainting/Tiling (`#4, #5, #11, #64, #70, #73, #78, #103, #104, #107, #108, #110, #111, #112, #113, #114, #118, #119, #120, #121, #125, #128, #141, #143`), 3D Mesh Texturing (`#68, #76, #96, #97, #99, #102, #124`), and Metrics/Statistics (`#53, #84, #85, #87, #89, #144, #146, #147, #148, #150, #161`).
- **4 foundational papers + 2 technical specifications newly verified on 2026-12-08 (recorded with verification notes in `paper/latex/references.bib`):**
  - Sharma, Wu & Dalal (2005), *Color Res. Appl.*, 30(1):21–30, `10.1002/col.20070` (Crossref API HTTP 200)
  - Wilcoxon (1945), *Biometrics Bulletin*, 1(6):80–83, `10.2307/3001968` (Crossref API HTTP 200)
  - Song, Meng & Ermon (2021), DDIM, ICLR 2021 / arXiv, `10.48550/arXiv.2010.02502` (DataCite API HTTP 200)
  - Oquab et al. (2023), DINOv2, arXiv / TMLR, `10.48550/arXiv.2304.07193` (DataCite API HTTP 200)
  - European Color Initiative (ECI), `ISOcoated_v2_eci.icc` (FOGRA39), `https://eci.org/` (HTTP 200; SHA-256 pinned in `code/dielinediff/color/__init__.py`)
  - Ollin Boer Bohan (`madebyollin`), `sdxl-vae-fp16-fix`, `https://huggingface.co/madebyollin/sdxl-vae-fp16-fix` (HTTP 200; revision & SHA-256 pinned in `code/scripts/fetch_E01_models.py`)

---

## 9. Open Tasks Remaining After Stage 2 Draft

### 9.1 Author Confirmations Required Before Submission（需作者确认与填写事项）

1. **Target journal:** Confirmed as ***PLOS ONE*** (2026-12-08).
2. **Final title.** See the title page of [the manuscript](../paper/latex/main.tex).
3. **Author details and declarations.** Check the title page, Data availability and Acknowledgments in [the manuscript](../paper/latex/main.tex) against the [submission checklist](../paper/submission/CHECKLIST.md). The checklist also records funding, competing interests and CRediT roles for the portal.
4. **Public data archive upload:** Review Codex's `docs/DATA_RELEASE_PLAN.md` (Task 54) and perform final GitHub Release / Zenodo DOI minting under the author's account.

### 9.2 Parallel & Downstream Tasks（并行与后续任务）

- **[Done — Codex Task 52]** `docs/experiments/E02/paper-evidence/` committed and merged; all derived numbers integrated into `docs/PAPER_STORY.md` and the initial manuscript.
- **[Done — Codex Task 54 & Gemini Task 53]** Initial manuscript draft (`PR #51`) and figure package + `docs/DATA_RELEASE_PLAN.md` (`PR #50`) merged.
- **[In progress — Gemini Task 55 & Codex Task 56]** R2 revisions aligning PLOS ONE first-citation figure order (`Fig 3` main → `Fig 4` original-pixel → `Fig 5` ablation `r` → `Fig 6` two-sided), stripping internal artifacts from manuscript prose, retracting unsupported causal phrasing, and updating figure visuals (`paper-figures-v2`).
- **[Pending — Claude]** Draw **Fig 1** (schematic + Codex's preflight-consistent 1:1 crops) and **Fig 2** (pipeline) in PowerPoint; review Tasks 55–56.
