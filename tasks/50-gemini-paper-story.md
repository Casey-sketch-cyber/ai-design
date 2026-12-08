# 任务 50：论文故事与大纲（Gemini，论文写作第 1 阶段）

- 执行者：Gemini
- 下达：Claude，2026-12-08
- 分支：`gemini/paper-story`
- 沟通语言：中文；**论文正文用英文**（目标是开放获取的 SCIE 期刊）

作者决定由 Gemini 执笔写论文，Claude 审查。写作必须遵循作者的 paperwrite 方法：
https://github.com/Casey-sketch-cyber/paperwrite/blob/main/skills/research-paper-story-writing/SKILL.md
模板：https://github.com/Casey-sketch-cyber/paperwrite/blob/main/templates/PAPER_STORY_TEMPLATE.md

按该方法，**先写故事，后写正文**。本任务只做第 1 阶段：把 `docs/PAPER_STORY.md` 按模板全部填好，经 Claude 审查、作者确认后，再下达正文写作任务。

## 1. 先读

- `AGENTS.md`、`docs/METHOD_PLAN.md`、`docs/METHOD_V3_CONSENSUS.md`、`docs/INNOVATION.md`、`docs/JOURNALS.md`、`docs/literature-tree/`
- `docs/DECISIONS.md`（全部，尤其是 K3 的定型、情况 3、两侧描述量、路线 B 的结束）
- `docs/experiments/E02/STEP2.md`（主结果与消融）、`TWO-SIDED-TEST.md`（任务 36）、`ROUTE-B2.md` 与 PR #46 中 Claude 的审查留言（单侧条带指标与折线忠实度的权衡）

## 2. 故事主线（Claude 建议，你可以改进，但改动要写明理由）

- **问题**：折叠包装是一张刀版展开图，多个面在三维折叠后首尾相接。逐面生成或普通文生图会在折线处断开，图案跨面错位、溢出出血线。
- **关键思路**：在冻结的 SDXL 上，不训练，用印刷约束改造生成过程：
  - 环形填充：侧面环在 UNet 与 VAE 中做水平循环卷积；
  - 区域提示；
  - 盖面按序补画，配合边距门控与 J3 各向同性纹理上托；
  - 初始化与预检。
- **主结果**：Step 2（E01-011..050 × 3 种子）中，K3 在接缝与出血上 9/9 显著胜过全部基线（B2、B2-post、B2-regional、B2-regional-M、SyncMVD、Paint3D）；单卡 RTX 3090 每盒 ≤ 60 s。
- **条带指标（如实报告）**：单侧条带 v1 的非劣检验未过。预先定义的双侧描述量（|log(E/R)|、糊边率）显示，K3 的折线两侧纹理最均匀（0.362，B2-regional-M 为 0.415），基线的 v1 较低主要来自近折变淡。开发集上的受控分析（任务 49，8 盒，只作描述）表明：在同一模型上压低 v1，代价是近折相对变淡（E/R 中位数 0.97 → 0.76–0.85）和重复度上升。
- **新认识**：评价展开图生成时，单侧的折线条带指标会奖励近折模糊；应同时报告双侧均匀度。

## 3. 写作边界（必须遵守）

1. **不提盲评**，也不写“预先登记”。只写已做的工作，突出重点。
2. 只用客观指标，不作任何人眼感知或用户研究的结论。
3. 不说 K3 在条带 v1 上胜过或不输基线。
4. 已放弃的路线（RK1J、UniFold 等）不写进正文。只有任务 49 的权衡分析可以作为讨论部分的一段，明确标为开发集描述性分析。
5. 每个数字都要能追溯到仓库中已提交的结果文件，写进 §8 证据表；缺证据处写 `[NEEDS EVIDENCE: …]`。
6. 参考文献只能来自已核实的文献：`docs/literature-tree/`，或你逐条用 DOI 核实过的文献。未核实的写 `[CITE: …]`，**严禁编造**。
7. 插图：框架图和预告图由 Claude 用 PowerPoint 绘制，几乎不放文字和数字。你在 §5 列出每张图的内容和数据来源即可。数据图可以注明由 Codex 出。

## 4. 目标期刊

从 `docs/JOURNALS.md` 第一梯队中推荐 1 个首选和 1 个备选，说明理由（篇幅、格式、范围是否匹配）。最终由作者决定。大纲先按首选期刊的格式写。

## 5. 交付

- `docs/PAPER_STORY.md`：按模板 §1–§9 全部填写（故事五句话、关键内容表、2–3 个标题选项、摘要结构、各节大纲（每段一个信息）、图表清单、术语表、需回避或限定的说法、证据表、待补证据）；
- 更新 `docs/PROGRESS.md`；
- 在分支 `gemini/paper-story` 上提交，推送并创建 PR，**不要自己合并**。
