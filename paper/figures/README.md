# DieLineDiff 论文图件

本目录保存图件链接、SHA-256 和裁块来源。图件均可从 [GitHub Release · paper-figures-v1](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v1) 下载。下载地址、字节数和校验值见 [发布清单](release-assets.csv)，原像素选盒、坐标及源图哈希见 [素材回执](native-figures-manifest.json)。

| 图件 | 内容 | 下载 |
| --- | --- | --- |
| Fig 1 素材 | 同盒整版、对应位置 1:1 裁块与折叠渲染 | [素材说明](fig1-assets/README.md) · [ZIP](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig1-assets.zip) |
| Fig 3 | 七方法主结果与耗时 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig3.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig3.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig3.png) |
| Fig 4 | A1–A13 配对消融 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig4.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig4.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig4.png) |
| Fig 5 | 双侧折线分布与 8 盒带能量权衡 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig5.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig5.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig5.png) |
| Fig 6 | 四盒五方法原像素比较 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig6.tif) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/Fig6.png) |
| S1 Fig | 刀版与环带、盖面坐标配准 | [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S1_Fig.tif) · [PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S1_Fig.pdf) · [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S1_Fig.png) |
| S2 Fig | TEST 扩展案例与压力测试原像素比较 | TEST [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S2_Fig_TEST.tif) / [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S2_Fig_TEST.png) · 压力 [TIFF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S2_Fig_Stress.tif) / [PNG](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v1/S2_Fig_Stress.png) |

## 数据图口径

- Fig 3 用 TEST preflight 的 40 盒 × 三个种子。每个盒先平均种子，点为 40 盒均值，线为按盒重采样的 95% BCa 区间。前三个面板的星号来自 STEP2 对应方法的归档 Holm 校正结果，耗时散点同时展示两个轴的盒级区间。 [逐盒结果](../../docs/experiments/E02/results-step2.csv) · [统计归档](../../docs/experiments/E02/step2-stats.json)
- Fig 4 包含 A1–A13 的 20 个归档对照端点。每项为 Ablation 减 DieLineDiff 的配对均值差，右列给原单位差值及 95% BCa 区间。横轴将同一差值和区间除以该端点的 DieLineDiff 均值后乘 100，以对称对数轴展示，±1% 内为线性。着色与实空标记对应归档 Holm 检验。A5 的色域外比例用 raw，其余用 preflight。 [统计归档](../../docs/experiments/E02/step2-stats.json)
- Fig 5a 用七个主方法的 TEST 折侧数据，每方法×折线×侧各 120 个盒×种子、直接绘制 ln(E/R)。箱体为四分位区间，须长为 1.5 倍 IQR，超出者单点显示。横向虚线为 E/R = 1。Fig 5b 用任务 49 的八盒描述性汇总，含零强度、八个全程引导配置和纯终点对照，横轴 v1、纵轴环带八侧 E/R 中位数、色阶 ΔM4。 [TEST 折侧归档](../../docs/experiments/E02/two-sided-test.csv) · [八盒带能量分解](../../docs/experiments/E02/paper-evidence/route-b2-band-decomposition.csv)
- S1 Fig 用冻结 RTE 几何和同一套配准函数绘制 1280 × 1024 环带及 2× 紧贴盖面画布。条纹代表环带缓冲或贴合盖面的冻结侧条，四个侧面共享配色和标签。 [坐标配准来源](../../docs/experiments/E02/REPORT.md) · [盖面几何来源](../../docs/experiments/E02/CAPGEOM.md)

Fig 3–5 和 S1 Fig 的宽度为 18.85–18.92 cm，采用 Arial 8–12 pt。TIFF 为 600 dpi、RGB、LZW 压缩。PDF 为矢量版并嵌入 Arial，PNG 用于预览。 [PLOS ONE 图件规范](https://journals.plos.org/plosone/s/figures)

## 原像素取样

- Fig 6 固定种子 42，按简报中的 `continuous` 分层，在每层按 ID 升序取前两盒。连续环绕为 E01-012、014，非连续为 E01-011、013。五个方法皆用 TEST preflight 原图。该规则只使用简报标记和编号。
- 四个 18 mm 长的窗口固定在相应边中点。L–B 环绕缝拼 B 面右缘和 L 面左缘，盖侧缝拼 R 面上缘和 T 面右缘，原生折线用 R 面右缘和 B 面左缘，两侧各保留 12 mm。外出血用 L 面左侧截取外侧 3 mm 与内侧 16 mm。
- 归档有 6.4 和约 4.129 px/mm 两种原生网格。各方法使用同一物理位置，按本方法的网格裁切，低分辨率裁块保留较少的原像素。拼缝包含按拓扑定向所需的整数转置和翻转。板内图块只做裁切、定向和粘贴，图像为原像素 1:1。
- Fig 1 用连续层的首盒 E01-012、种子 42，整版和裁块分文件给 Claude。Fig 1 和 Fig 2 均由 Claude 在 PowerPoint 排版。
- S2 Fig 的 TEST 板使用 Fig 6 未覆盖的每层首盒 E01-016、015，另加入冻结盖面留边门控已触发且未覆盖的最小 ID E01-047。压力板固定取 S2-001、002、种子 7777，展示归档中的 DieLineDiff、B2-regional-M、B2-post 和 B2-regional。原像素板的 TIFF 为 300 dpi、RGB、LZW 压缩。 [来源和裁切坐标](native-figures-manifest.json)

## 复现

从仓库的 `code` 目录运行。数据图需要 NumPy、SciPy、Matplotlib、Pillow 和系统安装的 Arial。S1 Fig 额外使用仓库的 PyTorch、Shapely 几何依赖。两个命令的输出目录可指向数据盘。

```bash
python -m dielinediff.paper_figures --output <figure-directory> --registration
python -m dielinediff.paper_native_figures --archive-root <data-disk-ai-design> --output <figure-directory>
```

原像素命令按已归档的清单、拓扑与 preflight 哈希读取 STEP2 数据，按像素校验裁块与板内对应区域。图件 Release 与论文数据归档分开管理。 [公开归档清单](../../docs/DATA_RELEASE_PLAN.md)
