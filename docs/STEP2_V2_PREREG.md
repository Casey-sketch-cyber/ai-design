> **2026-12-07 作废**：任务 45 的 Step 0 未过，路线 B 结束，回到路线 A（见 `docs/DECISIONS.md`）。本草案不再执行，H2 不生成任何图像。保留作历史记录。

> **状态声明（预登记草案）**：本文件依据 `tasks/42-gemini-step2v2-prereg.md`、`docs/STEP2_PREREG_GEMINI.md` 及 `docs/ROUTE_B_DISCUSSION.md` 共识记录起草，用于规范路线 B 全新二次留出集 **`H2`** 的独立终评（Step 2 v2）。**`H2` 简报与分层表已于 2026-12-02 提前冻结（SHA-256 见下方）；待任务 41 锁定唯一主配置 `K4` 后，由 Codex 补填 `K4` 配置与代码哈希并提交为正式预登记，严禁在此之前生成任何 `H2` 图像。** 若任务 41 开发集阶梯止损，本草案自动作废，项目退回路线 A 并补做 `step2-blind-v1` 盲评。

# Step 2 v2 预登记方案：二次留出集 H2 终评统计、敏感性分析、消融与盲评协议

## 0. 冻结元数据登记表（生成首张 H2 图像前锁定）

| 冻结项 | 锁定内容 / 占位符 | 备注 |
| --- | --- | --- |
| **二次留出集简报** | `data/briefs/H2_briefs.jsonl`（`H2-001` 至 `H2-040`，共 40 条） | SHA-256（git blob / LF）：`fcad40ff114c77e71c28edc83c4198507e349285f32371d7d57d209417743df2`（已于 2026-12-02 冻结，此后不得修改） |
| **二次留出集分层表** | `data/briefs/H2_strata.csv`（严格 2×2×2 每格 5 条） | SHA-256（git blob / LF）：`1e6f777d44eb7ccf979330a54d0fc21f1baa16e758a1cbc0e0abd9c8405b1407`（已于 2026-12-02 冻结，此后不得修改） |
| **固定随机种子** | `[101, 202, 303]`（每方法 `40 × 3 = 120` 盒×种子） | 与历史全部种子 `42 / 1234 / 2026 / 7777 / 3030` 零重叠 |
| **主方法 `Full`** | **`K4`（由任务 41 确定）** | 胜出阶梯级别：`<待填>`；配置哈希 `config_sha256`：`<待填>`；实现提交 `git_commit`：`<待填>`；引导网格参数：`<待填>` |
| **冻结指标定义** | `code/configs/E02_metrics.yaml`（Step 0 冻结定义不改） | 主口径为 `preflight`；另同步核验原口径指标 |
| **双侧折线描述量定义** | `code/dielinediff/e02_ring_k1_diagnostic.py`（提交 `7b43b16`） | 仅作预登记次终点与防作弊描述，不改动定义 |
| **盒型与物理规格** | 标准 RTE 折叠盒 `70 × 45 × 160 mm`，`3 mm` 出血，`4 px/mm` 物理网格 | 与 Step 2 v1（`E01`）完全一致 |
| **硬件实用性硬约束** | RTX 3090（24 GB）逐盒 `≤ 60 s`、峰值显存 `≤ 20 GiB` | 沿用预登记第 5 条硬关口 |

---

## 一、数据集结构、分析单位与零泄漏纪律

### 1.1 二次留出集 `H2` 的 2×2×2 平衡结构

`H2` 为完全独立于 `E01`（现降为开发集）与 `S2_stress` 的全新 40 条乡村农产品包装设计简报，10 个品类、10 种印刷色域内 sRGB 主色、40 种地域风格与 10 个中文商品名与历史集合零重复：

- **正交 2×2×2 均衡分层（8 个单元 × 每单元严格 5 条 = 40 条）**：
  1. **跨面连续性**：`continuous = True`（20 条）vs `False`（20 条）；
  2. **题材域**：`natural` 自然生态/农作（20 条）vs `geometric_craft` 几何/工艺/建筑/现代扁平（20 条），其中恰好 **8 条**显式含 `border / grid / patchwork / framed / checkerboard` 类负向冲突词（`H2-011, 012, 016, 017, 031, 032, 036, 037`，均匀分布于 4 个 `(continuous, density)` 子格各 2 条）；
  3. **构图密度**：`full_bleed_dense` 全幅丰富构图（20 条）vs **`sparse_gradient` 含留白或疏密渐变构图（20 条，专门检验 `v1` 最易判高的真实设计需求）**。
