# PLOS ONE Submission Build Package (`paper/submission/`)

This directory contains the reproducible Pandoc build pipeline, locally adapted CSL Project PLOS style, Word reference template, compiled submission manuscript, cover letter, and pre-submission checklist for *PLOS ONE*.

## Local Files in `paper/submission/`

- `manuscript.docx` — Word manuscript compiled from `../manuscript.md` and `../references.bib` using `pandoc 3.8.3` + `plos.csl` + `reference.docx` + `plos_filter.lua` (single-column, double-spaced Times New Roman 12 pt, continuous line numbers, centered page numbers, ≤ 3 heading levels, author affiliation superscripts, Vancouver numbered square-bracket citations `[1]`, 55 numbered references ordered by first citation, 3 editable black-text tables, and `Fig 1.`–`Fig 5.` captions placed immediately after first citation; `S1–S3 Fig` captions at end).
- `cover-letter.md` is the English source for [cover-letter.docx](cover-letter.docx). The build uses `cover-letter-reference.docx` for the separate, signed one-page letter. Replace the DOI and repository placeholders when Task 63 has a reserved DOI.
- `plos.csl` — Locally adapted CSL Project PLOS stylesheet (Vancouver / ICMJE numbered square-bracket style; `et-al-min="7"`, `et-al-use-first="6"`).
  - **Source URL:** https://raw.githubusercontent.com/citation-style-language/styles/master/plos.csl
  - Upstream source SHA-256 (before local changes) `9e4e46b754097ccc48377aeeeccf28e1d58c3fac169a46cbc7ef8a5fad97c35f`.
  - Adapted file SHA-256 (repository bytes, LF line endings) `b1be8d5acb1bfb2594eaae500176af055a5dc8b99dcfd31dc774127dde39701e`.
- `reference.docx` — Custom *PLOS ONE* Word reference template (US Letter, 1 in margins, continuous line numbers, centered footer page numbers, double-spaced Times New Roman 12 pt black prose, ≤ 3 heading levels, unshaded black horizontal-rule table styling).
- `plos_filter.lua` — Pandoc Lua filter promoting H1 to Word `Title` style and shifting H2–H4 to `Heading 1`–`Heading 3`, converting inline Markdown code spans to regular body font, and normalizing `**Figure N.**` captions to PLOS ONE `**Fig N.**`.
- `build.sh` — One-command reproducible build script (`bash paper/submission/build.sh`).
- `CHECKLIST.md` — Item-by-item *PLOS ONE* submission compliance checklist with remaining `[AUTHOR]` items flagged and author-confirmed declarations preserved. See the [itemized PLOS format audit](PLOS-FORMAT-AUDIT.md) for tested artifacts and open editorial questions.

## Complete Submission Upload Asset Manifest

| Submission Item | Source / Release | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `manuscript.docx` | [Compiled manuscript](manuscript.docx) | Rebuilt per commit | Verify the regenerated copy after editorial or DOI edits. |
| `cover-letter.docx` | [Compiled letter](cover-letter.docx) | Rebuilt per commit | Replace the outstanding archive placeholders and rebuild before submitting. |
| `Fig1.tif` | [paper-figures-claude-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig1.tif) | 5,856,728 | `03733144a6cbc54b8aa7601d96594460f4167dc280b833271b080c94fb6e4bfb` |
| `Fig2.tif` | [paper-figures-claude-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig2.tif) | 6,408,188 | `10a40348431d88a2c1f2f117f9e5db7c8fd29d5d4f1cb0ffdf557c68eacf5d2f` |
| `Fig3.tif` | [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig3.tif) | 1,024,176 | `fd4c70305cf14505eb7b30d6b7f78490427823cd536b18451c2e4bfa78dabc80` |
| `Fig4.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.tif) | 6,553,340 | `a21fce53d88af2e6dc2d461fbf8f055473f16663e976f4d08e3e381d063fd88d` |
| `Fig5.tif` | [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig5.tif) | 1,191,010 | `a2d1d93ba6eeb4263aab45b740377a00575cc4499928a8d9770537b18cdb04cd` |
| `S1_Text.docx` | [Submission copy](S1_Text.docx) | 13,222 | `65dfc21e01adfefe8692b389c83a1abbad44534277d8a0060aac752c2ef20740` |
| `S1_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Table.xlsx) | 11,578 | `f4988f203e21cc1f5899f56096ac2886ff233ff03f24f4815b96043ae44a5476` |
| `S2_Table.xlsx` | [paper-supplement-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v2/S2_Table.xlsx) | 11,152 | `26bac63754f83c36cd87527ec5a69f4c6c967170b965abf91fb3a094e0f26b7b` |
| `S3_Table.xlsx` | [paper-supplement-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v2/S3_Table.xlsx) | 18,494 | `8a2e7d589c2150385c6878de1cb4e6065d5014328e2cca7d77d776cb5099434c` |
| `S4_Table.xlsx` | [paper-supplement-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v2/S4_Table.xlsx) | 19,523 | `80d7505aa3290643bec000180d98ab9dbd4cece7f6d9b9758a564182f8577c01` |
| `S1_Data.zip` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Data.zip) | 3,780,412 | `72531876b3b8f11c56aa32edaf7d813637a38d3caaa909918b18c556c5c1ff67` |
| `S1_Fig.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.tif) | 1,241,416 | `d80940a32b17dc6ff9a2c5deb749410493db58513800032b3dd3bc3387c9ee9e` |
| `S2_Fig.pdf` | [Build from the two release PDFs](#preparing-the-supporting-files) | 2,593,541 | `a7ba39d5891835147870d1e87379204ad00bc5a29845d1b1618bf2908d3f8ea2` |
| `S3_Fig.tif` | [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/S3_Fig.tif) | 1,368,376 | `a0a1e1d113e9f20b1e42656ba48bee9572f65989e2e678cacaa81076f05fdd47` |

## Preparing the supporting files

Submit the nine separately labeled supporting items listed above. Use the submission version of S4 Table, which includes the manuscript's Overview and sections S4A–E. S2 Fig is one PDF with the held-out and stress boards on pages 1 and 2. Download its two source PDFs and build the submission copy outside the repository. The same command also regenerates S1 Text and S4 Table from `paper/supporting-information.md` and the committed tables.

```sh
python -m pip install pypdf==7.1.0 XlsxWriter==3.2.9
gh release download paper-figures-v2 --repo Casey-sketch-cyber/ai-design --pattern 'S2_Fig_*.pdf' --dir "$INPUT_DIR"
python paper/submission/prepare_supporting.py --boards "$INPUT_DIR" --output "$UPLOAD_DIR"
```

Set `INPUT_DIR` and `UPLOAD_DIR` to local directories. The build verifies both source PDF hashes before combining the pages without re-rendering. The table records the verified output hashes with Pandoc 3.8.3. Set `PANDOC` to use a specific Pandoc executable.

## Rebuilding the manuscript and cover letter

After editing the manuscript, references, or cover letter, run from the repository root:

```bash
bash paper/submission/build.sh
```

Requires `pandoc >= 2.11` (built-in `--citeproc`; tested with `pandoc 3.8.3`). To point to a specific binary, run `PANDOC=/path/to/pandoc bash paper/submission/build.sh`.
