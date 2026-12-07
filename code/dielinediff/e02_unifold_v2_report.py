"""Render the Task 45 mechanism, development and follow-up evidence package."""

import os
from pathlib import Path

from .e02_ring_ladder_report import (
    _band_table,
    _cap_table,
    _details,
    _first_paragraph,
    _format,
    _guard_table,
    _int,
    _label,
    _main_table,
    _p_table,
    _percent,
    _phase_table,
    _side_tables,
    _status,
    _table,
    _visual_section,
)


CHECKS = (
    ("零强度逐图复现", "5/5 与 C1a 逐字节一致"),
    ("补低谷强度区分", "同削峰档内，补低谷三档两两相同数为 0"),
    ("像素域补低谷兑现", "0.50 档中位数 ≥ 30%，随补低谷强度严格递增"),
    ("像素域削峰兑现", "0.30 档中位数 ≥ 25%，且高于 0.20 档"),
    ("潜空间有效写回", "九步改写率均值 ≥ 80%，平均 |Δx̂₀| 随补低谷强度严格递增"),
    ("潜空间削峰红线", "违规数为 0，披露回退与置零次数"),
    ("像素域不糊边", "P10(E/I) 比 C1a 下降不超过 0.05"),
)
REFERENCE_ORDER = ("c1a", "full", "b2_regional_m")


def _check_rows(decision):
    for check in decision["checks"]:
        identifier = check["id"]
        label, threshold = CHECKS[identifier]
        yield identifier, label, threshold, check["summary"], _status(check["passed"])


def _conclusion(rounds, gates, selected, cross, visual, step0_terminal, step1_complete):
    if not rounds:
        return "Step 0 机制检验待完成。Step 1 尚未启动，拟选 K4 与种子 3030 验真均待定。"
    decision = rounds[-1]["decision"]
    first = f"Step 0 {_status(decision['passed'])}。"
    first += "".join(f"第 {i} 项（{label}）{summary.rstrip('。')}，{passed}。"
                     for i, label, _, summary, passed in _check_rows(decision))
    if not decision["passed"]:
        state = "Step 1 未启动，K4 未提名，种子 3030 未启动。"
        if step0_terminal or len(rounds) >= 3:
            state += "结果提交 Claude 审查，由 Claude 决定路线 A 交接。"
        return first + state
    if not step1_complete:
        return first + f"Step 1 已完成 {len(gates)} / 9 组，拟选 K4 与种子 3030 验真待定。"
    if selected is None:
        return first + ("Step 1 九组一次性判定均未过关。K4 未提名，种子 3030 未启动。"
                        "按任务书止损并提交 Claude 审查，由 Claude 处理路线 A 交接。")
    return first + "Step 1 至少一组通过数值关口。" + _first_paragraph(selected, cross, visual, True)


def _mechanism_sections(rounds):
    if not rounds:
        return ["固定五盒的机制检验尚未完成。"]
    aggregation = rounds[-1]["decision"].get("aggregation", {})
    sections = [_details("机制指标统计口径", "\n\n".join(aggregation.values()))] if aggregation else []
    for record in rounds:
        number, decision = record["round"], record["decision"]
        caption = "初始实现" if number == 0 else f"第 {number} 次修复"
        sections.extend([
            f"### {caption}",
            record["change"],
            _table(("项", "检查", "固定门槛", "实测", "结论"), _check_rows(decision)),
            _table(("配置", "补低谷 γ", "削峰 γ", "低谷兑现中位数", "削峰兑现中位数", "FP16 改写率",
                    "平均 |Δx̂₀|", "P10(E/I)", "P10 降幅", "回退次数", "置零次数", "红线违例"),
                   ((_label(method), _format(row["gamma_valley"], 2), _format(row["gamma_peak"], 2),
                     _percent(row.get("valley_median")), _percent(row.get("peak_median")),
                     _percent(row.get("fp16_rewrite_rate")), _format(row.get("mean_abs_delta"), 6),
                     _format(row.get("p10_e_over_i")), _format(row.get("p10_drop")),
                     _int(row.get("peak_backoffs")), _int(row.get("peak_zeroed")), _int(row.get("peak_violations")))
                    for method, row in decision["configurations"].items())),
        ])
    return sections


def _oracle_comparison(oracle, references, gates):
    if not oracle or not gates:
        return ["候选与 Oracle 的对照待开发集评分。"]
    k3 = oracle["full"]["mean"]
    c1a = references.get("c1a", {}).get("stripe", {}).get("mean")
    rows = []
    for name, result in gates.items():
        family = "c3v" if name.startswith("c3v_") else "c3"
        target = oracle[family]["mean"]
        v1 = result["stripe"]["mean"]
        available_gain = k3 - target
        ratio = (k3 - v1) / available_gain if available_gain else None
        rows.append((_label(name), family.upper(), _format(k3), _format(c1a), _format(target), _format(v1),
                     _format(c1a - v1 if c1a is not None else None), _percent(ratio)))
    return [
        "沿用任务 41 从 K3 归档计算的两种 Oracle。兑现比例为（K3 v1 − 候选 v1）÷（K3 v1 − Oracle v1）。"
        "这个比例包含 C1a 底座的影响，C1a 到候选的 v1 变化单列。",
        _table(("配置", "Oracle", "K3 v1", "C1a v1", "Oracle v1", "候选 v1", "C1a v1 − 候选 v1",
                "Oracle 兑现比例"), rows),
    ]


