"""Derive the Task 52 paper evidence from the three committed E02 CSVs."""

import csv
from collections import Counter, defaultdict
from itertools import product
from math import ceil, floor, inf, isfinite, isinf, log
from pathlib import Path
from statistics import fmean, median, quantiles

import numpy as np

from .analysis import step2_stats as frozen_stats


METHODS = ("full", "b2", "b2_post", "b2_regional", "b2_regional_m", "b3", "b4", "a1", "a3", "a10")
FOLD_FACES = {
    "F-L": ("F", "L"),
    "F-R": ("F", "R"),
    "B-R": ("B", "R"),
    "F-T": ("F", "T"),
    "B-Btm": ("B", "Btm"),
}
FOLD_SIDES = tuple((fold, face) for fold, faces in FOLD_FACES.items() for face in faces)
CAP_SIDES = (("F-T", "T"), ("B-Btm", "Btm"))
RING_SIDES = tuple(side for side in FOLD_SIDES if side not in CAP_SIDES)
TEST_CASES = tuple(product(frozen_stats.BRIEFS, frozen_stats.SEEDS))


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _ratio(row):
    state = row["energy_ratio_state"]
    if state == "undefined":
        return None
    if state == "positive_infinity":
        return inf
    if state == "finite":
        value = float(row["energy_ratio"])
        if isfinite(value) and value >= 0:
            return value
    raise ValueError(f"Invalid archived E/R: {state}, {row['energy_ratio']}")


def _test_index(rows):
    expected = {(*case, *side) for case in TEST_CASES for side in FOLD_SIDES}
    index = {method: {} for method in METHODS}
    for row in rows:
        if row["scope"] != "test":
            continue
        method = row["method"]
        key = (row["brief_id"], int(row["seed"]), row["fold"], row["face"])
        if method not in index or key not in expected or key in index[method]:
            raise ValueError(f"Unexpected or repeated Task 36 TEST observation: {method}/{key}")
        ratio = _ratio(row)
        if row["blurred"] != (str(ratio < 0.5) if ratio is not None else ""):
            raise ValueError(f"Archived blur flag disagrees with E/R: {method}/{key}")
        index[method][key] = row
    for method, sides in index.items():
        if missing := expected - sides.keys():
            raise ValueError(f"Missing Task 36 TEST observation: {method}/{min(missing)}")
    return index


def _percentile(ordered, probability):
    """Use linear sample quantiles with the archived extended-real convention."""
    if not ordered:
        return None
    location = probability * (len(ordered) - 1)
    low, high = floor(location), ceil(location)
    if isinf(ordered[high]):
        return inf
    return ordered[low] + (ordered[high] - ordered[low]) * (location - low)


def _ratio_summary(values, prefix):
    ordered = sorted(values)
    return {
        f"{prefix}_n_defined": len(ordered),
        f"{prefix}_e_over_r_median": _percentile(ordered, 0.5),
        f"{prefix}_e_over_r_p10": _percentile(ordered, 0.10),
        f"{prefix}_e_over_r_p90": _percentile(ordered, 0.90),
    }


def _below_threshold_share(values):
    return fmean(value < 0.5 for value in values) if values else None


def _summarize_ratios(ratios, selected):
    observations, box_side_means, box_blur = [], [], []
    for brief in frozen_stats.BRIEFS:
        box = []
        for side in selected:
            seeds = [ratios[(brief, seed, *side)] for seed in frozen_stats.SEEDS]
            defined = [value for value in seeds if value is not None]
            if defined:
                box_side_means.append(fmean(defined))
                box.extend(defined)
        if box:
            observations.extend(box)
            box_blur.append(_below_threshold_share(box))
    return {
        **_ratio_summary(observations, "o_box_seed_side"),
        "o_box_seed_side_blur_rate": _below_threshold_share(observations),
        **_ratio_summary(box_side_means, "b_box_side_seed_mean"),
        "b_box_mean_blur_rate": fmean(box_blur) if box_blur else None,
        "b_seed_mean_ratio_below_0_5_share": _below_threshold_share(box_side_means),
    }


