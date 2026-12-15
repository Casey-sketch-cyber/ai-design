# 任务 70：正文只保留 LaTeX 稿（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-14
- 分支：`codex/latex-only`。任务 69 提交后，从 `codex/bar-figures` 拉出；若任务 69 已合入 main，就从 main 拉出
- 沟通语言：中文（代码与注释用英文）

## 背景

作者决定论文正文只要 LaTeX 稿，不再维护 Word 稿。

任务 66（PR #65，分支 `codex/latex`）已按 PLOS ONE 官方模板做过一版 LaTeX，由脚本从 `paper/manuscript.md` 自动生成 `main.tex`，并附有逐段比对脚本。但那一版是按重排前的结构转的。

PR #68（分支 `claude/paper-restructure`）之后，正文有三处变化：

- 结构改为五章：引言、相关工作、方法、实验、结论；
- 新增 16 个编号公式；
- 表格用粗体标最佳值、下划线标次佳值。

本任务以 PR #65 为基础，把新正文转成 LaTeX，并把 LaTeX 定为正文唯一的来源。转换完成后，不再保留正文的 Markdown 和 Word 副本。

## 1. 起步

1. 拉出 `codex/latex-only` 后，执行 `git merge origin/codex/latex`，取回 PR #65 的官方模板、`plos2025.bst` 和编译、比对脚本。
   - 冲突应当只出在 `docs/PROGRESS.md` 和 `paper/submission/PLOS-FORMAT-AUDIT.md`，两边内容都保留。
   - 不要强制推送，不要改写已推送的历史。
