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
| Title page: authors, affiliations, superscripts, corresponding email, short title (≤ 100 chars) | **`[AUTHOR]`** | Title updated (`DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging`, 11 words; Candidate 2 available in `docs/PAPER_STORY.md`). Authors & affiliations already filled in `paper/manuscript.md` (`Tianhua Zhao^1^, Zhantu Liang^2,3^\*`, superscripts verified in `manuscript.docx`). Author only needs to replace `[AUTHOR: corresponding author e-mail]` (and rebuild `manuscript.docx` via `bash paper/submission/build.sh`) and enter a short title (≤ 100 chars, e.g., `DieLineDiff: Seam and Bleed Continuity in Foldable Packaging`) in Editorial Manager. |
| Abstract ≤ 300 words, no citations, no keywords in manuscript body | **Ready** | **218 words**, 0 citations, 5 headline numbers (`54.7`, `1.84`, `52.0%`, `1.455`, `1.343`), primary seam & bleed breakthrough centered, no keywords in manuscript body (enter keywords only in Editorial Manager). |

---

## 2. References & Citations (Vancouver / ICMJE)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| Numbered square-bracket citations in order of first appearance (no superscripts) | **Ready** | Rendered via official CSL `paper/submission/plos.csl` (`[1,2]`, `[3–7]`, etc.); verified 0 raw `[@...]` tags remaining in `manuscript.docx`. |
| Reference list numbered sequentially (`1.`–`56.`), first 6 authors + `et al.`, DOIs / URLs | **Ready** | All 56 entries verified against `literature/papers.csv` (`verified=yes`) or Crossref/DataCite/official HTTP 200 on 2026-12-08; 56/56 cited, 0 unverified. |
| CSL style provenance recorded | **Ready** | Official `plos.csl` fetched from `https://raw.githubusercontent.com/citation-style-language/styles/master/plos.csl` (`SHA-256: 9E4E46B754097CCC48377AEEECCF28E1D58C3FAC169A46CBC7EF8A5FAD97C35F`). |
| References section placed before Supporting Information | **Ready** | Order in `paper/manuscript.md` & `manuscript.docx`: `Acknowledgments` → `References` (`1.`–`56.`) → `Supporting Information`. |

---

## 3. Tables (Editable In-Text Word Objects — 3 Main Tables)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| Tables placed directly in manuscript after first citation as editable cell-based Word tables | **Ready** | All 3 main tables (`Table 1` benchmark, `Table 2` ablations, `Table 3` out-of-domain stress test; former Table 3 merged into `S4 Table`) verified as native `<w:tbl>` objects in `manuscript.docx` (no images, no nested tables, no text boxes). |
| Black text, unshaded cells, concise caption above table | **Ready** | `Table` style in `reference.docx` enforces black horizontal rules, `#000000` text, zero background shading, and compact single-spaced 9.5 pt cells. |
| Final visual width check on wide table (`Table 1`) | **`[AUTHOR]`** | Open `paper/submission/manuscript.docx` in Microsoft Word / LibreOffice before upload to verify `Table 1` (15 cols) wraps cleanly within page margins (adjust column widths or landscape section if preferred). |

---

## 4. Main Figures (5 Separate High-Resolution Uploads — All Frozen `preflight` Outputs)

*PLOS ONE figure specifications: **TIFF** (LZW compression) or **EPS**; **300–600 dpi**; width **2.63–7.50 in (6.68–19.05 cm)**; max height **8.75 in (22.23 cm)**; file size **< 10 MB** per file; fonts **Arial, Times, or Symbol (8–12 pt)**; captions placed in manuscript right after first-citation paragraph (bold **`Fig N.`**); upload figure files separately (do **not** embed in `manuscript.docx`).*

