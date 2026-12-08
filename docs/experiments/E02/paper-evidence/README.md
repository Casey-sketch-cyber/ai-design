# 论文派生数字

K3 环带 E/R 中位数在 O、B 两种口径下分别为 **0.9921** 和 **1.0201**，B2-regional-M 分别为 0.7490 和 0.7902。K3 的全 10 侧盒均 d 为 **0.3618**，低于本表六个基线。A1 和 A10 分别为 0.3114 和 0.3482。K3 的 B–R 折两侧 E/R 中位数为 **1.0981 / 1.1370**，该折在 **41/120** 个盒×种子中单独取得 v1 最大值，是五折中占比最高的一折。任务 49 的八个全程引导配置将八盒 v1 均值从 **1.4736** 降至 **1.1209–1.2281**，同时环带 E/R 中位数从 0.9667 降至 0.7619–0.8531，双侧 d 从 0.2273 升至 0.2533–0.3393。

## two-sided-summary.csv

来自任务 36 的 TEST preflight 折侧数据，E01-011 至 E01-050 各三个种子，方法为 K3（`full`）、六个基线和 A1、A3、A10。近折带 E 为 0–3 mm，参考带 R 为 9–12 mm，能量均为沿折方向的一阶差分均方。E/R 使用归档的双侧描述量。 [数据表](two-sided-summary.csv) · [来源 CSV](../two-sided-test.csv) · [冻结定义](../ring-k1-diagnostic-definition.md)

- `group` 为环带 8 侧、盖面 2 侧、全部 10 侧或单一折侧。盖面组为 F–T 的 T 侧及 B–Btm 的 Btm 侧。单侧行由 `fold` 和 `face` 标识。
- `o_box_seed_side_*` 使用各盒×种子×折侧的归档 E/R。 `b_box_side_seed_mean_*` 在每盒每侧先对三个种子的 E/R 取算术均值。两者分别报告有定义的观测数和线性分位数 P10、中位数、P90。以 K3 环带为例，O 为 960 条，B 为 320 条。空值对应无定义，`inf` 对应正无穷。
- `o_box_seed_side_blur_rate` 为 O 口径归档折侧 E/R 严格小于 0.5 的比例。 `b_box_mean_blur_rate` 按相同逐种子阈值先得每盒糊边率，再在盒间等权平均，沿用 ROUTE-B2 表 2。 `b_seed_mean_ratio_below_0_5_share` 单列 B 口径三种子均值低于 0.5 的盒侧比例。K3 环带前两列为 4.2708%，最后一列为 1.25%。 [原盒级口径](../ROUTE-B2.md#表-2--双侧-er-护栏)

## two-sided-paired.csv

**exploratory, not pre-specified**。来源同任务 36。单位为 40 个配对盒。每个盒×种子按 10 侧计算等权 d（自然对数绝对值）和糊边比例，再在盒内平均三个种子。 `metric` 取 `d` 或 `blur_rate`，`reference` 是相应基线或消融。 [数据表](two-sided-paired.csv) · [任务 36 汇总](../TWO-SIDED-TEST.md)

- `k3_mean`、`reference_mean` 分别为两组盒均值的平均。每盒差取 K3 减对照，负值表示该盒指标更低。 `mean_difference` 为配对差均值，`hodges_lehmann` 为配对差的 Walsh 平均数中位数。
- `mean_bca_95_*`、`hodges_lehmann_bca_95_*` 分别记录均值差和 Hodges–Lehmann 估计的 95% BCa 上下界与计算状态。复用冻结统计实现，在盒级做 10,000 次重采样。 `wilcoxon_p_two_sided_unadjusted` 为未作多重比较校正的双侧精确 Wilcoxon p 值。 `wins`、`ties`、`losses` 按冻结实现的 12 位小数差值判定，胜表示 K3 值更小。糊边率与差值均以 0 到 1 的比例为原始单位。 [冻结统计实现](../../../../code/dielinediff/analysis/step2_stats.py)
- 对 B2-regional-M，d 均值差为 -0.05329，均值 BCa 区间为 [-0.10341, 0.00683]。Hodges–Lehmann 估计为 -0.07284，其 BCa 区间为 [-0.11824, -0.01339]，双侧 Wilcoxon p 为 0.02155。均值区间和秩检验针对不同统计量，保留各自口径。

## route-b2-band-decomposition.csv

只作描述。任务 49 的 8 盒均为种子 42。每种配置取 64 个对应环带侧，含零强度、八个全程引导配置和纯终点修正对照。 `v1_mean` 和 `m4_mean` 直接聚合质量表的 8 个 preflight 盒级分数，v1 覆盖全部五条原生折线。 `delta_m4_mean` 为相对零强度的盒级配对均值差。 [数据表](route-b2-band-decomposition.csv) · [原版折侧 CSV](../route-b2-screen.csv) · [preflight 质量 CSV](../route-b2-screen-quality.csv)

- `energy_ratio_*` 先在原整版图每侧计算能量比 `(E_rms / R_rms)^2`，再汇总 P10、中位数和 P90。 `mean_abs_log_energy_ratio` 为 64 侧 `abs(ln(E/R))` 的等权均值。
- `delta_e_*` 为近折带，`delta_r_*` 为参考带。按盒和折侧与零强度配对。RMS 变化为候选 RMS 除以零强度 RMS 后减 1，能量变化为上述 RMS 比的平方减 1。先算逐侧变化，再在 64 侧取均值和中位数。变化率列均用小数表示，正值表示增长。
- 八个全程引导配置的参考带 RMS 配对平均增长 +13.42%–+23.93%，近折带增长 +4.52%–+6.52%。对应能量增长分别为 +29.26%–+55.69% 和 +9.32%–+13.56%。纯终点修正对照的盒均 v1 为 1.3423，环带 E/R 中位数为 0.8830。

## fold-dominance.csv

使用任务 36 TEST preflight 数据的 K3 和 B2-regional-M。B–R 行的 `o_b_e_over_r_*`、`o_r_e_over_r_*` 分别给出 B 侧与 R 侧各 120 条原始盒×种子 E/R 的中位数和 P90。B2-regional-M 的 B–R 两侧中位数为 0.7116 / 0.7854。 [数据表](fold-dominance.csv) · [来源 CSV](../two-sided-test.csv)

逐折 v1 是该折两侧归档 `frozen_v1_side` 的算术均值。侧值用冻结的 `1 + max(0, E − R) / (R + (3/255)^2)`。整盒 v1 取五折最大值。 `mean_fold_v1`、`mean_box_v1` 分别在 120 个盒×种子上平均这两个量。 `max_count` 统计每折单独成为最大值的次数，`max_share` 统一除以 120。若最大值并列，则该盒×种子归入 `tied_max` 一次，保留各折占比的共同分母。以上为描述性统计。 [原 v1 实现](../../../../code/dielinediff/stripe_diag.py)

## 复现

在仓库的 `code` 目录运行以下命令。Python 环境需具备仓库冻结统计使用的 NumPy 和 SciPy。脚本直接读取三份已提交的来源 CSV。

```bash
python -m dielinediff.paper_evidence
```
