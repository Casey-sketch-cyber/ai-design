# 任务 57：论文修订第 2 轮与 PLOS ONE 投稿格式（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-12-08
- 分支：`gemini/manuscript-r3`
- 沟通语言：中文；论文用英文

## 1. 按 PR #52 的审查留言修正

1. **preflight 的事实描述**：按 `code/dielinediff/metrics/e01b.py` 的 `preflight_atlas`，版外和糊口为白色，插舌和防尘翼填充简报主色的平涂色、不含图案，其余像素不变。修改正文中所有相关说法（引言、2.1、2.2.5、表 1 注等），包括 “ink-free structural flaps”。“flap ink leakage”请先查 `flap_edge_pct` 的定义，再按定义准确命名（例如 flap edge/artwork leakage）。
2. 局限性第 1 条改为 “most often set by the B–R fold (34.2% of box-seed runs)”，不写 “stems from”。
3. 图注与最终图件一致：
   - Fig 1、Fig 2 见 `paper/figures/claude/README.md`。Fig 1 只有环绕缝和外出血两列，行依次为 B2-regional-M、Paint3D、DieLineDiff；
   - Fig 3–6 见 `paper/figures/README.md`。Fig 4 写明整数倍最近邻复制；Fig 5 为方向统一的秩双列相关；Fig 6a 纵轴截在 [−4, 3] 并标出超界观测数。
   - 论文中的图一律使用冻结 preflight 原始输出（见 DECISIONS），不要提白翼展示版。

## 2. PLOS ONE 投稿格式

- 按 PLOS ONE 的投稿要求整理（先查官方 Submission Guidelines 核对）：
  - 引用改为 PLOS 使用的数字编号格式（Vancouver，方括号）；
  - 参考文献按首次引用顺序编号；
  - 图注放在正文中首次引用该图的段落之后；
  - 补充材料只在正文末尾列标题与说明；
  - 行号、双倍行距等格式由 Word 模板实现。
- 用 pandoc 从 `paper/manuscript.md` 与 `paper/references.bib` 生成 `paper/submission/manuscript.docx`，配合 PLOS 的 CSL 样式（从官方或 Zotero 的 CSL 仓库获取 `plos.csl`，记录来源 URL）。如果环境中没有 pandoc，就写好 `paper/submission/build.sh`，并在 PR 中说明由谁运行。
- 新增 `paper/submission/CHECKLIST.md`，逐项对照 PLOS ONE 的要求：摘要字数、图件格式（TIFF、宽度、dpi）、数据可用性、伦理声明（本研究不涉及人或动物，写明不适用）、作者贡献、利益冲突、资助、AI 工具声明等。作者需要填写的项标 `[AUTHOR]`。

## 交付

修改后的 `paper/manuscript.md`、`paper/supporting-information.md`、`paper/number-check.md`、`paper/self-review.md`（重跑可读性脚本），以及 `paper/submission/`。在分支 `gemini/manuscript-r3` 上提交，推送并创建 PR，**不要自己合并**。
