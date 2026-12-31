# CMC 投稿包

期刊为 *Computers, Materials & Continua*（Tech Science Press）。[投稿入口](https://ijs.tspsubmission.com/submit/cmc) · [作者指南](https://www.techscience.com/cmc/info/auth_instru) · [收费说明](https://www.techscience.com/cmc/info/article_charge)

先解压外层 `DieLineDiff-CMC.zip`，再把里面的文件分别上传。内层 LaTeX ZIP 不要解压，期刊要求源文件和图片放在同一个 ZIP 里。

| 文件 | 用途 |
| --- | --- |
| `DieLineDiff-CMC.pdf` | 15 页英文稿，五张图和一张表都在正文里 |
| `DieLineDiff-CMC-LaTeX.zip` | 编辑部可直接编译的全部源文件，入口为 `main.tex` |
| `Cover-Letter.docx` | 一页英文[投稿信](cover-letter.md) |
| `Figures/Fig1.tif` 至 `Fig5.tif` | 单独的主图，RGB、600 dpi、宽 16.51 cm |

本稿没有随稿补充材料。英文稿和投稿信同时列出 [GitHub 仓库](https://github.com/ZTL-SZPU/DieLineDiff)、[固定版本的源代码](https://github.com/ZTL-SZPU/DieLineDiff/tree/dfb9c56ad797296b6c8450854f4d4535002f21ba)和[同一版本的实验细节](https://github.com/ZTL-SZPU/DieLineDiff/blob/dfb9c56ad797296b6c8450854f4d4535002f21ba/docs/EXPERIMENT_DETAILS.md)。图像和原始归档仍在 [Zenodo](https://doi.org/10.5281/zenodo.25077557)。投稿前请逐项看[核对清单](CHECKLIST.md)。

## 重新打包

先按[编译说明](../latex/README.md)更新正文并跑通测试，再在仓库根目录运行。另需 python-docx。打包时会检查正文、投稿信、本说明和核对清单中的链接，含 Word 文件中实际可点击的地址。

```sh
python paper/submission/build_package.py --figures <图件目录> --output <交付目录>
```

`<图件目录>` 放 Fig1 至 Fig5 的 PNG 和 TIFF，由 [build_figures.py](../figures/claude/build_figures.py) 生成。脚本从 [cover-letter.md](cover-letter.md) 重建投稿信，编译英文稿，再把 LaTeX ZIP 解到空目录里重新编译，逐页比对文字和画面，不一致就停止。加 `--letter-only` 只更新本目录的 `cover-letter.docx`。

## 早先的文件

`S1_Text.docx`、`S4_Table.xlsx` 和 `prepare_supporting.py` 属于有补充材料的上一稿，[PLOS-FORMAT-AUDIT.md](PLOS-FORMAT-AUDIT.md) 是最早投 PLOS ONE 时的格式核对，都不在本次投稿包里。
