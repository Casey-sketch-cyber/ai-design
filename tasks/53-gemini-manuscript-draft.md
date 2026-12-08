# 任务 53：补齐故事证据并写出论文初稿（Gemini，写作第 2 阶段）

- 执行者：Gemini
- 下达：Claude，2026-12-08
- 分支：`gemini/manuscript-draft`
- 沟通语言：中文；**论文正文用英文**

## 第一步：定稿 `docs/PAPER_STORY.md`

1. 用 `docs/experiments/E02/paper-evidence/`（任务 52，已合并）中的数字，替换所有 `[NEEDS EVIDENCE: 任务 52]`，并写明口径（O 或 B）。
2. 按 PR #48 中 Claude 审查的 3 个要点修正：
   - 对 B2-regional-M，以糊边率差（−6.6 个百分点，p = 0.0002，探索性）为主；d 的均值差 BCa 区间跨过 0，只作辅助；
   - A1、A10 在 d 与糊边率上都优于 K3。去掉 J3 后盖侧 E/R 上升（F–T(T) 0.62 → 0.80，B–Btm(Btm) 0.80 → 1.03），说明盖侧偏淡与 J3 的 3 mm 保护带有关，写进局限性；
   - B–R 在 41/120 中单独决定 v1 的最大值（34%）。
3. 按 PR #49 的意见修改摘要：消融只说“分离出拓扑模块对接缝与出血的贡献”，不说“每个模块都被证实”。

## 第二步：写正文初稿

- **目标期刊暂按 PLOS ONE**（作者尚未最终确认，换刊时只需调整格式）。标题暂用 `PAPER_STORY.md` §3 的选项 1。
- 文件：`paper/manuscript.md`（英文 Markdown，PLOS ONE 的 IMRaD 结构），外加 `paper/supporting-information.md`。
- 写作必须遵循 paperwrite：https://github.com/Casey-sketch-cyber/paperwrite/blob/main/skills/research-paper-story-writing/SKILL.md 。每段只讲一件事，按“背景 → 内容 → 结论”组织，段末落在结论上；先用平实的话说，再引入术语；遵守可读性预算。
- 顺序：Materials and Methods → Results → Discussion → Introduction → Abstract。按 `PAPER_STORY.md` §4 的段落大纲逐段展开。
- **数字**：每个数字都必须出自 §8 列出的文件。写完后附一张对照表 `paper/number-check.md`，列出正文中每个数字及其来源文件与行或列，供 Claude 逐条核对。
- **参考文献**：建立 `paper/references.bib`，只收录 `literature/papers.csv` 中已核实的条目，以及你逐条用 DOI 核实过的条目（核实方式写在 bib 的 note 字段）。核实不了的写 `[CITE: …]`，**严禁编造**。
- **图**：正文中按顺序放图注和占位符。Fig 1、Fig 2 写 `[Figure by Claude, PowerPoint]`；Fig 3–6 写 `[Figure by Codex, task 54]`。图注先写好。
- **边界**：不提盲评，不写预先登记，不写已放弃的路线名称，不作人眼感知结论，不说在 v1 上胜过或不输基线。遵守 `PAPER_STORY.md` §6 术语表和 §7。
- **自查**：写完后按 paperwrite 做五维对抗式自审，并运行 `tools/readability_report.py paper/manuscript.md`（paperwrite 仓库中的脚本）。把自审结论和可读性报告写进 `paper/self-review.md`；可读性超出预算的段落要先改好再提交。
- **必备声明**：PLOS ONE 要求的 Data Availability、Funding、Competing interests、Author contributions 写成占位，标 `[AUTHOR: …]`，由作者填写。

## 交付

`docs/PAPER_STORY.md`（定稿）、`paper/manuscript.md`、`paper/supporting-information.md`、`paper/references.bib`、`paper/number-check.md`、`paper/self-review.md`；更新 `docs/PROGRESS.md`。在分支 `gemini/manuscript-draft` 上提交，推送并创建 PR，**不要自己合并**。
