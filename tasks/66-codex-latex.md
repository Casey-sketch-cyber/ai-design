# 任务 66：按 PLOS ONE 官方 LaTeX 模板生成 LaTeX 稿与 PDF（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-10
- 分支：`codex/latex`
- 沟通语言：中文（代码与注释用英文）

作者觉得 Word 稿读起来费劲，要求按期刊要求改为 LaTeX 版本。PLOS ONE 接受 LaTeX 投稿。

## 1. 模板与规范

- 从 PLOS 官方 LaTeX 页面（https://journals.plos.org/plosone/s/latex）下载官方模板包（`plos_latex_template.tex`、`plos2015.bst` 等），在 README 中记录下载地址、日期和 SHA-256。**不要改动模板的宏定义和版式**，只填写内容。
- 逐条遵守该页面的 LaTeX 要求：使用的宏包限制；参考文献用 BibTeX 加 `plos2015.bst`，投稿时把 `.bbl` 内容粘进 `.tex`（按官方说明处理）；图不嵌入 `.tex`，图注放在首次引用后的位置；表格必须可编辑并符合官方格式；补充材料在文末只写标题和说明；行号；等等。以官方页面为准，不要凭记忆。

## 2. 内容转换

- 来源：`paper/manuscript.md`（以 main 上的最新版为准；若任务 63、65 已合入，包含其改动）、`paper/references.bib`（55 条）、`paper/supporting-information.md`（用于文末 S 文件说明）。
- 可以先用 pandoc 转出草稿，再手工整理到模板结构中，包括：
  - 标题、作者与单位上标、通讯作者和邮箱；
  - 摘要；
  - 各节；
  - 表 1–3：转为模板允许的 tabular 格式。表 1 已在任务 65 中转置为 8 列 × 14 行（指标为行、方法为列），通常不需要再特殊处理宽表；
  - 数学符号：E/R、|log(E/R)|、BCa 等改为规范的 LaTeX 写法；
  - 声明部分。
- **不改任何文字内容和数字。** 转换后逐段与 `manuscript.md` 比对：用脚本抽取纯文本做 diff，并把比对结果附在 PR 中，差异只允许是排版或符号层面的。

## 3. 产出（目录 `paper/latex/`）

1. `main.tex`（投稿版，按模板）、`references.bib`、`plos2015.bst`、`build.sh`（一条命令：pdflatex、bibtex、pdflatex、pdflatex）；
2. `main.pdf`：投稿版 PDF，按模板，不含图；
3. **`main-reading.pdf`：给作者阅读的版本**。内容与投稿版相同，但在图注位置把 Fig 1–5 的 PNG 预览直接插入（从各 Release 下载：Fig 1–2 用 `paper-figures-claude-v2`，Fig 3–5 用 v2/v3），方便通读。这一版只供阅读，不投稿。PNG 不要提交进 Git，在 build 脚本里下载或从本地路径读取，PDF 若超过 5 MB 就放进 Release `paper-latex-v1`；
4. `README.md`：说明两个 PDF 的区别、编译方法、模板来源，以及与 `manuscript.md` 的比对结果。

## 4. 与其他任务的关系

- **先做任务 67，合入后再做本任务**，以免内容改动和 LaTeX 转换互相冲突。如果已经开始，在 67 合入后把 main 合并进本分支，再同步一次。

- 任务 65（PLOS 格式核对）：如果尚未完成，请把 **LaTeX 版作为主要核对对象**，Word 版降为备用；如果已经完成，在本任务中按 65 的审计表复核 LaTeX 版的对应各项，结果追加到 `paper/submission/PLOS-FORMAT-AUDIT.md`。
- 任务 63（Zenodo DOI）：若 DOI 已回填，同步进 LaTeX；若尚未回填，保留 `[AUTHOR: DOI]` 占位，并在 README 中注明。
- `paper/manuscript.md` 仍是内容的唯一来源。以后改内容时先改 md，再重新生成或同步 LaTeX。

更新 `docs/PROGRESS.md`。在分支 `codex/latex` 上提交，推送并创建 PR，**不要自己合并**。
