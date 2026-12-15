# PLOS ONE Submission Checklist — DieLineDiff

> 本清单逐项对照 *PLOS ONE* 官方投稿规范（[Submission Guidelines](https://journals.plos.org/plosone/s/submission-guidelines)、[Figures](https://journals.plos.org/plosone/s/figures)、[Supporting Information](https://journals.plos.org/plosone/s/supporting-information)、[Data Availability](https://journals.plos.org/plosone/s/data-availability)、[Ethical Publishing Practice / AI Policy](https://journals.plos.org/plosone/s/ethical-publishing-practice)），用于投稿前逐项核验。需作者亲自填写或操作的条目均标注 **`[AUTHOR]`**。

---

## 1. Manuscript File & Typography (`paper/submission/manuscript.docx`)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| File format: DOC, DOCX, or RTF (unlocked, single column) | **Ready** | Native editable DOCX rebuilt with Pandoc 3.8.3 and the project Word template. Word opens it without a password; the document has a single US Letter column and 1-inch margins. |
| Double-spaced prose & standard black font | **Ready** | Verified in `reference.docx` (`Times New Roman`, 12 pt, `#000000`, line spacing `480` = double-spaced); inline Markdown code spans stripped to regular text via `plos_filter.lua`. |
| Continuous line numbers (never restarting per page) & page numbers | **Ready** | `<w:lnNumType w:countBy="1" w:restart="continuous"/>` in `word/document.xml` and centered `PAGE` field in `word/footer1.xml`. |
| Section heading depth ≤ 3 levels | **Ready** | Verified in `manuscript.docx`: Title (`Title` style) + strictly 3 heading levels (`Heading1`, `Heading2`, `Heading3`; zero `Heading4`+). |
| No footnotes | **Ready** | Zero footnotes in `paper/manuscript.md` and `manuscript.docx`. |
| Title page: full title (≤ 250 characters), short title (≤ 100), authors and affiliations | **Ready for author verification** | The separate first page gives the full title (92 characters), short title (60), authors, corresponding-author mark, and liangzhantu@szpu.edu.cn. Authors should confirm the province for each affiliation and mirror their details in Editorial Manager (preferred primary affiliation only per author). |
| Abstract ≤ 300 words and free of citations | **Ready for length and citations** | 220 whitespace-delimited words and zero citations. Check first-use expansions and reducible abbreviations with Claude. |

---

## 2. References & Citations (Vancouver / ICMJE)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| Numbered square-bracket citations in order of first appearance | **Ready** | Citeproc resolves all 74 citation-key occurrences to 55 distinct references. First appearances match the bibliography sequence, the abstract contains no citations, and the DOCX contains no raw citation keys. |
| Numbering, author lists, journal names, and identifiers | **Ready** | The DOCX has references 1–55, including nine with six authors followed by “et al.”. Journal names use the NLM form where available. The list has 52 full DOIs and three entries with source URLs only. See the [reference audit](PLOS-FORMAT-AUDIT.md) for the remaining source-version decisions. |
| Preprints and web resources | **[AUTHOR]** | The five explicitly cited arXiv preprints carry their identifiers, source type, access dates, and URLs. Check the intended version of the six conference entries that currently supply preprint DOIs, and whether to cite the published DINOv2 article. The model links to its pinned revision. |
| CSL provenance | **Ready** | Local adaptation of the [CSL Project’s PLOS style](https://github.com/citation-style-language/styles/blob/master/plos.csl). The vendored upstream file had SHA-256 `9e4e46b754097ccc48377aeeeccf28e1d58c3fac169a46cbc7ef8a5fad97c35f` before this audit corrected DOI spacing, preprint and web-resource rendering. |
| Position of the reference list | **Ready** | The 55 entries are in References, after Acknowledgments and before Supporting information. |

## 3. Tables (Editable In-Text Word Objects — 3 Main Tables)

| Requirement (PLOS ONE) | Status | Verification / Action |
| --- | --- | --- |
| Tables placed directly in manuscript after first citation as editable cell-based Word tables | **Ready** | All 3 main tables (`Table 1` benchmark, `Table 2` ablations, `Table 3` out-of-domain stress test; former Table 3 merged into `S4 Table`) verified as native `<w:tbl>` objects in `manuscript.docx` (no images, no nested tables, no text boxes). |
| Black text, unshaded cells, concise caption above table | **Ready** | `Table` style in `reference.docx` enforces black horizontal rules, `#000000` text, zero background shading, and compact single-spaced 9.5 pt cells. |
| Main table layout | **Ready** | Table 1 places 14 metrics in rows and seven methods in columns. Table 2 reserves room for intervention names and confidence intervals. Headers repeat on subsequent pages. |

---

## 4. Main figures

Upload each single-page TIFF separately. All five archived files were decoded and checked for 600 dpi, 8-bit RGB, LZW compression and absence of alpha channels. Each is under 10 MB and within the journal’s physical size limits. The font sizes below are from the corresponding editable PowerPoint or co-rendered PDF. [PLOS ONE figure instructions](https://journals.plos.org/plosone/s/figures)

| File | First citation | Source | Dimensions (px) | Arial (pt) | Bytes | SHA-256 |
| --- | --- | --- | --- | --- | ---: | --- |
| `Fig1.tif` | Sec 1 | [paper-figures-claude-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig1.tif) | 4200 × 1967 | 8 | 5,856,728 | `03733144a6cbc54b8aa7601d96594460f4167dc280b833271b080c94fb6e4bfb` |
| `Fig2.tif` | Sec 1 | [paper-figures-claude-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig2.tif) | 4200 × 1717 | 8 | 6,408,188 | `10a40348431d88a2c1f2f117f9e5db7c8fd29d5d4f1cb0ffdf557c68eacf5d2f` |
| `Fig3.tif` | Sec 4.2 | [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig3.tif) | 4470 × 3516 | 8–9 | 1,024,176 | `fd4c70305cf14505eb7b30d6b7f78490427823cd536b18451c2e4bfa78dabc80` |
| `Fig4.tif` | Sec 4.2 | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.tif) | 3218 × 4924 | 8.2–8.6 | 6,553,340 | `a21fce53d88af2e6dc2d461fbf8f055473f16663e976f4d08e3e381d063fd88d` |
| `Fig5.tif` | Sec 4.3 | [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig5.tif) | 4470 × 4680 | 8–9 | 1,191,010 | `a2d1d93ba6eeb4263aab45b740377a00575cc4499928a8d9770537b18cdb04cd` |

PLOS now links to NAAS for optional automated assessment. This audit used local file checks and source font measurements. Send only main figures if choosing to use NAAS. [PLOS figure assessment](https://journals.plos.org/plosone/s/figures#loc-automated-figure-assessment)

## 5. Supporting information

Upload one file per caption under Supporting Information. The held-out and stress boards are the two pages of S2 Fig. The S4 workbook includes its consolidated Overview and sections A–E. All nine files are below the recommended 10 MB. [PLOS supporting information](https://journals.plos.org/plosone/s/supporting-information)

| Manuscript caption | Upload filename | Source | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| S1 Text | `S1_Text.docx` | [Submission copy](S1_Text.docx) | 13,222 | `65dfc21e01adfefe8692b389c83a1abbad44534277d8a0060aac752c2ef20740` |
| S1 Table | `S1_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Table.xlsx) | 11,578 | `f4988f203e21cc1f5899f56096ac2886ff233ff03f24f4815b96043ae44a5476` |
| S2 Table | `S2_Table.xlsx` | [paper-supplement-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v2/S2_Table.xlsx) | 11,152 | `26bac63754f83c36cd87527ec5a69f4c6c967170b965abf91fb3a094e0f26b7b` |
| S3 Table | `S3_Table.xlsx` | [paper-supplement-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v2/S3_Table.xlsx) | 18,494 | `8a2e7d589c2150385c6878de1cb4e6065d5014328e2cca7d77d776cb5099434c` |
| S4 Table | `S4_Table.xlsx` | [paper-supplement-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v2/S4_Table.xlsx) | 19,523 | `80d7505aa3290643bec000180d98ab9dbd4cece7f6d9b9758a564182f8577c01` |
| S1 Data | `S1_Data.zip` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Data.zip) | 3,780,412 | `72531876b3b8f11c56aa32edaf7d813637a38d3caaa909918b18c556c5c1ff67` |
| S1 Fig | `S1_Fig.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.tif) | 1,241,416 | `d80940a32b17dc6ff9a2c5deb749410493db58513800032b3dd3bc3387c9ee9e` |
| S2 Fig | `S2_Fig.pdf` | [Build from the two release PDFs](README.md#preparing-the-supporting-files) | 2,593,541 | `a7ba39d5891835147870d1e87379204ad00bc5a29845d1b1618bf2908d3f8ea2` |
| S3 Fig | `S3_Fig.tif` | [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/S3_Fig.tif) | 1,368,376 | `a0a1e1d113e9f20b1e42656ba48bee9572f65989e2e678cacaa81076f05fdd47` |

---

## 6. Mandatory PLOS ONE Policy & Submission Portal Declarations

[PLOS 投稿表单说明](https://journals.plos.org/plosone/s/submit-now)和[逐项审计](PLOS-FORMAT-AUDIT.md)列出了实际输入栏及对应文件。

1. **Ethics** — 正文不写伦理声明，由投稿表单收集。表单中填写：这项计算研究未涉及人体、个人资料或动物，因此不需要伦理审查和知情同意。
2. **AI 使用** — 正文致谢已交代使用范围和核验方法。Claude 与作者需补具体工具名，核实影响范围与相关图注。
3. **Data Availability** — 正式站已保存草稿并预留版本 DOI。作者发布前在系统填下文，正式发布后再更新为实际公开状态。

   > Zenodo has reserved DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557) for the benchmark data and reproduction code. The record will be made public upon publication. The [archived source code](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff) identifies the exact revision used for the archive.

4. **Funding** — 已确认在投稿系统填 “The author(s) received no specific funding for this work.” 正文致谢不含资助信息。
5. **Competing interests** — 已确认在系统填 “The authors have declared that no competing interests exist.”
6. **Author contributions** — 在表单录入下列已确认的 CRediT 角色；通讯作者在个人资料中关联其 ORCID。
7. **Cover letter** — 独立文件 [cover-letter.docx](cover-letter.docx) 已由 Word 验证为一页。通讯作者邮箱已填。作者定稿时核对日期、既往沟通、建议的学术编辑和归档地址。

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