- **聚类结构说明**：与 `E01` 相同，`H2` 由 **10 个品类 × 每品类 4 种风格变体** 构成（每品类覆盖正交组合），同一品类内的 4 盒共享产品主体对象与 `main_color`，因此盒与盒之间并非完全独立——本预登记在第 3.2 节专门设置**按品类聚类的 bootstrap 敏感性分析**以显式处理类内相关。

### 1.2 实验单位与留出隔离纪律

- **主分析单位为简报盒（`N = 40`）**：每条简报在 3 个冻结种子 `[101, 202, 303]` 下各生成一次，先按盒跨 3 种子求算术均值 $\bar{y}_{i,m} = \frac{1}{3}\sum_{s \in \{101,202,303\}} y_{i,s,m}$，再构建 40 个盒级配对差值 $d_i = \bar{y}_{i,\text{K4}} - \bar{y}_{i,\text{Base}}$，严禁将 120 盒×种子当作独立样本伪重复（Cameron, Gelbach & Miller, 2008）。
- **零事后返修纪律**：`H2` 为一次性终评留出集（Dwork et al., *Science*, 2015；Nosek et al., *PNAS*, 2018）。自 `K4` 配置哈希提交并生成首张 `H2` 图像起，严禁修改提示词、掩码几何、引导强度、负向词去重规则或任何指标/检验口径。

---

## 二、比较对象、预登记主终点与成功声明规则

### 2.1 对比对象分组

- **主对比表（3 个主基线，纳入主终点族与统一 Holm 校正）**：
  1. **`B2-regional`**：平面刀版 ControlNet + 原版分面区域提示词；
  2. **`B2-post`**：平面刀版 ControlNet + 统一印前硬复位（不带区域提示词）；
  3. **`B2-regional-M`**：平面刀版 ControlNet + 与主方法逐字匹配的分面提示词（同任务 30 设立原则，严格隔离“仅差拓扑与环带架构”的公平对照；其精确提示词版本须在 Codex 填 `K4` 哈希时同步锁定并记入校验摘要，不得事后更换）。
- **辅助跨范式对照表（独立报告与独立 Holm 校正，不混入主终点族）**：
  - **`SyncMVD`**（3D 多视图同步扩散）、**`Paint3D`**（3D 粗到精纹理生成），以及原始 **`B2`**（同时作为 `CLIPScore` 非劣护栏参照之一）。

### 2.2 主终点族与多重比较校正（严格沿用 `STEP2_PREREG_GEMINI.md` 第 2.2 节）

所有主终点均采用冻结的 `preflight` 主口径（指标代码与公式零改动）：

| 终点层级 | 冻结指标（`preflight` 主口径） | 对比基线 | 检验方向与判定标准 | 校正家族与规模 |
| --- | --- | --- | --- | --- |
| **主优效族（Primary Superiority）** | ① 七缝 `non_native_7_sdr`（同步核验原口径 `seam_sdr`） | `B2-regional`、`B2-post`、`B2-regional-M` | **单侧优效（越低越好）** | **主优效族 $m = 9$**（3 项物理指标 × 3 主基线），Holm-Bonferroni 控制 FWER $\alpha = 0.05$ |
| | ② 七缝 `non_native_7_lpips`（同步核验原口径 `seam_lpips`） | `B2-regional`、`B2-post`、`B2-regional-M` | **单侧优效（越低越好）** | |
| | ③ 双准则出血 `bleed_fill_v2_pct`（M3；同步核验原 `bleed_fill_pct`） | `B2-regional`、`B2-post`、`B2-regional-M` | **单侧优效（越高越好）** | |
| **条带非劣主终点（Primary NI）** | ④ 折边条带指数 `stripe_index` (`v1`) | `B2-regional`、`B2-post`、`B2-regional-M` | **非劣硬门槛：盒均均值与 95% BCa 聚类 bootstrap CI 上界均 $\le 1.2 \times \min(\text{3 主基线盒均均值})$**；并列报告对 3 主基线的双侧配对检验（独立 Holm $m = 3$） | 固定 `1.2×` 最佳主基线非劣界（与 Step 2 v1 完全一致，不得放宽） |
| **质量护栏主终点（Primary Quality NI）** | ⑤ `CLIPScore` | `B2-regional`、`B2-post`、`B2` | **单侧非劣效（边界 $\delta = -0.05$）**：配对均值差的 95% BCa CI 下界 $> -0.05$ 即通过 | 独立非劣护栏族 $m = 3$，Holm $\alpha = 0.05$ |
| **工程实用性关口** | ⑥ RTX 3090 单盒耗时与峰值显存 | — | 逐盒均值与逐盒均满足 **`≤ 60 s`**、峰值显存 **`≤ 20 GiB`** | 预登记第 5 条硬关口 |

