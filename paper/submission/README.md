# PLOS ONE Submission Build Package (`paper/submission/`)

This directory contains the reproducible Pandoc build pipeline, official PLOS CSL style, Word reference template, compiled submission manuscript, cover letter, and pre-submission checklist for *PLOS ONE*.

## Local Files in `paper/submission/`

- `manuscript.docx` — Submission-ready Word manuscript compiled from `../manuscript.md` and `../references.bib` using `pandoc 3.14` + `plos.csl` + `reference.docx` + `plos_filter.lua` (single-column, double-spaced Times New Roman 12 pt, continuous line numbers, centered page numbers, ≤ 3 heading levels, author affiliation superscripts, Vancouver numbered square-bracket citations `[1]`, 56 numbered references ordered by first citation, 3 editable black-text tables, and `Fig 1.`–`Fig 5.` captions placed immediately after first citation; `S1–S3 Fig` captions at end).
- `cover-letter.md` — One-page English cover letter (407 words) addressed to the *PLOS ONE* editors, signed by corresponding author Zhantu Liang (no suggested/opposed reviewers; `[AUTHOR: Date]`, `[AUTHOR: e-mail]`, `[AUTHOR: DOI]`, and `[AUTHOR: GitHub release URL]` placeholders marked).
- `plos.csl` — Official PLOS Citation Style Language stylesheet (Vancouver / ICMJE numbered square-bracket style; `et-al-min="7"`, `et-al-use-first="6"`).
  - **Source URL:** https://raw.githubusercontent.com/citation-style-language/styles/master/plos.csl
  - **SHA-256:** `9E4E46B754097CCC48377AEEECCF28E1D58C3FAC169A46CBC7EF8A5FAD97C35F`
- `reference.docx` — Custom *PLOS ONE* Word reference template (US Letter, 1 in margins, continuous line numbers, centered footer page numbers, double-spaced Times New Roman 12 pt black prose, ≤ 3 heading levels, unshaded black horizontal-rule table styling).
- `plos_filter.lua` — Pandoc Lua filter promoting H1 to Word `Title` style and shifting H2–H4 to `Heading 1`–`Heading 3`, converting inline Markdown code spans to regular body font, and normalizing `**Figure N.**` captions to PLOS ONE `**Fig N.**`.
- `build.sh` — One-command reproducible build script (`bash paper/submission/build.sh`).
- `CHECKLIST.md` — Item-by-item *PLOS ONE* submission compliance checklist with remaining `[AUTHOR]` items flagged and author-confirmed declarations preserved.

## Complete Submission Upload Asset Manifest

| Submission Item | Source / Release | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `manuscript.docx` | Local build (`bash paper/submission/build.sh`) | Rebuilt per commit | Run `sha256sum paper/submission/manuscript.docx` after filling `[AUTHOR: corresponding author e-mail]` |
| `cover-letter.md` | Local (`paper/submission/cover-letter.md`) | — | Fill `[AUTHOR]` placeholders before upload |
| `Fig1.tif` | Current [paper-figures-claude-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v1/Fig1.tif) *(updated to `paper-figures-claude-v2` ≥ 8 pt in Codex Task 62)* | 5,854,606 (`v1`) | `8d8e690e02935b5b2d6bdc4ae78a1c983ef4ae97ea72546442e0cdd3692fc2f4` (`v1`) |
| `Fig2.tif` | Current [paper-figures-claude-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v1/Fig2.tif) *(updated to `paper-figures-claude-v2` ≥ 8 pt in Codex Task 62)* | 6,407,516 (`v1`) | `fbc3189282a3eaf7d59f3985da65904bbf0f129f746bf0c36f2954d70b0bb059` (`v1`) |
| `Fig3.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig3.tif) | 813,072 | `3e487f8f9f68acbea7e7c57a610598c5d03350b4e6fa41dc1356fb474d99c773` |
| `Fig4.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.tif) | 6,553,340 | `a21fce53d88af2e6dc2d461fbf8f055473f16663e976f4d08e3e381d063fd88d` |
| `Fig5.tif` | [paper-figures-v3](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v3/Fig5.tif) | 1,429,554 | `3ad84329fb99ff9f763eb119636712ad66991561c6511a93caf74ce8343cbaf9` |
| `S1_Text.pdf` *(or `.docx`)* | Export S1 Text section from `paper/supporting-information.md` | — | Export before upload (< 10 MB) |
| `S1_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Table.xlsx) | 11,578 | `f4988f203e21cc1f5899f56096ac2886ff233ff03f24f4815b96043ae44a5476` |
| `S2_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S2_Table.xlsx) | 11,106 | `8645856154ab894a977154a78bc3428993c75438dcaff6d1a2c2aff641babc66` |
| `S3_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S3_Table.xlsx) | 17,994 | `29ec225bfd1ef1bf9cda64dedfb62ac6ee2dba4e88f8cc43c02b3caf77988bc5` |
| `S4_Table.xlsx` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S4_Table.xlsx) | 17,673 | `dadb156df4cb8d76910ee70e3959ff97b0d027fff66c46065da02707fcf9ee88` |
| `S1_Data.zip` | [paper-supplement-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-supplement-v1/S1_Data.zip) | 3,780,412 | `72531876b3b8f11c56aa32edaf7d813637a38d3caaa909918b18c556c5c1ff67` |
| `S1_Fig.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.tif) | 1,241,416 | `d80940a32b17dc6ff9a2c5deb749410493db58513800032b3dd3bc3387c9ee9e` |
| `S2_Fig_TEST.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_TEST.tif) | 4,968,204 | `a864872a316ac57ca16e7ffbc15495325d3961e7a810d0a7b9f2f278a6d68044` |
| `S2_Fig_Stress.tif` | [paper-figures-v2](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_Stress.tif) | 2,922,858 | `9c02e790b332a62b97c5d78d277fface52b7b1c60ba2ef0e44326458f9d1c11d` |
| `S3_Fig.tif` *(renamed from `Fig6.tif`)* | Release `paper-figures-v4` *(pending Codex Task 62; current `Fig6.tif` in `paper-figures-v2`)* | 1,024,572 (`v2`) | `60db04d3b3157796617af224cb9e235cd23a51f57497163163bde69eadbd55a4` (`v2`) |

## Rebuilding `manuscript.docx`

After replacing `[AUTHOR: corresponding author e-mail]` in `paper/manuscript.md`, run from the repository root:

```bash
bash paper/submission/build.sh
```

Requires `pandoc >= 2.11` (built-in `--citeproc`; tested with `pandoc 3.14`). To point to a specific binary, run `PANDOC=/path/to/pandoc bash paper/submission/build.sh`.
