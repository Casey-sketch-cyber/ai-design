# DieLineDiff 的 PLOS ONE LaTeX 稿

**以后直接编辑 [main.tex](main.tex)。** [references.bib](references.bib) 是唯一文献库。[补充材料](../supporting-information.md)和[投稿信](../submission/cover-letter.md)分别维护。初投时上传无图 PDF，另附五张主图和九份补充材料。接收后，在最终修改完成时重新编译，提交同一次构建的单文件 TeX 和无图 PDF。[期刊指南](https://journals.plos.org/plosone/s/latex) · [上传清单](../submission/README.md)

2026-12-15 已按[会议论文核对记录](reference-pages.md)补全 23 条页码。本次构建同步更新了致谢、指标首现全称和消融检验族说明。下表为本地编译结果。[英文历史版本](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-latex-v2)早于此次修订。

| 成品 | 用途 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `main.pdf` | 初次投稿，16 页，含图注、表格与参考文献 | 381,230 | `0edec41a0e88dd1c1788c0540e4219e88dd137b1ce0db4cf464d3c29fbe52a49` |
| `main-reading.pdf` | 作者通读，19 页，含五张主图 | 7,309,638 | `926ddef84fcf5af33412ddbaafeda296f0287eb82b24b7be3b5b071cec2b16dc` |
| `main-submission.tex` | 接收后提供的单文件，已内联完整书目 | 74,487 | `e9bd07fec3fe52983da53de89ec7968240c810725104d1e3c62af80c1c83cb0b` |

## 作者核对稿

每次交作者核对时，同步[中文译文](../zh/manuscript-zh.md)，在仓库根目录运行以下命令，将 `main-reading.pdf`（英文）和 `main-reading-zh.pdf`（中文）一起交付。两份都含五张原图。投稿仍用 `main.pdf`。

```bash
bash paper/latex/build.sh --bilingual
```

双语构建还需要 Pandoc 3、XeLaTeX、xeCJK、TeX Gyre Termes / Heros 和等线字体（无等线时用 Fandol 宋体与黑体）。可用 `PANDOC` 和 `XELATEX` 指定程序。中文稿由[排版脚本](../zh/prepare_review.py)和[模板](../zh/review-template.tex)生成，复用本次英文构建的图片、编号公式与 BibTeX 文献表。正文翻译仍需人工核对。

脚本比对引文组、编号公式、三表数值及其强调标记，再检查总页数和图、表、公式的页码。英文稿改动引起分页变化时，按最新带图英文 PDF 调整脚本中的分页位置及图高，重新编译后逐页检查。核对通过才会更新输出目录。

## 编译英文稿

在仓库根目录运行以下命令。需要 Bash、配有 pdfLaTeX 和 BibTeX 的 TeX Live，以及 Python 3 和 Pillow。发布版使用 TeX Live 2026、Python 3.12.14 和 Pillow 13.0.0。

```bash
bash paper/latex/build.sh
```

脚本在临时目录调用 BibTeX 和原版 `plos2025.bst`，将生成的 `main.bbl` 嵌入单文件并编译。阅读版从同一份内容派生，只在各图注旁加入对应图片。交叉引用稳定、无越界框或缺字后，脚本将三份成品写入 `paper/latex/`。编译产物不纳入源文件管理。

- 维护正文时保留 `\bibliography{references}`、五个带 `\label{fig1}` 至 `\label{fig5}` 的图注环境和公式标签。初稿中的三处公式引用已改为 `\ref`。图表和公式由 LaTeX 编号。
- 文献库保留原始核验记录。构建时只在临时副本里去掉内部核验备注和重复的 DOI 网址，采用已核短刊名，并将访问日期、网页和预印本字段映射至官方样式。新增条目沿用现有的每行一个花括号字段的写法。
- 程序从[图件清单](../figures/release-assets.csv)读取 `current` 行，按文件大小和 SHA-256 逐一核验。[图 1、2](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-claude-v2)来自 TIFF，构建时无损转为 PNG。[图 3、5](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v5) 和 [图 4](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v2) 使用发布的 PNG。
- 离线编译时可用 `FIGURE_SOURCE_DIR` 指向已下载的 `Fig1.tif`、`Fig2.tif`、`Fig3.png`、`Fig4.png`、`Fig5.png` 所在目录。`PYTHON`、`PDFLATEX` 和 `BIBTEX` 可指定程序路径。`LATEX_BUILD_ROOT` 可指定临时目录，`KEEP_LATEX_BUILD=1` 保留日志。页脚日期默认取自最近一次改动稿件、文献库或样式的提交，复核本次编译可设 `SOURCE_DATE_EPOCH=1797336000`。

## 模板来源

2026-12-10 从 PLOS ONE 下载模板包。包内模板标记为 3.8（2026 年 4 月），配套的 BibTeX 样式实际名为 `plos2025.bst`，本稿据此编译。仓库保留原始模板和样式供校验。[官方说明](https://journals.plos.org/plosone/s/latex) · [官网下载 ZIP](https://journals.plos.org/plosone/s/file?id=1457/PLOS_latex_template.zip)

| 文件 | SHA-256 |
| --- | --- |
| PLOS_latex_template.zip | `ea3a8a0fdbac77f95de47639541b09ef1583e059ace6783367490af9fa0b9a60` |
| plos_latex_template.tex | `39e3d8ede54a3b4230f4e0dbb66fdba874cd9a16f2c5699263edb1bee4845842` |
| plos2025.bst | `8470ef5e547189a61d8eef2cfd7a65fbb84b77b881ccb42ed6815da86a04c490` |

## 迁移核对

迁移前使用按新结构适配的任务 66 比对脚本，基准为 [任务 69 的原稿](https://github.com/Casey-sketch-cyber/ai-design/blob/ed15d950fc1b5db2a6fd2c51f4dc295f11428d96/paper/manuscript.md)。核对通过后移除了旧稿及一次性转换和比对脚本。2026-12-14 复核的 [PLOS 表格指南](https://journals.plos.org/plosone/s/tables)明确允许黑色粗体和下划线。

### 转换前后比对结果

- 逐段对照 117 个正文、标题、表注和补充说明等文本块，文字与数字差异为零。统一了排版引号、空白、上下标和等价数学符号。文中 4 个链接目标及顺序一致。
- 5 条主图注逐条一致，均紧跟首次引用段。9 项补充说明与原稿一致，附件编号及顺序与独立补充材料一致。
- 16 个公式逐项核对了符号、分组、上下标和顺序。两版编译结果均自动编号为 (1)–(16)，三处引用按正文顺序指向 (1)、(12)、(8)。
- 77 次引用按原稿顺序逐一核对，BibTeX 的 55 条文献及两版编译编号均按首次引用排序，原始文献库内容一致。
- 三表共 277 格，逐格核对内容及标记范围。下表的单元格数包含表头，粗体与下划线只计数据行。表头按原有样式单独核对。

| 表 | 行 × 列 | 单元格 | 粗体 | 下划线 | 差异 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 15 × 8 | 120 | 15 | 15 | 0 |
| 2 | 14 × 8 | 112 | 13 | 0 | 0 |
| 3 | 5 × 9 | 45 | 8 | 11 | 0 |

投稿单文件与原稿展开 BibTeX 后的内容一致。阅读版只多出对应图注处的 5 张图。两版最终日志均无未解析引用、缺字或越界。

### 迁移时的成品检查

- 逐页核对两份 PDF。投稿版第 4–8 页有 16 个编号公式，第 9–11 页各有一张可编辑表，列和误差区间均在页面内。两版行号连续为 1–365，去掉页脚和行号后，8,673 个文本项完全一致。沿用模板原有版式，从引言起左页脚的编译日期移出纸面，正文和右下页码完整。
- 投稿版无嵌图。阅读版第 2、3、10、12、13 页依次为图 1–5，解码为 RGB 后逐像素匹配发布图源。分别通过在线下载和离线图源重建，三份交付件逐字节相同。移除旧稿后再次重建，结果不变。单独复制投稿 TeX 至空目录后可独立编译，16 页文字与投稿 PDF 相同。
- 2026-12-15 复核时，补全 23 条会议论文的起止页，BibTeX 不再报告空页码。中英文带图版均为 19 页，55 条文献按相同顺序排在第 15–19 页。其他投稿待核事项见[格式审计](../submission/PLOS-FORMAT-AUDIT.md)。

### 投稿包复核（2026-12-15）

- 无图投稿稿第 12 页和英文带图核对稿第 15 页的 GPT-6 段落已与作者提供的文字逐字核对，排除复制时混入的页边行号。中文版第 15 页同步更新。其他工具的研究用途和验证方法在致谢中另列。
- 英文投稿版共 16 页。两份核对稿各 19 页，5 图、3 表和 16 个编号公式逐项同页。三份最终日志均无未解析引用、缺字及越界。