> **主终点成功声明规则（预登记，缺一不可）**：
> 论文宣称 `K4` 在二次留出集 `H2` 上全面通过 Step 2 v2 终评，须**同时满足**：
> 1. 主优效族中七缝 SDR、七缝 LPIPS、M3 出血对 `B2-regional`、`B2-post`、`B2-regional-M` 的全部 **9/9 项**校正后 $p_{\text{Holm}} < 0.05$，且原口径（`seam_sdr / seam_lpips / bleed_fill_pct`）9/9 项同向显著；
> 2. 冻结条带指数 `v1` 的盒均均值 **及** 盒级 95% BCa CI 上界均 **$\le 1.2 \times$ 最佳主基线盒均均值**；
> 3. `CLIPScore` 非劣护栏 **3/3 项**全部通过；
> 4. RTX 3090 单盒耗时 **`≤ 60 s`**、峰值显存 **`≤ 20 GiB`**。

---

## 三、统计推断、预登记次终点与敏感性分析

### 3.1 主假设检验、效应量与置信区间规范（沿用原第 2.3 节）

1. **配对 Wilcoxon 符号秩检验**（`N = 40` 盒级配对差值，不依赖正态假设；Wilcoxon, 1945；Demšar, 2006；Dror et al., 2018）；
2. **配对符号翻转置换检验（平行验证）**：$B = 10{,}000$ 次固定种子重抽样，采用精确无零公式 $p = (b + 1) / (B + 1)$（Phipson & Smyth, 2010）；
3. **效应量并报**：**Hodges-Lehmann 配对中位数偏移量**（保留物理单位；Hodges & Lehmann, 1963）、**秩双列相关 $r_{\text{rb}}$**，以及逐盒 **Win / Tie / Loss** 计数；
4. **盒级 BCa 聚类 Bootstrap 95% CI**：以简报盒为聚类单位重抽样 $B = 10{,}000$ 次（内层保留该盒全部 3 个种子；Efron, 1987；Cameron et al., 2008）；
5. **Holm-Bonferroni 逐步校正**（Holm, 1979）：各预登记家族独立控制 FWER $\le 0.05$，同时公开原始 $p$ 与 $p_{\text{Holm}}$。

### 3.2 敏感性分析 1：按品类聚类的 Bootstrap（Category-Clustered Bootstrap，$G = 10$）

鉴于 `H2` 由 **10 个农产品品类 × 每品类 4 种变体**构成，同品类下 4 条简报共享主体词与主色，可能存在正的类内相关性（ICC > 0），盒级 $N = 40$ 抽样可能略微低估真实标准误。本预登记强制增加以下品类聚类敏感性分析（与盒级主结果并列报告）：

