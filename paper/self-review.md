# Five-Dimensional Adversarial Self-Review & Readability Report (`paper/manuscript.md` — R3)

> 本报告按 `paperwrite`（`research-paper-story-writing/SKILL.md` §8–§11）、`tasks/57-gemini-manuscript-r3.md` 与 PR #52 Claude 审查意见更新，包含：1) R3 修订后 `readability_report.py` 实测输出；2) 五维对抗式自审；3) 逐段首尾句逻辑流测试；4) 任务 57 事实修正、图注同步与 *PLOS ONE* 投稿包核验记录。

---

## 1. Readability Budget Report (`tools/readability_report.py paper/manuscript.md`)

执行上游脚本 `paperwrite/tools/readability_report.py`（剔除表格、图注/表注、独立公式与 `[@key]` 引文，仅统计正文散文）实测结果如下：

```text
Section     words  meanSL  maxSL   >35w  num/100w  labels/100w
Introduction    741    23.1     35     0%       4.5          0.0
2            2027    21.2     40     5%       5.9          0.6
3            1631    20.9     35     0%      11.2          0.7
4             832    20.9     33     0%       7.6          0.0
ALL          5231    21.3     40     2%
```

| Readability Measure | `paperwrite` Target | Manuscript Result (R3) | Status |
| --- | --- | --- | --- |
| Mean sentence length (`meanSL`) | ≤ 25 words (20–23 comfortable) | **21.3 words** (`20.9–23.1` across sections) | **PASS** |
| Share of sentences > 35 words (`>35w`) | ≤ 15% (stretch aim < 5%) | **2%** overall (**0%** in Intro, Results, and Discussion) | **PASS** |
| Longest sentence (`maxSL`) | ≤ 40–50 words | **40 words** (`35` in Intro & Results, `33` in Discussion) | **PASS** |
| Numbers per 100 words in Results (`Sec 3`) | ≤ 8–12 | **11.2** | **PASS** |
| Technical labels per 100 words (`Sec 3–4`) | ≤ 2.0 | **0.7** (Sec 3), **0.0** (Sec 4) | **PASS** |
| Abstract length & headline numbers (*PLOS ONE*) | ≤ 300 words, ≤ 6 key numbers | **256 words**, **6 numbers** (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`, `0.362`) | **PASS** |

*修订过程记录*：
- **R1（任务 53）**：完成英文初稿，经首轮可读性精简达 `5,137` 词、`meanSL 20.5`、`>35w 2%`、`Results num/100w 11.5`。
- **R2（任务 55）**：按 PR #51 4 条意见重排图号、清零内部代号与路径、收回 5 处无证据因果/机理判断、调整贡献 2 为 `We release …`；`5,171` 词、`meanSL 21.1`、`>35w 2%`、`Results num/100w 11.2`。
- **R3（任务 57）**：按 PR #52 意见逐处更正 `preflight_atlas`（版外与糊口置白，插舌与防尘翼填简报主色平涂、不含图案）与 `flap_edge_pct`（翼片图案边缘泄漏，阈值 `0.10`）事实描述，补入 *PLOS ONE* 伦理不适用声明，将局限性第 1 条 `"stems from"` 改为 `"is most often set by the B–R fold (34.2% of box-seed runs)"`，全面同步 Fig 1–6 与 S2 Fig 图注至最终冻结图件，重排 `References` 至 `Supporting Information` 之前并用 `pandoc 3.14` + 官方 `plos.csl` + `reference.docx` 构建并检验 `paper/submission/manuscript.docx`。全文维持 `5,231` 词、`meanSL = 21.3`、`maxSL = 40`、`>35w = 2%`（Intro / Results / Discussion 均为 **0%**）。

---

## 2. Five-Dimensional Adversarial Self-Review (`paperwrite` §9)

### 2.1 Contribution
- **What new knowledge do readers gain?** (a) Enforcing 3D folding topology and open vertical bleed buffers directly inside frozen 2D diffusion (circular side-ring convolutions + read-only sequential 2× cap outpainting) cuts non-native seam discontinuities by 2.7×–9.3× and lifts dual-criterion bleed fill to 52.0% on one 24 GB GPU without training; (b) evaluating crease fidelity with a one-sided excess-energy index (`v1`) flags near-crease density concentration (most often set on `B–R`) while remaining insensitive to near-crease fading ($E < R$), which dominates baseline outputs. **Status: `pass`.**
- **Is the failure meaningful and the idea non-obvious?** Yes: planar baselines break non-native seams (`SDR 4.91–6.78`) and truncate bleed (`32.5%–44.7%`), 3D mesh texturing suffers heavy near-crease fading (`56.3%–67.8%` blur) at double the runtime (`105.7–110.2 s`), while ablations show MultiDiffusion (`A2`), StyleAligned (`A6`), and SEGA (`A11`) degrade seams or add cost without gain, and direct latent suppression of `v1` (Sec 4.2) shifts ring $E/R$ downward and increases repetition `M4`. **Status: `pass`.**

### 2.2 Clarity
- **Reproducibility & factual accuracy:** Exact carton dimensions, canvas sizes, padding modes, SDEdit strength, high-pass $\sigma$, margin-sparsity threshold, cap texture uplift schedule, 33³ LUT profile, **exact `preflight_atlas` fixed-region rules** (white outside & glue flap, brief primary solid fill on tuck & dust flaps, panels & bleed untouched), exact `flap_edge_pct` threshold (`0.10`), seeds, and SHA-256 weight pins are verified directly against source code and documented in Sec 2 and **S1 Text**. **Status: `pass`.**
- **Consistency with final figures:** Every caption (`Fig 1`–`Fig 6`, `S1 Fig`, `S2 Fig`) matches the finalized figure files (`paper/figures/claude/fig1`, `fig2`, and `paper-figures-v2` / upcoming `v3` `Fig5`) strictly on frozen `preflight` outputs (no white-flap display variant mentioned). **Status: `pass`.**
- **Submission typography:** `paper/submission/manuscript.docx` satisfies *PLOS ONE* single-column, double-spaced Times New Roman 12 pt, continuous line numbering, page numbers, ≤ 3 heading levels, Vancouver square-bracket numbered citations `[1]`, 56 numbered references ordered by first citation, editable black-text tables, and `Fig 1.`–`Fig 6.` captions right after first mention. **Status: `pass`.**

### 2.3 Strength of results
- **Effect magnitude & consistency:** 18/18 Holm-significant wins across all six baselines on `7-seam SDR`, `7-seam LPIPS`, and `M3` bleed (`40/40` on `SDR` and `M2` vs. planar baselines), consistent across seeds (`42, 1234, 2026`), continuity strata (`20/20`), original 12-seam/bleed metrics (`9/9`), and out-of-domain stress briefs (`S2-001..010`) on seams and bleed. **Status: `pass`.**
- **Honest failure reporting:** `v1` non-inferiority failure (`1.455` vs. `1.343`) and `B–R` box-maximum frequency (`34.2%`), modest auxiliary `d` difference vs. `B2-regional-M` (BCa CI crossing zero), `A1`/`A10` lower descriptive `d` and blur rate (exploratory `A10` contrast described cautiously as *consistent with* cap-side fading), stress-test cap blur (`90.0% / 70.0%`), null ablations (`A3, A5, A12, A13`), and lower proxy scores than unconstrained `B2-post`. **Status: `pass`.**

### 2.4 Completeness
- Six baselines (planar + matched regional + 3D multi-view), 13 ablations (`A1–A13`), variance decomposition (**S2 Table**), continuity stratification (**S2 Table**), O vs. B dual aggregations (**Table 3**, **S4 Table**), out-of-domain stress test (**Table 4**), and controlled 8-box sensitivity trade-off (Sec 4.2, **Fig 6b**, **S4 Table**). **Status: `pass`.**

### 2.5 Soundness
- Single fixed `SHA-256`-pinned configuration without per-brief tuning; independent brief-boxes ($N = 40$) as inference unit; confirmatory Holm tests strictly separated from descriptive/exploratory comparisons; all unsupported causal/mechanistic phrasings retracted (including Limitation #1 `"stems from"` → `"is most often set by the B–R fold (34.2% of box-seed runs)"`). **Status: `pass`.**

---

## 3. Paragraph-Level Flow Check (Opening Topic → Closing Takeaway)

| Section / Paragraph | Role | Opening Focus | Closing Takeaway | Status |
| --- | --- | --- | --- | --- |
| Sec 1 P1 | Context & stakes | RTE cartons dominate retail/rural agricultural packaging | Print-ready die-lines (including white glue flap & solid-color tuck/dust flaps) require topology-aware synthesis | Pass |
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
| Sec 4.3 P1–P2 | Prior work & impact | Positions DieLineDiff between panoramic 2D and 3D texturing; single-GPU access | Negative ablations (`A6, A11`) underscore empirical testing of training-free hooks | Pass |
| Sec 4.4 | Limitations & scope | 7 numbered, labelled items (3 method defects + 4 scope boundaries; #1 calibrated) | Each defect tied cleanly to evidence and next steps; scope cleanly bounded | Pass |

---

## 4. Task 57 R3 Verification & PLOS ONE Packaging Audit

1. **`preflight_atlas` & `flap_edge_pct` factual correction (`paper/manuscript.md`, `supporting-information.md`, `number-check.md`, `PAPER_STORY.md`):**
   - Verified directly against `code/dielinediff/metrics/e01b.py` (`preflight_atlas`) and `code/dielinediff/metrics/__init__.py` (`_flap_edges`, `flap_edge_threshold = 0.10`): exterior (`label 0`) & glue flap (`label 7`) set to white `(255, 255, 255)`; tuck (`label 8`) & dust (`label 9`) flaps filled with solid flat brief primary color (`main_color`); panels & bleed untouched.
   - Automated scan confirms **0 remaining occurrences** of `"ink-free"`, `"flap ink leakage"`, `"clears … to white"`, or `"white-flap"` in `paper/manuscript.md`.
2. **Limitation #1 wording:** `"This penalty stems from …"` replaced with `"The box maximum is most often set by the B–R fold (34.2% of box-seed runs; per-side medians 1.098 and 1.137), where mild near-crease density concentration occurs."` (**0 occurrences** of `"stems from"` in `paper/manuscript.md`).
3. **Final figure caption sync (`Fig 1`–`Fig 6`, `S1–S2 Fig`):**
   - `Fig 1`: 2 columns (`L–B` wraparound seam + `3 mm` outer bleed), 3 rows (`B2-regional-M`, `Paint3D`, `DieLineDiff`), center isometric 3D render, integer nearest-neighbor scale alignment, frozen `preflight` only.
   - `Fig 2`: Matches Claude's PowerPoint/SVG diagram element-for-element (color-coded brief, snowflake frozen SDXL, Stage 1 circular wraparound & blue vertical bleed buffers, Stage 2 locked strips, dashed 3.0 mm mask, 3 bottom icons, flat `preflight` atlas & CMYK dots).
   - `Fig 3`: Panels A–D with BCa 95% CIs and Holm asterisks.
   - `Fig 4` & `S2 Fig`: Explicit 2× (`6.4 px/mm`) / 3× (`128/31 px/mm`) integer nearest-neighbor replication and exterior tick marks.
   - `Fig 5`: Direction-aligned rank-biserial correlation $r \in [-1, 1]$ + Holm markers + two-sided endpoint note + right-hand raw $\Delta$ & BCa 95% CI.
   - `Fig 6a`: $\ln(E/R)$ truncated to $[-4, 3]$ with marginal out-of-range counts (508 below $-4$, 3 above $3$).
4. **PLOS ONE Submission Build (`paper/submission/`):**
   - `paper/submission/plos.csl` fetched from official CSL GitHub repo (`SHA-256: 9E4E46B754097CCC48377AEEECCF28E1D58C3FAC169A46CBC7EF8A5FAD97C35F`).
   - `bash paper/submission/build.sh` tested cleanly under Git Bash with `pandoc 3.14` → produced `paper/submission/manuscript.docx` (`46,824` bytes).
   - OOXML audit of `paper/submission/manuscript.docx`: all XML parts valid; `<w:lnNumType w:countBy="1" w:restart="continuous"/>` present; footer `PAGE` field present; double spacing (`480`) in Times New Roman 12 pt black; strictly 3 heading levels (`Title` + `Heading1`–`Heading3`, zero `Heading4`+); 4 editable `<w:tbl>` Word tables; 0 raw `[@...]` remaining; 48 square-bracket Vancouver citations (`[1,2]`, `[3–7]`, ...); 56 numbered `Bibliography` entries (`1.`–`56.`, including corrected `Van Gool L`, `Le Bras RJ`, `ACM SIGGRAPH Asia`) placed above `Supporting Information`; all 6 captions normalized to `Fig 1.`–`Fig 6.`.
   - `paper/submission/CHECKLIST.md` created with every PLOS ONE requirement and `[AUTHOR]` tags.
5. **Hard-boundary & internal-leak scan:**
   - **0** internal artifacts (`K3`, `Task`, `Codex`, `Claude`, `PowerPoint`, `J3`, `U1`, `docs/`, `code/`, `data/`, `.py`, `.csv`, `.json`, `STEP2`, `TWO-SIDED`, `route-b2`, `paper/`) in `paper/manuscript.md`.
   - **0** blind review / preregistration / abandoned routes / hype words / human-perception claims / CJK characters.
   - **56/56** BibTeX references verified and cited.