| File | First Citation | Source / Release | Size | SHA-256 & Spec Check |
| --- | --- | --- | ---: | --- |
| `Fig1.tif` | Sec 1 P4 | Current: [paper-figures-claude-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v1/Fig1.tif) *(superseded once Codex Task 62 publishes `paper-figures-claude-v2` with ≥ 8 pt text)* | 5.85 MB (5,854,606 B) | `v1`: `8d8e690e02935b5b2d6bdc4ae78a1c983ef4ae97ea72546442e0cdd3692fc2f4` · 600 dpi LZW RGB, 7.00 in wide; update to `paper-figures-claude-v2` (≥ 8 pt text) once Task 62 merges. |
| `Fig2.tif` | Sec 2.2 | Current: [paper-figures-claude-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v1/Fig2.tif) *(superseded once Codex Task 62 publishes `paper-figures-claude-v2` with ≥ 8 pt text)* | 6.41 MB (6,407,516 B) | `v1`: `fbc3189282a3eaf7d59f3985da65904bbf0f129f746bf0c36f2954d70b0bb059` · 600 dpi LZW RGB, 7.00 in wide; update to `paper-figures-claude-v2` (≥ 8 pt text) once Task 62 merges. |
| `Fig3.tif` | Sec 3.1 P1 | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig3.tif) | 0.81 MB (813,072 B) | `3e487f8f9f68acbea7e7c57a610598c5d03350b4e6fa41dc1356fb474d99c773` · 600 dpi LZW RGB TIFF, Arial, ≤ 19.05 cm. |
| `Fig4.tif` | Sec 3.1 P2 | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.tif) | 6.55 MB (6,553,340 B) | `a21fce53d88af2e6dc2d461fbf8f055473f16663e976f4d08e3e381d063fd88d` · 600 dpi LZW RGB TIFF, 2×/3× nearest-neighbor + exterior ticks. |
| `Fig5.tif` | Sec 3.2 P1 | [paper-figures-v3](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v3/Fig5.tif) | 1.43 MB (1,429,554 B) | `3ad84329fb99ff9f763eb119636712ad66991561c6511a93caf74ce8343cbaf9` · 600 dpi LZW RGB TIFF, circles (directional) + diamonds (two-sided endpoints). |
| PLOS PACE check | `Fig1.tif`–`Fig5.tif` | https://pacev2.apexcovantage.com/ | — | **`[AUTHOR]`:** Run PLOS PACE pre-submission diagnostic on all 5 main TIFF files before final upload. |

---

## 5. Supporting Information (Separate Files; Captions Only at End of Manuscript)

| File Label | Upload Filename | Source / Release | Size | SHA-256 & Action |
| --- | --- | --- | ---: | --- |
| **S1 Text** | `S1_Text.pdf` *(or `.docx`)* | `paper/supporting-information.md` (S1 Text §§1–5; includes AlexNet LPIPS v0.1 and development-set crease trade-off analysis) | < 1 MB | **`[AUTHOR]`:** Export S1 Text section of `paper/supporting-information.md` to PDF/DOCX (< 10 MB) before upload. |
| **S1 Table** | `S1_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Table.xlsx) | 11.6 KB (11,578 B) | `f4988f203e21cc1f5899f56096ac2886ff233ff03f24f4815b96043ae44a5476` · Ready (< 10 MB). |
| **S2 Table** | `S2_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S2_Table.xlsx) | 11.1 KB (11,106 B) | `8645856154ab894a977154a78bc3428993c75438dcaff6d1a2c2aff641babc66` · Ready (< 10 MB). |
| **S3 Table** | `S3_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S3_Table.xlsx) | 18.0 KB (17,994 B) | `29ec225bfd1ef1bf9cda64dedfb62ac6ee2dba4e88f8cc43c02b3caf77988bc5` · Ready (< 10 MB). |
| **S4 Table** | `S4_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S4_Table.xlsx) | 17.7 KB (17,673 B) | `dadb156df4cb8d76910ee70e3959ff97b0d027fff66c46065da02707fcf9ee88` · Ready (< 10 MB; consolidated overview table also documented in `paper/supporting-information.md`). |
| **S1 Data** | `S1_Data.zip` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Data.zip) | 3.78 MB (3,780,412 B) | `72531876b3b8f11c56aa32edaf7d813637a38d3caaa909918b18c556c5c1ff67` · Ready (< 10 MB; includes English data dictionary). |
| **S1 Fig** | `S1_Fig.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.tif) | 1.24 MB (1,241,416 B) | `d80940a32b17dc6ff9a2c5deb749410493db58513800032b3dd3bc3387c9ee9e` · Ready (< 10 MB). |
| **S2 Fig** | `S2_Fig_TEST.tif` & `S2_Fig_Stress.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v2) | 4.97 MB + 2.92 MB | TEST `a864872a316ac57ca16e7ffbc15495325d3961e7a810d0a7b9f2f278a6d68044`; Stress `9c02e790b332a62b97c5d78d277fface52b7b1c60ba2ef0e44326458f9d1c11d`. **`[AUTHOR]`:** Per PLOS ONE 1:1 file-to-caption rule, either merge into one `S2_Fig.pdf` (< 10 MB) or split manuscript caption into `S2 Fig` (TEST) and `S4 Fig` (Stress) before upload. |
| **S3 Fig** | `S3_Fig.tif` *(renamed from `Fig6.tif`)* | Release `paper-figures-v4` *(pending Codex Task 62; identical content currently at [paper-figures-v2/Fig6.tif](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig6.tif))* | 1.02 MB (1,024,572 B) | Current `Fig6.tif` SHA-256: `60db04d3b3157796617af224cb9e235cd23a51f57497163163bde69eadbd55a4`; update link & SHA-256 to `paper-figures-v4/S3_Fig.tif` once Task 62 merges. |

