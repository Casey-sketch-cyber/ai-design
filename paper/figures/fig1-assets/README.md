# Fig 1 原像素素材

供 Claude 在 PowerPoint 中排版。固定 TEST 连续环绕层首盒 E01-012、种子 42，比较 DieLineDiff、B2-regional-M 和 Paint3D。 [Fig1-assets.zip](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig1-assets.zip)

- `*-atlas-preflight.png` 保留冻结评测用 preflight PNG 的原始字节。金色翼片来自归档预检规则。对本盒，插舌和防尘翼按简报主色 `#B68A42` 填充，糊口原本为白色。 [预检实现](../../../code/dielinediff/metrics/e01b.py)
- `*-atlas-white-flaps.png` 是归档中保留的白翼展示版。只按原归档区域图将糊口、插舌和防尘翼清白，其他区域与同方法 preflight 逐像素一致。此展示变体有独立的 SHA-256。论文图件统一使用冻结 preflight 原图。
- 九张原像素裁块分别对应 L–B 环绕缝、3 mm 外出血和 B–R 原生折线。裁块与翼片掩码不相交，保留原 preflight 像素。等轴测折叠图使用 DieLineDiff 白翼版作为纹理，渲染视图与原归档同视角逐像素一致。

ZIP 内含 `fig1-assets/`，收录上述 16 张素材。逐图 SHA-256、原预检和展示版的对应关系、裁切坐标及掩码核验见 [素材回执](../native-figures-manifest.json)，ZIP 校验值见 [发布清单](../release-assets.csv)。
