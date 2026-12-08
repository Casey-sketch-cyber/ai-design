"""Render the Task 49 evidence without rerunning generation or opening any new cases."""

import argparse
import os
from pathlib import Path
from statistics import fmean, median

from .e01 import read_json
from .e01b import file_hash
from .e02_ring_ladder_cap_monitor import cap_monitor
from .e02_ring_ladder_report import _band_table, _cap_table, _format, _guard_table, _main_table
from .e02_ring_ladder_report import _percent, _phase_table, _side_tables, _status, _table
from .e02_ring_ladder_stats import summarize_method
from .e02_route_b2 import REFERENCE_METHODS, TASK41_RUN, _read_csv
from .e02_route_b2_generation import ENDPOINT_CONTROL, RECIPES


CHECKS = {
    "0": "零强度一致性", "1": "配置输出区分", "2": "RGB 补低谷",
    "3": "RGB 削峰", "4": "FP16 有效改写", "5": "潜空间红线",
    "6": "折带 P10", "8": "M4 漂移",
}
QUALITY = ("m4_repeat_score", "image_reward", "hps_v2", "non_native_7_lpips")
EXTRAPOLATION = (
    (0.30, 0.219, 1.2875, 1.2537, 1.2503),
    (0.50, 0.365, 1.2650, 1.2088, 1.2031),
    (0.70, 0.511, 1.2472, 1.1683, 1.1602),
    (0.90, 0.657, 1.2342, 1.1318, 1.1214),
)


def _verified(directory, name):
    receipt = read_json(directory / name)
    if any(file_hash(directory / file) != digest for file, digest in receipt["data_sha256"].items()):
        raise ValueError(f"Cannot report unbound experiment data: {directory / name}")
    return receipt


def _screen_table(screen):
    survivors = screen["survivors"]
    rows = []
    for name, row in screen["configurations"].items():
        drift = row["quality_drift"]
        failures = "、".join(CHECKS[key] for key in row["pruned_by"])
        outcome = ("对照" if name in {"zero", "L2_only_e50"} else
                   "保留" if name in survivors else f"剪枝（{failures}）")
        rows.append((
            name, _percent(row["valley_median"]), _percent(row["peak_median"]), _percent(row["fp16_rewrite_rate"]),
            row["duplicate_pairs"], f'{row["peak_violations"]} / {row["endpoint_peak_violations"]}',
            _format(row["minimum_fp16_rms_over_projection_floor"], 6),
            f'{row["peak_backoffs"]} / {row["peak_zeroed"]}', _format(row["mean_abs_delta"], 6),
            _format(row["p10_e_over_i"]), _format(row["p10_drop"]),
            *(_format(drift[field]) for field in QUALITY), _format(row["elapsed_seconds_max"], 2),
            _format(row["peak_memory_mib_max"] / 1024, 2), outcome,
        ))
    return _table((
        "配置", "RGB 补低谷", "RGB 削峰", "FP16 改写", "重复对数", "红线总数 / z₀", "FP16 最低 E/floor", "回退 / 置零",
        "平均 |Δx̂₀/z₀|", "P10(E/I)", "P10 降幅", "ΔM4", "ΔIR", "ΔHPS", "Δ七缝 LPIPS",
        "最长秒数", "峰值 GiB", "剪枝结果",
    ), rows)


def _development_guards(gates):
    rows = []
    for name, gate in gates.items():
        v = gate["guard_values"]
        rows.append((name, _percent(v["non_valley_rms_median_gain"]), _percent(v["valley_ab_energy_gain"]),
                     _percent(v["valley_l_energy_gain"]), _format(v["valley_color_light_gain_ratio"]),
                     _format(v["interior_l_mean_abs_drift"] * 255), _percent(v["back_center_energy_median_gain"]),
                     _format(v["ring_p50"]), _format(gate["secondary"]["p"], 6),
                     _status(gate["secondary"]["passed"]), _status(gate["groups"]["route_b2"])))
    return _table(("配置", "非低谷 RMS 增幅", "色度能量增幅", "亮度能量增幅", "色度/亮度增幅比",
                   "面内 L* 均值绝对漂移 / 1/255", "B_center 能量变化", "环带 P50(E/R)",
                   "次要检验单侧 p", "次要目标", "新增护栏"), rows)


