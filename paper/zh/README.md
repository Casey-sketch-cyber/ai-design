# 论文中文阅读版（仅供作者审阅，不用于投稿）

> **本目录对应 Electronics 稿和更早版本。** 2026-12-30 起正文按 CMC 重写，图表、公式和文献编号都已改变。现行稿的中文核对 PDF 只在本地交给作者，不放进仓库。以下说明保留作记录，其中的编译命令见[提交 f5ea7cb](https://github.com/Casey-sketch-cyber/ai-design/tree/f5ea7cb/paper/latex)。

> **重要说明**：本目录中的中文稿件与补充信息**仅供作者阅读和内容核对使用，不用于期刊投稿**。所有表述、数字、统计量、图表与格式规范均以英文投稿定稿为准：
> - [最新构建说明](../latex/README.md)提供 Electronics 带图英文稿和本地中文核对稿的生成方式。
> - 英文正文唯一源文件 [paper/latex/main.tex](../latex/main.tex) 与文献库 [paper/latex/references.bib](../latex/references.bib)
> - 英文补充信息源文件：[paper/supporting-information.md](../supporting-information.md)
> - 投稿系统声明（资助、利益冲突、作者贡献 CRediT、数据可用性与投稿核对清单）：[paper/submission/CHECKLIST.md](../submission/CHECKLIST.md)

---

## 双语核对

作者核对时使用同次编译的英文 `DieLineDiff-Electronics.pdf` 和中文 `DieLineDiff-Electronics-ZH.pdf`，两份均含原图，图内标注保留英文，中文稿配中文图注。按[构建说明](../latex/README.md#作者核对稿)运行 `bash paper/latex/build.sh --bilingual`。转投稿同步了摘要和经费信息，GPT-6 声明译文不变，参考文献与英文版共享。中文版只供作者核对，修改正文时以 [main.tex](../latex/main.tex) 为准，并同步更新译文。

## 目录文件

| 文件 | 说明 |
| --- | --- |
| [manuscript-zh.md](manuscript-zh.md) | [英文正文](../latex/main.tex)的中文译本（含标题、作者与单位、摘要、正文 1–5 节（引言、相关工作、方法、实验、结论）、16 个编号公式、表 1–3、图 1–5 中文图注及图件预览链接、数据可用性、致谢与 AI 工具披露、英文原样参考文献 `[1]`–`[55]` 与补充信息目录） |
| [manuscript-zh.docx](manuscript-zh.docx) | 旧版 Word 阅读稿。最新译文见上方双语核对 PDF |
| [supporting-information-zh.md](supporting-information-zh.md) | 补充材料中文阅读稿，含 S1 Text、S1–S4 Table 的全部分表、S1 Data 说明、S1–S3 Fig 中文图注及原图链接。 |
| [S1_Text-zh.docx](S1_Text-zh.docx) | 对应英文 S1 Text 的独立 Word 阅读件，内容为折痕诊断：DieLineDiff 为何未达到 `v1` 界值。 |
| [s1-data-dictionary-zh.md](s1-data-dictionary-zh.md) | S1 Data 随包说明的中文译文，含文件索引、汇总口径与主要字段。 |

---

补充材料中文阅读稿对应[英文补充材料](../supporting-information.md)，保留 S3A、S4A 的舍入和 S4B 表注，并记录 S1 Data 的 Zenodo 公开记录与 DOI。S1 Fig 的中文图注按发布图中的 a–d 标注。S2 Fig 的两张预览按投稿 PDF 的页序排列。

## 翻译口径说明

1. **忠实与零改动**：对照英文定稿逐段翻译，不增删论点或段落，不改动任何数值、符号、统计量、置信区间与 $p$ 值。
2. **术语与缩写规范**：核心术语严格对齐 [docs/PAPER_STORY.md](../../docs/PAPER_STORY.md) 第 6 节术语表，首次出现时括注英文原文；方法名与指标缩写（如 `DieLineDiff`、`SDR`、`LPIPS`、`M2`、`M3`、`M4`、`v1`、`CLIPScore`、`HPS v2`、`ImageReward`、`preflight`、`raw` 等）保留英文原貌。
3. **参考文献与图件**：文末 55 条参考文献保留英文原样，编号 `[1]`–`[55]` 与 `main.pdf` 中的文献顺序一一对应；Markdown 译稿中各图位置均标注 `【图 N：中文图注】` 并附 GitHub Release 预览链接（注：Fig 1–2 的 `paper-figures-claude-v2` Release 提供 TIFF/PPTX，同时附仓库内 PNG 预览链接）。

---

## 核心术语中英对照速查

| 中文译法 | 英文术语 / 缩写 |
| --- | --- |
| 反向插口盒 | reverse-tuck-end (RTE) |
| 原生平面折线（5 条） | native planar folds (`F–L`, `F–R`, `B–R`, `F–T`, `B–Btm`) |
| 非原生三维接缝（7 条） | non-native 3D seams (`L–B` 水平环绕接缝 + 6 条盖侧接缝) |
| 圆柱侧环阶段 / 水平循环填充 | cylindrical side-ring pass / horizontal circular padding |
| 开放垂直出血缓冲区 | open vertical bleed buffers |
| 顺序只读盖面外绘 | sequential frozen-ring cap outpainting |
| 谐波加高频纹理初始化 | harmonic-plus-high-pass texture initialization |
| 边缘稀疏度门控 | margin-sparsity gate |
| 单侧各向同性潜空间纹理增强（盖面纹理增强） | single-sided isotropic latent texture uplift (cap texture uplift) |
| 后期 CMYK LUT 投影 | late-step CMYK LUT projection |
| 统一确定性印前规范化 | unified deterministic prepress normalization (`preflight`) |
| 提示词匹配的平面区域基线 | matched planar regional baseline (`B2-regional-M`) |
| 接缝不连续比 | Seam Discontinuity Ratio (`SDR`) |
| 跨缝感知距离 | cross-seam perceptual distance (`LPIPS`) |
| 双准则出血填充率 | dual-criterion bleed fill (`M3`) |
| 单侧折痕条带指数 | one-sided crease strip index (`v1`) |
| 描述性双侧折痕对称性指标 / 近折痕模糊率 | descriptive two-sided crease electronics ($d = \|\log(E/R)\|$) / near-crease blur rate ($E/R < 0.5$) |
| 观测级聚合 / 盒均值聚合 | observation-level aggregation (O) / box-averaged aggregation (B) |
| 学习型偏好代理分数 | learned preference proxy scores (`HPS v2`, `ImageReward`) |
