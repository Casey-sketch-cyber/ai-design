# Five-Dimensional Adversarial Self-Review & Readability Report (`paper/manuscript.md` — R2)

> 本报告按 `paperwrite`（`research-paper-story-writing/SKILL.md` §8–§11）、`tasks/55-gemini-manuscript-r2.md` 与 PR #51 Claude 审查意见（4 条）更新，包含：1) 修订后 `readability_report.py` 实测输出；2) 五维对抗式自审（Contribution / Clarity / Strength of results / Completeness / Soundness）；3) 逐段首尾句逻辑流测试；4) 核心主张—证据映射与任务 55 逐条核验。

---

## 1. Readability Budget Report (`tools/readability_report.py paper/manuscript.md`)

执行上游脚本 `paperwrite/tools/readability_report.py`（剔除表格、图注/表注、独立公式与 `[@key]` 引文，仅统计正文散文）实测结果如下：

```text
Section     words  meanSL  maxSL   >35w  num/100w  labels/100w
Introduction    733    22.8     35     0%       4.5          0.0
2            1976    20.7     40     4%       6.0          0.6
3            1631    20.9     35     0%      11.2          0.7
4             831    20.9     33     0%       7.6          0.0
ALL          5171    21.1     40     2%
```

| Readability Measure | `paperwrite` Target | Manuscript Result (R2) | Status |
| --- | --- | --- | --- |
| Mean sentence length (`meanSL`) | ≤ 25 words (20–23 comfortable) | **21.1 words** (`20.7–22.8` across sections) | **PASS** |
| Share of sentences > 35 words (`>35w`) | ≤ 15% (stretch aim < 5%) | **2%** overall (**0%** in Intro, Results, and Discussion) | **PASS** |
| Longest sentence (`maxSL`) | ≤ 40–50 words | **40 words** (`35` in Intro & Results, `33` in Discussion) | **PASS** |
| Numbers per 100 words in Results (`Sec 3`) | ≤ 8–12 | **11.2** (improved from `11.5`) | **PASS** |
| Technical labels per 100 words (`Sec 3–4`) | ≤ 2.0 | **0.7** (Sec 3), **0.0** (Sec 4) | **PASS** |
| Abstract length & headline numbers (*PLOS ONE*) | ≤ 300 words, ≤ 6 key numbers | **256 words**, **6 numbers** (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`, `0.362`) | **PASS** |

*修订过程记录*：
- **R1（任务 53）**：首稿经可读性精简后达 `5,137` 词、`meanSL 20.5`、`>35w 2%`、`Results num/100w 11.5`。
- **R2（任务 55）**：按 PR #51 的 4 条意见完成图号重排（移除正文中 6 条短占位行 `[Figure by ...]` 使脚本不再混入伪短句）、清理内部代号与路径、收回 5 处无证据因果/机理判断、将贡献 2 改为 `We release …`；拆分 1.5 与 4.4 中的两处微长句后，Intro / Results / Discussion 三节的 `>35w` 全部降至 **0%**，全文维持 `meanSL = 21.1`、`maxSL = 40`、`>35w = 2%`。

---

## 2. Five-Dimensional Adversarial Self-Review (`paperwrite` §9)

### 2.1 Contribution
- **What new knowledge do readers gain?** Readers gain two concrete insights: (a) enforcing 3D folding topology and flat bleed buffers directly inside frozen 2D diffusion (circular side-ring convolutions + read-only sequential 2× cap outpainting) cuts non-native seam discontinuities by 2.7×–9.3× and lifts dual-criterion bleed fill to 52.0% on a single 24 GB GPU without fine-tuning; (b) evaluating fold-line texture fidelity with a one-sided excess-energy index (`v1`) alone flags genuine near-crease concentration (`B–R`) while remaining insensitive to near-crease fading ($E < R$), which dominates baseline outputs. **Status: `pass`.**
- **Is the failure we address meaningful and not trivial?** Yes. Planar baselines break across all seven non-native folded seams (`SDR = 4.91–6.78`) and truncate bleed (`32.5%–44.7%`); 3D mesh texturing suffers severe sharp-fold blurring (`56.3%–67.8%` blur rate), poor flat bleed (`6.5%–33.2%`), and roughly double the runtime (`105.7–110.2 s`). **Status: `pass`.**
- **Is the idea non-obvious, or is the gain predictable?** Non-obvious in two ways demonstrated by ablations: (a) simply adapting MultiDiffusion (`A2`) or stacking popular training-free hooks like StyleAligned (`A6`) and SEGA (`A11`) degrades seams or adds cost without gain; (b) naively forcing down one-sided `v1` in frozen latent space (Sec 4.2, 8-box sensitivity) backfires by shifting $E/R$ downward into the faded-edge regime and increasing repetition `M4`. **Status: `pass`.**
- **Which novelty type do we claim?** Training-free topology-aligned pipeline, released physical RTE benchmark with 13-ablation dissection (`We release …`, aligned with the Data Availability Statement), and an empirical methodological insight on two-sided crease evaluation (zero claims of "first" or "novel"). **Status: `pass`.**

### 2.2 Clarity
- **Is the work reproducible from the text?** Yes. Exact carton dimensions, canvas sizes, padding modes, SDEdit strength, high-pass $\sigma$, margin-sparsity threshold, cap texture uplift step schedule, 33³ LUT profile, seeds, and SHA-256 weight pins are documented in Sec 2 and **S1 Text**, with all repository module mappings moved cleanly into **S1 Text**. **Status: `pass`.**
- **Does every module have a motivation?** Yes. Subsections 2.2.1–2.2.5 each follow Motivation → Design → Technical advantage, with unsupported claims (e.g., tiled VAE stripe speculation) removed. **Status: `pass`.**
- **Are terms and notation consistent?** Yes. Every concept matches `docs/PAPER_STORY.md` §6; internal codes (`K3`, `J3`, `U1`), task IDs, collaborator names, and repository paths (`code/`, `docs/`, `data/`) have been completely scrubbed from `paper/manuscript.md` (`cap texture uplift` used uniformly throughout). **Status: `pass`.**
- **Does each paragraph carry one message, end on its takeaway, and pass the first-and-last-sentence test?** Verified in Section 3 below; all seven limitations in Sec 4.4 are cleanly split into numbered, labelled items distinguishing method limitations (1–3) from scope boundaries (4–7). **Status: `pass`.**
- **Do prose names and figure order match PLOS ONE and figure outputs?** Yes. First-citation order is strictly monotonic (`Fig 1 → Fig 2 → Fig 3 → Fig 4 → Fig 5 → Fig 6`, `S1 Fig → S2 Fig`), synchronized with Codex Task 56 (`Fig 3` main → `Fig 4` original-pixel board → `Fig 5` rank-biserial ablation plot → `Fig 6` two-sided crease plot) and Claude's PowerPoint `Fig 1–2`. **Status: `pass`.**

### 2.3 Strength of results
- **Is the gain meaningful, not marginal?** Yes: 18/18 Holm-significant wins across all six 2D/3D baselines on `7-seam SDR`, `7-seam LPIPS`, and `M3` bleed (`40/40` boxes won on `SDR` and `M2` against every planar baseline; `−3.09` to `−15.35` SDR reduction; `+7.3` to `+45.5 pp` bleed gain). **Status: `pass`.**
- **Is it consistent across datasets and settings?** Consistent across all three seeds (`42, 1234, 2026`), both continuity strata (`20` continuous / `20` non-continuous), original 12-seam/bleed metrics (`9/9`), and out-of-domain stress briefs (`S2-001..010`) on seams and bleed. **Status: `pass`.**
- **Are failures reported?** Yes, prominently and honestly: (1) `v1` non-inferiority failure (`1.455` vs `1.343`) and `B–R` sole dominance (`41/120 = 34.2%`); (2) modest `d` difference vs `B2-regional-M` (`−0.053`, BCa CI crossing zero); (3) `A1` and `A10` scoring lower than DieLineDiff on both `d` and blur rate, with exploratory `A10` contrast carefully described as *consistent with* cap-side relative fading outside the masked 3.0 mm crease zone; (4) severe stress-test cap blur (`90.0% / 70.0%`); (5) null ablations `A3, A5, A12, A13` and lower proxy scores (`HPS v2`, `ImageReward`) than unconstrained `B2-post`. **Status: `pass`.**

### 2.4 Completeness
- **Are key comparisons, baselines, and metrics present?** Yes: six baselines spanning flat ControlNet, post-hoc LUT, flat regional, prompt-matched regional, and two 3D mesh texturing frameworks (`SyncMVD`, `Paint3D`), plus 13 single-factor ablations and comprehensive seam, bleed, crease, semantic, repetition, gamut, and runtime metrics. **Status: `pass`.**
- **Are sensitivity analyses there?** Yes: seed variance decomposition (**S2 Table**), continuity stratification (**S2 Table**), dual aggregation check (O vs B in **Table 3** and **S4 Table**), out-of-domain stress test (**Table 4**), and controlled 8-box development-set guidance sweep (Sec 4.2, **S4 Table**). **Status: `pass`.**
- **Is the data challenging and representative enough?** 40 held-out briefs across 10 agricultural categories + 10 high-contrast food stress briefs test both wraparound and panel-independent layouts, though restricted to a single RTE geometry (explicitly bounded in Sec 4.4 #4). **Status: `pass` (bounded as scope).**

### 2.5 Soundness
- **Is the setting realistic?** Yes: physical 4 px/mm grid, 3.0 mm offset bleed, `ISOcoated_v2_eci.icc` FOGRA39 profile, identical deterministic `preflight` across all methods, single RTX 3090 24 GB. **Status: `pass`.**
- **Are any assumptions unreasonable or causal claims over-reached?** No. All five unsupported causal or mechanistic phrasings identified in PR #51 have been retracted or calibrated (`likely` grounded in measured fading for oblique 3D views; tiled VAE stripe claim deleted; `"rather than random noise"` deleted; `"stems from the frozen-ring regime"` deleted; `"directly induces"` softened to `"is consistent with"` for exploratory `A10`). Statistical inference uses independent brief-boxes ($N = 40$) with confirmatory Holm-corrected tests strictly separated from descriptive and exploratory analyses. **Status: `pass`.**
- **Is it robust without per-case tuning?** Yes: all 40 test briefs × 3 seeds and 10 stress briefs run with one fixed configuration (`SHA-256` pinned) without per-brief hyperparameter adjustment. **Status: `pass`.**
- **Do the benefits outweigh the new limitations?** Yes for structural prepress continuity and bleed delivery, while `B–R` concentration and cap-margin relative fading are explicitly disclosed as real method limitations. **Status: `pass`.**

### Open Non-Prose Items Before Final Submission (`needs external asset / author input`)
- **[In progress — Codex Task 56]** Re-numbered and updated TIFF/PDF/PNG figures (`Fig 3–6`, `S1–S2 Figs`, preflight-consistent `Fig 1` assets) under `paper-figures-v2`.
- **[In progress — Claude]** Final PowerPoint files for **Fig 1** and **Fig 2**, plus review of Task 55 (`gemini/manuscript-r2`) and Task 56 (`codex/figure-revisions`).
- **[Pending — Author]** Fill `[AUTHOR: …]` placeholders (author list, affiliations, Data Availability GitHub release tag & Zenodo DOI executing `docs/DATA_RELEASE_PLAN.md`, Funding Statement in portal, Competing Interests, CRediT Author Contributions, Acknowledgments).

---

## 3. Paragraph-Level Flow Check (Opening Topic → Closing Takeaway)

| Section / Paragraph | Role | Opening Focus | Closing Takeaway | Status |
| --- | --- | --- | --- | --- |
| Sec 1 P1 | Context & stakes | RTE cartons dominate retail/rural agricultural packaging | Print-ready die-lines require embedding topology and prepress rules in synthesis | Pass |
| Sec 1 P2 | Challenge (2D) | General 2D diffusion & layout pipelines treat sheets as flat rectangles | Existing 2D/panoramic methods target spheres or periodic tiles, not cartons with bleed | Pass |
| Sec 1 P3 | Challenge (3D + metrics) | Multi-view 3D texturing enforces 3D adjacency (oblique views *likely* contribute to measured fading) | Existing visual auditing lacks a two-sided physical measure of crease fidelity | Pass |
| Sec 1 P4 | Solution | Introduces training-free DieLineDiff on frozen SDXL (**Fig 1**) | Registers 7 non-native seams & bleed natively at roughly half 3D runtime | Pass |
| Sec 1 P5 | Evidence & contributions | Summarizes 40-brief objective benchmark + honest `v1` twist | 3 verifiable contributions (pipeline, released benchmark/13 ablations, two-sided analysis) | Pass |
| Sec 3.1 P1 | Evidence (primary) | DieLineDiff beats all 3 primary planar baselines (9/9, **Fig 3**) | Topology alignment yields consistent gains even with matched prompts | Pass |
| Sec 3.1 P2 | Evidence (auxiliary) | DieLineDiff surpasses `B2`, `SyncMVD`, `Paint3D` (9/9, **Fig 4**) | 2D topology coordinates avoid 3D seam steps and bleed collapse | Pass |
| Sec 3.1 P3 | Guardrails & strata | Checks continuity strata, `CLIPScore`, `M4`, `raw OOG%`, proxies, runtime | Seam/bleed gains respect semantic, printability, and single-GPU budgets | Pass |
| Sec 3.2 P1 | Ablations (ring/buffer) | Asks which modules drive improvements (`A1, A2, A4`, **Fig 5**) | Circular wraparound, read-only caps, and open buffers form structural backbone | Pass |
| Sec 3.2 P2 | Ablations (cap stage) | Examines cap abutment, high-pass init, cap texture uplift, prompts (`A7–A10`) | Cap fidelity requires combining halo-free geometry with texture init and uplift | Pass |
| Sec 3.2 P3 | Ablations (null/excluded) | Documents counterproductive/neutral hooks (`A6, A11, A5, A12, A3, A13`) | Clarifies exactly which modules carry empirical weight | Pass |
| Sec 3.3 P1 | Failure (`v1` & `B–R`) | Honest report of `v1` non-inferiority failure + `B–R` 41/120 dominance | Reflects mild near-crease density concentration along the `B–R` fold | Pass |
| Sec 3.3 P2 | Two-sided across 7 methods | Asks why baselines score low on `v1`; leads with blur rate (`−6.6 pp`) vs `B2-regional-M` (**Fig 6a**) | Heavy near-crease attenuation explains baselines' low one-sided scores | Pass |
| Sec 3.3 P3 | Ring vs cap & `A1`/`A10` | Splits side-ring vs cap-side $E/R$ and reports `A1`/`A10` outperforming DieLineDiff | Exploratory `A10` contrast is consistent with cap-side fading outside masked 3.0 mm zone | Pass |
| Sec 3.4 P1 | Stress test | Evaluates 10 unseen food categories (`S2-001..010`, seed 7777, **S2 Fig**) | High-contrast cap transitions stand out as the main out-of-domain vulnerability | Pass |
| Sec 4.1 | New understanding | Crease fidelity is two-sided; uniform folds are not penalized by `v1` | Packaging benchmarks should pair `v1` with blur rate and two-sided `d` | Pass |
| Sec 4.2 | Sensitivity trade-off | Controlled 8-box dev sweep (seed 42, descriptive, **Fig 6b**) | Aggressively suppressing `v1` trades fold symmetry and diversity for a lower score | Pass |
| Sec 4.3 P1–P2 | Prior work & impact | Positions DieLineDiff between panoramic 2D and 3D texturing (calibrated `likely` oblique fading); single-GPU access | Negative ablations (`A6, A11`) underscore empirical testing of training-free hooks | Pass |
| Sec 4.4 | Limitations & scope | 7 numbered, labelled items (3 method defects + 4 scope boundaries) | Each defect tied cleanly to evidence and next steps; scope cleanly bounded | Pass |

---

## 4. Claim–Evidence Map, Task 55 Compliance & Hard-Boundary Audit

- `Claim: DieLineDiff beats all 6 baselines on 7-seam SDR, 7-seam LPIPS, and M3 bleed (18/18 Holm-significant) in 54.7 s on RTX 3090 | Evidence: Table 1, Fig 3, Fig 4, S1–S2 Tables, S1 Data | Status: supported`
- `Claim: Circular padding (A1), sequential frozen-ring caps (A2), open vertical bleed buffers (A4), halo-free cap abutment (A7), high-pass seeding (A8), and cap texture uplift (A10) drive specific seam/bleed/cap-density gains, while A3/A5/A12/A13 are neutral/localized and A6/A11 are excluded | Evidence: Table 2, Fig 5, S3 Table, S1 Data | Status: supported`
- `Claim: DieLineDiff fails non-inferiority on one-sided v1 (1.455 vs 1.343), led by B–R sole maximum in 41/120 runs (34.2%) | Evidence: Table 1, Table 3, S4 Table, S1 Data | Status: supported`
- `Claim: Among 7 compared methods, DieLineDiff has the lowest descriptive blur rate (9.3%, exploratory −6.6 pp vs B2-regional-M, p=0.00024) and auxiliary smallest d (0.362, BCa CI vs B2-regional-M crossing zero), while A1 and A10 score lower on both and exploratory A10 is consistent with cap-side fading outside the 3.0 mm mask | Evidence: Table 3, Fig 6a, S4 Table, S1 Data | Status: supported`
- `Claim: Directly pushing down v1 on an 8-box dev subset (seed 42, descriptive) grows reference RMS (+13.4%–+23.9%) faster than near-crease RMS (+4.5%–+6.5%), lowering ring E/R (0.967→0.762–0.853) and raising M4 (+0.012–+0.023) | Evidence: Fig 6b, S4 Table, S1 Data | Status: supported (descriptive)`

**Task 55 R2 Review-Point Compliance (`paper/manuscript.md` & `paper/supporting-information.md`):**
1. **Monotonic first-citation figure order (PLOS ONE):** `Fig 1` (1.4) → `S1 Fig` (2.1) → `Fig 2` (2.2) → `Fig 3` (3.1 P1) → `Fig 4` (3.1 P2) → `Fig 5` (3.2 P1) → `Fig 6a` (3.3 P2) → `S2 Fig` (3.4) → `Fig 6b` (4.2). **Verified: 100% monotonic.**
2. **Internal artifact scrub (`paper/manuscript.md`):** Automated scan confirmed **0 occurrences** of `K3`, `k3`, `Task`/`task`, `Codex`, `Claude`, `PowerPoint`, `J3`, `U1`, `docs/`, `code/`, `data/`, `.py`, `.csv`, `.json`, `.jsonl`, `.yaml`, `STEP2`, `TWO-SIDED`, `route-b2`, `paper-evidence`, `paper/`. Code module paths moved to **S1 Text**; table sources point cleanly to **S1 Data** and the public data repository.
3. **Retraction of 5 unsupported causal/mechanistic claims:**
   - Sec 3.3 P3 `"stems from the frozen-ring regime rather than any single ablation module"` → **deleted**.
   - Sec 3.3 P3 `"thus directly induces cap-side relative fading"` (and Sec 4.4 #2) → **revised to `"is consistent with"`** framed as an exploratory contrast.
   - Sec 3.3 P1 `"rather than random noise"` → **deleted**.
   - Sec 1 P3 `"oblique camera views heavily attenuate texture near sharp 90° creases"` (and Sec 4.3 P1) → **hedged with `"likely"`** grounded in measured near-crease fading.
   - Sec 2.2.1 `"Tiled VAE decoding introduces additional vertical stripe artifacts"` → **deleted**.
4. **Contribution 2 phrasing:** Revised from `"Open physical benchmark … We establish …"` to `"Physical benchmark and 13-ablation study: We release a reproducible 60-brief RTE benchmark … linked in the Data Availability Statement."`

**Hard-boundary audit (`paper/manuscript.md` & `paper/supporting-information.md`):**
- Mentions of blind review or preregistration: **0**.
- Mentions of abandoned routes (`RK1J`, `UniFold`, `C1a`, `K4`, `H2`, `Route B2`): **0**.
- Claims of human perception / consumer preference: **0** (explicitly disclaimed).
- Claims of `v1` superiority/non-inferiority or "penalizing uniform folds": **0**.
- Unverified or fabricated references in `paper/references.bib`: **0** (56/56 verified; 56/56 cited in `paper/manuscript.md`).
- CJK characters in English manuscript & supporting information: **0**.