2. 模板沿用 PR #65 记录过 SHA-256 的官方包（2026-12-10 下载），不改模板的宏定义和版式。
3. 动手前重新打开以下两个官方页面，核对要求有无变化：
   - [PLOS ONE LaTeX 指南](https://journals.plos.org/plosone/s/latex)
   - [表格指南](https://journals.plos.org/plosone/s/tables)

   重点确认表格中能否使用粗体和下划线。如果不允许，停下来在 PR 里说明，不要自行换成别的标记。

## 2. 转换要求

来源是分支上最新的三个文件：`paper/manuscript.md`、`paper/references.bib`、`paper/supporting-information.md`。

可以先用 PR #65 的脚本或 pandoc 生成草稿，再手工整理成一份可以直接编辑的 `paper/latex/main.tex`。以后改正文都直接改这个文件，所以它要写得干净易读，不能是只给机器读的生成物。

- **节标题**
  - 用模板的带星号命令（`\section*`、`\subsection*`、`\subsubsection*`），最多三级。
  - 保留 md 中的节号，例如 `\section*{2. Related work}`、`\subsubsection*{3.4.1 Frozen-ring cap canvas}`。
  - 正文中“Section 4.2”这类引用原样保留。
- **公式**
  - 16 个编号公式都改为 `equation` 环境。多行公式用 `aligned` 或 `split`，每个公式只占一个编号。
  - 用 `\label{eq:...}` 自动编号，删掉 md 中为 Word 加的 `\qquad (n)`。
  - 编号必须仍是 (1)–(16)，顺序与 md 一致，以便和 `code/README.md` 代码对照表中的公式号对上。
  - 正文中的“Eq (14)”“Eqs (4)–(7)”改用 `\ref` 引用，编译出的文字保持不变。
  - 遵守模板注释中的公式规则：不用强制编号，也不用 `\nonumber`；粗体符号用 `\boldsymbol`；不把普通文字放进数学环境；行内公式两侧留空格。
- **表格**
  - 表 1–3 用模板允许的 `tabular`。粗体用 `\textbf{}`，下划线用 `\underline{}`，位置与 md 逐格一致：
    - 表 1、表 3：粗体为最佳值，下划线为次佳值；
    - 表 2：粗体为两个均值中较好的那个。
  - 宽表用 `adjustwidth`。不加颜色，单元格内不换行，不嵌套表格。
- **图**
  - 投稿版 `main.tex` 里不出现任何图形命令。
  - 只在每张图首次被引用的段落之后放 Fig 1–5 的图注，图注用分支上的新版（Fig 3、Fig 5 是柱状图图注）。
- **参考文献**
  - 继续用 BibTeX 和 `plos2025.bst`。
  - 把 `paper/references.bib` 移到 `paper/latex/references.bib`，作为唯一的文献库。PR #65 中由脚本复制出来的那份，用这份原件替换。
  - 如果官方要求上传的 `.tex` 必须内联参考文献，由 `build.sh` 从 `main.tex` 生成内联 `.bbl` 的单文件版本，并在 README 中说明上传哪个文件。手工维护的 `main.tex` 用 `\bibliography{references}`，里面不放 `.bbl` 内容。
- **其余部分**
  - Data availability、Acknowledgments 与 md 相同。DOI 用分支上已回填的值。
  - 文末 Supporting information 按 `paper/supporting-information.md` 的标题和说明写，格式用模板示例中的 `\paragraph*{S1 Text.}` 加 `\label`。

## 3. 内容不变的核对

1. 删除 md 之前，用 PR #65 的 `check_content.py` 比对 `main.tex` 与 `paper/manuscript.md`。脚本需要先按新结构改写，能处理公式、粗体和下划线。比对范围：
   - 文字与数字；
   - 表格逐格比对，包括粗体、下划线的位置；
   - 图注；
   - 文献的引用顺序和条数（55 条，按首次引用排序）；
   - 公式的数目、编号和内容。

   差异只允许出现在排版或符号层面。比对报告附在 PR 中。
2. 逐页查看编译出的 PDF，重点看 16 个公式和三张表：粗体、下划线是否正确，宽表有没有越出页面。
3. 核对通过后，删除 `paper/manuscript.md`，以及只为“从 md 生成 tex”服务的脚本（如 `render_manuscript.py`、`check_content.py`）。比对结果写进 PR 和 `paper/latex/README.md`。

## 4. 停止维护 Word 正文

1. 删除 `paper/submission/manuscript.docx`。
2. `paper/submission/build.sh` 只保留 cover letter 的构建。`plos_filter.lua`、`plos.csl`、`reference.docx` 等只为正文 docx 服务的文件，先用 grep 确认没有其他脚本在用，再删除。
3. 更新投稿说明：
   - `paper/submission/CHECKLIST.md`、`paper/submission/README.md`：正文文件改为 LaTeX 稿（投稿 PDF 和 TeX 源）。删去针对 Word 正文的检查项，换成对应的 LaTeX 检查项。
   - `paper/submission/PLOS-FORMAT-AUDIT.md`：按任务 65 的审计表对新 LaTeX 稿复核一遍，Word 稿相关的行标为“不再适用”。
4. 仓库中其他现行说明里指向 `paper/manuscript.md`、`manuscript.docx`、`paper/references.bib` 的地方，改为指向 `paper/latex/main.tex` 和 `paper/latex/references.bib`。至少检查：
   - `README.md`
   - `paper/zh/README.md`：其中把中文稿写作 `paper/manuscript.md` 的忠实译本
   - `docs/PAPER_STORY.md`
   - `docs/DATA_RELEASE_PLAN.md`
5. 以下文件是当时的记录，不要改：
   - `docs/PROGRESS.md`、`docs/DECISIONS.md` 中的历史条目；
   - `tasks/` 中的旧任务书；
   - `paper/number-check.md`、`paper/self-review.md`。
6. 以下文件不在本任务范围内，保持现状：补充材料 `S1_Text.docx`、cover letter、中文阅读稿（`paper/zh/` 下的 md 和 docx）。

## 5. 产出（目录 `paper/latex/`）

1. 源文件：
   - `main.tex`：正文的唯一来源；
   - `references.bib`；
   - `plos2025.bst`；
   - 官方原始模板，保留以便校验；
   - `build.sh`：一条命令生成两个 PDF。
2. `main.pdf`：投稿版，不含图。
3. `main-reading.pdf`：给作者通读的阅读版。
   - 由 `build.sh` 在临时目录里从 `main.tex` 派生，在各图注处插入图片；`main.tex` 本身不含图形命令。
   - 图片取 `paper/figures/release-assets.csv` 中当前有效（非 `superseded`）的版本：Fig 1–2 来自 `paper-figures-claude-v2`，Fig 3 和 Fig 5 来自任务 69 的 `paper-figures-v5`。
   - PNG 不提交进 Git。PDF 超过 5 MB 时放进 Release `paper-latex-v2`。
4. `README.md`，写明：
   - 编译方法，以及两个 PDF 的区别；
   - 模板来源；
   - 本次比对的结果；
   - 以后改正文直接改 `main.tex`，改完运行 `build.sh`。

## 6. 其他

- 更新 `docs/PROGRESS.md`。在 PR 中说明 PR #65 已被本任务取代（PR #65 由 Claude 关闭）。
- 提 PR，base 设为 `codex/bar-figures`（若任务 69 已合入 main，则设为 main）。不要自己合并。

## 验收

- `bash paper/latex/build.sh` 一条命令生成两个 PDF，编译日志中没有未解析的引用，也没有越界的 overfull box。
- 比对报告满足以下各项：
  - 文字和数字的差异为零；
  - 三张表逐格一致，粗体、下划线位置一致；
  - 16 个公式编号为 (1)–(16)，顺序与 md 一致；
  - 55 条文献按首次引用排序。
- PR 中附上公式页和三张表所在页的截图。
- 仓库中不再有正文的 md 和 docx 副本。
