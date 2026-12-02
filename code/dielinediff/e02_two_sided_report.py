"""Render the descriptive Task 36 tables and faceted fold boxplot."""

from collections import Counter, defaultdict
import math
from pathlib import Path
from statistics import fmean, median

from .e02_ring_k1_diagnostic import FOLDS, INFINITE, UNDEFINED


METHOD_NAMES = {
    "full": "Full (K3)",
    "b2": "B2",
    "b2_post": "B2-post",
    "b2_regional": "B2-regional",
    "b2_regional_m": "B2-regional-M",
    "b3": "SyncMVD",
    "b4": "Paint3D",
    "a1": "A1",
    "a3": "A3",
    "a10": "A10",
}
FOLD_ORDER = ("F-T", "B-Btm", "F-L", "F-R", "B-R")
PLOT_NAME = "two-sided-test-boxplot.png"


def _value(value, state):
    if state == INFINITE:
        return math.inf
    if state == UNDEFINED:
        return None
    return value


def _observed(values):
    return [value for value in values if value is not None]


def _mean(values):
    values = _observed(values)
    return fmean(values) if values else None


def _percentile(ordered, probability):
    """Use the linear sample percentile, with an explicit infinite upper tail."""
    position = probability * (len(ordered) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return ordered[low]
    if math.isinf(ordered[high]):
        return ordered[high]
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def _summarize(values):
    ordered = sorted(_observed(values))
    if not ordered:
        return (None,) * 4
    return fmean(ordered), median(ordered), _percentile(ordered, 0.25), _percentile(ordered, 0.75)


def _number(value):
    if value is None:
        return "—"
    if math.isinf(value):
        return "∞"
    return f"{value:.4f}"


def _percent(value):
    return "—" if value is None else f"{value:.2%}"


def _table(headers, rows):
    return "\n".join([
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *("| " + " | ".join(map(str, row)) + " |" for row in rows),
    ])


def _box_table(boxes):
    cases = defaultdict(list)
    for box in boxes:
        cases[box["method"], box["brief_id"]].append(box)

    distances = defaultdict(list)
    blur_rates = defaultdict(list)
    for (method, _), box_seeds in cases.items():
        distances[method].append(_mean(_value(box["mean_d"], box["mean_d_state"]) for box in box_seeds))
        blur_rates[method].append(_mean(box["blurred_side_rate"] for box in box_seeds))

    rows = []
    for method, name in METHOD_NAMES.items():
        if method not in distances:
            continue
        distance = distances[method]
        blur = blur_rates[method]
        rows.append((
            name, len(distance), len(_observed(distance)), len(_observed(blur)),
            *map(_number, _summarize(distance)), *map(_percent, _summarize(blur)),
        ))
    return _table(
        ("方法", "盒数", "有定义 d", "有定义糊边率", "d 均值", "d 中位数", "d P25", "d P75",
         "糊边率均值", "糊边率中位数", "糊边率 P25", "糊边率 P75"),
        rows,
    )


def _group_sides(sides):
    groups = defaultdict(list)
    for row in sides:
        groups[row["method"], row["fold"], row["face"]].append(row)
    return groups


def _fold_table(groups):
    rows = []
    for method, name in METHOD_NAMES.items():
        cells = []
        for fold in FOLD_ORDER:
            side_medians = []
            for face, _ in FOLDS[fold]:
                sides = groups.get((method, fold, face), ())
                values = _observed(_value(row["energy_ratio"], row["energy_ratio_state"]) for row in sides)
                side_medians.append(_number(median(values)) if values else "—")
            cells.append(" / ".join(side_medians))
        if any(key[0] == method for key in groups):
            rows.append((name, *cells))
    headers = ("方法", *(f"{fold}（{FOLDS[fold][0][0]} / {FOLDS[fold][1][0]}）" for fold in FOLD_ORDER))
    return _table(headers, rows)


def _finite_log_ratios(sides):
    values = []
    omitted = Counter()
    for row in sides:
        near, reference = row["near_energy"], row["reference_energy"]
        if near > 0 and reference > 0:
            values.append(math.log(near) - math.log(reference))
        elif near == reference:
            omitted["undefined"] += 1
        elif near == 0:
            omitted["negative infinity"] += 1
        else:
            omitted["positive infinity"] += 1
    return values, omitted


def _plot(path, groups):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.patches import Patch

    methods = tuple(method for method in METHOD_NAMES if any(key[0] == method for key in groups))
    labels = [METHOD_NAMES[method] for method in methods]
    positions = range(len(methods))
    colors = ("#28738C", "#B95E28")
    figure, axes = plt.subplots(3, 2, sharey=True, figsize=(13.4, 10.6), layout="constrained")

    for axis, fold in zip(axes.flat, FOLD_ORDER):
        omitted = Counter()
        axis.axhline(0, color="#374151", linewidth=1, linestyle="--", zorder=0)
        for offset, color, (face, _) in zip((-0.17, 0.17), colors, FOLDS[fold], strict=True):
            distributions = []
            for method in methods:
                values, counts = _finite_log_ratios(groups.get((method, fold, face), ()))
                distributions.append(values)
                omitted.update(counts)
            axis.boxplot(
                distributions, positions=[position + offset for position in positions],
                widths=0.28, manage_ticks=False, patch_artist=True,
                boxprops={"facecolor": color, "edgecolor": color, "alpha": 0.7},
                medianprops={"color": "#17212A", "linewidth": 1.1},
                whiskerprops={"color": color}, capprops={"color": color},
                flierprops={"marker": ".", "markersize": 3, "markeredgecolor": color, "alpha": 0.38},
            )
        faces = " / ".join(face for face, _ in FOLDS[fold])
        axis.set_title(f"{fold} ({faces})", loc="left", fontweight="semibold")
        if omitted:
            kinds = {"negative infinity": "−∞", "positive infinity": "+∞", "undefined": "undefined"}
            omitted_label = ", ".join(f"{kinds[key]} {count}" for key, count in omitted.items())
            axis.set_title(f"Omitted: {omitted_label}", loc="right", fontsize=8)
        axis.set_xticks(list(positions), labels, rotation=28, ha="right")
        axis.set_xlim(-0.55, len(methods) - 0.45)
        axis.set_ylabel("log(E/R)")
        axis.grid(axis="y", alpha=0.16)

    legend_axis = axes.flat[-1]
    legend_axis.set_axis_off()
    legend_axis.legend(
        handles=[Patch(facecolor=color, alpha=0.7, label=label) for color, label in
                 zip(colors, ("First face in panel title", "Second face in panel title"), strict=True)],
        loc="upper left", bbox_to_anchor=(0.05, 0.72), frameon=False,
    )
    legend_axis.text(0.065, 0.36, "Dashed line: equal near-fold and reference energy",
                     transform=legend_axis.transAxes, color="#374151")
    figure.suptitle("Native-fold texture by method on the archived TEST set", fontsize=15, fontweight="semibold")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def write_report(sides, boxes, output):
    """Write the Markdown report and plot from separately archived measurements."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    side_scopes = defaultdict(list)
    box_scopes = defaultdict(list)
    for row in sides:
        side_scopes[row["scope"]].append(row)
    for row in boxes:
        box_scopes[row["scope"]].append(row)
    if not side_scopes["test"] or not box_scopes["test"]:
        raise ValueError("Task 36 report requires archived TEST measurements")

    test_groups = _group_sides(side_scopes["test"])
    stress_groups = _group_sides(side_scopes["stress"])
    stress_methods = {row["method"] for row in box_scopes["stress"]}
    missing_stress = "、".join(name for method, name in METHOD_NAMES.items() if method not in stress_methods)
    _plot(output / PLOT_NAME, test_groups)

    parts = [
        "# 任务 36 · TEST 双侧折线描述量",
        "本报告只作描述，沿用提交 `7b43b16` 冻结的定义与测量实现。Step 2 仍维持情形 3 的判定。"
        "数据来自已归档的 preflight 图像。"
        " [冻结定义](ring-k1-diagnostic-definition.md) · [Step 2 正式报告](STEP2.md)",
        "## TEST 盒级汇总",
        "E01-011 至 E01-050 × 种子 42、1234、2026。"
        "近折带 0–3 mm 与参考带 9–12 mm 的沿折方向能量分别记为 E 和 R。"
        "每盒对有定义折侧等权汇总，d 为 |log(E/R)| 的均值，糊边率为 E/R < 0.5 的侧占比。"
        "每盒先对有定义的种子结果等权取均值，再按方法汇总 40 盒。"
        "P25 与 P75 采用线性样本分位数。∞ 表示正无穷，— 表示未定义。",
        _box_table(box_scopes["test"]),
        "## TEST 逐折逐侧 E/R 中位数",
        "每格按列标题列出同一折线的两侧，分别在 120 个盒×种子观测中取有定义比值的中位数。"
        "零值与正无穷保留在汇总中。",
        _fold_table(test_groups),
        "## TEST 原生折线箱线图",
        "每小图对应一条折线，每个方法的两个箱体对应标题中依次列出的两个面。"
        "纵轴使用自然对数，虚线表示近折带与参考带纹理能量相等。"
        "箱线图显示有限值。面板右上角标出未画入的非有限观测数量。",
        f"![按原生折线分面的双侧 log(E/R) 箱线图]({PLOT_NAME})",
        "## 压力测试",
        "S2-001 至 S2-010 × 种子 7777。以下表格汇总已归档方法，计算口径与 TEST 相同。"
        + (f"{missing_stress} 没有该轮压力测试归档。" if missing_stress else ""),
        _box_table(box_scopes["stress"]),
        _fold_table(stress_groups),
        "逐侧能量、状态与来源标识见 [two-sided-test.csv](two-sided-test.csv)。",
    ]
    (output / "TWO-SIDED-TEST.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
