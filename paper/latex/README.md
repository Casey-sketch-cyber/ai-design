# CMC 稿件（LaTeX）

[main.tex](main.tex) 是英文正文的唯一来源，使用 *Computers, Materials & Continua* 的[官方 LaTeX 模板](https://www.techscience.com/files/template/TSP-Latex.zip)，文档类选项为 `cmc,article,submit,moreauthors,pdftex`。`Definitions/` 是模板自带的文件，未改动。

| 文件 | 用途 |
| --- | --- |
| [main.tex](main.tex) | 正文、公式、算法、表格、图注、声明和参考文献 |
| [references.bib](references.bib) | 47 条文献的书目信息，改文献只改这里 |
| [make_sources.py](make_sources.py) | 从结果文件写出表 1，从 `references.bib` 写出文献列表，都直接写进 `main.tex` |
| [build_pdf.py](build_pdf.py) | 编译，并在有未解析引用、缺字或越界时报错 |
| `Fig1.png` 至 `Fig5.png` | 主图，约 15 MB，不进仓库。从投稿包的 LaTeX ZIP 取出，或用 [build_figures.py](../figures/claude/build_figures.py) 重画 |

## 修改与编译

在仓库根目录运行。需要 Python 3.10 以上，依赖为 NumPy、SciPy、Pillow、pypdfium2、pytest 和 shapely，另需 TeX Live 或 TinyTeX 的 pdfLaTeX。

```sh
python paper/latex/make_sources.py               # 数据或文献有改动时运行
python paper/make_details.py                     # 更新 docs/EXPERIMENT_DETAILS.md
python paper/latex/build_pdf.py paper/latex/output/main.pdf
python -m pytest -q paper/test_manuscript.py     # 正文每个数字都从结果文件重算
```

- 正文目前 15 页。期刊对超过 15 页的部分每页加收 100 美元，加内容前先看页数。
- 正文和投稿信引用独立的 [DieLineDiff 代码仓库](https://github.com/ZTL-SZPU/DieLineDiff)，源代码与两处[实验细节](../../docs/EXPERIMENT_DETAILS.md)链接固定在同一提交。更新实验细节时，先在代码仓库提交并验证，再同步 `main.tex`、`cover-letter.md`、[投稿包说明](../submission/README.md)、[清单](../submission/CHECKLIST.md)和 [release_links.py](../submission/release_links.py) 的提交号与实验细节 SHA-256（UTF-8、LF）。运行 `python paper/submission/build_package.py --letter-only` 重建投稿信。设置环境变量 `DIELINEDIFF_RELEASE_REPO` 为独立仓库的本地目录后，测试还会直接读取该提交，核对实验细节全文和生成代码。
- 投稿文件由[打包脚本](../submission/build_package.py)生成，见[投稿包说明](../submission/README.md)。

## 早先的文件

[reference-pages.md](reference-pages.md) 是会议论文页码的核对记录，编号对应 Electronics 稿。`plos2025.bst` 和 `plos_latex_template.tex` 是最早投 PLOS ONE 时的模板，现已不用。Electronics 稿及其构建脚本见[提交 f5ea7cb](https://github.com/Casey-sketch-cyber/ai-design/tree/f5ea7cb/paper/latex)。
