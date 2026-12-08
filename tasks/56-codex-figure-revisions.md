# 任务 56：论文图修订（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-08
- 分支：`codex/figure-revisions`
- 沟通语言：中文（代码与注释用英文）

请读 PR #50 中 Claude 的审查留言，按 5 条意见修改 `code/dielinediff/paper_figures.py`、`paper_native_figures.py` 与输出。Fig 1、Fig 2 仍由 Claude 用 PowerPoint 绘制，你不画。

1. **重新编号**：主结果 Fig 3 → 原像素对比板 Fig 4 → 消融 Fig 5 → 双侧折线 Fig 6。文件名、脚本、`paper/figures/README.md`、`release-assets.csv` 同步修改。
2. **消融图**：横轴改为方向统一的配对效应量，即秩双列相关 r ∈ [−1, 1]，正值表示消融后变差（各终点的方向按 STEP2 的预设方向对齐）。点按 Holm 显著与否区分，右侧保留原始 Δ 与 BCa 区间文字列。
3. **双侧折线图 (a)**：纵轴限制在约 [−4, 3]，超出范围的观测在边缘用小箭头和个数标注；或把两个 3D 方法放进单独的分图。目标是让 DieLineDiff 与 B2-regional-M 的差别清楚可见。(b) 保持不变。
4. **原像素对比板**：
   - 按物理尺寸统一显示。低分辨率网格用整数倍最近邻放大，不插值；在 README 和图下方小字中写明各方法的倍数；
   - 在每个裁块外侧用细刻度标出缝或折线的位置，不压像素；
   - 选盒规则不变。
5. **Fig 1 素材**：说明整版图中金色翼片是可视化叠加还是 preflight 的真实输出，并另外提供与 preflight 交付一致的整版图（翼片为白色）。三维折叠渲染图同样使用 preflight 结果。

保持 PLOS ONE 尺寸与格式（TIFF 600 dpi LZW、PDF、PNG），大文件放 Release（新标签 `paper-figures-v2`），附 SHA-256。更新 `docs/PROGRESS.md`。在分支 `codex/figure-revisions` 上提交，推送并创建 PR，**不要自己合并**。
