# DieLineDiff 论文图件

## 现行图件（CMC 稿）

五张主图由 [claude/](claude/README.md) 里的脚本画出，Fig 1、2、4 用 PowerPoint 排版，Fig 3、5 为数据图。600 dpi 的 PNG 和 TIFF 较大，不进仓库，随投稿包交付，也可用 [build_figures.py](claude/build_figures.py) 重画。

| 图 | 内容 | 缩略图 |
| --- | --- | --- |
| Fig 1 | 纸上相距 230 mm 的两条边，折好后是同一条棱 | [fig1-preview.png](claude/fig1/fig1-preview.png) |
| Fig 2 | 先画首尾相接的一圈，再贴着它画上下盖 | [fig2-preview.png](claude/fig2/fig2-preview.png) |
| Fig 3 | 接缝更平，出血更满 | [fig3-preview.png](claude/fig3/fig3-preview.png) |
| Fig 4 | 折好后图案转过了转角 | [fig4-preview.png](claude/fig4/fig4-preview.png) |
| Fig 5 | 拿掉一个邻居，依赖它的接缝就断 | [fig5-preview.png](claude/fig5/fig5-preview.png) |

## 上一稿的图件

以下内容记录 Electronics 稿和更早版本的图件，图号与现行稿不同。

图号按正文首次引用的顺序排列。图件下载地址、字节数和 SHA-256 见 [发布清单](release-assets.csv)，选盒、裁块、缝位坐标与源图哈希见 [素材回执](native-figures-manifest.json)。 [Fig 1–2 Release](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-claude-v2) · [Fig 3、Fig 5、S3 Fig Release](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v5) · [其余图件 Release](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v2)

| 图件 | 内容 | 下载 |
| --- | --- | --- |
| Fig 1 | 刀版结构、折叠效果和原像素对比 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig1.tif) · [可编辑 PPTX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/fig1.pptx) |
| Fig 2 | DieLineDiff 方法流程 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig2.tif) · [可编辑 PPTX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/fig2.pptx) |
| Fig 1 素材 | 同盒预检整版、白翼展示版、同位裁块与折叠渲染 | [素材说明](fig1-assets/README.md) · [ZIP](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig1-assets.zip) |
| Fig 3 | 七方法主结果与耗时 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig3.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig3.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig3.png) |
| Fig 4 | 四盒五方法原像素比较 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.png) |
| Fig 5 | 单因素消融对接缝和出血的影响 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig5.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig5.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig5.png) |
| S1 Fig | 刀版与环带、盖面坐标配准 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.png) |
| S2 Fig | TEST 扩展案例与压力测试原像素比较 | TEST [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_TEST.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_TEST.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_TEST.png) · 压力 [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_Stress.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_Stress.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_Stress.png) |
| S3 Fig | 折线侧模糊率与八盒事后敏感性分析 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/S3_Fig.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/S3_Fig.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/S3_Fig.png) |

### Fig 1–2 的 TIFF 投稿自查

两份 TIFF 来自暂存提交 `8642b9d`，两份 PPTX 来自 `main` 提交 `c20ee2d`。四份原件与正式下载文件的 SHA-256 均与 Claude 的暂存清单一致。发布清单中 `current` 为当前文件，`superseded` 为已由 v2 取代的 v1 原件。 [文件大小与 SHA-256](release-assets.csv) · [v1 历史归档](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-claude-v1)

| 文件 | 像素尺寸 | 印刷尺寸（英寸） | 分辨率 | 文件大小（字节） |
| --- | ---: | ---: | ---: | ---: |
| `Fig1.tif` | 4200 × 1967 | 7.000 × 3.278 | 600 × 600 dpi | 5,856,728 |
| `Fig2.tif` | 4200 × 1717 | 7.000 × 2.862 | 600 × 600 dpi | 6,408,188 |