- **整群重抽样协议**：外层对 $G = 10$ 个品类聚类有放回抽样 $B = 10{,}000$ 次（固定随机种子，Cameron, Gelbach & Miller, 2008），每次抽中某品类即完整保留其下全部 4 盒 × 3 种子（共 12 条观测），计算全部主终点差值及 `K4` 条带 `v1` 均值的 **Percentile 与 BCa 95% 置信区间**；
- **品类级精确检验与方差分解**：同步报告按品类聚合（$N = 10$）后的配对符号翻转精确置换检验（$2^{10} = 1{,}024$ 全部精确符号组合）及各主终点的品类内相关系数（ICC）与“品类间 / 盒间 / 种子间”三层方差占比；
- **解读原则**：若品类聚类 95% CI 与盒级 $N = 40$ 主结果方向一致且不跨越零点（或非劣界），则证明结论对同品类变体相关性高度稳健；若品类聚类导致某项 CI 明显展宽并触及临界线，须在论文“统计稳健性与局限性”中如实披露。

### 3.3 预登记次终点 1：双侧折线描述量（冻结提交 `7b43b16`）

严格按提交 `7b43b16` 的 `code/dielinediff/e02_ring_k1_diagnostic.py`（不得改动任何定义、阈值或聚合方式），在 `H2` 全 120 盒×种子上对主方法 `K4`、全部主/辅基线及全部消融计算：
- 每条原生折线（`F-T、B-Btm、F-L、F-R、B-R`）、每一侧（共 10 侧）的近折能量 $E$（`0–3 mm`）、参考能量 $R$（`9–12 mm`）、比值 $E/R$、对称对数距离 $d = |\log(E/R)|$ 与糊边标志（$E/R < 0.5$）；
- 报告环带 8 侧合并、全 10 侧合并以及逐折逐侧的 `P10 / P50 / P90` 与糊边率，并绘制按折线分面的 $\log(E/R)$ 箱线图（标出 `0` 线即跨折纹理均匀位置），公开核验 `K4` 是否在不发生近折衰减（区别于基线 `E/R < 1`）的前提下达成条带 `v1` 非劣。

### 3.4 预登记次终点 2：换带稳健性检查（对所有方法报告）

为排除方法对 `0–3 / 9–12 mm` 单一评测带过拟合的质疑，在 `H2` 全 120 盒×种子上对**所有主方法、主/辅基线及全部消融**额外计算以下 **3 组换带条带指数**（与主 `v1` 相同的单侧比值与盒级聚合公式，纯 CPU，仅作描述性报告，不改变主终点判定）：

1. **近移窄带**：`0–2 mm` vs `6–9 mm`；
2. **中移宽带**：`0–4 mm` vs `10–14 mm`；
3. **远移外带**：`0–3 mm` vs `12–15 mm`。

同步报告 `K4` 与最佳主基线在全部 4 组带（含原冻结带 `0–3 / 9–12 mm`）上的比值，证明环带几何均匀化的收益不依赖单一窗口位置。

### 3.5 预登记次终点 3：2×2×2 分层亚组与逐种子拆解

按冻结分层表 `data/briefs/H2_strata.csv` 预设报告以下全部亚组（每组均报告均值、中位数与 95% BCa CI，不作事后删盒）：
1. **构图密度层（重点预设压力亚组）**：`full_bleed_dense`（20 条）vs **`sparse_gradient`（含留白/疏密渐变构图，20 条，单列汇报）**；
2. **题材域层与冲突词子集**：`natural`（20 条）vs `geometric_craft`（20 条），并单列 **8 条冲突词子集**（`H2-011, 012, 016, 017, 031, 032, 036, 037`）与其余 32 条的对照，检验动态负向词去重规则在未见简报上的表现；
3. **跨面连续性层**：`continuous = True`（20 条）vs `False`（20 条）；
4. **完整 8 单元表（每单元 5 条）与 3 种子分层表（`101 / 202 / 303` 各 `N = 40`）**。

### 3.6 预登记次终点 4：次级审美、语义与印刷机制指标

- **审美与语义次终点族（独立 Holm 校正）**：`HPS v2`、`ImageReward`、`side_clip_score`（分别与 3 个主基线配对检验）；
- **细粒度机制与印刷合规指标**：`cap_6_delta_e00`、`cap_6_lpips`、`wrap_lb_delta_e00`、`cross_seam_edge_cont`（M2）、`m4_repeat_score`（M4）、`raw` 口径 `OOG%` 与往返 `ΔE00`、胶口禁墨覆盖率 `glue_ink_pct`、`d2_white_halo_pct`、耗时与显存。

