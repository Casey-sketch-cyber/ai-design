# Five-Dimensional Adversarial Self-Review & Readability Report (`paper/manuscript.md` — Final Polish R4)

> 本报告按 `paperwrite`（`research-paper-story-writing/SKILL.md` §8–§11）、`tasks/59-gemini-final-polish.md` 与 PR #55 Claude 审查意见更新，包含：1) 终稿 `readability_report.py` 实测输出；2) 五维对抗式自审；3) 逐段首尾句逻辑流测试；4) 任务 59 投稿前收尾与 Word 稿核验记录。

---

## 1. Readability Budget Report (`tools/readability_report.py paper/manuscript.md`)

执行上游脚本 `paperwrite/tools/readability_report.py`（剔除表格、图注/表注、独立公式与 `[@key]` 引文，仅统计正文散文）实测结果如下：

```text
Section     words  meanSL  maxSL   >35w  num/100w  labels/100w
Introduction    741    23.1     35     0%       4.5          0.0
2            2029    21.3     40     5%       5.9          0.6
3            1631    20.9     35     0%      11.2          0.7
4             832    20.9     33     0%       7.6          0.0
ALL          5233    21.3     40     2%
```

| Readability Measure | `paperwrite` Target | Manuscript Result (Final Polish) | Status |
| --- | --- | --- | --- |
| Mean sentence length (`meanSL`) | ≤ 25 words (20–23 comfortable) | **21.3 words** (`20.9–23.1` across sections) | **PASS** |
| Share of sentences > 35 words (`>35w`) | ≤ 15% (stretch aim < 5%) | **2%** overall (**0%** in Intro, Results, and Discussion) | **PASS** |
| Longest sentence (`maxSL`) | ≤ 40–50 words | **40 words** (`35` in Intro & Results, `33` in Discussion) | **PASS** |
| Numbers per 100 words in Results (`Sec 3`) | ≤ 8–12 | **11.2** | **PASS** |
| Technical labels per 100 words (`Sec 3–4`) | ≤ 2.0 | **0.7** (Sec 3), **0.0** (Sec 4) | **PASS** |
| Abstract length & headline numbers (*PLOS ONE*) | ≤ 300 words, ≤ 6 key numbers | **260 words**, **6 numbers** (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`, `0.362`) | **PASS** |

*修订过程记录*：
- **R1（任务 53）**：完成英文初稿，`5,137` 词、`meanSL 20.5`、`>35w 2%`、`Results num/100w 11.5`。
- **R2（任务 55）**：重排图号、清零内部代号与路径、收回 5 处无证据因果判断、调整贡献 2；`5,171` 词、`meanSL 21.1`、`>35w 2%`、`Results num/100w 11.2`。
- **R3（任务 57）**：修正 `preflight_atlas` 与 `flap_edge_pct` 事实描述、校准局限性第 1 条、同步全部图注、接入官方 `plos.csl` 与 Word 模板生成 `paper/submission/manuscript.docx` 与 `CHECKLIST.md`；`5,231` 词、`meanSL 21.3`、`>35w 2%`。
- **R4（任务 59 投稿前收尾）**：更正 S1 Text 与正文 2.4 节 LPIPS 骨干网络为 `AlexNet`（`lpips.LPIPS(net="alex", version="0.1")`），限定摘要“胜出”范围为 `on the primary seam and bleed metrics`，同步 Fig 5 图注至 `paper-figures-v3` 菱形双侧端点图例，接入任务 58 补充材料与 Fig 5 v3 的精确链接/SHA-256，起草一页内英文 cover letter，完整保留 Claude 已写入的作者、单位、资助、利益冲突与 CRediT 声明并重建 `paper/submission/manuscript.docx`（OOXML 核验全部作者上标正确显示）。全文维持 `5,233` 词、`meanSL = 21.3`、`maxSL = 40`、`>35w = 2%`（Intro / Results / Discussion 均为 **0%**）。

---

## 2. Five-Dimensional Adversarial Self-Review (`paperwrite` §9)

### 2.1 Contribution
- **What new knowledge do readers gain?** (a) Enforcing 3D folding topology and open vertical bleed buffers directly inside frozen 2D diffusion (circular side-ring convolutions + read-only sequential 2× cap outpainting) cuts non-native seam discontinuities by 2.7×–9.3× and lifts dual-criterion bleed fill to 52.0% on one 24 GB GPU without training; (b) evaluating crease fidelity with a one-sided excess-energy index (`v1`) flags near-crease density concentration (most often set on `B–R`) while remaining insensitive to near-crease fading ($E < R$), which dominates baseline outputs. **Status: `pass`.**
- **Is the failure meaningful and the idea non-obvious?** Yes: planar baselines break non-native seams (`SDR 4.91–6.78`) and truncate bleed (`32.5%–44.7%`), 3D mesh texturing suffers heavy near-crease fading (`56.3%–67.8%` blur) at double the runtime (`105.7–110.2 s`), while ablations show MultiDiffusion (`A2`), StyleAligned (`A6`), and SEGA (`A11`) degrade seams or add cost without gain, and direct latent suppression of `v1` (Sec 4.2) shifts ring $E/R$ downward and increases repetition `M4`. **Status: `pass`.**

### 2.2 Clarity
- **Reproducibility & factual accuracy:** Exact carton dimensions, canvas sizes, padding modes, SDEdit strength, high-pass $\sigma$, margin-sparsity threshold, cap texture uplift schedule, 33³ LUT profile, exact `preflight_atlas` fixed-region rules, exact `flap_edge_pct` threshold (`0.10`), **AlexNet-based LPIPS v0.1** (`lpips.LPIPS(net="alex", version="0.1")`), seeds, and SHA-256 weight pins are verified directly against source code and documented in Sec 2 and **S1 Text**. **Status: `pass`.**
- **Consistency with final figures & submission artifacts:** Every caption (`Fig 1`–`Fig 6`, `S1 Fig`, `S2 Fig`) matches finalized figure assets (including `paper-figures-v3` Fig 5 diamond two-sided markers) strictly on frozen `preflight` outputs. `paper/submission/manuscript.docx` passes full OOXML audit with properly rendered author affiliation superscripts (`<w:vertAlign w:val="superscript"/>`), double spacing, continuous line numbering, page numbers, ≤ 3 heading levels, 56 numbered Vancouver references, and 4 editable black-text tables. **Status: `pass`.**

### 2.3 Strength of results
- **Effect magnitude & consistency:** 18/18 Holm-significant wins across all six baselines on primary seam (`7-seam SDR`, `7-seam LPIPS`) and bleed (`M3`) metrics (`40/40` on `SDR` and `M2` vs. planar baselines), explicitly scoped to primary seam and bleed metrics in both Abstract and main text; consistent across seeds (`42, 1234, 2026`), continuity strata (`20/20`), original 12-seam/bleed metrics (`9/9`), and out-of-domain stress briefs (`S2-001..010`) on seams and bleed. **Status: `pass`.**
- **Honest failure reporting:** `v1` non-inferiority failure (`1.455` vs. `1.343`) and `B–R` box-maximum frequency (`34.2%`), modest auxiliary `d` difference vs. `B2-regional-M` (BCa CI crossing zero), `A1`/`A10` lower descriptive `d` and blur rate (exploratory `A10` contrast described cautiously as *consistent with* cap-side fading), stress-test cap blur (`90.0% / 70.0%`), null ablations (`A3, A5, A12, A13`), and lower proxy scores than unconstrained `B2-post`. **Status: `pass`.**

### 2.4 Completeness
- Six baselines, 13 ablations (`A1–A13`), variance decomposition (**S2 Table**), continuity stratification (**S2 Table**), O vs. B dual aggregations (**Table 3**, **S4 Table**), out-of-domain stress test (**Table 4**), controlled 8-box sensitivity trade-off (Sec 4.2, **Fig 6b**, **S4 Table**), separate Supporting Information workbooks & dataset (`S1_Table.xlsx`–`S4_Table.xlsx`, `S1_Data.zip` in `paper-supplement-v1`), and one-page *PLOS ONE* cover letter (`paper/submission/cover-letter.md`). **Status: `pass`.**

### 2.5 Soundness
- Single fixed `SHA-256`-pinned configuration without per-brief tuning; independent brief-boxes ($N = 40$) as inference unit; confirmatory Holm tests strictly separated from descriptive/exploratory comparisons; all unsupported causal/mechanistic phrasings retracted; zero fabricated references or hype words. **Status: `pass`.**

---

## 3. Paragraph-Level Flow Check (Opening Topic → Closing Takeaway)

| Section / Paragraph | Role | Opening Focus | Closing Takeaway | Status |
| --- | --- | --- | --- | --- |
| Sec 1 P1 | Context & stakes | RTE cartons dominate retail/rural agricultural packaging | Print-ready die-lines (white glue flap & solid-color tuck/dust flaps) require topology-aware synthesis | Pass |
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

## 4. Task 59 Final-Polish Verification Audit

1. **LPIPS backbone correction (`AlexNet` v0.1):** Verified against `code/dielinediff/metrics/learned.py:62` (`lpips.LPIPS(net="alex", version="0.1")`). Corrected in `paper/supporting-information.md` (S1 Text §1 & §3) and stated explicitly in `paper/manuscript.md` (Sec 2.4). Scan confirms **0 occurrences** of `VGG` across `paper/manuscript.md` and `paper/supporting-information.md`.
2. **Abstract scoping:** Updated to `"It statistically outperforms all six planar and multi-view baselines on the primary seam and bleed metrics, while ablations isolate how the topology and bleed-buffer modules drive these gains."` (260 words ≤ 300; 6 headline numbers).
3. **Fig 5 v3 caption sync:** Updated `paper/manuscript.md` Fig 5 caption to describe circles (directional endpoints) and diamonds (four two-sided endpoints plotted with raw `Ablation − DieLineDiff` sign), filled vs. open Holm significance markers.
4. **Supplement & Figure manifest integration:** All Task 58 assets (`S1_Table.xlsx`–`S4_Table.xlsx`, `S1_Data.zip` in `paper-supplement-v1`; `Fig5.tif` in `paper-figures-v3`) plus `paper-figures-v2` assets integrated with exact byte sizes, URLs, and SHA-256 digests into `paper/submission/CHECKLIST.md` and `paper/submission/README.md`, with `Fig1.tif`/`Fig2.tif` explicitly tracked for Codex Task 60 (`paper-figures-claude-v1`).
5. **Cover letter (`paper/submission/cover-letter.md`):** Concise one-page English letter (453 words), zero hype words, zero suggested/opposed reviewers, signed by corresponding author Zhantu Liang with both confirmed affiliations and `[AUTHOR: e-mail]`, Zenodo DOI `[AUTHOR: DOI]`, stating no prior submission, no funding, no competing interests, ethics N/A, and AI disclosure.
6. **Preserved author declarations & rebuilt `paper/submission/manuscript.docx`:** Claude's 2026-12-10 author, affiliation, funding, competing-interest, CRediT, and Acknowledgments entries preserved verbatim. Rebuilt `manuscript.docx` via `bash paper/submission/build.sh` (`pandoc 3.14`); OOXML audit verified:
   - Author superscripts rendered via `<w:vertAlign w:val="superscript"/>` (`Tianhua Zhao¹`, `Zhantu Liang²,³*`, affiliations `¹`, `²`, `³`).
   - All XML valid, continuous line numbers, centered footer page numbers, double-spaced Times New Roman 12 pt, ≤ 3 heading levels, 4 editable `<w:tbl>` tables, 56 numbered Vancouver references (`0` raw `[@...]` tags), 56/56 BibTeX cited, **0** internal leaks or boundary violations.
