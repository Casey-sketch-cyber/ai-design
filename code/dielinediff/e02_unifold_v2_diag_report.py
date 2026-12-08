"""Render the Task 46 paired UniFold v2 loss diagnosis."""

import os
from pathlib import Path

from .e02_ring_ladder_report import _format, _percent, _table


STAGES = {
    "a": "第 24 步引导后的洁净潜变量",
    "b": "最后一步去噪后的潜变量",
    "c": "最终 RGB，任务 45 口径",
    "d": "最终 RGB，匹配潜格尺度",
}
COMPARISONS = {
    "a_minus_b": "(a) → (b) 的下降",
    "b_minus_c": "(b) → (c) 的下降",
    "d_minus_c": "(d) 相对 (c) 的改善",
}
METHODS = {"c1a": "C1a", "c3v_v50": "C3v_v50"}
STAGE_SPANS = {
    "a_minus_b": "第 24 步引导后至去噪结束的 (a) → (b)",
    "b_minus_c": "最终潜变量至任务 45 RGB 口径的 (b) → (c)",
}


def _percentage_points(value):
    return _format(value * 100, 2) if value is not None else "—"


def _conclusion(paired, frequency):
    losses = {span: paired[key]["median"] for key, span in STAGE_SPANS.items()}
    if any(value is None for value in losses.values()):
        loss = "相邻阶段存在未定义配对，主要下降位置无法比较。"
    elif max(losses.values()) <= 0:
        loss = "两段的盒内配对差中位数均未显示兑现率下降。"
    elif len(set(losses.values())) == 1:
        loss = f"两段的盒内配对差中位数均下降 {_percentage_points(max(losses.values()))} 个百分点。"
    else:
        span = max(losses, key=losses.get)
        loss = f"五盒中，兑现率的配对下降主要出现在{span}，中位下降 {_percentage_points(losses[span])} 个百分点。"
    change = paired["d_minus_c"]["median"]
    if frequency["p_value"] is None:
        frequency_result = "可用配对不足，(d) 相对 (c) 的单侧检验没有结果。"
    else:
        direction = "检验支持 (d) 高于 (c)" if frequency["higher_at_0_05"] else "检验未支持 (d) 高于 (c)"
        frequency_result = (
            f"(d)−(c) 的配对中位差为 {_percentage_points(change)} 个百分点，"
            f"单侧精确 p = {_format(frequency['p_value'], 5)}，{direction}。"
        )
    return f"{loss}{frequency_result}"


def _distribution_rows(distributions, *, percent):
    display = _percent if percent else _percentage_points
    for name, values in distributions.items():
        yield name, values["n"], *(display(values[key]) for key in ("median", "mean", "min", "max"))


def _frequency_summary(frequency):
    sample = frequency["n"]
    p_value = _format(frequency["p_value"], 5)
    statistic = _percentage_points(frequency["statistic"])
    return (
        f"以每盒的 (d)−(c) 为配对差，统计量为配对差均值（{statistic} 个百分点）。"
        f"在零差假设下对 {sample} 个配对差全枚举符号翻转，单侧精确 p = {p_value}，"
        "方向事先设为 (d) 高于 (c)，判读水平为 0.05。结果只用于这五个固定诊断样本。"
    )


def _ratio_rows(rgb):
    for key, label in METHODS.items():
        for band in ("c", "d"):
            for metric_scope, scope in (("all", "全部折侧"), ("ring", "环带折侧")):
                values = rgb[key]["bands"][band][metric_scope]
                median = "∞" if values["median_state"] == "positive_infinity" else _format(values["median"])
                mean = "∞" if values["mean_state"] == "positive_infinity" else _format(values["mean"])
                yield (
                    label, f"({band})", scope, values["n"], median, mean,
                    values["n_undefined"], values["n_infinite"],
                )