两张 TIFF 均为单页扁平 RGB（每通道 8 位）、LZW 压缩、无 alpha 通道，文件均小于 10 MB。按 7 英寸印刷宽度核对，SVG 母版与 PPTX 的六处文字均为 **8 pt**，达到 PLOS ONE 要求的 8–12 pt。两份 PPTX 的文本均指定 Arial。完整解码后目视检查，文字清晰，未见裁切或重叠。 [PLOS ONE 图件规范](https://journals.plos.org/plosone/s/figures) · [Claude 图件源文件](claude/README.md)

### 数据图口径

- Fig 3 对比七种方法的七缝 SDR、七缝 LPIPS、双准则出血填充率和每盒耗时。Fig 5 对比完整方法与 13 个单因素变体，虚线标出完整方法的均值。两图均以 40 份留出简报为单位，先平均每盒的三个种子，再计算均值和盒级 BCa 95% 区间。[逐盒结果](../../docs/experiments/E02/results-step2.csv)
- 星号取自[已归档的 Holm 校正结果](../../docs/experiments/E02/step2-stats.json)。Fig 3 只标出前三项指标显著较差的基线。Fig 5 只标预设检验中对应指标的显著差异，盖面六缝色差取自逐盒数据的 `cap_6_delta_e00` 列。
- S3 Fig A 在每次观测上判断 `E/R < 0.5`，再按盒平均，分别报告八个侧面折线侧和两个盖面折线侧的比例（S4A 的 B 口径）。B、C 只使用八份留出简报和种子 42，比较引导方案的 `v1` 与配对纹理幅度变化。[折线侧观测](../../docs/experiments/E02/two-sided-test.csv) · [事后扫描](../../docs/experiments/E02/paper-evidence/route-b2-band-decomposition.csv)
- S1 Fig 用冻结 RTE 几何绘制 1280 × 1024 环带及 2× 紧贴盖面画布。条纹代表环带缓冲或贴合盖面的冻结侧条，四个侧面共享配色和标签。 [坐标配准来源](../../docs/experiments/E02/REPORT.md) · [盖面几何来源](../../docs/experiments/E02/CAPGEOM.md)

### 原像素比较与 Fig 1 素材

- Fig 4 固定种子 42，按简报中的 `continuous` 分层，在每层按 ID 升序取前两盒。连续环绕为 E01-012、014，非连续为 E01-011、013。五方法皆用归档 TEST preflight。S2 的 TEST 板为 E01-016、015、047，压力板为 S2-001、002，沿用原选盒。
- 各方法使用相同物理位置及 18 mm 切向范围。L–B 环绕缝由 B 面右缘和 L 面左缘组成，盖侧缝为 R 面上缘与 T 面右缘，原生折线为 R 面右缘与 B 面左缘，两侧各保留 12 mm。出血窗口位于 L 面左侧，截取外侧 3 mm 与内侧 16 mm。
- 各方法共用窗口框并对齐缝或裁切线。DieLineDiff、B2-regional-M 和 B2-regional 使用 6.4 px/mm 网格，按 **2×** 复制像素。B2-post、Paint3D 和 SyncMVD 使用 128/31 px/mm 网格，按 **3×** 复制。有效密度为 12.8 和约 12.39 px/mm，较低一组相差 3.23%。精确共同密度需要 20×/31×，在保留窗口范围的情况下会超过投稿画布。图下方标明倍率，细刻度在窗口框外标出折线、接缝或裁切线，避免遮盖原像素。
- TIFF 和 PNG 的板内 172 个裁块经过逐像素核验。PDF 保留矢量文字与刻度，整数复制的图块无平滑插值。Fig 1 素材使用连续层首盒 E01-012、种子 42，分别提供冻结预检原件及白翼展示版。Fig 1 和 Fig 2 由 Claude 在 PowerPoint 排版。 [Fig 1 两套整版的区别](fig1-assets/README.md) · [来源、放大倍数和刻度坐标](native-figures-manifest.json)

### 复现

从仓库的 `code` 目录运行以下命令。数据图和比较板用 Arial，原像素脚本可通过 `--font` 指定安装位置。TIFF 为 600 dpi、RGB、LZW 压缩，PDF 和 PNG 分别用于矢量排版与预览。

```bash
python -m dielinediff.paper_figures --output <figure-directory> --registration
python -m dielinediff.paper_native_figures --archive-root <data-disk-ai-design> --output <figure-directory>
```

原像素导出按已归档的清单、拓扑与 preflight 哈希读取 STEP2 数据。v2 的 Arial 排版逐块对照 AutoDL 数据盘复算后的放大裁块。图件 Release 与论文数据档案分开管理。 [公开归档清单](../../docs/DATA_RELEASE_PLAN.md)