def two_sided_summary(indexed):
    groups = [
        ("ring_8", "", "", RING_SIDES),
        ("cap_2", "", "", CAP_SIDES),
        ("all_10", "", "", FOLD_SIDES),
        *(("fold_side", fold, face, ((fold, face),)) for fold, face in FOLD_SIDES),
    ]
    rows = []
    for method, sides in indexed.items():
        ratios = {key: _ratio(row) for key, row in sides.items()}
        for group, fold, face, selected in groups:
            rows.append({"scope": "test", "method": method, "group": group, "fold": fold, "face": face,
                         **_summarize_ratios(ratios, selected)})
    return rows


def _paired_box_values(sides):
    grouped = defaultdict(list)
    for (brief, seed, _fold, _face), row in sides.items():
        grouped[brief, seed].append(row)
    values = []
    for brief in frozen_stats.BRIEFS:
        seed_distances, seed_blur_rates = [], []
        for seed in frozen_stats.SEEDS:
            rows = grouped[brief, seed]
            if len(rows) != 10:
                raise ValueError(f"Expected ten fold-side measurements for {brief}/{seed}")
            distances, flags = [], []
            for row in rows:
                state, flag = row["d_state"], row["blurred"]
                if state == "finite":
                    distance = float(row["d"])
                    if not isfinite(distance) or distance < 0:
                        raise ValueError(f"Invalid finite d for {brief}/{seed}")
                    distances.append(distance)
                elif state == "positive_infinity":
                    distances.append(inf)
                elif state != "undefined":
                    raise ValueError(f"Unknown d state for {brief}/{seed}: {state}")
                if flag in ("True", "False"):
                    flags.append(flag == "True")
                elif flag != "":
                    raise ValueError(f"Unknown blur flag for {brief}/{seed}: {flag}")
            if distances:
                seed_distances.append(fmean(distances))
            if flags:
                seed_blur_rates.append(fmean(flags))
        if not seed_distances or not seed_blur_rates or any(not isfinite(d) for d in seed_distances):
            raise ValueError(f"Exploratory pairing requires finite box-level d and blur rate for {brief}")
        values.append((fmean(seed_distances), fmean(seed_blur_rates)))
    return np.asarray(values, dtype=np.float64)


def paired_comparisons(indexed):
    """Compare the frozen box means using the same independent paired boxes for both metrics."""
    k3 = _paired_box_values(indexed["full"])
    rows = []
    for method in METHODS:
        if method == "full":
            continue
        reference = _paired_box_values(indexed[method])
        for column, metric in enumerate(("d", "blur_rate")):
            differences = k3[:, column] - reference[:, column]
            intervals = frozen_stats.bca_intervals(differences)
            counts = frozen_stats._counts(differences, "less")
            rows.append({
                "analysis": "exploratory, not pre-specified",
                "metric": metric,
                "method": "full",
                "reference": method,
                "n_boxes": len(differences),
                "k3_mean": float(k3[:, column].mean()),
                "reference_mean": float(reference[:, column].mean()),
                "mean_difference": float(differences.mean()),
                "hodges_lehmann": frozen_stats.hodges_lehmann(differences),
                **{f"{label}_bca_95_{field}": value
                   for label, bounds in intervals.items() for field, value in bounds.items()},
                "wilcoxon_p_two_sided_unadjusted": frozen_stats.wilcoxon_signed_rank(differences)["p"],
                "wins": counts["win"],
                "ties": counts["tie"],
                "losses": counts["loss"],
            })
    return rows