### 3.7 预登记次终点 5：双域盲评协议（盖面贴片 + 原生折线窄带；Gemini 全量判读，Claude 抽检 10%）

在零人工被试（评价方案 A）约束下，完整沿用 `tasks/34-codex-step2-k3.md` 第 3 节、`docs/VISUAL_RUBRIC.md` 与 `docs/STEP2_BLIND_FOLDS.md` 的双域盲评规范，但评审安排按作者 2026-12-02 的决定修改如下（**不再使用 Qwen**）：

- **纳入盲评的方法（锁定后不增删）**：主方法 **`Full (K4)`**、3 个主基线 **`B2-regional`、`B2-regional-M`、`B2-post`**，以及 2 项与视觉伪影直接相关的关键消融（建议为 **`A19 w/o UniFold`** 检验环带折线视觉净收益、**`A10 w/o Cap J3`** 或 **`A14 w/o Prompt/B-Subregion`**，于 Codex 填 `K4` 哈希时最终写定）；
- **两个独立匿名包**（随机打乱、匿名 ID、映射表仅公开 SHA-256，发布为 Release `step2-v2-blind-v1`）：
  1. **盖面贴片包（`step2-v2-blind-caps.zip`）**：每盒顶盖 `T` 与底盖 `Btm` 原像素 PNG，严格按 `docs/VISUAL_RUBRIC.md` 及 4 张无标签锚定图（`docs/rubric-anchors/{P1,P2,N1,N2}.png`）判读 `collage / ghosting / mirror_repeat`；
  2. **原生折线窄带包（`step2-v2-blind-folds.zip`）**：严格按 `docs/STEP2_BLIND_FOLDS.md`（`step2-fold-rubric-v1`，折线水平居中、两侧各 15 mm、无刻度标签）判读 `visible_artifact`（可独立辨认的贴折亮暗窄带或硬拼痕，单纯纹理密度或色调渐变不计）。鉴于路线 B 同时改进水平与竖向环带折线，除 `F-T`、`B-Btm` 外，**将 `B-R` 竖折（旋转 90° 使折线水平居中）一并纳入原生折线盲评包**（若算力/评审体量允许，可在冻结时明确为全 3 种子或预先指定的代表性分层抽样，包生成后即封存不得改动）；
- **评审安排（作者决定）**：
  - **Gemini 全量判读**：所有匿名图像都由 Gemini 判读，作为**主标签**。结果以 JSON 回执提交到分支 `review/step2-v2-blind`。
  - **Claude 抽检 10%**：揭盲前，由 Codex 用固定抽样种子（`20261202`）从匿名 ID 中做**分层随机抽样**，按“包（盖面/折线）× 匿名批次”分层，各层抽 10%。抽样脚本、种子和抽中的 ID 清单先提交，再发布图包。Claude 只判读这些 ID，判读时看不到 Gemini 的结果，也看不到映射表。
  - Claude 与 Gemini 彼此隔离，判读完成后才能揭盲。
  - **不使用 Qwen**（作者判断其视觉判读能力不足）。
- **统计与一致性指标**：盖面与折线分开报告——各方法伪影率及 **Wilson 95% CI**、两两配对 **McNemar 精确检验**，并列报告 **Cohen's $\kappa$**、原始一致率 $P_o$、**Gwet's $AC_1$**（防范低患病率 $\kappa$ 悖论；Gwet, 2008；Landis & Koch, 1977；McHugh, 2012），以及两种口径：
  - **主口径**：全部样本用 Gemini 标签；
  - **抽检口径**：在 10% 重叠样本上，报告 Claude 与 Gemini 的一致率 P_o、Cohen's κ、Gwet's AC₁，以及按方法分列的两人标记率对比；同时报告“重叠样本上取并集”的保守标记率。
  - 若重叠样本上 κ < 0.40 或 AC₁ < 0.60，在论文中把盲评结论降级为“仅供参考”，并如实披露评审一致性不足；另针对 `K4` 的 `B_center` 背面安静信息区，在补充材料给出典型原像素展示。

---

