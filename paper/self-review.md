# Five-Dimensional Adversarial Self-Review & Readability Report (`paper/manuscript.md` — Focus Revision R5)

> 本报告按 `paperwrite`（`research-paper-story-writing/SKILL.md` §8–§11）、`tasks/61-gemini-focus-revision.md` 与 PR #57 Claude 审查意见更新，包含：1) 修订版 `readability_report.py` 实测输出；2) 五维对抗式自审；3) 逐段首尾句逻辑流测试；4) 任务 61 聚焦压缩与 Word 稿核验记录。

---

## 1. Readability Budget Report (`tools/readability_report.py paper/manuscript.md`)

执行上游脚本 `paperwrite/tools/readability_report.py`（剔除表格、图注/表注、独立公式与 `[@key]` 引文，仅统计正文散文）实测结果如下：

```text
Section     words  meanSL  maxSL   >35w  num/100w  labels/100w
Introduction    688    22.1     35     0%       4.8          0.0
2            2029    21.3     40     5%       5.9          0.6
3            1199    21.3     35     0%      10.8          1.1
4             507    21.7     35     0%       4.1          0.2
ALL          4423    21.5     40     2%
```

| Readability Measure | `paperwrite` Target | Manuscript Result (Focus Revision R5) | Status |
| --- | --- | --- | --- |
| Mean sentence length (`meanSL`) | ≤ 25 words (20–23 comfortable) | **21.5 words** (`21.3–22.1` across sections) | **PASS** |
| Share of sentences > 35 words (`>35w`) | ≤ 15% (stretch aim < 5%) | **2%** overall (**0%** in Intro, Results, and Discussion) | **PASS** |
| Longest sentence (`maxSL`) | ≤ 40–50 words | **40 words** (`35` in Intro, Results, and Discussion) | **PASS** |
| Numbers per 100 words in Results (`Sec 3`) | ≤ 8–12 | **10.8** | **PASS** |
| Technical labels per 100 words (`Sec 3–4`) | ≤ 2.0 | **1.1** (Sec 3), **0.2** (Sec 4) | **PASS** |
| Abstract length & headline numbers (*PLOS ONE*) | ≤ 300 words, ≤ 6 key numbers | **218 words**, **5 numbers** (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`) | **PASS** |

*修订过程记录*：
- **R1（任务 53）**：完成英文初稿，`5,137` 词、`meanSL 20.5`、`>35w 2%`、`Results num/100w 11.5`。
- **R2（任务 55）**：重排图号、清零内部代号与路径、收回 5 处无证据因果判断、调整贡献 2；`5,171` 词、`meanSL 21.1`、`>35w 2%`、`Results num/100w 11.2`。
- **R3（任务 57）**：修正 `preflight_atlas` 与 `flap_edge_pct` 事实描述、校准局限性第 1 条、同步全部图注、接入官方 `plos.csl` 与 Word 模板生成 `paper/submission/manuscript.docx` 与 `CHECKLIST.md`；`5,231` 词、`meanSL 21.3`、`>35w 2%`。
- **R4（任务 59）**：更正 S1 Text 与正文 2.4 节 LPIPS 骨干网络为 `AlexNet`（`lpips.LPIPS(net="alex", version="0.1")`），限定摘要“胜出”范围，同步 Fig 5 v3 菱形图例，接入任务 58 补充材料清单，起草英文 cover letter，保留作者与声明并重建 Word 稿；`5,233` 词、`meanSL 21.3`、`>35w 2%`。
- **R5（任务 61 聚焦压缩）**：按作者“围绕突破点（接缝连续性与印刷出血）、弱点只在局限性中简要提及”原则压缩正文——标题去掉 `Two-Sided Crease Evaluation`（11 词），引言去掉双侧折痕铺垫并将贡献收敛为 2 条，摘要压缩至 218 词 / 5 个核心数字，3.3 节压成 1 小段，原 Table 3 并入 `S4 Table`（`S4 Overview`），原 Table 4 重编号为 `Table 3`，原 Fig 6 移至 `S3 Fig`，删去原 Discussion 4.1 与 4.2 并保留一句精要表述与 `[@lipton2019troubling]` 汇入局限性第 1 条（完整双侧诊断与 8 盒开发集权衡保留在 `S1 Text §4`、`S4 Table` 与 `S3 Fig`），局限性前两条压至各 3 句且零数字，并按 PR #57 清除正文与 cover letter 全部内部词 `hooks`。全文正文从 `5,233` 词精简至 `4,423` 词（净减 `810` 词，其中 Results 与 Discussion 减少 `757` 词；Methods Sec 2 字数与全部数值、`Table 1–2`、`Table 3` 原表 4 数据及作者声明保持完全不变），Intro / Results / Discussion 三大章节 `>35w` 均为 **0%**。

---

## 2. Five-Dimensional Adversarial Self-Review (`paperwrite` §9)

### 2.1 Contribution
- **What new knowledge do readers gain?** (a) Enforcing 3D folding topology and open vertical bleed buffers directly inside frozen 2D diffusion (circular side-ring convolutions + read-only sequential 2× cap outpainting) cuts non-native seam discontinuities by 2.7×–9.3× and lifts dual-criterion bleed fill to 52.0% on one 24 GB GPU without training; (b) an open 60-brief rural packaging benchmark (40 held-out test, 10 development, 10 out-of-domain stress), 20-method reproducible evaluation across six baselines and 13 controlled ablations, and unified prepress pipeline quantify which training-free design modules carry empirical weight. **Status: `pass`.**
- **Is the narrative focused on the breakthrough rather than the limitation?** Yes: Title, Abstract, Introduction, Results 3.1–3.2, and Discussion 4.1 center squarely on non-native seam continuity and print-bleed fill, while the `v1` non-inferiority shortfall is reported transparently in one concise Results paragraph (Sec 3.3), one sentence in the Abstract and cover letter, and two concise number-free items in Limitations (Sec 4.2), with complete two-sided diagnostics preserved in **S4 Table**, **S3 Fig**, and **S1 Text §4**. **Status: `pass`.**

### 2.2 Clarity
- **Reproducibility & factual accuracy:** Sec 2 (Methods) is identical to the previously verified manuscript except for replacing the single internal jargon term `hooks` with `modifications`; exact carton dimensions, canvas sizes, padding modes, SDEdit strength, high-pass $\sigma$, margin-sparsity threshold, cap texture uplift schedule, 33³ LUT profile, `preflight_atlas` fixed-region rules, `flap_edge_pct` threshold (`0.10`), AlexNet-based LPIPS v0.1, seeds, and SHA-256 pins remain unchanged. **Status: `pass`.**
- **Consistency with final figures & submission artifacts:** Every main caption (`Fig 1`–`Fig 5`) and supporting caption (`S1 Fig`–`S3 Fig`, `S1 Table`–`S4 Table`, `S1 Text`, `S1 Data`) matches its release asset and is cited in strictly monotonic order (`Fig 1` → `Fig 2` → `Fig 3` → `Fig 4` → `Fig 5`; `S1 Fig` → `S2 Fig` → `S3 Fig`). `paper/submission/manuscript.docx` passes full OOXML audit with author affiliation superscripts, double spacing, continuous line numbering, footer page numbers, ≤ 3 heading levels, 56 numbered Vancouver references, and 3 editable black-text tables. **Status: `pass`.**

### 2.3 Strength of results
- **Effect magnitude & consistency:** 18/18 Holm-significant wins across all six baselines on primary seam (`7-seam SDR`, `7-seam LPIPS`) and bleed (`M3`) metrics (`40/40` on `SDR` and `M2` vs. planar baselines), explicitly scoped to primary seam and bleed metrics in both Abstract and main text; consistent across seeds (`42, 1234, 2026`), continuity strata (`20/20`), original 12-seam/bleed metrics (`9/9`), and out-of-domain stress briefs (`S2-001..010`, **Table 3**) on seams and bleed. **Status: `pass`.**
- **Honest failure reporting:** `v1` non-inferiority failure (`1.455` vs. `1.343`) and `B–R` box-maximum frequency (`34.2%`) reported transparently in Sec 3.3 and Table 1; stress-test cap blur (`90.0% / 70.0%`) reported in Sec 3.4 and Table 3; null/counterproductive ablations (`A3, A5, A6, A11, A12, A13`) retained in Sec 3.2 and Table 2; full two-sided diagnostic numbers preserved without omission in **S4 Table** (`S4 Overview` + `S4A–S4E`), **S3 Fig**, and **S1 Text §4**. **Status: `pass`.**

### 2.4 Completeness
- Six baselines, 13 ablations (`A1–A13`), variance decomposition (**S2 Table**), continuity stratification (**S2 Table**), out-of-domain stress test (**Table 3**), full two-sided crease symmetry & controlled 8-box development-set trade-off (**S4 Table**, **S3 Fig**, **S1 Text §4**), separate Supporting Information workbooks & dataset (`S1_Table.xlsx`–`S4_Table.xlsx`, `S1_Data.zip` in `paper-supplement-v1`), and concise one-page *PLOS ONE* cover letter (`paper/submission/cover-letter.md`, 407 words). **Status: `pass`.**

### 2.5 Soundness
- Single fixed `SHA-256`-pinned configuration without per-brief tuning; independent brief-boxes ($N = 40$) as inference unit; confirmatory Holm tests strictly separated from descriptive/exploratory comparisons; all 56 references cited and verified (`Missing: []`, `Uncited: []`); zero internal jargon (`hooks`), zero `VGG`, zero fabricated references or hype words. **Status: `pass`.**

---

## 3. Paragraph-Level Flow Check (Opening Topic → Closing Takeaway)

| Section / Paragraph | Role | Opening Focus | Closing Takeaway | Status |
| --- | --- | --- | --- | --- |
| Sec 1 P1 | Context & stakes | RTE cartons dominate retail/rural agricultural packaging | Print-ready die-lines (white glue flap & solid-color tuck/dust flaps) require topology-aware synthesis | Pass |
| Sec 1 P2 | Challenge (2D) | General 2D diffusion & layout pipelines treat sheets as flat rectangles | Existing 2D/panoramic methods target spheres or periodic tiles, not cartons with bleed | Pass |
| Sec 1 P3 | Challenge (3D + gap) | Multi-view 3D texturing enforces 3D adjacency (oblique views *likely* contribute to measured fading) | No open, reproducible benchmark couples 3D folded seams with outer-cut print bleed on a single GPU | Pass |
| Sec 1 P4 | Solution | Introduces training-free DieLineDiff on frozen SDXL (**Fig 1**) | Registers 7 non-native seams & bleed natively at roughly half 3D runtime | Pass |
| Sec 1 P5 | Evidence & contributions | Summarizes 40-brief benchmark + honest one-sentence `v1` note | 2 verifiable contributions (training-free pipeline; released benchmark, 13 ablations & prepress pipeline) | Pass |
| Sec 3.1 P1 | Evidence (primary) | DieLineDiff beats all 3 primary planar baselines (9/9, **Fig 3**) | Topology alignment yields consistent gains even with matched prompts | Pass |
| Sec 3.1 P2 | Evidence (auxiliary) | DieLineDiff surpasses `B2`, `SyncMVD`, `Paint3D` (9/9, **Fig 4**, **S2 Fig**) | 2D topology coordinates avoid 3D seam steps and bleed collapse | Pass |
| Sec 3.1 P3 | Guardrails & strata | Checks continuity strata, `CLIPScore`, `M4`, `raw OOG%`, proxies, runtime | Seam/bleed gains respect semantic, printability, and single-GPU budgets | Pass |
| Sec 3.2 P1 | Ablations (ring/buffer) | Asks which modules drive improvements (`A1, A2, A4`, **Fig 5**) | Circular wraparound, read-only caps, and open buffers form structural backbone | Pass |
| Sec 3.2 P2 | Ablations (cap stage) | Examines cap abutment, high-pass init, cap texture uplift, prompts (`A7–A10`) | Cap fidelity requires combining halo-free geometry with texture init and uplift | Pass |
| Sec 3.2 P3 | Ablations (null/excluded) | Documents counterproductive/neutral modifications (`A6, A11, A5, A12, A3, A13`) | Clarifies exactly which modules carry empirical weight | Pass |
| Sec 3.3 P1 | Native-fold check (compressed) | Honest report of `v1` non-inferiority failure (`1.455` vs. `1.343`) + `B–R` `34.2%` | Notes `v1` misses near-crease fading and points to **S4 Table**, **S3 Fig**, and **S1 Text** | Pass |
| Sec 3.4 P1 | Stress test | Evaluates 10 unseen food categories (`S2-001..010`, seed 7777, **Table 3**, **S2 Fig**) | High-contrast cap transitions stand out as the main out-of-domain vulnerability | Pass |
| Sec 4.1 P1–P2 | Prior work & impact | Positions DieLineDiff between panoramic 2D and 3D texturing; single-GPU access | Negative ablations (`A6, A11`) underscore empirical testing of training-free modifications | Pass |
| Sec 4.2 | Limitations & scope | 7 numbered, labelled items (3 method limitations + 4 scope boundaries; #1–#2 compressed to 3 sentences each, 0 numbers) | Each defect tied cleanly to supplementary evidence and next steps; scope cleanly bounded | Pass |

---

## 4. Task 61 Focus-Revision Verification Audit

1. **Title candidates (≤ 12 words, removing `Two-Sided Crease Evaluation`):**
   - **Preferred (adopted):** *DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging* (11 words).
   - **Alternative:** *DieLineDiff: Training-Free Diffusion for Seam Continuity and Print Bleed in Packaging* (11 words).
2. **Abstract & Cover letter compression:** Abstract compressed to **218 words** (≤ 300) and **5 headline numbers** (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`), retaining one honest sentence on `v1` while dropping two-sided `d` and blur-rate figures. `paper/submission/cover-letter.md` compressed to **407 words** (≤ 1 page) with matching one-sentence `v1` disclosure, zero `hooks`, zero suggested/opposed reviewers, and unchanged corresponding-author signature (`Zhantu Liang`, two affiliations, `[AUTHOR: e-mail]`).
3. **Contributions & Introduction cleanup:** Removed two-sided crease evaluation framing from Intro P3 and deleted Contribution 3; Intro P5 now presents exactly **2 contributions**.
4. **Results & Supporting Information restructuring:** Compressed Sec 3.3 (`Native-fold strip index check`) into one concise paragraph; moved former **Table 3** verbatim into `paper/supporting-information.md` (`S4 Overview` right above `S4A–S4E`); renumbered former **Table 4** → **Table 3** (body identical to `origin/main`); moved former **Fig 6** → **S3 Fig** (aligned with Codex Task 62 `paper-figures-v4`); moved full two-sided crease diagnostics & 8-box development-set sensitivity analysis to `S1 Text §4` (shifting AI disclosure to `§5`).
5. **Discussion compression:** Deleted former Sec 4.1 and Sec 4.2; merged the essential one-sentence `v1` blindness / latent trade-off summary (with `[@lipton2019troubling]`, preserving 56/56 BibTeX coverage) into Limitation #1; renumbered Discussion to **4.1** and **4.2**; verified Limitations #1 and #2 are each **3 sentences** with **0 numbers**.
6. **Zero unintended edits verified against `origin/main`:** Automated diff confirmed Sec 2 (only 1-word `hooks` → `modifications`), **Table 1**, **Table 2**, **Table 3** (ex-Table 4), Author/Affiliation/Short-title header, and Acknowledgments/Funding/Competing/CRediT declarations are **100% unchanged**; **0** hits for `hooks`, `VGG`, `Fig 6`, `Table 4`, `blind`, `preregist`, or hype words across `manuscript.md`, `supporting-information.md`, and `cover-letter.md`.
7. **Rebuilt `paper/submission/manuscript.docx` OOXML audit:** Built via `bash paper/submission/build.sh` (`pandoc 3.14`, 42,880 bytes); verified valid XML, author affiliation superscripts (`Tianhua Zhao¹`, `Zhantu Liang²,³*`; `¹`, `²`, `³`), continuous line numbers, footer `PAGE` field, `Heading1–Heading3` only, **3** editable `<w:tbl>` tables, **5** main `Fig 1.`–`Fig 5.` captions, monotonic citation order (`Fig 1–5`, `S1–S3 Fig`), **56** numbered Vancouver bibliography entries (`0` raw `[@...]`), and `56/56` BibTeX citation coverage.
