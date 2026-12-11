# DieLineDiff 的 PLOS ONE LaTeX 稿

[投稿 PDF](main.pdf) 包含正文、表 1–3、图注、参考文献与补充材料说明。[作者阅读 PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-latex-v1/main-reading.pdf) 在相同正文的图注旁显示五张主图，便于对照阅读。初次投稿上传前者，同时分别上传主图及补充附件。接收后按期刊要求提供含完整参考文献的单一 TeX 源文件。[PLOS ONE LaTeX 指南](https://journals.plos.org/plosone/s/latex)

## 从 Markdown 重建

正文以 [manuscript.md](../manuscript.md) 为准，参考文献以 [references.bib](../references.bib) 为准，补充附件及说明见 [supporting-information.md](../supporting-information.md)。修改内容时先更新相应源文件，再重建两版 PDF。投稿源文件为 [main.tex](main.tex)，文末已内联 BibTeX 生成的参考文献。

在仓库根目录运行以下命令。需要 Bash、Python 3 及 Pillow、Pandoc、含 pdfLaTeX 和 BibTeX 的 TeX Live。本次使用 TeX Live 2026、Pandoc 3.8.3 和 Pillow 13.0.0。

```bash
bash paper/latex/build.sh
python3 paper/latex/check_content.py
```

脚本在独立目录内运行 pdfLaTeX、BibTeX，再把生成的参考文献写进源文件，连续运行 pdfLaTeX 直到交叉引用稳定。阅读版共用这份参考文献，在相同图注位置插入原图后另行编译。两个目标各运行 2–4 遍以解析行号、书签和末页编号，本次阅读版使用三遍。要保留两版的编译日志及阅读版 TeX 供复核，可设置 `KEEP_LATEX_BUILD=1`。用 `LATEX_BUILD_ROOT` 指定临时编译目录。

阅读图源由[图件清单](../figures/release-assets.csv)定位，脚本下载后逐件校验字节数和 SHA-256。离线复现可设置 `FIGURE_SOURCE_DIR` 指向存有 `Fig1.tif`、`Fig2.tif`、`Fig3.png`、`Fig4.png`、`Fig5.png` 的目录。图 1、2 分别由 ≥8 pt 正式 TIFF 无损转为 PNG，图 3–5 直接使用发布的 PNG。[图 1–2](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-claude-v2) · [图 3–4](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v2) · [图 5](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v3)

## 模板来源

2026-12-10 从 PLOS ONE 下载模板包。包内模板标记为 3.8（2026 年 4 月），配套的 BibTeX 样式实际名为 `plos2025.bst`，本稿据此编译。仓库保留原始模板和样式供校验。[官方说明](https://journals.plos.org/plosone/s/latex) · [官网下载 ZIP](https://journals.plos.org/plosone/s/file?id=1457/PLOS_latex_template.zip)

| 文件 | SHA-256 |
| --- | --- |
| PLOS_latex_template.zip | `ea3a8a0fdbac77f95de47639541b09ef1583e059ace6783367490af9fa0b9a60` |
| plos_latex_template.tex | `39e3d8ede54a3b4230f4e0dbb66fdba874cd9a16f2c5699263edb1bee4845842` |
| plos2025.bst | `8470ef5e547189a61d8eef2cfd7a65fbb84b77b881ccb42ed6815da86a04c490` |

## 定稿比对

[逐段核对脚本](check_content.py) 分别读取 Markdown 和生成的 TeX，统一排版引号、引用标签、等价的数学符号和上下标写法，然后依序比较文本与表格。用 `--tex <阅读版 TeX 路径>` 可检验阅读版源件，用 `--report-dir <目录>` 可保存逐标记差异。

- 两版都通过原稿 122 个内容块、9,479 个标记的比对，差异为零。三表含表头分别为 15 × 8、14 × 8、5 × 9，277 个单元格逐格相同。5 条主图注均在首次引用段后，74 次文献引用对应 55 个按首次引用排序的条目，4 个正文及补充说明的外链目标一致。
- 文末 9 项说明的编号与独立补充材料一致，依次为 S1 Text、S1–S4 Table、S1 Data、S1–S3 Fig。投稿版的内联参考文献与实际生成的 `.bbl` 相同。BibTeX 对 23 条缺少页码的源条目给出提示，保留了已核实的书目信息。
- 已逐页查看投稿版的 16 页和阅读版的 19 页。排除页脚与行号后，两版 PDF 的 8,190 个文本项及其次序一致，正文行号均从 1 连续排到 398。投稿版含 0 张嵌图；阅读版第 3、4、9、10、12 页依次显示图 1–5。将 PDF 图像解码到 RGB 后，五张图逐像素匹配已校验的图源。模板在引言切换页边距后，正文页左下角的编译日期落在纸张外，右下角页码正常。两版的最终 LaTeX 日志均无溢出或未解析引用。
- 正式 Zenodo 草稿的预留 DOI 为 `10.5281/zenodo.25077557`。两版的 Data availability 和 S1 Data 说明各有一处可点击的相同 DOI。记录在草稿阶段，文中列出固定代码版本。[代码快照](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff)

| 成品 | 大小（字节） | SHA-256 |
| --- | ---: | --- |
| 投稿 PDF | 286033 | `ee4d9cef6d081e5633af7a896c4de312c4a921e2ef3058f369b2963987e7ebfd` |
| 阅读 PDF | 7246487 | `0e58ea1966a32cb2e1282cda8327a962fbc5af0baf5b4f39a6a9328af957f1d0` |
