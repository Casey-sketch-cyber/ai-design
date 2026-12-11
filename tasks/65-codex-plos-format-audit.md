# 任务 65：逐项核对 PLOS ONE 投稿格式（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-10
- 分支：`codex/plos-format-audit`
- 沟通语言：中文

作者要求仔细核对论文是否符合 PLOS ONE 的投稿规范。请以 PLOS ONE 官方页面为准逐项核对，每一项都要附官方原文链接，不要凭记忆判断：
https://journals.plos.org/plosone/s/submission-guidelines 、/s/figures 、/s/tables 、/s/supporting-information 、/s/data-availability 、/s/latex（如适用），以及 Editorial Manager 的投稿说明。

## 核对范围

对象：`paper/submission/manuscript.docx`（以重新运行 `build.sh` 后的版本为准）、`paper/manuscript.md`、`paper/supporting-information.md`、`paper/submission/cover-letter.md`，以及全部图件与补充文件。至少包括：

1. **文件格式与版式**：DOCX；双倍行距；行号；页码；字体与字号；页边距；标题层级（不超过 3 级）；正文中不嵌入图片。
2. **标题页**：完整标题；短标题（running title，≤ 70 字符，按官方要求核对）；作者与单位的上标格式；通讯作者标注与邮箱；单位写法。
3. **结构**：各节的顺序和名称（Abstract、Introduction、Materials and methods、Results、Discussion、Conclusions〔是否必需〕、Acknowledgments、References、Supporting information）；摘要字数上限；摘要中不得有引用；缩写首次出现时给出全称。
4. **引用与参考文献**：方括号数字编号，按首次出现顺序编号；Vancouver 格式细节（作者数超过 6 人时用 “et al.”，期刊缩写，DOI 格式）；预印本和软件条目的写法；正文中的引用与列表一一对应。
5. **图**：
   - 每张图在正文中按顺序引用；图注放在首次引用该图的段落之后；
   - 图注格式为 “Fig 1.” 加加粗标题；
   - 文件名为 Fig1.tif 等；TIFF 或 EPS；尺寸、dpi、颜色模式、文件大小；图中文字 ≥ 8 pt；无多页 TIFF；
   - 能运行 PACE 的话就运行，不能运行就逐项手工核对，并说明原因。
6. **表**：可编辑表格（不是图片）；表注放在表格上方；表格位置在首次引用之后；没有竖线、彩色底纹等禁止格式（按官方要求）。
7. **补充材料**：命名（S1 Table、S1 Fig、S1 Text、S1 Data）；正文末尾的标题和说明格式；文件格式与大小；正文中有引用。
8. **声明**：
   - Data Availability（与任务 63 的 DOI 衔接）；
   - Funding（“The author(s) received no specific funding for this work.”）；
   - Competing interests；
   - 伦理（不涉及人和动物）；
   - 作者贡献（CRediT）；
   - AI 工具使用的披露位置是否符合 PLOS 的现行政策（查官方页面）；
   - 致谢中不得出现资助信息。
9. **Cover letter**：PLOS 对 cover letter 的要求。
10. **其他**：期刊对软件或代码可用性的要求，统计报告的要求，以及其他官方明确列出的检查项。

## 产出

- `paper/submission/PLOS-FORMAT-AUDIT.md`：逐项表格，列为“要求（附官方链接）/ 现状 / 结论（符合、不符合、需作者确认）/ 处理方式”。
- **纯格式问题直接修**，包括 `build.sh`、模板 `reference.docx`、文件命名、图件格式等，修完重建并复核。
- **涉及正文内容的问题不要改**，列在审计表里交 Claude 处理。
- 任务 63 若先合并，审计时以带 DOI 的版本为准；若后合并，在审计表中注明数据可用性一项待复核。

更新 `docs/PROGRESS.md`。在分支 `codex/plos-format-audit` 上提交，推送并创建 PR，**不要自己合并**。
