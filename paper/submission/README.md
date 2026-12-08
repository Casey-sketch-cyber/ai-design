# PLOS ONE Submission Build Package (`paper/submission/`)

This directory contains the reproducible Pandoc build pipeline, official PLOS CSL style, Word reference template, compiled submission manuscript, and pre-submission checklist for *PLOS ONE*.

## Files

- `manuscript.docx` — Submission-ready Word manuscript compiled from `../manuscript.md` and `../references.bib` using `pandoc 3.14` + `plos.csl` + `reference.docx` + `plos_filter.lua` (single-column, double-spaced Times New Roman 12 pt, continuous line numbers, centered page numbers, ≤ 3 heading levels, Vancouver numbered square-bracket citations `[1]`, 56 numbered references ordered by first citation, editable black-text tables, and `Fig 1.`–`Fig 6.` captions placed immediately after first citation).
- `plos.csl` — Official PLOS Citation Style Language stylesheet (Vancouver / ICMJE numbered square-bracket style; `et-al-min="7"`, `et-al-use-first="6"`).
  - **Source URL:** https://raw.githubusercontent.com/citation-style-language/styles/master/plos.csl
  - **SHA-256:** `9E4E46B754097CCC48377AEEECCF28E1D58C3FAC169A46CBC7EF8A5FAD97C35F`
- `reference.docx` — Custom *PLOS ONE* Word reference template (US Letter, 1 in margins, continuous line numbers, centered footer page numbers, double-spaced Times New Roman 12 pt black prose, ≤ 3 heading levels, unshaded black horizontal-rule table styling).
- `plos_filter.lua` — Pandoc Lua filter promoting H1 to Word `Title` style and shifting H2–H4 to `Heading 1`–`Heading 3`, converting inline Markdown code spans to regular body font, and normalizing `**Figure N.**` captions to PLOS ONE `**Fig N.**`.
- `build.sh` — One-command reproducible build script (`bash paper/submission/build.sh`).
- `CHECKLIST.md` — Item-by-item *PLOS ONE* submission compliance checklist with `[AUTHOR]` action items clearly flagged.

## Rebuilding `manuscript.docx`

After filling `[AUTHOR: …]` placeholders in `paper/manuscript.md`, run from the repository root:

```bash
bash paper/submission/build.sh
```

Requires `pandoc >= 2.11` (built-in `--citeproc`; tested with `pandoc 3.14`). To point to a specific binary, run `PANDOC=/path/to/pandoc bash paper/submission/build.sh`.
