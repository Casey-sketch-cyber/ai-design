# DieLineDiff submission files for PLOS ONE

## Which manuscript to use

Use the [current LaTeX build](../latex/README.md) for the revised references. The archived `paper-latex-v2` files predate the page-range corrections.

- **Initial submission.** Upload `main.pdf` as the manuscript. It includes the text, tables, figure captions, references and supporting information captions. Upload the five main figures separately, along with the cover letter and nine supporting files.
- **Author review.** Use `main-reading.pdf` to read the text with all five figures in place. Keep this version out of the upload set.
- **After acceptance.** Rebuild the final revision. Supply `main-submission.tex`, which includes the formatted references, with the matching updated PDF. See the [PLOS ONE LaTeX guidelines](https://journals.plos.org/plosone/s/latex).

Edit only [main.tex](../latex/main.tex) for the manuscript and [references.bib](../latex/references.bib) for the bibliography. Run `bash paper/latex/build.sh` from the repository root to regenerate all three files. The [build instructions](../latex/README.md) describe the toolchain, original template and figure sources.

See the [submission checklist](CHECKLIST.md) for author confirmations and the [format audit](PLOS-FORMAT-AUDIT.md) for verification details.

## File manifest

The initial submission consists of 16 files. Exclude `main-submission.tex`, listed here for production after acceptance. Upload the files separately and keep `S1_Data.zip` intact.

| File | Source | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `main.pdf` | [Build from LaTeX](../latex/README.md) | 380,981 | `8af7d5c91479714ce4d8cd843a84686ba790dbf904a2de22979ef318d6aeeb8d` |
| `main-submission.tex` | [Build from LaTeX](../latex/README.md) | 74,075 | `915c07650bad4e484b7c1e112317942104eb2238274f20b11526c9ba024c4677` |
| `cover-letter.docx` | [Compiled letter](cover-letter.docx) | 23,956 | `561da095ee86a87e76790c9927fc7a143a6a358d749cbcf89277c03e2bad375c` |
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
| `S1_Data.zip` | [Build S1 Data](../supplement/README.md#build-s1-data) | 3,780,552 | `8b28b9843b0061f15b7e4832e8f9ad90317abedb3e03384e8d522735d70296f8` |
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

## Rebuilding the cover letter

After editing [cover-letter.md](cover-letter.md), run the following command at the repository root.

```bash
bash paper/submission/build.sh
```

The script uses [cover-letter-reference.docx](cover-letter-reference.docx) to rebuild only [cover-letter.docx](cover-letter.docx). It requires Pandoc 2.11 or later and was tested with 3.8.3. Set `PANDOC` to the executable path if needed. The digest above identifies the committed letter. A fresh export can change document timestamps.
