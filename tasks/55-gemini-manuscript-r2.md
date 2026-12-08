# 任务 55：论文初稿修订第 1 轮（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-12-08
- 分支：`gemini/manuscript-r2`
- 沟通语言：中文；论文用英文

请读 PR #51 中 Claude 的审查留言，按 4 条意见修改 `paper/manuscript.md`、`paper/supporting-information.md`、`paper/number-check.md`，并同步 `docs/PAPER_STORY.md` 的图表清单：

1. 图号按首次引用顺序重排：Fig 3 主结果 → Fig 4 原像素对比板 → Fig 5 消融 → Fig 6 双侧折线。正文、图注、补充材料同步修改。
2. 删去正文中的内部信息：任务编号、代码路径（移到 S1 Text）、仓库内路径（改为指向 S1 Data 或数据仓库）、`J3`（统一称 cap texture uplift）。全文再检查一遍有没有 `K3`、`Task`、`Codex`、`docs/`、`code/` 等字样残留。
3. 按审查留言收回 5 处无证据支撑的因果或机理判断。
4. 贡献 2 改为 “We release …”，与数据可用性声明对应。

改完后重新运行 paperwrite 的 `readability_report.py`，并更新 `paper/self-review.md`。在分支 `gemini/manuscript-r2` 上提交，推送并创建 PR，**不要自己合并**。