def _clock_text(clock):
    if isinstance(clock, dict):
        return "，".join(f"{key}={value}" for key, value in clock.items())
    return str(clock) if clock is not None else "—"


def _timing_table(rows):
    return _table(("配置", "盒", "种子", "首跑（秒）", "同机复跑（秒）", "首跑 GPU 读数", "复跑 GPU 读数"),
                  ((_label(row["method"]), row["brief_id"], row["seed"], _format(row["previous_seconds"], 2),
                    _format(row["retry_seconds"], 2), _clock_text(row.get("previous_clock")),
                    _clock_text(row.get("retry_clock"))) for row in rows))


def write_report(path, *, rounds, references=None, gates=None, multiband_rows=(), selected=None, cross=None,
                 supplemental=None, cap_monitoring=None, oracle=None, visual=None, step0_terminal=False,
                 step1_complete=False, timing_retries=()):
    """Write a reproducible report snapshot from measured stage results."""
    path = Path(path)
    rounds = tuple(rounds)
    references, gates = references or {}, gates or {}
    methods = {**{name: references[name] for name in REFERENCE_ORDER if name in references}, **gates}
    conclusion = _conclusion(rounds, gates, selected, cross, visual, step0_terminal, step1_complete)
    no_development = "Step 1 候选实测待完成。"
    if rounds and not rounds[-1]["decision"]["passed"]:
        no_development = "Step 0 尚未通过，Step 1 候选实测未启动。"
    stopped = step1_complete or (rounds and not rounds[-1]["decision"]["passed"]
                                 and (step0_terminal or len(rounds) >= 3))
    if cross or supplemental:
        phases = _phase_table(cross, supplemental, selected)
    elif selected:
        phases = ["已提名 K4，3030、候选 DEV 与压力测试结果待完成。"]
    else:
        phases = ["无拟选 K4，3030 验真、候选 DEV 和压力测试未启动。" if stopped else
                  "3030 验真、候选 DEV 和压力测试随 K4 提名启动。"]
    bands = _band_table(multiband_rows, methods) if multiband_rows else no_development
    links = ["[任务 41 归档](RING-LADDER.md)"]
    if rounds:
        links.insert(0, "[机制检验明细](unifold-v2-mechanism.csv)")
    if gates:
        links[:0] = ["[逐盒结果](results-unifold-v2.csv)", "[双侧结果](unifold-v2-two-sided.csv)",
                     "[换带结果](unifold-v2-multiband.csv)"]

    sections = [
        "# 任务 45 · UniFold v2 实现有效性检验与一次性判定",
        conclusion,
        "本轮锁定 C1a 底座。Step 0 为 E01-011、020、023、032、043 × 种子 42。"
        "Step 1 使用 E01-011 至 E01-050 × 种子 42、1234、2026，按盒聚合为 40 个分析单位。",
        "## 表 0 · 实现有效性检验",
        "零强度样本运行真实挂钩路径。低谷兑现率以 C1a 的固定掩码为准，削峰兑现率使用 C1a"
        " 中满足 E > 1.10·max(R₀, I₀) 的折侧。潜空间检查使用 FP16 实际写回数据。",
        *_mechanism_sections(rounds),
        "## 表 1 · 开发集主结果",
        "开发护栏及配对检验沿用任务 41。条带 v1 均值门槛为 1.2308，BCa 上界门槛为 1.3427，"
        "v1 > 2.0 的样本最多 1 个，盒均最大值上限为 1.60。逐盒 RTX 3090 耗时门槛为 60 s，"
        "峰值显存门槛为 20 GiB。",
        *([no_development] if not gates else []),
        *([_main_table(methods)] if methods else []),
        *([_guard_table(gates), _details("配对单侧 Wilcoxon 结果", _p_table(gates))] if gates else []),
        *(["### 环境耗时复核", _timing_table(timing_retries)] if timing_retries else []),
        "## 表 2 · 双侧 E/R 护栏",
        *(_side_tables(methods) if methods else [no_development]),
        "## 表 3 · 换带稳健性检查",
        "括号内为三种子完整配对的盒数。换带只作描述。",
        bands,
        "## 表 4 · 3030 验真、DEV 与压力测试",
        *phases,
        "## 表 5 · 盖面侧 E/R 与糊边率",
        *_cap_table(cap_monitoring, selected),
        "## 表 6 · Oracle 对照",
        *_oracle_comparison(oracle, references, gates),
        "## 原像素对比板",
        *(_visual_section(visual, selected, step1_complete) if selected else
          ["拟选 K4 提名后导出原像素对比板。" if not stopped else
           "开发阶段无拟选 K4，原像素抽检未启动。"]),
        "## 复现与数据",
        "```bash\nbash code/scripts/run_E02_unifold_v2.sh\n```",
        "诊断回执 JSONL 保存在 AutoDL 数据盘，机制 CSV 汇总本报告的检查结果。",
        " · ".join(links),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    temporary.replace(path)