def _comparisons(screen, quality, oracle, methods):
    scores = {}
    for row in quality:
        scores.setdefault(row["method"], []).append(float(row["stripe_index"]))
    measured = _table(("配置", "z₀ 兑现 (b)", "RGB 兑现 (c)", "c/b", "终点修正局部兑现",
                       "Step 0 v1 均值", "开发集 v1 均值"), (
        (name, _percent(row["z0_median"]), _percent(row["valley_median"]), _percent(row["rgb_over_z0"]),
         _percent(row["endpoint_valley_median"]), _format(fmean(scores[name])),
         _format(methods.get(name, {}).get("stripe", {}).get("mean")))
        for name, row in screen["configurations"].items()
    ))
    projection = _table(("假设 (b)", "外推 (c)", "只补低谷 v1", "双向 RMS 触发 1.05 的 v1",
                         "双向无门限 v1"), (
        (_percent(b), _percent(c), _format(valley), _format(both), _format(unbounded))
        for b, c, valley, both, unbounded in EXTRAPOLATION
    ))
    return [
        f"任务 41 的 K3 面内能量 Oracle 中，只补低谷的 v1 为 {oracle['rk1j']['mean']:.4f}，"
        f"双向上限为 {oracle['unbounded']['mean']:.4f}。C1a 开发集均值为 {methods['c1a']['stripe']['mean']:.4f}。"
        "下表同时列实际八盒读数与已有开发集外推。终点修正局部兑现的固定掩码来自该图修正前的 z₀，"
        "(b) 则使用对应 C1a 的固定潜空间掩码。", measured,
        "Gemini 外推假设解码保留率为 73%，双向情景假设补低谷和削峰同等兑现。实际 B2 使用能量门限 1.10，"
        "折算的 RMS 门限约 1.0488。外推基于 120 个开发样本，八盒快筛的 v1 均值按其原有样本口径报告。",
        projection, "[既有外推与局限](../../ROUTE_B2_DISCUSSION.md)",
    ]