## 四、预登记消融实验清单（按 `K4` 实际所含组件取舍）

所有消融均在 `H2-001..040 × [101, 202, 303]`（每组 120 盒×种子）上执行，完整复用与 `K4` 相同的随机状态与冻结指标。下表列出全部候选消融项；**待任务 41 锁定 `K4` 后，Codex 仅勾选执行 `K4` 实际包含组件的去除版（不含则标注“不适用、跳过”）**：

| 编号 | 消融名称 | 启用条件 | 去掉 / 改动什么 | 是否可复用 `K4` 环带缓存 | 预期主要影响的指标 |
| --- | --- | --- | --- | :---: | --- |
| **A1** | `w/o Circular Conv` | 必跑 | 环带 UNet/VAE 水平填充由 `circular` 退回 `zeros` | 否 | **`L–B` 绕接缝**（`wrap_lb_delta_e00 / sdr / lpips`）、七缝 SDR/LPIPS |
| **A3** | `w/o Regional Prompting` | 必跑 | 四侧面关闭区域交叉注意力掩码，共用全局正面提示词 | 否 | 背面 `B_center` 安静度、`side_clip_score`、`M4`、右尾离群分布 |
| **A10** | `w/o Cap J3 Uplift` | 必跑 | 关闭盖面阶段 `J3` 环内单向上托（$\gamma_{\text{cap}} = 0$） | **是**（仅重跑双盖） | 盖侧 `9–12 mm` 能量、`F-T / B-Btm` 盖侧 `v1`、盖/环能量比 |
| **A14** | `w/o Prompt Purif. & B-Subregion` | 若 `K4` 含 `C1a`（必含） | 恢复环带 `"centered graphic elements with clear margins"` 与单区 `B` 面原后缀 | 否 | **`F-T / B-Btm` 水平折线右尾离群**、`B-R`、`B` 面安静区功能完整性 |
| **A15** | `w/o Y-Reflect Padding` | 仅当 `K4` 含 `C1b` | 环带 Y 轴填充由 `reflect` 退回 `zeros` | 否 | `F-T / B-Btm` 环带侧 `v1`、原口径/M3 出血、盖侧 6 缝 |
| **A16** | `w/o Shared Early & Fold Feather` | 仅当 `K4` 含 `C2` | 去掉前 30% 步共享构图与 `F-L / F-R / B-R` `±6 mm` 软羽化（恢复全步硬切） | 否 | **`B-R` 等竖折右尾离群数**、`P90(E/R)`、跨折 `M2` |
| **A17** | `w/o Narrow-Face Interp.` | 仅当 `K4` 含 `C2-narrow` | 恢复窄面 `L / R` 独立区域上下文 | 否 | 窄面 `L / R` 的 `E/R` 分布与 `v1`、`side_clip_score` |
| **A18** | `w/o UniFold Peak-Shaving`（留 `C3v`） | 仅当 `K4` 含 `C3 / C4 / C5` | 关闭 `0–3 mm` 折痕带削峰支路，仅保留 `> 3 mm` 补低谷支路 | 否 | **核心原则修订消融**：验证削峰对消解 `E > I` 局部尖峰与压低 `v1` 均值的必要性 |
| **A19** | `w/o UniFold Full` | 仅当 `K4` 含 `C3 / C4 / C5` | 同时关闭 `UniFold` 补低谷与削峰（退回 `C2*` 或 `C1*`） | 否 | **折带离散度 $\sigma$**、双侧 `d = |log(E/R)|`、`P90(E/R)`、`v1` 均值与 CI 上界 |
| **A20** | `w/o RGB-Sensored Loop` | 仅当 `K4` 含 `C5` | 关闭 3 步只读 VAE 解码 RGB 传感闭环（退回纯潜空间 `C4`） | 否 | 潜空间→RGB 像素域 Oracle 兑现率差距、`v1` 均值/CI 与单盒耗时差 |

> 注：上述编码沿用 Step 2 v1（`A1–A13`），自 `A14` 起顺延，避免与 `E01` 阶段消融编号混淆；盖面侧 `A6–A9 / A11–A13` 已在 `E01`（120 盒×种子）完成充分验证，本轮在 `H2` 上不再重复消耗，论文中注明分工即可。

