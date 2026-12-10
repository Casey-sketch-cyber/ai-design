# PLOS ONE Submission Checklist — DieLineDiff

> 本清单逐项对照 *PLOS ONE* 官方投稿规范（[Submission Guidelines](https://journals.plos.org/plosone/s/submission-guidelines)、[Figures](https://journals.plos.org/plosone/s/figures)、[Supporting Information](https://journals.plos.org/plosone/s/supporting-information)、[Data Availability](https://journals.plos.org/plosone/s/data-availability)、[Ethical Publishing Practice / AI Policy](https://journals.plos.org/plosone/s/ethical-publishing-practice)），用于投稿前逐项核验。需作者亲自填写或操作的条目均标注 **`[AUTHOR]`**。

---

## 1. Manuscript File & Typography (`paper/submission/manuscript.docx`)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| File format: DOC, DOCX, or RTF (unlocked, single column) | **Ready** | `paper/submission/manuscript.docx` built from `paper/manuscript.md` + `paper/references.bib` via `pandoc 3.14` + `plos.csl` + `reference.docx` (single-column US Letter, unlocked). |
| Double-spaced prose & standard black font | **Ready** | Verified in `reference.docx` (`Times New Roman`, 12 pt, `#000000`, line spacing `480` = double-spaced); inline Markdown code spans stripped to regular text via `plos_filter.lua`. |
| Continuous line numbers (never restarting per page) & page numbers | **Ready** | `<w:lnNumType w:countBy="1" w:restart="continuous"/>` in `word/document.xml` and centered `PAGE` field in `word/footer1.xml`. |
| Section heading depth ≤ 3 levels | **Ready** | Verified in `manuscript.docx`: Title (`Title` style) + strictly 3 heading levels (`Heading1`, `Heading2`, `Heading3`; zero `Heading4`+). |
| No footnotes | **Ready** | Zero footnotes in `paper/manuscript.md` and `manuscript.docx`. |
| Title page: full title, short title (≤ 100 chars), authors, affiliations, corresponding author email | **`[AUTHOR]`** | Replace `[AUTHOR: Full author list, institutional affiliations, and corresponding author email address.]` at top of `paper/manuscript.md` (and rebuild `manuscript.docx` via `bash paper/submission/build.sh`), and enter a short title (≤ 100 characters, e.g., `DieLineDiff: Print-Constrained Packaging Diffusion`) in Editorial Manager. |
| Abstract ≤ 300 words, no citations, no keywords in manuscript body | **Ready** | **256 words**, 0 citations, 6 headline numbers, no keywords in manuscript body (enter keywords only in Editorial Manager). |

---

## 2. References & Citations (Vancouver / ICMJE)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| Numbered square-bracket citations in order of first appearance (no superscripts) | **Ready** | Rendered via official CSL `paper/submission/plos.csl` (`[1,2]`, `[3–7]`, etc.); verified 0 raw `[@...]` tags remaining in `manuscript.docx`. |
| Reference list numbered sequentially (`1.`–`56.`), first 6 authors + `et al.`, DOIs / URLs | **Ready** | All 56 entries verified against `literature/papers.csv` (`verified=yes`) or Crossref/DataCite/official HTTP 200 on 2026-12-08; 56/56 cited, 0 unverified. |
| CSL style provenance recorded | **Ready** | Official `plos.csl` fetched from `https://raw.githubusercontent.com/citation-style-language/styles/master/plos.csl` (`SHA-256: 9E4E46B754097CCC48377AEEECCF28E1D58C3FAC169A46CBC7EF8A5FAD97C35F`). |
| References section placed before Supporting Information | **Ready** | Order in `paper/manuscript.md` & `manuscript.docx`: `Acknowledgments` → `References` (`1.`–`56.`) → `Supporting Information`. |

---

## 3. Tables (Editable In-Text Word Objects)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| Tables placed directly in manuscript after first citation as editable cell-based Word tables | **Ready** | All 4 tables (`Table 1`–`Table 4`) verified as native `<w:tbl>` objects in `manuscript.docx` (no images, no nested tables, no text boxes). |
| Black text, unshaded cells, concise caption above table | **Ready** | `Table` style in `reference.docx` enforces black horizontal rules, `#000000` text, zero background shading, and compact single-spaced 9.5 pt cells. |
| Final visual width check on wide tables (`Table 1`, `Table 3`) | **`[AUTHOR]`** | Open `paper/submission/manuscript.docx` in Microsoft Word / LibreOffice before upload to verify `Table 1` (15 cols) and `Table 3` (9 cols) wrap cleanly within page margins (adjust column widths or landscape section if preferred). |

---

## 4. Figures (Separate High-Resolution Uploads)

*PLOS ONE figure specifications: **TIFF** (LZW compression) or **EPS**; **300–600 dpi**; width **2.63–7.50 in (6.68–19.05 cm)**; max height **8.75 in (22.23 cm)**; file size **< 10 MB** per file; fonts **Arial, Times, or Symbol (8–12 pt)**; captions placed in manuscript right after first-citation paragraph (bold **`Fig N.`**); upload figure files separately (do **not** embed in `manuscript.docx`). All figures use frozen `preflight` outputs only.*

| Figure | In-Text First Citation & Caption Order | Source / Asset Status | Size & Spec Check |
| --- | --- | --- | --- |
| **Fig 1** | Sec 1 P4 (`Fig 1.` right after P4) | Claude PowerPoint/SVG ready (`paper/figures/claude/fig1/fig1.pptx`, `fig1.svg`) | **`[AUTHOR]` / Claude:** Export `Fig1.tif` (600 dpi, RGB, LZW, width ≤ 7.5 in, < 10 MB, Arial 8–12 pt) and run PLOS PACE check. |
| **Fig 2** | Sec 2.2 (`Fig 2.` right after Sec 2.2 intro) | Claude PowerPoint/SVG ready (`paper/figures/claude/fig2/fig2.pptx`, `fig2.svg`) | **`[AUTHOR]` / Claude:** Export `Fig2.tif` (600 dpi, RGB, LZW, width ≤ 7.5 in, < 10 MB, Arial 8–12 pt) and run PLOS PACE check. |
| **Fig 3** | Sec 3.1 P1 (`Fig 3.` after Table 1) | Ready (`paper-figures-v2/Fig3.tif`) | **0.81 MB** (< 10 MB), 600 dpi LZW TIFF, Arial, width ~18.9 cm (≤ 19.05 cm). |
| **Fig 4** | Sec 3.1 P2 (`Fig 4.` right after P2) | Ready (`paper-figures-v2/Fig4.tif`) | **6.55 MB** (< 10 MB), 600 dpi LZW TIFF, Arial, integer 2×/3× nearest-neighbor crops + exterior ticks. |
| **Fig 5** | Sec 3.2 P1 (`Fig 5.` after Table 2) | Ready in `v2` (`1.43 MB`); Codex Task 58 updates two-sided markers in **`paper-figures-v3/Fig5.tif`** | **`[AUTHOR]`:** Upload final `Fig5.tif` from `paper-figures-v3` once merged (< 10 MB, 600 dpi LZW TIFF). |
| **Fig 6** | Sec 3.3 P2 (`Fig 6.` right after P2; `Fig 6b` in Sec 4.2) | Ready (`paper-figures-v2/Fig6.tif`) | **1.02 MB** (< 10 MB), 600 dpi LZW TIFF, y-axis truncated to `[−4, 3]` with out-of-range counts (508 below −4, 3 above 3). |
| PLOS PACE pre-submission diagnostic | All main figures `Fig1.tif`–`Fig6.tif` | https://pacev2.apexcovantage.com/ | **`[AUTHOR]`:** Verify all 6 TIFF files pass PLOS PACE before final submission. |

---

## 5. Supporting Information (Separate Files; Captions Only at End of Manuscript)

| File Label | Manuscript Caption Status | Upload File & Action |
| --- | --- | --- |
| **S1 Text** | Listed under `Supporting Information` in `manuscript.md` & `manuscript.docx` | **`[AUTHOR]` / Codex:** Export S1 Text section from `paper/supporting-information.md` as `S1_Text.pdf` (or `.docx`, < 10 MB). |
| **S1–S4 Tables** | Listed under `Supporting Information` (`S1 Table`–`S4 Table`) | Generated by Codex Task 58 as `S1_Table.xlsx`–`S4_Table.xlsx` (`paper-supplement-v1`). |
| **S1 Data** | Listed under `Supporting Information` (`S1 Data`) | Generated by Codex Task 58 as `S1_Data.zip` (`paper-supplement-v1`, < 10 MB check or link via Zenodo DOI). |
| **S1 Fig** | Listed under `Supporting Information` (`S1 Fig`) | Ready (`paper-figures-v2/S1_Fig.tif`, **1.24 MB** < 10 MB). |
| **S2 Fig** | Listed under `Supporting Information` (`S2 Fig`) | **`[AUTHOR]`:** `paper-figures-v2` provides `S2_Fig_TEST.tif` (**4.97 MB**) and `S2_Fig_Stress.tif` (**2.92 MB**). Per PLOS ONE 1:1 file-to-caption rule, either combine into a single `S2_Fig.pdf` (< 10 MB) or split the manuscript caption into `S2 Fig` (TEST) and `S3 Fig` (Stress) before upload. |

---

## 6. Mandatory PLOS ONE Policy & Submission Portal Declarations

*(In PLOS ONE, Data Availability, Funding, Competing Interests, and Author Contributions are entered exclusively in the Editorial Manager submission form—**never** put funding details inside Acknowledgments.)*

1. **Ethics Statement (`Not Applicable`):**
   - **In manuscript (Methods 2.4):** Already included verbatim: *"Evaluation is strictly objective and involves no human participants, personal data, or animal subjects; institutional ethics review and informed consent are therefore not applicable."*
   - **In Editorial Manager (`[AUTHOR]`):** Select *"This study did not involve human participants, human tissue, or animal subjects"* / state **Not applicable**.

2. **AI Tool Usage Disclosure (PLOS ONE Mandatory Policy):**
   - **In manuscript (`Acknowledgments` & `S1 Text`):** Already included verbatim: *"Large language model coding and writing assistants were used during software engineering, automated statistical verification, and manuscript drafting; all quantitative results derive directly from reproducible execution scripts and archived experiment logs verified by the authors."*
   - **`[AUTHOR]`:** Review and confirm this disclosure accurately reflects all AI assistance used and verify compliance with PLOS authorship/integrity responsibility rules.

3. **Data Availability Statement (`[AUTHOR]` — Submission Portal):**
   - **Draft text ready to paste after Zenodo DOI minting:**
     > *"All minimal underlying data, packaging briefs, source code, statistical logs, and raw/preflight image archives required to reproduce all tables, metrics, and figures are publicly available without restriction in Zenodo (DOI: `[AUTHOR: insert Zenodo DOI]`) and the GitHub release `[AUTHOR: insert GitHub release tag & URL]`."*
   - **Action (`[AUTHOR]`):** Execute upload steps in `docs/DATA_RELEASE_PLAN.md` (updated by Codex Task 58) under the author's Zenodo and GitHub accounts, confirm licenses (e.g., MIT for code, CC BY 4.0 for data/briefs), and paste the minted DOI into Editorial Manager.

4. **Funding Statement (`[AUTHOR]` — Submission Portal ONLY, NOT in Acknowledgments):**
   - **Action (`[AUTHOR]`):** Enter grant numbers, funder names, funder URLs, and whether funders had any role in study design, data collection/analysis, decision to publish, or manuscript preparation—or state: *"The authors received no specific funding for this work."*

5. **Competing Interests (`[AUTHOR]` — Submission Portal):**
   - **Action (`[AUTHOR]`):** Declare any financial/non-financial competing interests, or state: *"The authors have declared that no competing interests exist."*

6. **Author Contributions — CRediT Taxonomy (`[AUTHOR]` — Submission Portal):**
   - **Action (`[AUTHOR]`):** Assign each author's CRediT roles (*Conceptualization, Data Curation, Formal Analysis, Investigation, Methodology, Software, Validation, Visualization, Writing – Original Draft, Writing – Review & Editing*) and verify ORCID IDs.

7. **Acknowledgments (`[AUTHOR]` — Manuscript Body, Non-Funding Only):**
   - **Action (`[AUTHOR]`):** Replace the `[AUTHOR: Add non-funding acknowledgments here...]` placeholder in `paper/manuscript.md` (or remove the placeholder if no non-funding acknowledgments apply) and rebuild `paper/submission/manuscript.docx` via `bash paper/submission/build.sh`.

8. **Cover Letter & Suggested Reviewers (`[AUTHOR]` — Submission Portal):**
   - **Action (`[AUTHOR]`):** Prepare brief PLOS ONE cover letter summarizing why the work fits *PLOS ONE*'s rigorous methodology and open-science scope, and provide suggested Academic Editor / reviewers if requested.

## 作者已确认的声明（2026-12-10）

在投稿系统中照此填写：

- **Authors and affiliations**: Tianhua Zhao¹ (first author); Zhantu Liang²,³ (corresponding author).
  - ¹ College of Arts and Media, Shenyang Institute of Technology, Fushun 113122, China;
  - ² Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China;
  - ³ Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China.
  - 通讯作者邮箱：**仍待作者提供**。
- **Funding Statement**: "The author(s) received no specific funding for this work."
- **Competing Interests**: "The authors have declared that no competing interests exist."
- **Author Contributions (CRediT)**：按作者的说明映射，作者可在系统中再调整。
  - Tianhua Zhao: Methodology; Writing – original draft; Writing – review & editing.（作者原话：负责实验设计和论文撰写）
  - Zhantu Liang: Conceptualization; Methodology.（作者原话：负责创新点设计以及实验设计）
- **Suggested / opposed reviewers**: 不提供。
- **Acknowledgments**: 无非资助类致谢，已删去占位符；保留 AI 工具声明。
