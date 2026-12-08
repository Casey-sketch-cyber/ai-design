# 任务 54：论文数据图、原像素对比板与公开归档清单（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-08
- 分支：`codex/paper-figures`
- 沟通语言：中文（代码与注释用英文）

先读 `docs/PAPER_STORY.md` §5（图表清单）。分工：**Fig 1（预告图）和 Fig 2（框架图）由 Claude 用 PowerPoint 绘制**，Codex 不画，只提供 Fig 1 需要的原像素素材。Codex 负责数据图 Fig 3–5、原像素对比板 Fig 6，以及补充材料中的数据图。

## 1. 数据图（Fig 3、Fig 4、Fig 5）

- 只从已提交的 CSV 和 JSON 读数据（`results-step2.csv`、`step2-stats.json`、`two-sided-test.csv`、`paper-evidence/*.csv`、`route-b2-screen*.csv`），脚本为 `code/dielinediff/paper_figures.py`，一条命令复现。
- 内容按 `PAPER_STORY.md` §5：
  - Fig 3：主结果 4 联图；
  - Fig 4：13 项消融森林图；
  - Fig 5：(a) 5 条折线的 log(E/R) 箱线图，(b) 任务 49 的 v1 与环带 E/R 中位数散点，按 ΔM4 着色，标注“8 boxes, seed 42, descriptive”。
- 风格：
  - 配色参照 CVPR、ECCV 论文常用的克制配色；K3（论文中称 DieLineDiff）用一个强调色，基线用中性灰阶或低饱和色；
  - 色盲友好，黑白打印也能区分（形状或线型加以区分）；
  - 字体用无衬线体，最终尺寸下字号 ≥ 8 pt；
  - 图中不写解释性句子；
  - 方法名统一用论文名称：DieLineDiff、B2-regional-M 等，不出现 K3、Full。
- 尺寸与格式按 PLOS ONE：宽度 ≤ 19.05 cm（单栏 13.2 cm 以内为佳）；输出 TIFF（600 dpi，LZW 压缩）用于投稿，另出 PDF 矢量版和 PNG 预览版。

## 2. 原像素对比板（Fig 6）与 Fig 1 素材

- 从数据盘归档的 TEST preflight 原图中，选 3–4 盒（连续环绕与非连续各半，选盒规则写进报告，**不得按结果挑最好看的**；建议按简报 ID 的固定规则选），每盒取 4 个窗口：L–B 环绕缝、盖侧接缝、3 mm 外出血边、原生折线带。比较 DieLineDiff、B2-regional-M、B2-post、Paint3D、SyncMVD。1:1 原像素，不缩放、不锐化；排版成板，输出 TIFF 与 PNG。
- Fig 1 素材：同一盒的 DieLineDiff、B2-regional-M、Paint3D 整版展开图原图，以及对应的 1:1 局部裁块（每个方法都裁 3 个窗口：L–B 环绕缝、3 mm 外出血边、一条原生折线带；三个方法的窗口位置完全相同），单独放进 `paper/figures/fig1-assets/`，供 Claude 在 PowerPoint 中排版。如果仓库已有折叠后的三维渲染脚本，也一并输出 DieLineDiff 的折叠渲染图；没有就不做，在报告中说明。
- 大文件不要提交 Git：图片若单张超过 5 MB，放进 GitHub Release（标签 `paper-figures-v1`），仓库中只保留链接与 SHA-256。

## 3. 公开归档清单（PLOS ONE 的数据可用性要求）

- 统计数据盘上 STEP2 TEST、DEV、压力测试以及任务 49 的 raw 和 preflight 图像总量（GB，按方法与批次分列），以及代码、简报、CSV、JSON 的体积。
- 草拟 `docs/DATA_RELEASE_PLAN.md`：建议的 Zenodo 归档结构（代码提交哈希、简报 JSONL、全部指标 CSV/JSON、模型 SHA-256 清单、图像包的划分方式）、预计体积、各部分的许可证建议，以及哪些步骤需要作者本人账号操作。**不要实际上传。**

## 交付

脚本、图（TIFF/PDF/PNG）、对比板、Fig 1 素材、`paper/figures/README.md`（逐图说明来源与选盒规则）、`docs/DATA_RELEASE_PLAN.md`；更新 `docs/PROGRESS.md`。在分支 `codex/paper-figures` 上提交，推送并创建 PR，**不要自己合并**。
