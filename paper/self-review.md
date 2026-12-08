# Five-Dimensional Adversarial Self-Review & Readability Report (`paper/manuscript.md`)

> 本报告按 `paperwrite`（`research-paper-story-writing/SKILL.md` §8–§11）与 `tasks/53-gemini-manuscript-draft.md` 编写，包含：1) `readability_report.py` 实测输出；2) 五维对抗式自审（Contribution / Clarity / Strength of results / Completeness / Soundness）；3) 逐段首尾句逻辑流测试；4) 核心主张—证据映射；5) 写作边界与引文核查。

---

## 1. Readability Budget Report (`tools/readability_report.py paper/manuscript.md`)

执行上游脚本 `paperwrite/tools/readability_report.py`（剔除表格、图注/表注、独立公式与 `[@key]` 引文，仅统计正文散文）实测结果如下：

```text
Section        words  meanSL  maxSL   >35w  num/100w  labels/100w
Introduction     722    22.5     36     3%       4.8          0.0
2               1965    20.4     40     4%       6.1          0.4
3               1632    19.6     35     0%      11.5          0.5
4                818    21.1     32     0%       7.8          0.0
ALL             5137    20.5     40     2%
```

| Readability Measure | `paperwrite` Target | Manuscript Result | Status |
| --- | --- | --- | --- |
| Mean sentence length (`meanSL`) | ≤ 25 words (20–23 comfortable) | **20.5 words** (`19.6–22.5` across sections) | **PASS** |
| Share of sentences > 35 words (`>35w`) | ≤ 15% (stretch aim < 5%) | **2%** overall (**0%** in Results & Discussion) | **PASS** |
| Longest sentence (`maxSL`) | ≤ 40–50 words | **40 words** (`35` in Results, `32` in Discussion) | **PASS** |
| Numbers per 100 words in Results (`Sec 3`) | ≤ 8–12 | **11.5** | **PASS** |
| Technical labels per 100 words (`Sec 3–4`) | ≤ 2.0 | **0.5** (Sec 3), **0.0** (Sec 4) | **PASS** |
| Abstract length & headline numbers (*PLOS ONE*) | ≤ 300 words, ≤ 6 key numbers | **256 words**, **6 numbers** (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`, `0.362`) | **PASS** |

*修订过程记录*：首稿跑脚本时 `meanSL = 27.9`、`>35w = 24%`、`Results num/100w = 13.6`（主因列表项间未空行导致长句合并、Methods 指标定义长复合句与 Results 重复抄表）。经一轮可读性精简（拆分长复合句、将次要精确值归入表 1–4 与 S1–S4 Table、编号 Methods 2.2.1–2.2.5 子节）后，全部指标均落入 `paperwrite` 预算区间以内。

---

## 2. Five-Dimensional Adversarial Self-Review (`paperwrite` §9)

### 2.1 Contribution
- **What new knowledge do readers gain?** Readers gain two concrete insights: (a) enforcing 3D folding topology and flat bleed buffers directly inside frozen 2D diffusion (circular side-ring convolutions + read-only sequential 2× cap outpainting) cuts non-native seam discontinuities by 2.7×–9.3× and lifts dual-criterion bleed fill to 52.0% on a single 24 GB GPU without fine-tuning; (b) evaluating fold-line texture fidelity with a one-sided excess-energy index (`v1`) alone flags genuine near-crease concentration (`B–R`) while remaining insensitive to near-crease fading ($E < R$), which dominates baseline outputs. **Status: `pass`.**
- **Is the failure we address meaningful and not trivial?** Yes. Planar baselines break across all seven non-native folded seams (`SDR = 4.91–6.78`) and truncate bleed (`32.5%–44.7%`); 3D mesh texturing suffers severe sharp-fold blurring (`56.3%–67.8%` blur rate), poor flat bleed (`6.5%–33.2%`), and roughly double the runtime (`105.7–110.2 s`). **Status: `pass`.**
- **Is the idea non-obvious, or is the gain predictable?** Non-obvious in two ways demonstrated by ablations: (a) simply adapting MultiDiffusion (`A2`) or stacking popular training-free hooks like StyleAligned (`A6`) and SEGA (`A11`) actually degrades seams or adds cost without gain; (b) naively forcing down one-sided `v1` in frozen latent space (Sec 4.2, 8-box sensitivity) backfires by shifting $E/R$ downward into the faded-edge regime and increasing repetition `M4`. **Status: `pass`.**
- **Which novelty type do we claim?** Training-free topology-aligned pipeline, open physical RTE benchmark with 13-ablation dissection, and an empirical methodological insight on two-sided crease evaluation (zero claims of "first" or "novel"). **Status: `pass`.**

### 2.2 Clarity
- **Is the work reproducible from the text?** Yes. Exact carton dimensions, canvas sizes, padding modes, SDEdit strength, high-pass $\sigma$, margin-sparsity threshold, J3 step schedule, 33³ LUT profile, seeds, and SHA-256 weight pins are documented in Sec 2 and **S1 Text**. **Status: `pass`.**
- **Does every module have a motivation?** Yes. Subsections 2.2.1–2.2.5 each follow Motivation → Design → Technical advantage. **Status: `pass`.**
- **Are terms and notation consistent?** Yes. Every concept matches `docs/PAPER_STORY.md` §6 (internal codes `full`/`k3` appear only once in **S1 Text** for repo mapping; all main text uses `DieLineDiff` and plain-English names before labels). **Status: `pass`.**
- **Does each paragraph carry one message, end on its takeaway, and pass the first-and-last-sentence test?** Verified in Section 3 below; all seven limitations in Sec 4.4 are cleanly split into numbered, labelled items distinguishing method limitations (1–3) from scope boundaries (4–7). **Status: `pass`.**
- **Do prose names match figure labels?** Yes (`DieLineDiff`, `B2-regional-M`, `B2-regional`, `B2-post`, `B2`, `Paint3D`, `SyncMVD`, `A1–A13` match Codex Task 54 instructions verbatim). **Status: `pass` (final visual check once Codex Task 54 & Claude PPT figures land).**

### 2.3 Strength of results
- **Is the gain meaningful, not marginal?** Yes: 18/18 Holm-significant wins across all six 2D/3D baselines on `7-seam SDR`, `7-seam LPIPS`, and `M3` bleed (`40/40` boxes won on `SDR` and `M2` against every planar baseline; `−3.09` to `−15.35` SDR reduction; `+7.3` to `+45.5 pp` bleed gain). **Status: `pass`.**
- **Is it consistent across datasets and settings?** Consistent across all three seeds (`42, 1234, 2026`), both continuity strata (`20` continuous / `20` non-continuous), original 12-seam/bleed metrics (`9/9`), and out-of-domain stress briefs (`S2-001..010`) on seams and bleed. **Status: `pass`.**
- **Are failures reported?** Yes, prominently and honestly: (1) `v1` non-inferiority failure (`1.455` vs `1.343`) and `B–R` sole dominance (`41/120 = 34.2%`); (2) modest `d` difference vs `B2-regional-M` (`−0.053`, BCa CI crossing zero); (3) `A1` and `A10` scoring lower than DieLineDiff on both `d` and blur rate, linking J3's 3.0 mm mask directly to cap-side relative fading (`F–T(T)` `0.615 → 0.796`, `B–Btm(Btm)` `0.804 → 1.034`); (4) severe stress-test cap blur (`90.0% / 70.0%`); (5) null ablations `A3, A5, A12, A13` and lower proxy scores (`HPS v2`, `ImageReward`) than unconstrained `B2-post`. **Status: `pass`.**

### 2.4 Completeness
- **Are key comparisons, baselines, and metrics present?** Yes: six baselines spanning flat ControlNet, post-hoc LUT, flat regional, prompt-matched regional, and two 3D mesh texturing frameworks (`SyncMVD`, `Paint3D`), plus 13 single-factor ablations and comprehensive seam, bleed, crease, semantic, repetition, gamut, and runtime metrics. **Status: `pass`.**
- **Are sensitivity analyses there?** Yes: seed variance decomposition (**S2 Table**), continuity stratification (**S2 Table**), dual aggregation check (O vs B in **Table 3** and **S4 Table**), out-of-domain stress test (**Table 4**), and controlled 8-box development-set guidance sweep (Sec 4.2, **S4 Table**). **Status: `pass`.**
- **Is the data challenging and representative enough?** 40 held-out briefs across 10 agricultural categories + 10 high-contrast food stress briefs test both wraparound and panel-independent layouts, though restricted to a single RTE geometry (explicitly bounded in Sec 4.4 #4). **Status: `pass` (bounded as scope).**

### 2.5 Soundness
- **Is the setting realistic?** Yes: physical 4 px/mm grid, 3.0 mm offset bleed, `ISOcoated_v2_eci.icc` FOGRA39 profile, identical deterministic `preflight` across all methods, single RTX 3090 24 GB. **Status: `pass`.**
- **Are any assumptions unreasonable?** No. Statistical inference uses independent brief-boxes ($N = 40$) rather than correlated seeds; confirmatory Holm-corrected tests are strictly separated from descriptive and exploratory (`exploratory, not pre-specified`) two-sided analyses. **Status: `pass`.**
- **Is it robust without per-case tuning?** Yes: all 40 test briefs × 3 seeds and 10 stress briefs run with one fixed configuration (`SHA-256` pinned) without per-brief hyperparameter adjustment. **Status: `pass`.**
- **Do the benefits outweigh the new limitations?** Yes for structural prepress continuity and bleed delivery, while `B–R` concentration and J3 cap-margin fading are explicitly disclosed as real method limitations rather than minimized. **Status: `pass`.**

### Open Non-Prose Items Before Final Submission (`needs external asset / author input`)
- **[Pending — Codex Task 54]** Final TIFF/PDF/PNG files for **Fig 3–6**, **S1–S2 Figs**, **Fig 1** 1:1 assets, and `docs/DATA_RELEASE_PLAN.md`.
- **[Pending — Claude]** Final PowerPoint files for **Fig 1** and **Fig 2**, plus peer review of this PR.
- **[Pending — Author]** Fill `[AUTHOR: …]` placeholders (author list, affiliations, Data Availability Zenodo DOI, Funding Statement in portal, Competing Interests, CRediT Author Contributions, Acknowledgments).

---

## 3. Paragraph-Level Flow Check (Opening Topic → Closing Takeaway)

| Section / Paragraph | Role | Opening Focus | Closing Takeaway | Status |
| --- | --- | --- | --- | --- |
| Sec 1 P1 | Context & stakes | RTE cartons dominate retail/rural agricultural packaging | Print-ready die-lines require embedding topology and prepress rules in synthesis | Pass |
| Sec 1 P2 | Challenge (2D) | General 2D diffusion & layout pipelines treat sheets as flat rectangles | Existing 2D/panoramic methods target spheres or periodic tiles, not cartons with bleed | Pass |
| Sec 1 P3 | Challenge (3D + metrics) | Multi-view 3D texturing enforces 3D adjacency but has geometric/runtime/metric gaps | Existing visual auditing lacks a two-sided physical measure of crease fidelity | Pass |
| Sec 1 P4 | Solution | Introduces training-free DieLineDiff on frozen SDXL (**Fig 1**) | Registers 7 non-native seams & bleed natively at roughly half 3D runtime | Pass |
| Sec 1 P5 | Evidence & contributions | Summarizes 40-brief objective benchmark + honest `v1` twist | 3 verifiable contributions (pipeline, benchmark/13 ablations, two-sided analysis) | Pass |
| Sec 3.1 P1 | Evidence (primary) | DieLineDiff beats all 3 primary planar baselines (9/9) | Topology alignment yields consistent gains even with matched prompts | Pass |
| Sec 3.1 P2 | Evidence (auxiliary) | DieLineDiff surpasses `B2`, `SyncMVD`, `Paint3D` (9/9) | 2D topology coordinates avoid 3D seam steps and bleed collapse | Pass |
| Sec 3.1 P3 | Guardrails & strata | Checks continuity strata, `CLIPScore`, `M4`, `raw OOG%`, proxies, runtime | Seam/bleed gains respect semantic, printability, and single-GPU budgets | Pass |
| Sec 3.2 P1 | Ablations (ring/buffer) | Asks which modules drive improvements (`A1, A2, A4`) | Circular wraparound, read-only caps, and open buffers form structural backbone | Pass |
| Sec 3.2 P2 | Ablations (cap stage) | Examines cap abutment, high-pass init, J3 uplift, prompts (`A7–A10`) | Cap fidelity requires combining halo-free geometry with texture init and uplift | Pass |
| Sec 3.2 P3 | Ablations (null/excluded) | Documents counterproductive/neutral hooks (`A6, A11, A5, A12, A3, A13`) | Clarifies exactly which modules carry empirical weight | Pass |
| Sec 3.3 P1 | Failure (`v1` & `B–R`) | Honest report of `v1` non-inferiority failure + `B–R` 41/120 dominance | Reflects real mild concentration defect on `B–R`, not random noise | Pass |
| Sec 3.3 P2 | Two-sided across 7 methods | Asks why baselines score low on `v1`; leads with blur rate (`−6.6 pp`) vs `B2-regional-M` | Heavy near-crease attenuation explains baselines' low one-sided scores | Pass |
| Sec 3.3 P3 | Ring vs cap & `A1`/`A10` | Splits side-ring vs cap-side $E/R$ and reports `A1`/`A10` outperforming DieLineDiff | Lower asymmetry vs baselines stems from frozen-ring regime, not one module | Pass |
| Sec 3.4 P1 | Stress test | Evaluates 10 unseen food categories (`S2-001..010`, seed 7777) | High-contrast cap transitions stand out as the main out-of-domain vulnerability | Pass |
| Sec 4.1 | New understanding | Crease fidelity is two-sided; uniform folds are not penalized by `v1` | Packaging benchmarks should pair `v1` with blur rate and two-sided `d` | Pass |
| Sec 4.2 | Sensitivity trade-off | Controlled 8-box dev sweep (seed 42, descriptive) | Aggressively suppressing `v1` trades fold symmetry and diversity for a lower score | Pass |
| Sec 4.3 P1–P2 | Prior work & impact | Positions DieLineDiff between panoramic 2D and 3D texturing; single-GPU access | Negative ablations (`A6, A11`) underscore empirical testing of training-free hooks | Pass |
| Sec 4.4 | Limitations & scope | 7 numbered, labelled items (3 method defects + 4 scope boundaries) | Each defect tied directly to concrete next steps; scope cleanly bounded | Pass |

---

## 4. Claim–Evidence Map & Boundary Compliance

- `Claim: DieLineDiff beats all 6 baselines on 7-seam SDR, 7-seam LPIPS, and M3 bleed (18/18 Holm-significant) in 54.7 s on RTX 3090 | Evidence: Table 1, Fig 3, Fig 6, S1–S2 Tables, STEP2.md | Status: supported`
- `Claim: Circular padding (A1), sequential frozen-ring caps (A2), open vertical bleed buffers (A4), halo-free cap abutment (A7), high-pass seeding (A8), and J3 uplift (A10) drive specific seam/bleed/cap-density gains, while A3/A5/A12/A13 are neutral/localized and A6/A11 are excluded | Evidence: Table 2, Fig 4, S3 Table, STEP2.md | Status: supported`
- `Claim: DieLineDiff fails non-inferiority on one-sided v1 (1.455 vs 1.343), led by B–R sole maximum in 41/120 runs (34.2%) | Evidence: Table 1, Table 3, S4 Table, STEP2.md, paper-evidence/fold-dominance.csv | Status: supported`
- `Claim: Among 7 compared methods, DieLineDiff has the lowest descriptive blur rate (9.3%, exploratory −6.6 pp vs B2-regional-M, p=0.00024) and auxiliary smallest d (0.362, BCa CI vs B2-regional-M crossing zero), while A1 and A10 score lower on both and A10 links J3's 3.0 mm mask to cap-side relative fading | Evidence: Table 3, Fig 5a, S4 Table, TWO-SIDED-TEST.md, paper-evidence/two-sided-summary.csv, two-sided-paired.csv | Status: supported`
- `Claim: Directly pushing down v1 on an 8-box dev subset (seed 42, descriptive) grows reference RMS (+13.4%–+23.9%) faster than near-crease RMS (+4.5%–+6.5%), lowering ring E/R (0.967→0.762–0.853) and raising M4 (+0.012–+0.023) | Evidence: Fig 5b, S4 Table, paper-evidence/route-b2-band-decomposition.csv | Status: supported (descriptive)`

**Hard-boundary audit (`paper/manuscript.md` & `paper/supporting-information.md`):**
- Mentions of blind review or preregistration: **0**.
- Mentions of abandoned routes (`RK1J`, `UniFold`, `C1a`, `K4`, `H2`, `Route B2`): **0**.
- Claims of human perception / consumer preference: **0** (explicitly disclaimed).
- Claims of `v1` superiority/non-inferiority or "penalizing uniform folds": **0**.
- Unverified or fabricated references in `paper/references.bib`: **0** (56/56 verified; 56/56 cited in `paper/manuscript.md`).