B2_CONFIGS = (
    "zero",
    "L1_c50_p30", "L1_r35_75_p40", "L1_r35_100_p50",
    "L3_c50_e25", "L3_c50_e35", "L3_r75_e25", "L3_r75_e50", "L1_r75_vonly",
    "L2_only_e50",
)
B2_BRIEFS = ("E01-011", "E01-017", "E01-020", "E01-022", "E01-023", "E01-024", "E01-032", "E01-043")


def _b2_index(rows, fields, expected, source):
    indexed = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key not in expected or key in indexed:
            raise ValueError(f"{source}: unexpected or duplicate Task 49 observation {key}")
        indexed[key] = row
    if missing := expected - indexed.keys():
        raise ValueError(f"{source}: {len(missing)} Task 49 observations missing, including {min(missing)}")
    return indexed


def band_decomposition(screen_rows, quality_rows):
    """Summarize frozen Task 49 scores and paired changes in the eight ring sides."""
    boxes = tuple(product(B2_BRIEFS, ("42",)))
    ring = tuple((*case, *side) for case in boxes for side in RING_SIDES)
    folds = _b2_index(
        (row for row in screen_rows if row["kind"] == "fold" and row["config"] != "c1a"),
        ("config", "brief_id", "seed", "fold", "face"),
        {(config, *slot) for config in B2_CONFIGS for slot in ring},
        "route-b2-screen.csv",
    )
    quality = _b2_index(
        (row for row in quality_rows if (row["cohort"], row["variant"]) == ("test", "preflight")),
        ("method", "brief_id", "seed"),
        {(config, *case) for config in B2_CONFIGS for case in boxes},
        "route-b2-screen-quality.csv",
    )
    rms = {
        key: (float(row["E_rms"]), float(row["R_rms"])) for key, row in folds.items()
    }
    if any(not isfinite(value) or value <= 0 for values in rms.values() for value in values):
        raise ValueError("Task 49 band decomposition requires positive finite archived band RMS values")
    scores = {
        key: (float(row["stripe_index"]), float(row["m4_repeat_score"])) for key, row in quality.items()
    }
    if any(not isfinite(value) for values in scores.values() for value in values):
        raise ValueError("Task 49 has a non-finite archived v1 or M4 score")
    output = []
    for config in B2_CONFIGS:
        ratios = [(rms[config, *slot][0] / rms[config, *slot][1]) ** 2 for slot in ring]
        deciles = quantiles(ratios, n=10, method="inclusive")
        changes = {}
        for band_index, band in enumerate(("e", "r")):
            paired = [rms[config, *slot][band_index] / rms["zero", *slot][band_index] for slot in ring]
            for scale, exponent in (("rms", 1), ("energy", 2)):
                deltas = [ratio ** exponent - 1 for ratio in paired]
                changes[f"delta_{band}_{scale}_median"] = median(deltas)
                changes[f"delta_{band}_{scale}_mean"] = fmean(deltas)
        v1, m4 = zip(*(scores[config, *case] for case in boxes), strict=True)
        output.append({
            "configuration": config,
            "analysis": "descriptive",
            "seed": 42,
            "n_boxes": len(boxes),
            "n_ring_side_observations": len(ring),
            "v1_mean": fmean(v1),
            "energy_ratio_median": median(ratios),
            "energy_ratio_p10": deciles[0],
            "energy_ratio_p90": deciles[-1],
            "mean_abs_log_energy_ratio": fmean(abs(log(ratio)) for ratio in ratios),
            **changes,
            "m4_mean": fmean(m4),
            "delta_m4_mean": fmean(scores[config, *case][1] - scores["zero", *case][1] for case in boxes),
        })
    return output


