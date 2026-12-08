# 任务 58：补充材料文件与公开归档包（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-08
- 分支：`codex/supplementary`
- 沟通语言：中文（代码与注释用英文）

## 1. 补充材料文件（PLOS ONE 要求以独立文件提交）

按 `paper/supporting-information.md` 的清单，从已提交的 CSV 和 JSON 生成：
- `S1_Table.xlsx` 至 `S4_Table.xlsx`：每张表一个工作表，列名用英文，方法名用论文名称（DieLineDiff，不出现 K3、Full）。每张表在 README 中注明来源文件；
- `S1_Data.zip`：盒级与盒×种子级的全部指标 CSV（preflight 与 raw），加上一份英文数据字典。

脚本：`code/dielinediff/paper_supplement.py`，一条命令复现。输出放进 Release `paper-supplement-v1`，仓库中只保留脚本、清单和 SHA-256。

## 2. 公开归档包（不上传）

按 `docs/DATA_RELEASE_PLAN.md` 在数据盘上组装 Zenodo 分卷：
- 代码快照：指定提交哈希的 `git archive`；
- 简报；
- 指标表；
- 模型 SHA-256 清单；
- 图像分卷。

每卷附 `MANIFEST.csv`（文件、大小、SHA-256）和英文 `README`。**不要上传**：上传需要作者本人的 Zenodo 账号。在 `docs/DATA_RELEASE_PLAN.md` 中补一节“作者上传步骤”，写清楚每卷上传什么、元数据怎么填、许可证选哪个，以及拿到 DOI 后要回填论文的哪些位置。

## 3. 消融图微调

PR #53 的建议：对 4 个“无预设方向”的端点，按“消融 − DieLineDiff”的原始符号画出秩双列相关，使用另一种标记，并在图例中注明 “two-sided endpoint”，不再只显示文字。重新输出 Fig 5（TIFF/PDF/PNG），放进 Release `paper-figures-v3`，其余图沿用 v2。

## 交付

脚本、清单、README、更新后的 `docs/DATA_RELEASE_PLAN.md`、`docs/PROGRESS.md`。在分支 `codex/supplementary` 上提交，推送并创建 PR，**不要自己合并**。
