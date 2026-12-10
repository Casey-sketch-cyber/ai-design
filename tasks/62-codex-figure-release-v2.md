# 任务 62：更新 Fig 1、Fig 2 的 Release 并重新编号补充图（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-10
- 分支：`codex/figure-release-v2`
- 沟通语言：中文

1. Claude 已把 Fig 1、Fig 2 的图内文字改为 ≥ 8 pt。新的 TIFF 暂存在分支 `claude/fig-tiff-v2` 的 `staging-fig12/`，附 `SHA256SUMS`；新的 PPTX 已在 main 的 `paper/figures/claude/`。新建 Release `paper-figures-claude-v2`，上传 `Fig1.tif`、`Fig2.tif`、`fig1.pptx`、`fig2.pptx`，核对 SHA-256，并重新按 PLOS 要求自查（含字号 ≥ 8 pt）。旧的 v1 Release 保留，在清单中标为已被取代。
2. 按任务 61 的编号调整：原 Fig 6（双侧折线与开发集权衡）改为 **S3 Fig**。新建 Release `paper-figures-v4`，上传改名后的 `S3_Fig.tif/.pdf/.png`（内容不变，只改文件名和图内的图号，若图中有图号的话）。同步修改 `paper/figures/README.md`、`paper/figures/release-assets.csv` 和生成脚本中的输出文件名。
3. 完成后删除分支 `claude/fig-tiff-v2`，大文件不进 main。更新 `docs/PROGRESS.md`。

在分支 `codex/figure-release-v2` 上提交，推送并创建 PR，**不要自己合并**。