def fold_dominance(indexed):
    """Attribute the frozen per-atlas v1 maximum to a fold when unique."""
    rows = []
    for method in ("full", "b2_regional_m"):
        sides = indexed[method]
        wins = Counter()
        fold_values = defaultdict(list)
        maxima = []
        for case in TEST_CASES:
            scores = {}
            for fold, faces in FOLD_FACES.items():
                values = [float(sides[(*case, fold, face)]["frozen_v1_side"]) for face in faces]
                if not all(isfinite(value) and value >= 1 for value in values):
                    raise ValueError(f"Invalid archived v1 side values: {method}/{case}/{fold}")
                score = fmean(values)
                fold_values[fold].append(score)
                scores[fold] = score
            best = max(scores.values())
            maxima.append(best)
            top = [fold for fold, score in scores.items() if score == best]
            wins[top[0] if len(top) == 1 else "tied_max"] += 1
        br_stats = {}
        for face in FOLD_FACES["B-R"]:
            values = [_ratio(sides[(*case, "B-R", face)]) for case in TEST_CASES]
            ordered = sorted(value for value in values if value is not None)
            br_stats[f"o_{face.lower()}_e_over_r_median"] = _percentile(ordered, 0.50)
            br_stats[f"o_{face.lower()}_e_over_r_p90"] = _percentile(ordered, 0.90)
        for fold in (*FOLD_FACES, "tied_max"):
            rows.append({
                "scope": "test",
                "method": method,
                "fold": fold,
                "n_box_seeds": len(TEST_CASES),
                "mean_box_v1": fmean(maxima),
                "mean_fold_v1": fmean(fold_values[fold]) if fold in FOLD_FACES else None,
                "max_count": wins[fold],
                "max_share": wins[fold] / len(TEST_CASES),
                **{key: value if fold == "B-R" else None for key, value in br_stats.items()},
            })
    return rows