---

## 6. Mandatory PLOS ONE Policy & Submission Portal Declarations

*(In PLOS ONE, Data Availability, Funding, Competing Interests, and Author Contributions are entered exclusively in the Editorial Manager submission form—**never** put funding details inside Acknowledgments.)*

1. **Ethics Statement (`Not Applicable` — Ready):**
   - **In manuscript (Methods 2.4):** Included verbatim: *"Evaluation is strictly objective and involves no human participants, personal data, or animal subjects; institutional ethics review and informed consent are therefore not applicable."*
   - **In Editorial Manager (`[AUTHOR]`):** Select *"This study did not involve human participants, human tissue, or animal subjects"* / **Not applicable**.

2. **AI Tool Usage Disclosure (PLOS ONE Mandatory Policy — Ready):**
   - **In manuscript (`Acknowledgments` & `S1 Text`):** Included verbatim: *"Large language model coding and writing assistants were used during software engineering, automated statistical verification, and manuscript drafting; all quantitative results derive directly from reproducible execution scripts and archived experiment logs verified by the authors."*

3. **Data Availability Statement (`[AUTHOR]` — Submission Portal):**
   - **Draft text ready to paste after Zenodo DOI minting:**
     > *"All minimal underlying data, packaging briefs, source code, statistical logs, and raw/preflight image archives required to reproduce all tables, metrics, and figures are publicly available without restriction in Zenodo (DOI: `[AUTHOR: DOI]`) and the GitHub release `[AUTHOR: GitHub release URL]`."*
   - **Action (`[AUTHOR]`):** Follow the step-by-step upload guide in `docs/DATA_RELEASE_PLAN.md` (volumes cataloged in `docs/zenodo-task58-volumes.csv`) under the author's Zenodo and GitHub accounts, confirm licenses (MIT for code, CC BY 4.0 for data/briefs), and paste the minted DOI into Editorial Manager and `paper/submission/cover-letter.md`.

4. **Funding Statement (Confirmed — enter in Submission Portal ONLY, NOT in Acknowledgments):**
   - Paste verbatim: *"The author(s) received no specific funding for this work."*

5. **Competing Interests (Confirmed — Submission Portal):**
   - Paste verbatim: *"The authors have declared that no competing interests exist."*

6. **Author Contributions — CRediT Taxonomy (Confirmed — Submission Portal; `[AUTHOR]` verify ORCIDs):**
   - Enter confirmed roles listed in Section 7 below and link each author's ORCID ID.

7. **Acknowledgments (Confirmed — Manuscript Body):**
   - Non-funding acknowledgments placeholder removed; AI tool usage disclosure retained in `paper/manuscript.md`.

8. **Cover Letter & Suggested Reviewers (`paper/submission/cover-letter.md` — `[AUTHOR]` fill date, e-mail, Zenodo DOI, GitHub URL):**
   - Drafted in `paper/submission/cover-letter.md` (407 words, ≤ 1 page, signed by corresponding author Zhantu Liang; **no suggested or opposed reviewers** per author decision).

## 作者已确认的声明（2026-12-10）

在投稿系统中照此填写：

- **Authors and affiliations**: Tianhua Zhao¹ (first author); Zhantu Liang²,³ (corresponding author).
  - ¹ College of Arts and Media, Shenyang Institute of Technology, Fushun 113122, China;
  - ² Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China;
  - ³ Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China.
  - 通讯作者邮箱：liangzhantu@szpu.edu.cn（2026-12-11 写入正文与 cover letter）。
- **Funding Statement**: "The author(s) received no specific funding for this work."
- **Competing Interests**: "The authors have declared that no competing interests exist."
- **Author Contributions (CRediT)**：按作者的说明映射，作者可在系统中再调整。
  - Tianhua Zhao: Methodology; Writing – original draft; Writing – review & editing.（作者原话：负责实验设计和论文撰写）
  - Zhantu Liang: Conceptualization; Methodology.（作者原话：负责创新点设计以及实验设计）
- **Suggested / opposed reviewers**: 不提供。
- **Acknowledgments**: 无非资助类致谢，已删去占位符；保留 AI 工具声明。
