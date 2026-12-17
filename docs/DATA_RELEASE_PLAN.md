# DieLineDiff 公开归档清单

## 公开版本（2026-12-17）

[DieLineDiff 数据与复现代码 1.0.0](https://zenodo.org/records/25077557) 已发布，版本 DOI 为 [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)。首次核对时 DOI 解析返回 404，可直接使用上面的记录链接。

记录与文件均为 Open。发布前后分别比对了 [30 件文件的 MD5](zenodo-task63-checks.csv)，均与冻结清单一致，共 14,474,284,542 字节。归档含 5,100 张原始和印前处理图。作者数据、简报与图像采用 CC BY 4.0，作者代码采用 MIT，第三方资源沿用各自许可。以下为归档内容、历史准备步骤和复核记录。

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

| 文件 | 归档内容 |
| --- | --- |
| `dielinediff-code.zip` | 由 `git archive` 导出复算提交 `a62274c45e1225a3b532b4e77222d70b0aafb9ff`，包括续用的冻结实现、最终 Fig 5 和补充材料脚本。DieLineDiff 实现提交为 `8f752f94d107a109872b5391d8dd34b76f704cf7`，指标冻结提交为 `33fe37229119c47f7aafdb0b5ee5f3116a2a57d1`。 |
| `briefs-and-settings.zip` | 两份 JSONL、公开的语料与种子映射、提示模板、刀版与色彩配置、批次与方法映射及版本元数据。 |
| `metrics-and-provenance.zip` | 表中所有论文范围的 CSV 和 JSON、逐盒分数回执、双侧折线、快筛与派生数字、统计及数据图源输入，以及与图像包对应的公开路径索引。出处回执沿用 SHA-256，公开索引使用相对路径并保留档案与槽位键。 |
| `images-step2-test-<method>.zip` × 20 | TEST 每方法一个包，内有独立的 `raw/` 与 `preflight/` 目录，保留 `<brief-id>-<seed>.png` 和源字节。 |
| `images-step2-dev.zip`、`images-step2-stress.zip` | 按方法再分 raw 与 preflight，文件名保留简报和种子。 |
| `images-task49-step0.zip` | 按 10 个配置分 raw 与 preflight，并附图像与配置的映射。 |
| `README.md`、`manifest.csv`、`SHA256SUMS.txt`、`models-sha256.tsv` | 复现步骤、字段字典、来源、许可、各分卷及文件校验。 `manifest.csv` 记录批次、方法、简报、种子、变体、包内路径、字节与 SHA-256。 |

数据盘暂存共 **30 个文件、14,474,284,542 字节（14.4743 GB）**，包括 26 个独立 ZIP 和 4 个顶层文件。每张 PNG 均与原归档的冻结 SHA-256 一致。Zenodo 当前的默认上限为每条记录 50 GB、100 文件。 [暂存文件字节数及 SHA-256](zenodo-task58-volumes.csv) · [Zenodo 上传配额](https://help.zenodo.org/docs/deposit/create-new-upload/)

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

`models-sha256.tsv` 已记录 67 项本地核验指纹，覆盖 SDXL、DINOv2、CLIP、HPS、ImageReward、LPIPS AlexNet、PaddleOCR、ICC 与 LUT，以及 SyncMVD 和 Paint3D 的固定源码与权重。第三方权重与 ICC 的取得方式及许可指向上游。 [SDXL 权重固定脚本](../code/scripts/fetch_E01_models.py) · [Inpainting 模型清单](experiments/E02/capfix-inpainting-model.json) · [DINOv2 评估配置](../code/configs/E02_metrics.yaml) · [CLIP、LPIPS 与 HPS 固定实现](../code/dielinediff/metrics/learned.py) · [ImageReward 核验](../code/dielinediff/metrics/image_reward.py) · [ICC 固定配置](../code/dielinediff/color/__init__.py)

## 授权与发布责任

- 作者自有代码建议采用 MIT，正式发布同时附版权声明和许可文本。清点基准中没有顶层许可证文件，作者需先核定权属与贡献者许可。已有第三方代码保持其各自声明。
- 作者有权许可的简报、评价数据、图像和素材建议采用 CC BY 4.0。对模型生成图与来自第三方基线的图像分别核对适用条款和再分发权。独立列出各部分的范围、归属与许可；上游模型、依赖和色彩配置文件沿用原权属。若确有法律或伦理限制，作者在投稿的 Data Availability Statement 里如实说明原因和取得途径。 [Zenodo 许可证与权利](https://help.zenodo.org/docs/deposit/describe-records/licenses/) · [PLOS ONE 访问限制政策](https://journals.plos.org/plosone/s/data-availability#loc-acceptable-data-access-restrictions)
- 复现人员在数据盘上准备暂存分卷和清单，请作者核定公开范围。核对公开清单与文稿所引图表，排除账号数据、凭据、平台缓存、中间匿名包、服务日志及 H2。图像及所需数据进入专门的论文归档，GitHub 图件 Release 管理审稿交接素材。
- 作者本人登录 GitHub 确认复现版本和 tag，登录 Zenodo 确认作者顺序、ORCID、资助、许可证、关联仓库与版本，按需预留 DOI，审核文件可见性并发布。发表时应能以匿名浏览器下载论文所需的数据与代码。投稿声明引用对应版本的 DOI，后续数据更新使用记录版本机制。 [Zenodo 建档与 DOI](https://help.zenodo.org/docs/deposit/create-new-upload/) · [Zenodo 版本管理](https://help.zenodo.org/docs/deposit/manage-versions/)

## 作者上传步骤

1. **核对暂存文件。** 在 AutoDL 数据盘的 `/root/autodl-tmp/ai-design/releases/zenodo-task58` 读取顶层 `README.md` 和 `SHA256SUMS.txt`。在该目录运行 `sha256sum -c SHA256SUMS.txt`。把清单所列文件与 `SHA256SUMS.txt` 复制到可访问 Zenodo 的工作站，再核对 SHA-256。每卷是独立 ZIP，可单独解包。卷内 `MANIFEST.csv` 记录其余成员的路径、字节数和 SHA-256。
2. **创建一条 Dataset 记录并添加分卷。** 上传代码、简报配置、指标出处三卷，TEST 20 个方法卷、DEV 卷、压力卷、任务 49 快筛卷，以及顶层 README、图像索引、SHA-256 与模型清单。按上方分卷表逐项确认内容。投稿系统单独提交 `S1_Table.xlsx` 至 `S4_Table.xlsx` 与 `S1_Data.zip`。 [Zenodo 建档和上传上限](https://help.zenodo.org/docs/deposit/create-new-upload/) · [补充表与数据下载清单](../paper/supplement/README.md) · [PLOS ONE 补充材料](https://journals.plos.org/plosone/s/supporting-information)
3. **填写记录元数据。** 题名建议为 *DieLineDiff: Benchmark Data and Reproduction Code for Print-Constrained Multi-Face Diffusion for Foldable Packaging Design*。版本填 `1.0.0`，发布日期填实际首次公开日期。Creators 按作者确认的顺序填写姓名、ORCID 和单位，Funding 使用正式基金名称及编号。关键词可用 `foldable packaging`、`print constraints`、`diffusion models`、`benchmark`、`dieline`。Description 可用下方英文。加入 GitHub 的代码快照链接和两个论文 Release 链接，论文 DOI 生效后加为相关作品。 [Zenodo 元数据字段](https://help.zenodo.org/docs/deposit/describe-records/)
4. **确认许可范围。** 对确认有权再分发的自有简报、指标和图像选择 CC BY 4.0。作者自有代码如获权属方批准，使用 MIT，并在最终代码快照附版权及许可文本。Zenodo 混合许可可声明多项，在 Description 和 README 列清各卷及成员适用的许可。保留第三方代码、模型、ICC 的原始许可和归属。上游权重通过清单中的上游地址取得。许可或文件有变动时重建相应 ZIP 和全套校验清单，再上传。 [Zenodo 混合许可设置](https://help.zenodo.org/docs/deposit/describe-records/licenses/)
5. **预留 DOI，核对可见性并发布。** 在草稿用 *Get a DOI now!* 预留版本 DOI，保存并预览元数据和文件列表。审稿期间需要私密访问时，用 *Can preview draft* 生成只读审稿链接。确认可公开后选择 Public files 并点击 Publish，登出检查 DOI、下载和索引。 [Zenodo DOI 和发布步骤](https://help.zenodo.org/docs/deposit/create-new-upload/) · [Zenodo 草稿分享](https://help.zenodo.org/docs/share/link-sharing/)
6. **回填论文。** 将能解析的版本 DOI 与代码提交或版本链接填入 [英文正文](../paper/latex/main.tex)的 **Data availability** 小节，同步投稿系统中的数据可用性声明。正文末尾 **S1 Data** 说明和 `paper/supporting-information.md` 的 **S1 Data** 小节指向该版本 DOI，并保留补充材料文件入口。修改后在仓库根目录执行 `bash paper/latex/build.sh`，核对投稿 PDF 和内联参考文献的 TeX 文件中的版本 DOI。修改研究文件后用 Zenodo 新版本，论文引用与分析一致的版本 DOI。 [PLOS ONE 数据可用性声明](https://journals.plos.org/plosone/s/data-availability) · [Zenodo 版本管理](https://help.zenodo.org/docs/deposit/manage-versions/)

**Description 建议文本**

> This dataset accompanies the DieLineDiff study of print-constrained multi-face diffusion for foldable packaging design. It contains 60 structured packaging briefs, pinned evaluation settings, per-box and per-seed metrics, and raw and preflight atlases for the benchmark and a post-hoc v1 sensitivity sweep on eight held-out test briefs. The 5,100 atlas PNGs are split by cohort and method. A pinned source snapshot, model checksum pointers, a file index, and SHA-256 manifests accompany the image volumes.

### 任务 68 续传核对（2026-12-15）

继续使用[已有 Dataset 草稿](https://zenodo.org/uploads/25077557)，预留 DOI `10.5281/zenodo.25077557`。本地 26 个 ZIP 与 4 个顶层文件共 14,474,284,542 字节，文件名、字节数、SHA-256 和 MD5 均与冻结清单一致。`SHA256SUMS.txt` 涵盖其余 29 件。

2026-12-15 通过作者已登录的 Chrome 上传。原草稿已保存，尚未发布。已核对 30/30 件，共 14,474,284,542 字节。待作者确认后发布。已完成项的文件名、网页显示大小和 MD5 均与本地相符。网页按十进制显示大小，保留两位小数，上述字节数来自本地清单。[逐件记录](zenodo-task63-checks.csv)中 `web-md5-verified` 表示网页核对通过。未从草稿重新下载，`download_sha256` 留空。[文件列表截图](zenodo-task68-files.jpg)

草稿的英文描述已说明，八盒实验是对八份留出测试简报进行的事后 v1 敏感性扫描。作者自有数据和图像采用 CC BY 4.0，自有代码采用 MIT，第三方资源保留原许可。

`S1_Data.zip` 由[现行生成器](../code/dielinediff/paper_supplement_data.py)单独生成，随稿提交。原归档的代码卷对应既定快照，其中的旧版脚本和说明沿用当时的措辞。复核八盒事后扫描时采用本次[投稿附件及其说明](../paper/supplement/README.md#build-s1-data)。归档数据与代码卷均未改写。

### 任务 68 网页草稿（2026-12-10）

正式 Zenodo 已保存一条 Dataset 草稿，版本 1.0.0，预留 DOI 为 `10.5281/zenodo.25077557`。记录已填写作者、单位、关键词、许可证与代码和图表链接。12 月 10 日保存时网页显示 0 个文件。30 个源文件的字节数和摘要见下方任务 63 记录；网页端校验须在文件传完后逐项补记。作者确认后在 Zenodo 执行最终发布。[草稿页面截图](zenodo-task68-draft.jpg)

### 任务 63 运行记录（2026-12-10）

已在 AutoDL 数据盘实读 26 个 ZIP 与 4 个顶层文件，共 14,474,284,542 字节。每个文件的大小和 SHA-256 均与仓库冻结清单相同，另逐项计算了 MD5。`SHA256SUMS.txt` 覆盖其余 29 项，自身 SHA-256 由仓库清单校验。[逐文件记录](zenodo-task63-checks.csv) · [冻结清单](zenodo-task58-volumes.csv)

本轮执行环境没有读取到生产令牌或独立的 Sandbox 令牌。任务 63 结束时**仅完成本地校验**。正式站及 Sandbox 均未建档，未预留 DOI，未上传或发布。12 月 10 日的记录中 `zenodo_md5` 和 `download_sha256` 两列留空。脚本的离线模拟覆盖中断续传、回读不一致、已发布状态及元数据不一致；这些检查不能替代 Zenodo 实际回执。

**续办草稿。** 在能访问分卷的执行环境中使用 Python 3.9+ 和 requests。作者将正式站个人令牌设为环境变量 `ZENODO_TOKEN`，权限为 `deposit:write` 及 `deposit:actions`。另有 `ZENODO_SANDBOX_TOKEN` 时，先用 `--sandbox` 和单独的核对表路径完成同一流程。下例从仓库根目录运行；核对表与相邻的草稿 ID 文件均保存在分卷目录外。令牌不作为命令参数。[Zenodo API](https://developers.zenodo.org/)

```bash
staged=/root/autodl-tmp/ai-design/releases/zenodo-task58
receipts=/root/autodl-tmp/ai-design/task63-upload
mkdir -p "$receipts"
python3 code/scripts/zenodo_upload.py "$staged" --check-only --receipt "$receipts/local-receipt.csv"
python3 code/scripts/zenodo_upload.py "$staged" --receipt "$receipts/production-receipt.csv"
```

任务 63 的题名使用 *DieLineDiff: Benchmark Data and Reproduction Code for Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging*。脚本为未经发布的 Dataset 草稿预留 DOI、核对版本与作者信息，说明自有数据和图像 CC BY 4.0、自有代码 MIT、第三方资源保留原许可。上传后逐件对照 Zenodo 的 MD5，并流式读回文件核对 SHA-256。中断后用同一个核对表路径重跑；建档请求结果不明时先查明原草稿 ID，使用 `--draft-id` 续办。保持单个上传进程。脚本仅保存草稿；定稿的公开日期及最终发布由作者确认。

取得正式站预留 DOI 后，回填论文、补充材料、投稿信和投稿清单，再重新生成 Word 文件。预留 DOI 在发布前不解析，审稿所需的私密链接只通过合适的私密渠道提供。核对表只有带 `verified-draft` 状态及双方摘要的行才证明上传与回读完成。

### 按核对目标选择下载内容

- **复算四张统计表。** 随稿的 `S1_Data.zip` 和归档中的 `dielinediff-code.zip` 合计 4.78 MB。按[复算步骤](../paper/supplement/README.md#recompute-four-statistical-tables-without-downloading-images)，在没有 PNG 的独立目录中用 3 份 CSV 重算双侧指标汇总、配对比较、折侧主导性和频带能量分解。4 张结果表共 170 行，与投稿包中对应 CSV 逐字节一致。
- **从像素复核测量结果。** 在 `manifest.csv` 按方法、简报、种子和处理阶段筛选，再下载 `volume` 列指定的图像卷。完整归档保留 2,550 次生成的原图和印前处理图，合计 5,100 张。只核对其中一种方法时可以单独下载对应分卷。

### 从分卷复算

校验下载后，把代码卷的 `code/`、简报卷的 `data/` 和 `docs/`、指标卷的 `docs/` 解到同一个工作目录，保留相对路径。各卷 README 与内部清单可单独解出核对。Python 环境需要 NumPy、SciPy、Matplotlib、Pillow 与 XlsxWriter，图件使用 Arial。 [补充材料依赖](../paper/supplement/README.md) · [图件复现](../paper/figures/README.md)

```bash
export PYTHONPATH="$PWD/code"
python -m dielinediff.paper_evidence
python code/dielinediff/paper_supplement.py --output reproduced/supplement
python -m dielinediff.paper_figures --output reproduced/figures --registration
```

图像索引的 `volume` 与 `file` 可定位固定选盒的原像素。原像素板脚本的自动选盒核验依赖 AutoDL 的原始目录和回执字节，公开索引保留所用槽位与图像摘要。 [原像素选盒规则与裁切坐标](../paper/figures/native-figures-manifest.json)

需要在数据盘重新组卷时，在含任务 58 脚本和上述代码提交的仓库工作树里用 Python 3.11 或更新版本运行。脚本校验冻结图像哈希、每卷成员和外层 SHA-256。以下命令写入数据盘上的新目录。

```bash
data=/root/autodl-tmp/ai-design
python code/dielinediff/paper_archive.py \
  --data-root "$data" --output "$data/releases/zenodo-task58-rebuild" \
  --repository "$PWD" --commit a62274c45e1225a3b532b4e77222d70b0aafb9ff
```
