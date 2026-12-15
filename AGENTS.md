# AGENTS.md：给所有 AI 助手的项目说明

> Gemini、Codex、Cursor、Claude、Grok 等所有 AI 工具在本项目工作前，必须先读完本文件。

## 项目概述

设计 + AI 方向的论文选题与研究仓库。当前课题：**DieLineDiff：面向折叠包装设计的印刷约束多面扩散生成方法**（DieLineDiff: Print-Constrained Multi-Face Diffusion for Foldable Packaging Design），以乡村农产品包装为测试场景，目标是一篇开放获取的 SCIE 期刊论文。方案见 `docs/METHOD_PLAN.md`。

（课题最初为“从图像生成到方案交付：OPC 驱动的乡村农产品包装设计实践”，2026-11-24 调整，过程见 `docs/DECISIONS.md`。）

## 共享方法（开工前先读）

- 选题、文献树、判断创新点：
  https://github.com/Casey-sketch-cyber/findInnovation/blob/main/skills/research-innovation-points/SKILL.md
  模板：https://github.com/Casey-sketch-cyber/findInnovation/tree/main/templates
- 写论文故事：https://github.com/Casey-sketch-cyber/paperwrite
- 多 AI 协作流程：https://github.com/Casey-sketch-cyber/ai-workflow （`skills/agent-session/SKILL.md`）

## 目录结构

- `tasks/`：下达给各个 AI 的任务书，按编号排列。先看最新的、指派给你的那一份。
- `code/`、`third_party/`：实验代码与第三方基线（固定 commit）。
- `docs/`：方案设计（`METHOD_PLAN.md`）、实验报告（`experiments/`）、文献树（`docs/literature-tree/`）、创新点评估（`INNOVATION.md`）、期刊调研（`JOURNALS.md`）、进度（`PROGRESS.md`）、决策（`DECISIONS.md`）。
- `literature/`：检索记录、文献清单。

## 研究约束

- 实验必须能在 RTX 3090（24 GB 显存）上跑通；RTX 5090（32 GB）可用于加速。不训练大模型，主方法免训练。
- 论文正式插图由 Claude 用 PowerPoint 绘制；其他 AI 只出数据图。

- 文献检索只用免费来源（作者没有 Scopus、Web of Science 权限）。
- 数据只用公开数据或自行网上采集的数据，不购买数据集。
- 不编造文献；引用必须打开原文或官方页面核对。

## 工作规则（所有 AI 必须遵守）

1. **开始前**：先读 `docs/PROGRESS.md`、`docs/DECISIONS.md` 和指派给你的任务书。
2. **分支与合并**：每个任务新建分支 `<工具名>/<任务简述>`（例如 `gemini/literature-tree-opc-packaging`），做完后推送并创建 PR；不能创建 PR 时只推送分支也可以。**不要自己合并到 `main`，也不用等用户**：Claude 审查后，通过就合并，没通过就在 PR 里留言并在 `docs/PROGRESS.md` 的待办里登记原因。开工前先看有没有自己之前被退回的 PR，先把它改完。不要强制推送，不要改写已推送的历史。
3. **范围**：只改与当前任务相关的文件。
4. **安全**：不要提交密钥、`.env`、大文件（论文 PDF 不要上传，只记链接）、AI 工具的缓存或对话记录。
5. **结束时**：更新 `docs/PROGRESS.md`（做了什么、没做完什么、遇到的坑）；重要取舍写进 `docs/DECISIONS.md`。
6. **沟通**：始终用中文。
7. **论文核对**：每次交作者核对正文，默认同时提供从同一版稿件编译的英文带图 PDF 和对应中文带图 PDF，分别给出可直接打开的链接。先同步译文，按 `paper/latex/README.md` 核对图、表、公式与引用。投稿用无图 PDF 单独标明。中文 PDF 只在对话中交付，不上传 GitHub Release，也不提交进仓库。