def render(root, directory):
    step0 = _verified(directory, "step0.json")
    step1 = _verified(directory, "step1.json") if (directory / "step1.json").is_file() else {}
    if step1 and step1["step0_sha256"] != file_hash(directory / "step0.json"):
        raise ValueError("Development and Step 0 reports belong to different checkpoints")
    screen = step0["decision"]
    survivors = screen["survivors"]
    selected = step1.get("selected")
    phase = step1.get("cross_phase")
    screen_files = _read_csv(directory / "route-b2-screen-resources.csv")
    quality = _read_csv(directory / "route-b2-screen-quality.csv")
    task41 = root / "outputs/e02/ring-ladder/runs" / TASK41_RUN
    k3 = root / "outputs/e02/step2/k3/runs/1a406cf88183"
    two_sided = root / "outputs/e02/two-sided-test/two-sided-test.csv"
    bands = [row for row in _read_csv(task41 / "ring-ladder-multiband.csv") if row["method"] in REFERENCE_METHODS]
    reference_results = _read_csv(k3 / "results-step2.csv") + [
        row for row in _read_csv(task41 / "results-ring-ladder.csv") if row["method"] == "c1a"
    ]
    reference_sides = _read_csv(two_sided) + [
        row for row in _read_csv(task41 / "ring-ladder-two-sided.csv") if row["method"] == "c1a"
    ]
    refs = step1.get("references") or {
        method: summarize_method(reference_results, reference_sides, method) for method in REFERENCE_METHODS
    }
    gates = step1.get("gates", {})
    methods = {**refs, **gates}
    if step1:
        bands.extend(_read_csv(directory / "route-b2-multiband.csv"))
    cap_rows = cap_monitor(k3, two_sided, directory / "route-b2-two-sided.csv", selected)
    complete = len(survivors) if step1 else 0
    passed = sum(gate["passed"] for gate in gates.values())
    zero = screen["zero"]
    total_dups = sum(pair["identical"] for pair in screen["pairwise"])
    peak_note = ("少于 6 条，按预登记仅作描述。" if screen["peak_descriptive"] else
                 "达到 6 条，第 3 项按 25% 门槛判定。")
    times = [float(row["elapsed_seconds"]) for row in screen_files]
    memory = [float(row["peak_memory_mib"]) / 1024 for row in screen_files]
    state = (f"开发集已判定 {complete} 组，通过 {passed} 组。" if step1 else "开发集判定未启动。")
    cross = "3030 验证" + ("通过。" if phase and phase["passed"] else "未通过。" if phase else "未启动。")
    intro = (
        f"Step 0 八个候选保留 {len(survivors)} 个，剪枝 {8 - len(survivors)} 个。"
        + (f"保留 {'、'.join(survivors)}。" if survivors else "停止于快筛。")
        + state + (f"拟选 K4 为 {selected}。" if selected else "无拟选 K4。")
        + ("次要目标达成。" if step1.get("secondary_goal_met") else
           "次要目标未达成。" if step1 else "开发集次要目标未评估。") + cross
    )
    candidates = {recipe.name: screen["configurations"][recipe.name] for recipe in RECIPES}
    control = screen["configurations"][ENDPOINT_CONTROL.name]
    failed_by = {key: sum(key in row["pruned_by"] for row in candidates.values()) for key in ("3", "6", "8")}
    best_valley, best = max(candidates.items(), key=lambda item: item[1]["valley_median"] or float("-inf"))
    screen_findings = (
        f"八个候选中，{sum(bool(row['checks']['2']) for row in candidates.values())} 个达到 RGB 补低谷门槛，"
        f"最高为 {best_valley} 的 {_percent(best['valley_median'])}。"
        f"RGB 削峰、折带 P10 和 M4 漂移分别剪枝 {failed_by['3']}、{failed_by['6']}、{failed_by['8']} 个。"
        f"纯终点对照的 RGB 补低谷为 {_percent(control['valley_median'])}，"
        f"RGB 削峰为 {_percent(control['peak_median'])}，ΔM4 为 {_format(control['quality_drift']['m4_repeat_score'])}。"
    )
    parts = [
        "# 任务 49 · 路线 B2 全程引导与终点修正", intro, screen_findings,
        "以 C1a 为底座，K3 盖面合成流程保持冻结。L1 在第 8–29 步引导，γ 按任务书线性插值。"
        "第 30 步由原 UNet 与 DDIM 结束，L2 在 FP32 z₀ 上单次更新再转 FP16。"
        "削峰用能量比 1.10 触发，FP32 投影的 1.01 RMS 安全垫沿用 v2。"
        "FP16 写回逐折侧以 `fp16_audit_floor` 核验，计入实际量化后的面内和参考带 RMS。H2 处于封存状态。"
        " [v2 最终伪代码](../../UNIFOLD_FIX_DISCUSSION.md#最终伪代码)",
        f"本轮实现回执为 `{step0['revision']}`，登记轮次 {step0['round']}。"
        + (f"修正说明为 {step0['change']}。" if step0["change"] else "本轮使用初始实现。"),
        "## 表 0 · 机制与质量快筛",
        "样本为种子 42 的 E01-011、017、020、022、023、024、032、043 共 8 盒。"
        f"第 0 项归档 PNG 逐字节一致 {zero['identical']}/{zero['total']}，潜变量逐字节一致 "
        f"{zero['latent_identical']}/{zero['total']}。第 1 项 {total_dups}/{len(screen['pairwise']) * zero['total']}"
        f" 对图像逐字节相同。冻结 C1a 中有 {screen['initial_triggered_sides']} 条初始触发折侧，{peak_note}"
        f"C1a P10(E/I) 为 {screen['baseline_p10_e_over_i']:.4f}。",
        "第 2 项至少 30%，第 3 项判定时至少 25%，第 4 项至少 80%，第 5 项零违例，第 6 项 P10 降幅至多 0.05。"
        "第 8 项按八盒配对 M4 均值漂移大于 +0.01 剪枝。局部质量对比板以实际原像素展示。",
        _screen_table(screen),
        f"RTX 3090 24 GB 实测 {len(times)} 盒，逐盒耗时 {min(times):.2f}–{max(times):.2f} 秒，"
        f"中位 {median(times):.2f} 秒，最高显存 {max(memory):.2f} GiB。"
        + ("所有盒达到 ≤60 秒和 ≤20 GiB。" if step0["resources_passed"] else "存在超过注册资源上限的样本。")
        + f"耗时复跑 {len(step0['timing_retries'])} 盒，环带与盖面的 GPU 时钟、温度、功耗逐盒留档。",
        "改写率对有活跃写入的引导步与终点等权平均。P10 在 64 条环带侧上计算。"
        "低谷补偿逐盒累计固定 C1a 掩码上的 σ 改善与缺口，再取八盒中位数。RGB 削峰取固定触发折侧的中位数。",
        "首组完成时曾暂停核对 FP16 舍入。复核任务 45 的最终伪代码后，从同一批已完成的检查点续跑，"
        "沿用同一实现、网格与判定规则。表中最低 E/floor 使用投影前的 floor，红线计数使用实际写回的审计 floor。",
        "## 表 1 · 开发集主表", state, _main_table(methods),
        *([_guard_table(gates)] if gates else []),
        "## 表 2 · 双侧 E/R 护栏", *_side_tables(methods),
        "## 表 3 · 换带", _band_table(bands, methods),
        "## 表 4 · 新增护栏", _development_guards(gates) if gates else "无进入开发集的实测配置。",
        "## 表 5 · 3030、DEV 和压力测试",
        *(_phase_table(phase, step1.get("supplemental"), selected) if phase else ["无拟选 K4，三项后续未启动。"]),
        *(["后续新生成样本逐盒满足 RTX 3090 资源上限。"] if step1.get("followup_resources_passed") else
          ["后续新生成样本存在超过 RTX 3090 资源上限的记录。"]
          if step1.get("followup_resources_passed") is False else []),
        "## 表 6 · 盖面侧监测", *_cap_table(cap_rows, selected),
        "## 表 7 · 实测兑现与 Oracle、Gemini 外推",
        *_comparisons(screen, quality, read_json(task41 / "oracle.json"), methods),
        "## 原像素对比板",
        "Step 0 八盒的五条折带与 F 面固定低谷同位裁块已归档在数据盘，原像素 1:1。",
    ]
    if step1.get("visual"):
        visual = step1["visual"]
        parts += [
            "拟选 K4 的 10 盒均取种子 42。固定包含 E01-023、025、031、039。其余按归档 C1a 选取，"
            "先按四环面内域像素 RGB 三通道均 ≥217 的比例取 3 盒浅底，再从剩余盒按内域切向局部 σ 的 P25 "
            "取 3 盒高纹理，比例或 σ 并列按简报编号排序。对比板交 Claude 审查。",
            _table(("盒", "选取类别", "局部板", "整版板"), (
                (case["brief_id"], case["reason"], case["file"], case["overview"]["file"])
                for case in visual["cases"]
            )),
        ]
    parts += [
        "## 复现与数据",
        "```bash\nbash code/scripts/run_E02_route_b2.sh step0\nbash code/scripts/run_E02_route_b2.sh step1\n```",
        f"数据盘归档位于 `{directory}`，含 Step 0 决策、逐盒分数、环带与盖面时钟、原像素板及逐步 FP16 回执。",
        "[快筛逐项数据](route-b2-screen.csv) · [逐盒质量](route-b2-screen-quality.csv)"
        " · [逐盒资源](route-b2-screen-resources.csv)"
        " · [任务书](../../../tasks/49-codex-route-b2.md) · [任务 41](RING-LADDER.md)",
    ]
    if step1:
        parts.append(
            "[开发判定逐盒分数](results-route-b2.csv) · [双侧明细](route-b2-two-sided.csv)"
            " · [换带明细](route-b2-multiband.csv) · [新增护栏明细](route-b2-development-guards.csv)"
        )
    if step0["timing_retries"] or step1.get("timing_retries"):
        parts += [
            "## 环境耗时复跑",
            _table(("批次", "方法", "盒", "种子", "首次秒数", "复跑秒数"), (
                (row["cohort"], row["method"], row["brief_id"], row["seed"], _format(row["previous_seconds"], 2),
                 _format(row["retry_seconds"], 2))
                for row in step0["timing_retries"] + step1.get("timing_retries", [])
            )),
        ]
    return "\n\n".join(parts) + "\n"


def write_report(root, directory):
    output = directory / "ROUTE-B2.md"
    temporary = output.with_suffix(f".{os.getpid()}.tmp")
    temporary.write_text(render(root, directory), encoding="utf-8")
    temporary.replace(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--root", type=Path, default=os.environ.get("DIELINEDIFF_ROOT", "/root/autodl-tmp/ai-design"))
    args = parser.parse_args()
    print(write_report(args.root.resolve(), args.directory.resolve()))


if __name__ == "__main__":
    main()
