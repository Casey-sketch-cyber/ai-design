## S1 Data 随包说明与主要字段

本节译自 `S1_Data.zip` 内的 `README.md`，并结合随包字段字典列出主要字段。数据表和统计记录采用 UTF-8 编码，数值和标识符保留归档原样，同时保留 Git 中的换行格式。配套公开数据归档包含刀版图集 PNG、拓扑、模型校验和及完整溯源记录。

### 文件索引

下列文件的归档路径按 ZIP 内实际名称保留。`metrics/` 下的直接归档文件取自仓库 `docs/experiments/E02/` 下的同名文件，并保留 `paper-evidence/` 子目录。`briefs/` 内的文件取自仓库的 `data/briefs/`。三份派生表的输入在索引中另行列出。

- `metrics/results-step2.csv`：Step 2 指标，按数据划分、方法、盒、种子和处理版本记录。
- `metrics/results-step2-phase0.csv`：归档的 Phase 0 留出测试集基线指标，按盒、种子和处理版本记录。
- `metrics/two-sided-test.csv`：留出测试集和域外压力测试中，每条原生折线两侧在 `preflight` 后的实测能量。
- `metrics/step2-stats.json`：冻结的配对比较、置换检验、区间和分析说明。
- `metrics/route-b2-screen.csv`：八盒事后扫描的折线原始 RGB 能量与诊断记录。
- `metrics/route-b2-screen-quality.csv`：八盒事后扫描的 `preflight` 质量分数。
- `metrics/route-b2-screen-resources.csv`：八盒事后扫描的资源用量。
- `metrics/paper-evidence/two-sided-summary.csv`：留出测试集的观测级与盒均值折痕指标。
- `metrics/paper-evidence/two-sided-paired.csv`：留出测试集盒级 $d$ 与近折痕模糊率的探索性配对比较。
- `metrics/paper-evidence/fold-dominance.csv`：留出测试集各折线主导冻结版 `v1` 的情况及 `B–R` 折线能量比分位数。
- `metrics/paper-evidence/route-b2-band-decomposition.csv`：事后扫描的配对带能量分解。
- `briefs/E01_briefs.jsonl`：50 份包装简报，其中 10 份为开发集，40 份为留出测试集。
- `briefs/S2_stress_briefs.jsonl`：10 份域外压力测试简报。
- `metrics/results-step2-box.csv`：按盒、方法、数据划分和处理版本，对种子取等权均值。来源为同包的 `metrics/results-step2.csv`。
- `metrics/two-sided-box-seed.csv`：每盒、每种子对折线侧求均值后的冻结 `preflight` 折痕描述量。来源为同包的 `metrics/two-sided-test.csv`。
- `metrics/two-sided-box.csv`：对每盒各个种子求均值后的冻结 `preflight` 折痕描述量。来源为同包的 `metrics/two-sided-box-seed.csv`。
- `data-dictionary.csv`：逐一解释 13 份测量 CSV 的 478 个字段记录。`file` 是 ZIP 内路径，`field` 是原字段名，`unit_or_type` 是单位或数据类型，`description` 是字段定义。
- `MANIFEST.csv`：列出包内其余各文件的字节数和 SHA-256。

### 方法标识、种子和汇总口径

仓库标识与论文方法名的对应关系为 `full` → DieLineDiff、`b2` → B2、`b2_post` → B2-post、`b2_regional` → B2-regional、`b2_regional_m` → B2-regional-M、`b3` → SyncMVD、`b4` → Paint3D、`a1`–`a13` → A1–A13。事后扫描保留原配置标识，以便追溯。每份简报记录产品和地域风格、主色的 RGB 十六进制值、中文产品展示名、各面提示词，以及指示设计是否连续的布尔标记。

