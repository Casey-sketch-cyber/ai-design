# 任务 60：把 Fig 1、Fig 2 的 TIFF 移入 Release（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-09
- 沟通语言：中文

Claude 绘制的 Fig 1、Fig 2 已导出 600 dpi LZW TIFF（7.0 in 宽）。由于 Claude 的会话不能创建 Release，文件暂存在分支 `claude/fig-tiff` 的 `staging-fig12/` 目录中（附 `SHA256SUMS`）。

1. 新建 Release `paper-figures-claude-v1`，上传以下文件，并核对 SHA-256 与 `SHA256SUMS` 一致：
   - `Fig1.tif`、`Fig2.tif`；
   - `paper/figures/claude/fig1/fig1.pptx`、`fig2/fig2.pptx`（来自 main）。
2. 在 main 上更新 `paper/figures/release-assets.csv` 与 `paper/figures/README.md`，补上这 4 个文件的链接和 SHA-256。
3. 用 PLOS 的图件要求自查两张 TIFF：宽度 ≤ 7.5 in，分辨率 300–600 dpi，RGB，LZW 压缩，无 alpha 通道。结果写进 README。
4. 完成后**删除分支 `claude/fig-tiff`**，大文件不进入 main。
5. 更新 `docs/PROGRESS.md`。在分支 `codex/fig12-release` 上提交，推送并创建 PR，**不要自己合并**。