---

## 五、处置预案（绝对止损：不再建第三个留出集）

严守预登记透明度与留出集一次性使用原则（Dwork et al., 2015；Nosek et al., 2018；Lipton & Steinhardt, 2019），在 `H2` 终评结果产出后按以下三级预案执行：

1. **情形 A（全面通过）**：第 2.2 节全部 4 条主终点成功规则全部满足，且品类聚类 bootstrap 与换带稳健性检查方向一致 → 正式进入 **S2 多盒型泛化实验** 与论文定稿。
2. **情形 B（主终点通过，但个别预设亚组出现局部退化）**：若 `H2` 整体 `N = 40` 通过全部主终点，但预设的 `sparse_gradient` 20 条留白层、8 条冲突词子集或某一品类聚类在敏感性分析中出现局部退化 → 主表仍必须完整保留全部 `N = 40` 盒（**绝不剔除异常盒、不回改参数**），在论文“适用边界与误差分析”中如实剖析该亚组机理。
3. **情形 C（`H2` 终评未通过主终点）**：**立即停止方法开发，绝不构造第三个留出集**。将完整研究链条（`E01` 情形 3 → 机理归因与原则修订 → 开发集递增阶梯与跨相位种子 `3030` 验证 → `H2` 二次留出集独立终评、双侧描述量、换带稳健性与三方盲评）如实写入论文，客观界定免训练扩散模型在印刷约束折叠包装上的能力边界与失效机制。

---

## 六、正式执行前冻结检查表（由 Codex 在锁定 `K4` 后补填提交）

- [ ] 任务 41 全部硬护栏与未见开发种子 `3030` 跨相位验真通过，Claude 已正式批准锁定 **`K4`**。
- [ ] 已在本文件第 0 节填入 `K4` 胜出阶梯级别、`config_sha256`、`git_commit`、引导网格参数及 `B2-regional-M` 对应提示词哈希。
- [ ] 已在本文件第 4 节逐项勾选 `K4` 实际包含组件对应的消融（`A1, A3, A10` + `A14–A20` 中适用项）。
- [ ] 已确认 `data/briefs/H2_briefs.jsonl` 与 `data/briefs/H2_strata.csv` 的 git blob SHA-256 与 2026-12-02 冻结值逐字节一致。
- [ ] 本预登记正式版提交哈希严格早于任何 `H2` 图像的生成时间戳。

---

## 七、方法学参考文献（均已在 `literature/papers.csv` 核对官方摘要与 DOI）

1. Holm, S. (1979). *A simple sequentially rejective multiple test procedure*. *Scandinavian Journal of Statistics*.
2. Efron, B. (1987). *Better bootstrap confidence intervals*. *JASA*.
3. Hodges, J. L., & Lehmann, E. L. (1963). *Estimates of location based on rank tests*. *Annals of Mathematical Statistics*.
4. Demšar, J. (2006). *Statistical comparisons of classifiers over multiple data sets*. *JMLR*.
5. Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). *Bootstrap-based improvements for inference with clustered errors*. *Review of Economics and Statistics*.
6. Phipson, B., & Smyth, G. K. (2010). *Permutation P-values should never be zero*. *SAGMB*.
7. Dror, R., Baumer, G., Shlomov, S., & Reichart, R. (2018). *The hitchhiker's guide to testing statistical significance in natural language processing*. *ACL*.
8. Dwork, C., et al. (2015). *The reusable holdout: Preserving validity in adaptive data analysis*. *Science*.
9. Nosek, B. A., et al. (2018). *The preregistration revolution*. *PNAS*.
10. Lipton, Z. C., & Steinhardt, J. (2019). *Troubling Trends in Machine Learning Scholarship*. *ACM Queue*.
11. Landis, J. R., & Koch, G. G. (1977). *The measurement of observer agreement for categorical data*. *Biometrics*; Gwet, K. L. (2008). *Computing inter-rater reliability and its variance in the presence of high agreement*. *BJMSP*; McHugh, M. L. (2012). *Interrater reliability: the kappa statistic*. *Biochemia Medica*.
