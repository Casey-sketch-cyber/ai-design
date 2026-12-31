# DieLineDiff 的 Symmetry 稿件

[main.tex](main.tex) 是英文正文，[references.bib](references.bib) 保存 55 条已核实的书目信息。使用 [Symmetry 投稿说明](https://www.mdpi.com/journal/symmetry/instructions)链接的 [MDPI ACS 模板](https://res.mdpi.com/data/MDPI_template_ACS.zip?v=20261215)，文档类选项为 `symmetry,article,submit,moreauthors`。五张主图都在英文 PDF 中。

## 编译英文稿

在仓库根目录运行以下命令。需要 Python 3.10 以上、Pillow、TeX Live 的 pdfLaTeX、epstopdf 和 BibTeX。

```sh
python paper/latex/build_symmetry.py --output paper/latex/output
```

也可以用 `bash paper/latex/build.sh`。环境变量 `MDPI_TEMPLATE_ZIP` 可指定已下载的官方模板，`FIGURE_SOURCE_DIR` 可指定本地 Fig1.tif 至 Fig5.tif 的目录。未指定时，脚本从期刊网站和[图件清单](../figures/release-assets.csv)下载，校验版本后用原始像素生成 600 dpi PNG。若更新官方模板，先复核文档类、页码和引文，再更新 [构建脚本](build_symmetry.py)中的模板校验值。

- `DieLineDiff-Symmetry.pdf` 为带图投稿稿。
- `DieLineDiff-Symmetry-LaTeX.zip` 包含入口 `main.tex`、完整的 `references.tex`、五张主图和所需的 `Definitions` 文件。解压后运行三遍 `pdflatex -no-shell-escape main.tex` 即可离线重建英文稿。源码包已包含使用官方 mdpi.bst 生成的参考文献，编辑部无需另跑 BibTeX。

## 作者核对稿

添加 `--bilingual` 可同时生成 `DieLineDiff-Symmetry-ZH.pdf`，仅供作者核对。需要 XeLaTeX、xeCJK、等线或 Fandol、TeX Gyre 和 Pandoc。脚本从既有译文生成当次核对版，共用英文稿的公式、图件和参考文献，检查引文组、表格数值、强调格式、总页数及图表和公式页码。更新正文后请同时核对译文及分页锚点。

## 2026-12-17 迁移复核

与 [12 月 16 日的底稿](https://github.com/Casey-sketch-cyber/ai-design/tree/c36403350840c540c36ed64c35b46c4add190d94/paper/latex) 对照，摘要、数据可用性和 GPT-6 声明逐字相同。忽略交叉引用记法、自动编号、排版命令和浮动体位置，五章正文、8 条图表标题与 3 条表注相同。16 个公式、277 个表格单元格及 59 组引用均已核对。55 条参考文献采用 MDPI ACS 样式，保留[已核实的出版页码](reference-pages.md)。

本次两份 PDF 均为 18 页，24 个图表和公式位置相同。只用源码 ZIP 在空目录编译后，18 页英文稿逐页提取的文本与渲染像素均与出包稿相同。投稿文件见[清单](../submission/README.md)。
