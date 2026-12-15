# 任务 69：把 Fig 3、Fig 5、S3 Fig 改画成柱状图（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-14
- 分支：`codex/bar-figures`，从 `claude/paper-restructure` 拉出（该分支合入 main 后改为从 main 拉出）
- 沟通语言：中文（代码与注释用英文）

## 背景

作者认为现有数据图（点估计加置信区间、秩双列相关森林图、箱线图加散点）是生物医学论文的画法，要求改成人工智能方向常见的柱状图或折线图。正文已在 `claude/paper-restructure` 分支按“相关工作—方法—实验—结论”重排，Fig 3、Fig 5、S3 Fig 的新图注已写进 `paper/manuscript.md`、`paper/supporting-information.md` 和中文稿。**图要按新图注画，不改图注和任何数字。** 如果数据和图注对不上，停下来在 PR 里说明，不要自行改图注。

## 统一风格

- 在 `code/dielinediff/paper_figures.py` 中改写 `figure3`、`figure5`、`figure6`，沿用现有的 `FIGURE_STYLE`（Arial，8–9 pt）、`_export`（PDF、PNG、600 dpi LZW TIFF，单文件 ≤ 10 MB）和数据来源 `docs/experiments/E02`。
- DieLineDiff 用现有的 `DIELINEDIFF_BLUE`，其余方法统一用中性灰（可用两档灰区分平面基线与三维基线，并加图例）。不要每个方法一种颜色。
- 柱高为 40 个纸盒的均值（每盒先对三个种子取平均），误差线为盒级 BCa 95% 置信区间，计算方法与 `analysis/step2_stats.py` 一致。柱顶不标数值，避免拥挤。
- 分图字母用大写粗体 A、B、C、D。每个分图的纵轴标题写指标名和方向，例如 “7-seam SDR (lower is better)”。
- 宽度不超过 7.5 in（PLOS 双栏宽），高度不超过 8.75 in。

## Fig 3：与基线的比较（四个分图，2 × 2）

| 分图 | 指标 | 必须与之一致 |
| --- | --- | --- |
| A | 七缝 SDR | 表 1 第 1 行 |
| B | 七缝 LPIPS | 表 1 第 2 行 |
| C | 双准则出血填充 `M3`（%） | 表 1 第 3 行 |
| D | 每盒耗时（s） | 表 1 “Time (s)” 行 |

- 方法顺序：DieLineDiff、B2-regional-M、B2-regional、B2-post、B2、Paint3D、SyncMVD（与表 1 列顺序相同）。
- A–C 中，对 Holm 校正后显著劣于 DieLineDiff 的基线在柱顶误差线上方标星号，星号与表 1 一致。D 不标星号。
- 横轴标签过长时可旋转 30°，或用两行标签。

## Fig 5：消融结果（三个分图，纵向排列或 1 × 3）

| 分图 | 指标 | 必须与之一致 |
| --- | --- | --- |
| A | 七缝 SDR | S1 Table 中 DieLineDiff 与 A1–A13 的数值 |
| B | 双准则出血填充 `M3`（%） | 同上 |
| C | 盖面六缝 ΔE00 | 同上 |

- 14 根柱：DieLineDiff（蓝色）在最左，A1–A13 依次排列（灰色）。横轴标签用 `A1` 等编号，并在图下方或图例中给出每个编号的一句话说明（与表 2 “Change to DieLineDiff” 列一致）。
- 每个分图画一条水平虚线，表示 DieLineDiff 的均值。
- 星号只标在**预设消融检验族**（56 项）中经 Holm 校正后显著、且正好是该分图指标的比较上，来源为 `step2-stats.json` 和 S3 Table。不是预设检验的指标不标星号，也不另做检验。
- 至少核对：A2 的 SDR 为 6.52，A4 的 `M3` 为 29.4%，A7 的盖面六缝 ΔE00 为 11.17，与表 2 一致。

## S3 Fig：折痕诊断（三个分图）

- **A**：分组柱状图。七个对比方法，每个方法两根柱：侧面折线侧（8 个侧面折线侧）和盖面折线侧（`F–T(T)`、`B–Btm(Btm)`）的模糊率（$E/R < 0.5$ 的比例）。口径用 S4A 的 B 聚合（`B: Box-Mean Blur (%)`）。核对：全部 10 个折线侧合并后，DieLineDiff 为 9.3%，B2-regional-M 为 15.8%，SyncMVD 为 56.3%，Paint3D 为 67.8%（正文第 4.2 节与 S1 Text 使用这些数）。
- **B**：柱状图。八盒事后扫描（种子 42）中无引导对照（`zero`）、八种引导方案和仅端点对照（`L2_only_e50`）的平均 `v1`，数据来自 `docs/experiments/E02/paper-evidence/route-b2-band-decomposition.csv`。核对：无引导对照 1.474，八种方案在 1.121–1.228 之间，仅端点对照 1.342（S1 Text 第 3 节）。
- **C**：分组柱状图。八种方案中参考带 $R$ 与近折痕带 $E$ 纹理 RMS 幅度的配对变化（%），数据来源同 B。核对：$R$ 增长 13–24%，$E$ 增长 4.5–6.5%。
- 方案标签用 csv 中的配置名，并在图下方说明命名规则（一句话即可）。

## 其他同步

1. 新建 Release `paper-figures-v5`，上传三张图的 TIFF、PDF、PNG；更新 `paper/figures/release-assets.csv`（旧行状态改为 `superseded`）和 `paper/submission/CHECKLIST.md` 中的大小与 SHA-256。
2. 把中文稿中三处“新版柱状图待任务 69 生成；当前链接为旧版图”替换为新 Release 的 PNG 链接：`paper/zh/manuscript-zh.md`（图 3、图 5、S3 Fig）和 `paper/zh/supporting-information-zh.md`（S3 Fig）。改完重建 `paper/zh/manuscript-zh.docx`。
3. 把 PR #67 中加到 `paper/supporting-information.md` 的表注（S2B、S3A、S3B、S4A、S4C）同步进对应的 `S2_Table.xlsx`、`S3_Table.xlsx`、`S4_Table.xlsx`。`code/dielinediff/paper_supplement.py` 中 S4E 的标题 “Eight-box development-set band-energy decomposition” 改为与 SI 一致的 “Post-hoc eight-box band-energy decomposition”（这八盒是留出测试简报，不是开发集），然后重新生成三个 xlsx。
4. 任务 66 的 LaTeX 稿基于旧结构，正文重排合入 main 后需要按新 `paper/manuscript.md` 重新转换，包括 16 个编号公式和表格中的粗体、下划线。这一步在本任务合入后另开 PR 做。
5. 更新 `docs/PROGRESS.md`。

## 验收

- 三张图的数值逐一与表 1、表 2、S1 Table、S3 Table、S4 Table 和 S1 Text 对上，在 PR 中附核对表（图中每根柱的均值与对应表格数值）。
- 图中没有散点、箱线图或森林图。
- PR 中附三张 PNG 预览。