def _readme(summary, paired, bands, dominance):
    ring = {row["method"]: row for row in summary if row["group"] == "ring_8"}
    k3_ring, matched_ring = ring["full"], ring["b2_regional_m"]
    distance = {row["reference"]: row for row in paired if row["metric"] == "d"}
    d = distance["b2_regional_m"]
    dom = {row["method"]: row for row in dominance if row["fold"] == "B-R"}
    k3_br, matched_br = dom["full"], dom["b2_regional_m"]
    zero, *guided, endpoint = bands

    def value_range(field, spec="0.4f"):
        values = [row[field] for row in guided]
        return f"{min(values):{spec}}–{max(values):{spec}}"

    return f"""# 论文派生数字

K3 环带 E/R 中位数在 O、B 两种口径下分别为 **{k3_ring['o_box_seed_side_e_over_r_median']:.4f}** 和 **{k3_ring['b_box_side_seed_mean_e_over_r_median']:.4f}**，B2-regional-M 分别为 {matched_ring['o_box_seed_side_e_over_r_median']:.4f} 和 {matched_ring['b_box_side_seed_mean_e_over_r_median']:.4f}。K3 的全 10 侧盒均 d 为 **{d['k3_mean']:.4f}**，低于本表六个基线。A1 和 A10 分别为 {distance['a1']['reference_mean']:.4f} 和 {distance['a10']['reference_mean']:.4f}。K3 的 B–R 折两侧 E/R 中位数为 **{k3_br['o_b_e_over_r_median']:.4f} / {k3_br['o_r_e_over_r_median']:.4f}**，该折在 **{k3_br['max_count']}/{k3_br['n_box_seeds']}** 个盒×种子中单独取得 v1 最大值，是五折中占比最高的一折。任务 49 的八个全程引导配置将八盒 v1 均值从 **{zero['v1_mean']:.4f}** 降至 **{value_range('v1_mean')}**，同时环带 E/R 中位数从 {zero['energy_ratio_median']:.4f} 降至 {value_range('energy_ratio_median')}，双侧 d 从 {zero['mean_abs_log_energy_ratio']:.4f} 升至 {value_range('mean_abs_log_energy_ratio')}。

## two-sided-summary.csv

来自任务 36 的 TEST preflight 折侧数据，E01-011 至 E01-050 各三个种子，方法为 K3（`full`）、六个基线和 A1、A3、A10。近折带 E 为 0–3 mm，参考带 R 为 9–12 mm，能量均为沿折方向的一阶差分均方。E/R 使用归档的双侧描述量。 [数据表](two-sided-summary.csv) · [来源 CSV](../two-sided-test.csv) · [冻结定义](../ring-k1-diagnostic-definition.md)

- `group` 为环带 8 侧、盖面 2 侧、全部 10 侧或单一折侧。盖面组为 F–T 的 T 侧及 B–Btm 的 Btm 侧。单侧行由 `fold` 和 `face` 标识。
- `o_box_seed_side_*` 使用各盒×种子×折侧的归档 E/R。 `b_box_side_seed_mean_*` 在每盒每侧先对三个种子的 E/R 取算术均值。两者分别报告有定义的观测数和线性分位数 P10、中位数、P90。以 K3 环带为例，O 为 {k3_ring['o_box_seed_side_n_defined']} 条，B 为 {k3_ring['b_box_side_seed_mean_n_defined']} 条。空值对应无定义，`inf` 对应正无穷。
- `o_box_seed_side_blur_rate` 为 O 口径归档折侧 E/R 严格小于 0.5 的比例。 `b_box_mean_blur_rate` 按相同逐种子阈值先得每盒糊边率，再在盒间等权平均，沿用 ROUTE-B2 表 2。 `b_seed_mean_ratio_below_0_5_share` 单列 B 口径三种子均值低于 0.5 的盒侧比例。K3 环带前两列为 {k3_ring['o_box_seed_side_blur_rate']:.4%}，最后一列为 {k3_ring['b_seed_mean_ratio_below_0_5_share']:.2%}。 [原盒级口径](../ROUTE-B2.md#表-2--双侧-er-护栏)

## two-sided-paired.csv

**exploratory, not pre-specified**。来源同任务 36。单位为 40 个配对盒。每个盒×种子按 10 侧计算等权 d（自然对数绝对值）和糊边比例，再在盒内平均三个种子。 `metric` 取 `d` 或 `blur_rate`，`reference` 是相应基线或消融。 [数据表](two-sided-paired.csv) · [任务 36 汇总](../TWO-SIDED-TEST.md)

- `k3_mean`、`reference_mean` 分别为两组盒均值的平均。每盒差取 K3 减对照，负值表示该盒指标更低。 `mean_difference` 为配对差均值，`hodges_lehmann` 为配对差的 Walsh 平均数中位数。
- `mean_bca_95_*`、`hodges_lehmann_bca_95_*` 分别记录均值差和 Hodges–Lehmann 估计的 95% BCa 上下界与计算状态。复用冻结统计实现，在盒级做 10,000 次重采样。 `wilcoxon_p_two_sided_unadjusted` 为未作多重比较校正的双侧精确 Wilcoxon p 值。 `wins`、`ties`、`losses` 按冻结实现的 12 位小数差值判定，胜表示 K3 值更小。糊边率与差值均以 0 到 1 的比例为原始单位。 [冻结统计实现](../../../../code/dielinediff/analysis/step2_stats.py)
- 对 B2-regional-M，d 均值差为 {d['mean_difference']:.5f}，均值 BCa 区间为 [{d['mean_bca_95_low']:.5f}, {d['mean_bca_95_high']:.5f}]。Hodges–Lehmann 估计为 {d['hodges_lehmann']:.5f}，其 BCa 区间为 [{d['hodges_lehmann_bca_95_low']:.5f}, {d['hodges_lehmann_bca_95_high']:.5f}]，双侧 Wilcoxon p 为 {d['wilcoxon_p_two_sided_unadjusted']:.5f}。均值区间和秩检验针对不同统计量，保留各自口径。

## route-b2-band-decomposition.csv

只作描述。任务 49 的 8 盒均为种子 42。每种配置取 64 个对应环带侧，含零强度、八个全程引导配置和纯终点修正对照。 `v1_mean` 和 `m4_mean` 直接聚合质量表的 8 个 preflight 盒级分数，v1 覆盖全部五条原生折线。 `delta_m4_mean` 为相对零强度的盒级配对均值差。 [数据表](route-b2-band-decomposition.csv) · [原版折侧 CSV](../route-b2-screen.csv) · [preflight 质量 CSV](../route-b2-screen-quality.csv)

- `energy_ratio_*` 先在原整版图每侧计算能量比 `(E_rms / R_rms)^2`，再汇总 P10、中位数和 P90。 `mean_abs_log_energy_ratio` 为 64 侧 `abs(ln(E/R))` 的等权均值。
- `delta_e_*` 为近折带，`delta_r_*` 为参考带。按盒和折侧与零强度配对。RMS 变化为候选 RMS 除以零强度 RMS 后减 1，能量变化为上述 RMS 比的平方减 1。先算逐侧变化，再在 64 侧取均值和中位数。变化率列均用小数表示，正值表示增长。
- 八个全程引导配置的参考带 RMS 配对平均增长 {value_range('delta_r_rms_mean', '+.2%')}，近折带增长 {value_range('delta_e_rms_mean', '+.2%')}。对应能量增长分别为 {value_range('delta_r_energy_mean', '+.2%')} 和 {value_range('delta_e_energy_mean', '+.2%')}。纯终点修正对照的盒均 v1 为 {endpoint['v1_mean']:.4f}，环带 E/R 中位数为 {endpoint['energy_ratio_median']:.4f}。

## fold-dominance.csv

使用任务 36 TEST preflight 数据的 K3 和 B2-regional-M。B–R 行的 `o_b_e_over_r_*`、`o_r_e_over_r_*` 分别给出 B 侧与 R 侧各 120 条原始盒×种子 E/R 的中位数和 P90。B2-regional-M 的 B–R 两侧中位数为 {matched_br['o_b_e_over_r_median']:.4f} / {matched_br['o_r_e_over_r_median']:.4f}。 [数据表](fold-dominance.csv) · [来源 CSV](../two-sided-test.csv)

逐折 v1 是该折两侧归档 `frozen_v1_side` 的算术均值。侧值用冻结的 `1 + max(0, E − R) / (R + (3/255)^2)`。整盒 v1 取五折最大值。 `mean_fold_v1`、`mean_box_v1` 分别在 120 个盒×种子上平均这两个量。 `max_count` 统计每折单独成为最大值的次数，`max_share` 统一除以 120。若最大值并列，则该盒×种子归入 `tied_max` 一次，保留各折占比的共同分母。以上为描述性统计。 [原 v1 实现](../../../../code/dielinediff/stripe_diag.py)

## 复现

在仓库的 `code` 目录运行以下命令。Python 环境需具备仓库冻结统计使用的 NumPy 和 SciPy。脚本直接读取三份已提交的来源 CSV。

```bash
python -m dielinediff.paper_evidence
```
"""


def main():
    archive = Path(__file__).resolve().parents[2] / "docs" / "experiments" / "E02"
    indexed = _test_index(_read_csv(archive / "two-sided-test.csv"))
    summary = two_sided_summary(indexed)
    paired = paired_comparisons(indexed)
    bands = band_decomposition(_read_csv(archive / "route-b2-screen.csv"),
                               _read_csv(archive / "route-b2-screen-quality.csv"))
    dominance = fold_dominance(indexed)
    readme = _readme(summary, paired, bands, dominance)

    output = archive / "paper-evidence"
    output.mkdir(exist_ok=True)
    for name, rows in (
        ("two-sided-summary.csv", summary),
        ("two-sided-paired.csv", paired),
        ("route-b2-band-decomposition.csv", bands),
        ("fold-dominance.csv", dominance),
    ):
        _write_csv(output / name, rows)
    (output / "README.md").write_text(readme, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
