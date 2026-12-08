# DieLineDiff 公开归档清单

截至 2026-12-08，已清点 2,550 个归档槽位的 raw 和 preflight PNG，共 **5,100 文件、14.4496 GB**。建议将完整测评图像和从逐盒指标到论文表图的复算数据一起存档，预留约 **14.6 GB**，分卷便于按需下载。发布前由作者确认再分发权、许可证和 DOI。当前工作仅形成清单。

## 归档范围与体积

PLOS ONE 要求论文发表时公开足以复现所报告发现的数据、元数据与方法，并在投稿时提供 Data Availability Statement。按本文范围，公开包包括用于各表各图的逐盒和逐折侧记录、完整简报与种子表、测评预处理来源和可运行代码。代码按期刊政策提供清晰的开源许可与复现说明。[PLOS ONE 数据可用性政策](https://journals.plos.org/plosone/s/data-availability) · [材料、软件与代码政策](https://journals.plos.org/plosone/s/materials-and-software-sharing)

清点用数据盘 STEP2 K3 归档 `outputs/e02/step2/k3/runs/1a406cf88183/atlas-inventory.json` 的键 `(cohort, method, brief_id, seed)`。五个已有 TEST 基线的 preflight 路径来自 Phase 0 的 `outputs/e02/step2/phase0/runs/dffe369ea345/evaluation/<method>/`，其他 STEP2 preflight 来自对应批次的 `evaluation/<method>/`。任务 49 以 `outputs/e02/route-b2/round-0/route-b2-screen-quality.csv` 的 80 个槽位定位 `atlases/<configuration>/test/` 下的 raw 和 `test/evaluation/` 下的 preflight。[STEP2 归档与范围](experiments/E02/STEP2.md) · [任务 49 归档](experiments/E02/ROUTE-B2.md)

PNG 体积按文件逻辑字节数统计，1 GB 为 10⁹ 字节。每层汇总按设备与 inode 去重，统计范围共有 5,100 个不同 inode，归档槽位无缺图。按归档 SHA-256 推算，同内容可合并为 4,680 个 PNG 对象，体积 **13.1774 GB**。分卷估算采用两种口径原文件全量，以便各方法独立解包。

| 批次 | raw 文件 | raw GB | preflight 文件 | preflight GB | 合计 GB |
| --- | ---: | ---: | ---: | ---: | ---: |
| STEP2 TEST | 2400 | 7.190 | 2400 | 6.281 | 13.472 |
| STEP2 DEV | 30 | 0.091 | 30 | 0.085 | 0.175 |
| STEP2 压力 | 40 | 0.143 | 40 | 0.106 | 0.249 |
| 任务 49 Step 0 | 80 | 0.286 | 80 | 0.267 | 0.554 |
| 全部 | 2,550 | 7.710 | 2,550 | 6.739 | 14.450 |

STEP2 TEST 覆盖 E01-011～050 与种子 42、1234、2026，含七个主方法和 A1～A13。STEP2 DEV 归档仅有 DieLineDiff 的 E01-001～010 与三个种子。压力测试含四个已登记方法与 S2-001～010、种子 7777。任务 49 仅有 Step 0 的 8 盒、10 个配置、种子 42。其余方法与批次在这些归档中没有登记槽位。

<details>
<summary>逐方法与配置的体积</summary>

| 批次与方法 | raw 文件 | raw GB | preflight 文件 | preflight GB | 合计 GB |
| --- | ---: | ---: | ---: | ---: | ---: |
| STEP2 TEST · DieLineDiff | 120 | 0.376 | 120 | 0.351 | 0.728 |
| STEP2 TEST · B2 | 120 | 0.244 | 120 | 0.164 | 0.408 |
| STEP2 TEST · B2-post | 120 | 0.244 | 120 | 0.164 | 0.408 |
| STEP2 TEST · B2-regional | 120 | 0.585 | 120 | 0.401 | 0.986 |
| STEP2 TEST · B2-regional-M | 120 | 0.586 | 120 | 0.402 | 0.988 |
| STEP2 TEST · SyncMVD | 120 | 0.098 | 120 | 0.098 | 0.196 |
| STEP2 TEST · Paint3D | 120 | 0.178 | 120 | 0.125 | 0.303 |
| STEP2 TEST · A1 | 120 | 0.387 | 120 | 0.360 | 0.747 |
| STEP2 TEST · A2 | 120 | 0.420 | 120 | 0.409 | 0.829 |
| STEP2 TEST · A3 | 120 | 0.377 | 120 | 0.352 | 0.729 |
| STEP2 TEST · A4 | 120 | 0.322 | 120 | 0.311 | 0.633 |
| STEP2 TEST · A5 | 120 | 0.380 | 120 | 0.354 | 0.734 |
| STEP2 TEST · A6 | 120 | 0.376 | 120 | 0.351 | 0.727 |
| STEP2 TEST · A7 | 120 | 0.379 | 120 | 0.350 | 0.729 |
| STEP2 TEST · A8 | 120 | 0.359 | 120 | 0.334 | 0.694 |
| STEP2 TEST · A9 | 120 | 0.377 | 120 | 0.352 | 0.729 |
| STEP2 TEST · A10 | 120 | 0.374 | 120 | 0.349 | 0.723 |
| STEP2 TEST · A11 | 120 | 0.376 | 120 | 0.351 | 0.728 |
| STEP2 TEST · A12 | 120 | 0.377 | 120 | 0.352 | 0.728 |
| STEP2 TEST · A13 | 120 | 0.376 | 120 | 0.351 | 0.727 |
| STEP2 DEV · DieLineDiff | 30 | 0.091 | 30 | 0.085 | 0.175 |
| STEP2 压力 · DieLineDiff | 10 | 0.031 | 10 | 0.029 | 0.060 |
| STEP2 压力 · B2-post | 10 | 0.018 | 10 | 0.012 | 0.030 |
| STEP2 压力 · B2-regional | 10 | 0.048 | 10 | 0.032 | 0.080 |
| STEP2 压力 · B2-regional-M | 10 | 0.048 | 10 | 0.032 | 0.080 |
| 任务 49 Step 0 · `zero` | 8 | 0.028 | 8 | 0.026 | 0.055 |
| 任务 49 Step 0 · `L1_c50_p30` | 8 | 0.029 | 8 | 0.027 | 0.055 |
| 任务 49 Step 0 · `L1_r35_75_p40` | 8 | 0.029 | 8 | 0.027 | 0.055 |
| 任务 49 Step 0 · `L1_r35_100_p50` | 8 | 0.029 | 8 | 0.027 | 0.056 |
| 任务 49 Step 0 · `L1_r75_vonly` | 8 | 0.029 | 8 | 0.027 | 0.055 |
| 任务 49 Step 0 · `L3_c50_e25` | 8 | 0.029 | 8 | 0.027 | 0.055 |
| 任务 49 Step 0 · `L3_c50_e35` | 8 | 0.029 | 8 | 0.027 | 0.055 |
| 任务 49 Step 0 · `L3_r75_e25` | 8 | 0.029 | 8 | 0.027 | 0.056 |
| 任务 49 Step 0 · `L3_r75_e50` | 8 | 0.029 | 8 | 0.027 | 0.056 |
| 任务 49 Step 0 · `L2_only_e50` | 8 | 0.028 | 8 | 0.027 | 0.055 |

</details>

### 代码、简报与指标

Git 文件体积取 `b6232a6a226d106156193b1a647145f89525ef6c` 的未压缩 blob，排除换行转换。归档 JSON 按盘上逻辑字节计。MB 为 10⁶ 字节，以下条目用于估计体积。同一结果的 Git 与数据盘副本只纳入一个。

| 范围 | 文件数 | 字节 | 内容 |
| --- | ---: | ---: | --- |
| `code/` | 333 | 2,492,179 | 源码、配置、脚本、测试与依赖清单，约 2.49 MB |
| 简报 JSONL | 2 | 31,897 | `E01_briefs.jsonl` 25,895 B 与 `S2_stress_briefs.jsonl` 6,002 B |
| 已提交的论文范围 CSV | 10 | 13,725,956 | STEP2 汇总与 Phase 0、双侧折线、任务 49 快筛三表、论文证据四表 |
| 已提交的论文范围 JSON | 4 | 671,525 | STEP2 统计、K3 与 Phase 0 证明、SDXL inpainting 固定模型清单 |
| STEP2 逐槽 `metrics.json` | 2,470 | 10,537,024 | raw 与 preflight 指标 |
| STEP2 逐槽补充指标 JSON | 2,470 | 4,746,306 | 补充纹理与物理指标 |
| STEP2 逐槽 `run.json` | 2,470 | 36,328,320 | 生成出处与配置回执 |
| 任务 49 逐槽 `metrics.json` 与 `metrics.ladder.json` | 160 | 997,722 | 快筛分数与来源绑定 |
| 任务 49 逐槽 `run.json` | 80 | 24,274,583 | FP16 回执、运行时间与资源 |
| 对应刀版拓扑 JSON | 2 | 12,602 | STEP2 清单中用到的两套拓扑 |

发布候选包含源证明、STEP2 atlas 清单与来源记录，以及任务 49 的 `step0.json` 和协议参数。图像包外的代码、简报、结果与出处元数据约 **0.10 GB**，以最终 ZIP、公开索引和 SHA-256 清单为准。图示发布与论文数据存档分别管理。

## Zenodo 分卷与文件清单

| 建议文件 | 归档内容 |
| --- | --- |
| `dielinediff-code.zip` | 作者确认的最终论文复现提交。写入 Git commit、tag、跨平台依赖与运行入口。当前清点基准为 `b6232a6a226d106156193b1a647145f89525ef6c`，K3 实现为 `8f752f94d107a109872b5391d8dd34b76f704cf7`，指标冻结提交为 `33fe37229119c47f7aafdb0b5ee5f3116a2a57d1`。一并收入最终表图与复算所需配置、刀版定义及复现说明。 |
| `briefs-and-settings.zip` | 两份 JSONL、公开的语料与种子映射、提示模板、刀版与色彩配置、批次与方法映射及版本元数据。 |
| `metrics-and-provenance.zip` | 表中所有论文范围的 CSV 和 JSON、逐盒分数回执、双侧折线、快筛与派生数字、统计及数据图源输入，以及与图像包对应的公开路径索引。出处回执沿用 SHA-256，公开索引使用相对路径并保留档案与槽位键。 |
| `images-step2-test-<method>.zip` × 20 | TEST 每方法一个包，内有独立的 `raw/` 与 `preflight/` 目录，保留 `<brief-id>-<seed>.png` 和源字节。 |
| `images-step2-dev.zip`、`images-step2-stress.zip` | 按方法再分 raw 与 preflight，文件名保留简报和种子。 |
| `images-task49-step0.zip` | 按 10 个配置分 raw 与 preflight，并附图像与配置的映射。 |
| `README.md`、`manifest.csv`、`SHA256SUMS.txt`、`models-sha256.tsv` | 复现步骤、字段字典、来源、许可、各分卷及文件校验。 `manifest.csv` 记录批次、方法、简报、种子、变体、包内路径、字节与 SHA-256。 |

预计约 **30 个文件、14.6 GB**，按清点范围可放入单条记录。Zenodo 当前的默认上限为每条记录 50 GB、100 文件。作者签核前对暂存包逐一复算 SHA-256，按公开索引抽查测试、开发、压力及任务 49 的 raw/preflight 对应关系，并用解包后的档案复算论文全部主表和图表数据。[Zenodo 文件规则](https://help.zenodo.org/docs/deposit/manage-files/) · [Zenodo 配额说明](https://help.zenodo.org/docs/deposit/manage-quota/)

### 模型与配套依赖的 SHA-256 清单

`models-sha256.tsv` 建议每个文件一行，列为用途、上游标识、模型修订、相对文件名、字节、SHA-256、官方获取地址、许可来源。复现依赖用固定修订和文件校验取回，公开包纳入清单与安装脚本。下表的核心指纹可作起始值。

| 模型或依赖 | 固定修订 | 文件 | SHA-256 |
| --- | --- | --- | --- |
| SDXL 1.0 base | `462165984030d82259a11f4367a4eed129e94a7b` | `unet/diffusion_pytorch_model.fp16.safetensors` | `83e012a805b84c7ca28e5646747c90a243c65c8ba4f070e2d7ddc9d74661e139` |
| SDXL 1.0 base | 同上 | `text_encoder/model.fp16.safetensors` | `660c6f5b1abae9dc498ac2d21e1347d2abdb0cf6c0c0c8576cd796491d9a6cdd` |
| SDXL 1.0 base | 同上 | `text_encoder_2/model.fp16.safetensors` | `ec310df2af79c318e24d20511b601a591ca8cd4f1fce1d8dff822a356bcdb1f4` |
| SDXL inpainting 0.1 | `115134f363124c53c7d878647567d04daf26e41e` | `unet/diffusion_pytorch_model.fp16.safetensors` | `6470840731e98cc16713ddf3ac7ee458c9fdbcb881a98c6727cd4a938f227d3f` |
| SDXL VAE fp16 fix | `207b116dae70ace3637169f1ddd2434b91b3a8cd` | `diffusion_pytorch_model.safetensors` | `1b909373b28f2137098b0fd9dbc6f97f8410854f31f84ddc9fa04b077b0ace2c` |
| SDXL ControlNet Canny | `eb115a19a10d14909256db740ed109532ab1483c` | `diffusion_pytorch_model.fp16.safetensors` | `b2e7d3921058a442cc80430d1ec8847f42599c705e2451c95e77cf4dcf8d6c25` |
| DINOv2-small | `ed25f3a31f01632728cabb09d1542f84ab7b0056` | `model.safetensors` | `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1` |
| DINOv2-small | 同上 | `config.json` | `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d` |
| DINOv2-small | 同上 | `preprocessor_config.json` | `14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828` |
| ECI 印刷 ICC | `ISOcoated_v2_eci` | `ISOcoated_v2_eci.icc` | `128dc02f7246cc3807af0323695379f64151a8f27a587736acc59f8b6ce894b8` |

DINOv2 三项指纹读取自数据盘缓存。其余核心指纹与已提交的固定配置一致。发布清单还应从最终复现环境补齐评估模型、LPIPS 和 OCR 依赖、色彩 LUT 配置，以及 SyncMVD 与 Paint3D 的实现提交、权重来源及 SHA-256。第三方权重与 ICC 的取得方式及许可指向上游。 [SDXL 权重固定脚本](../code/scripts/fetch_E01_models.py) · [Inpainting 模型清单](experiments/E02/capfix-inpainting-model.json) · [DINOv2 评估配置](../code/configs/E02_metrics.yaml) · [CLIP 与 HPS 固定实现](../code/dielinediff/metrics/learned.py) · [ImageReward 核验](../code/dielinediff/metrics/image_reward.py) · [ICC 固定配置](../code/dielinediff/color/__init__.py)

## 授权与发布责任

- 作者自有代码建议采用 MIT，正式发布同时附版权声明和许可文本。清点基准中没有顶层许可证文件，作者需先核定权属与贡献者许可。已有第三方代码保持其各自声明。
- 作者有权许可的简报、评价数据、图像和素材建议采用 CC BY 4.0。对模型生成图与来自第三方基线的图像分别核对适用条款和再分发权。独立列出各部分的范围、归属与许可；上游模型、依赖和色彩配置文件沿用原权属。若确有法律或伦理限制，作者在投稿的 Data Availability Statement 里如实说明原因和取得途径。 [Zenodo 许可证与权利](https://help.zenodo.org/docs/deposit/describe-records/licenses/) · [PLOS ONE 访问限制政策](https://journals.plos.org/plosone/s/data-availability#loc-acceptable-data-access-restrictions)
- 复现人员在数据盘上准备暂存分卷和清单，请作者核定公开范围。核对公开清单与文稿所引图表，排除账号数据、凭据、平台缓存、中间匿名包、服务日志及 H2。图像及所需数据进入专门的论文归档，GitHub 图件 Release 管理审稿交接素材。
- 作者本人登录 GitHub 确认复现版本和 tag，登录 Zenodo 确认作者顺序、ORCID、资助、许可证、关联仓库与版本，按需预留 DOI，审核文件可见性并发布。发表时应能以匿名浏览器下载论文所需的数据与代码。投稿声明引用对应版本的 DOI，后续数据更新使用记录版本机制。 [Zenodo 建档与 DOI](https://help.zenodo.org/docs/deposit/create-new-upload/) · [Zenodo 版本管理](https://help.zenodo.org/docs/deposit/manage-versions/)