Step 2 逐条记录有 4,940 行盒×种子×处理版本观测，其中留出测试集 4,800 行、开发集 60 行、压力测试 80 行。对应盒级表有 1,700 行。在每个数据划分、方法、盒和处理版本内，数值指标取各归档种子的算术均值。留出测试集和开发集使用种子 42、1234、2026，压力测试使用种子 7777。某指标若有种子分数留空，则该指标的盒级汇总也留空。Phase 0 基线保留原有测量结构。冻结的 Step 2 盲评拼图占位字段为空。

Step 2 中，两个处理版本所附的补充纹理与折线字段取自同一批归档图集测量。原始图集、指标文件和运行记录的哈希值用于定位其来源，各折线侧记录标识对应的 `preflight` PNG。

DieLineDiff 的配置固定并完成评测后，我们在八份留出测试简报（E01-011、E01-017、E01-020、E01-022、E01-023、E01-024、E01-032、E01-043）上进行了事后敏感性扫描，使用种子 42。扫描中的设置均未采用。`preflight` 质量 CSV 保留原独立运行的划分标签 `test`。`route-b2-screen.csv` 的折线记录使用原始 RGB，给出近折痕带、参考带和内部带的均方根（RMS）。两个带的 RMS 之比取平方，即为相应的能量比。

留出测试集与压力测试的双侧折痕测量均基于 `preflight` 图。近折痕能量 $E$ 与参考能量 $R$ 分别是 0–3 mm 和 9–12 mm 带内沿折线方向的 RGB 均方差分。单个折线侧的 $d=|\ln(E/R)|$，近折痕模糊的判据为 $E/R<0.5$。每盒每种子的汇总以 10 个原生折线侧为基础，有定义的折线侧等权，有定义的种子级汇总也在同一盒内等权。若参与平均的 $d$ 为正无穷，则所得均值也为正无穷。状态列用于区分留空值代表未定义还是正无穷。其余空值表示未记录、未定义或不适用于该行。

标为 `proportion` 的比率采用 0–1，标为 `percent` 的字段采用 0–100。双侧配对比较的 $p$ 值未经校正，供探索性分析使用。观测级汇总（O）直接合并盒×种子×折线侧观测。盒均值汇总（B）的比率列先对每个盒和折线侧求种子均值。B 口径的盒均模糊率先逐盒根据原始能量比判定模糊并求盒内比例，再对各盒的模糊率取均值。B 口径的阈值占比则使用对种子取均值后的能量比判定。

### 主要字段速查

- `cohort`、`method`、`brief_id`、`seed` 和 `variant` 标识 Step 2 的数据划分、方法、简报、随机种子与处理版本。`raw` 表示印前规范化前，`preflight` 表示统一印前规范化后。`brief_id` 对应简报 JSONL 的 `id`。
- `non_native_7_sdr` 是七条非原生接缝的平均接缝不连续比，单位为比值。`non_native_7_lpips` 是同七条接缝的平均跨缝感知距离，单位为分数。`bleed_fill_v2_pct` 是双准则出血填充率 M3，单位为百分比。`stripe_index` 是冻结的单侧折痕条带指数 `v1`，单位为比值。
- `near_energy` 与 `reference_energy` 分别对应 $E$ 与 $R$，单位为归一化 RGB 差分平方。`energy_ratio` 为 $E/R$，`d` 为其绝对自然对数。`energy_ratio_state` 与 `d_state` 取 `finite`（有限）、`positive_infinity`（正无穷）或 `undefined`（未定义）。`blurred` 是布尔值，空值代表未定义。
- `elapsed_seconds` 是逐盒实际运行时间，单位为 s。`peak_memory_mib` 是记录的峰值显存，单位为 MiB。

正文第 4.1.3 节的 LPIPS v0.1 使用 AlexNet 骨干网络。`flap_edge_pct` 统计插舌和防尘翼内的水平或垂直相邻像素对，仅计入两个像素标签相同的情况，报告 $L^*/100$ 绝对差超过 0.10 的像素对所占的百分比。