def write_report(path, summary, *, replay_verified=None, replay_command=None):
    """Render controlled-stage summaries and the paired frequency comparison."""
    path = Path(path)
    if replay_command is None:
        replay_command = "bash code/scripts/run_E02_unifold_v2_diag.sh"
    stages, paired = summary["stages"], summary["paired"]
    rgb = summary["rgb"]
    replay = (
        f"共重放 {replay_verified} 个配对配置样本，最终潜变量、环带 RGB 和随机状态均复现对应归档。"
        "最终 RGB 评分使用已归档的整版图像。"
        if replay_verified is not None else "最终 RGB 评分使用已归档的整版图像。"
    )
    pixel_replay = summary.get("task45_rgb_replay")
    if pixel_replay is not None:
        replay += (
            f"(c) 逐盒复核了任务 45 的 {pixel_replay['cases']} 个结果，"
            f"最大绝对差为 {pixel_replay['max_abs_difference']:.2g}。"
        )
    stats_columns = ("位置", "有效盒数", "中位数", "均值", "最小", "最大")
    box_rows = (
        (box["brief_id"], box["seed"], *(_percent(box[key]) for key in STAGES),
         *(_percentage_points(box[key]) for key in COMPARISONS),
         _format(box["c1a_v1"]), _format(box["c3v_v50_v1"]))
        for box in summary["boxes"]
    )
    sections = [
        "# 任务 46 · UniFold v2 损失分解诊断",
        _conclusion(paired, summary["frequency_test"]),
        "诊断使用任务 45 Step 0 的 E01-011、E01-020、E01-023、E01-032、E01-043，种子 42。"
        "C1a 为同盒对照，C3v_v50 为补低谷强度 0.50、削峰强度 0 的任务 45 配置。"
        f"{replay}",
        "## 三个采样位置的补低谷兑现率",
        "每处用同一位置的 C1a 切向局部标准差分布确定中位数 I₀。"
        "在距原生折线超过 3 mm 的面内、排除 B 面安静区后，以 σ_C1a < 0.90·I₀ 固定低谷掩码。"
        "在各盒各面各方向内累计候选 σ 改善量和距 I₀ 的初始缺口，先分别在盒内求和，再相除。"
        "跨位置比较使用盒内配对差。",
        _table(stats_columns, _distribution_rows(
            {f"({key}) {label}": stages[key] for key, label in STAGES.items()}, percent=True,
        )),
        "(a) 用第 24 步实际写回的采样器预测恢复洁净潜变量。(b) 取最后一步去噪后的潜变量。"
        "(c) 使用 4 px/mm 物理 RGB 网格和任务 45 的 1、2 像素切向高通及局部窗口半径。"
        "(d) 在同一 RGB 网格上先用半径 6 像素（约一个潜格）的切向盒式低通，"
        "再用半径 6、12 像素的切向高通及局部窗口。",
        _table(("盒", "种子", "(a)", "(b)", "(c)", "(d)", "a−b（百分点）", "b−c（百分点）",
                "d−c（百分点）", "C1a v1", "C3v_v50 v1"), box_rows),
        _table(("配对比较", *stats_columns[1:]), _distribution_rows(
            {description: paired[key] for key, description in COMPARISONS.items()}, percent=False,
        )),
        _frequency_summary(summary["frequency_test"]),
        "每处的 C1a 掩码和初始缺口都按该位置重算。相邻位置的配对百分点差描述兑现率变化。"
        "(a)→(b) 同时包含后续去噪和最终潜变量的表征差异，"
        "(b)→(c) 包含 VAE 解码、整版合成、物理配准与测量尺度的综合影响。"
        "这些量无法拆成独立的能量损失份额。(d) 与 (c) 使用同一整版 RGB，"
        "两者的比较只涉及统计所选尺度及其对应低谷集合。",
        "## 条带 v1 与两种频段的 E/R",
        "条带 v1 使用未滤波 RGB 上冻结的原生折线算法。"
        "E/R 使用切向相邻差分的均方能量比，E 和 R 分别取近折 0–3 mm 与同侧 9–12 mm。"
        "(c) 直接使用 RGB 差分，(d) 对匹配频段的高通残差取差分，两个物理带的位置相同。",
        _table(("配置", *stats_columns[1:]), (
            (label, rgb[key]["v1"]["n"], *(_format(rgb[key]["v1"][stat]) for stat in ("median", "mean", "min", "max")))
            for key, label in METHODS.items()
        )),
        _table(("配置", "频段", "汇总范围", "有定义折侧数", "E/R 中位数", "E/R 均值", "未定义", "正无穷"),
               _ratio_rows(rgb)),
        "折侧逐条明细与各盒各方向的兑现率写入 CSV。「—」表示未定义。",
        "## 复现与数据",
        "在已有任务 41 和任务 45 归档的 AutoDL 数据盘环境中，从仓库根目录运行以下命令。",
        f"```bash\n{replay_command}\n```",
        "[逐盒与逐折侧数据](unifold-v2-diag.csv) · [任务 45 报告](UNIFOLD-V2.md)",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    temporary.replace(path)
