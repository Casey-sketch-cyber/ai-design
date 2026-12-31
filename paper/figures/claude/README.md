# 论文图件（Claude 绘制）

| 图 | 内容 | 源文件 | 输出方式 |
| --- | --- | --- | --- |
| Fig 1 | 纸上相距 230 mm 的两条边在盒子上是同一条棱；同一盒由三种方法画出后的转角与出血 | `fig1/make.py` → `fig1.svg` → `fig1.pptx` | PowerPoint |
| Fig 2 | 四个侧面画成首尾相接的一圈，再对着画好的一圈画上下盖 | `fig2/make.py` → `fig2.svg` → `fig2.pptx` | PowerPoint |
| Fig 3 | 主结果柱状图与 40 个盒子的逐盒折线 | `fig3/make.py` | matplotlib |
| Fig 4 | 三个测试盒折好后的同一转角 | `fig4/make.py` → `fig4.svg` → `fig4.pptx` | PowerPoint |
| Fig 5 | 每次拿掉一个邻居 | `fig5/make.py` | matplotlib |

- 转角图由 `render.py` 从公开数据集的整版图按盒型几何正交投影得到，只换观察角度，不修图。橙色三角标出接缝，蓝色三角标出裁切线。
- 选例规则：Fig 1、2 为测试集中第一个连续环绕设计的第一个种子（E01-012，42）。Fig 4 为接缝断裂值降幅位于第 25、50、75 百分位的三次运行（E01-013/1234、E01-015/42、E01-041/1234）。Fig 5 为三项变化最接近中位数的一次运行（E01-040/1234）。
- 柱状图读取 `paper/evidence.py`，误差线为 40 个盒子的 BCa 95% 区间。
- 图中文字均为 Arial、黑色、不小于 8 pt；画布宽 468 pt（16.51 cm）。`style.py` 是数据图样式，`svg_to_pptx.py` 把 SVG 转成可编辑的 PPTX。

## 重画

从 [Zenodo 数据集](https://zenodo.org/records/25077557) 取出图中用到的整版图，放成 `<目录>/<方法>/preflight/<简报>-<种子>.png`，再设置 `DIELINEDIFF_IMAGES=<目录>` 并运行各 `make.py`。`build_figures.py` 依次生成五张图的 600 dpi TIFF 与 PNG（需要 PowerPoint）。
