"""Render Task 41 development, phase-check and original-pixel results."""

import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import fmean


METHODS = {
    "full": "K3",
    "b2_regional_m": "B2-regional-M",
    "b2_post": "B2-post",
    "c1a-textb": "C1a-textB",
    "rk1j-on-c1": "RK1J-on-C1*",
    "c1a": "C1a", "c1b": "C1b", "c2": "C2", "c2-narrow": "C2-narrow",
    "c3v": "C3v", "c3": "C3", "c4": "C4", "c5": "C5",
}
ORACLES = {
    "full": "K3 已归档",
    "rk1j": "RK1J 面内上托",
    "r_s1": "R-S1 封顶",
    "r_s1_always": "R-S1 封顶恒触发",
    "unbounded": "无上限上托至 E",
    "unbounded_0.85": "无上限上托至 0.85 E",
    "c3v": "UniFold 只补低谷",
    "c3": "UniFold 双向",
    "c3_residual_10pct": "UniFold 双向保留 10% 残余峰值",
}
FOLDS = ("F-L(F)", "F-L(L)", "F-R(F)", "F-R(R)", "B-R(B)", "B-R(R)",
         "F-T(F)", "F-T(T)", "B-Btm(B)", "B-Btm(Btm)")
BANDS = ("0-2/6-9", "0-4/10-14", "0-3/12-15")
SCOPE_NAMES = {"original_dev": "DEV", "dev": "DEV", "stress": "压力测试"}
GROUPS = {"stripe": "条带", "seams": "接缝与出血", "anti_blur": "双侧与 M2", "quality": "语义与资源"}
VISUAL_APPROVED = {"approved", "pass", "passed", "accepted"}
VISUAL_REJECTED = {"rejected", "fail", "failed"}


def _label(method):
    if method is None:
        return "待定"
    key = str(method).lower()
    key = key.replace("-", "_") if key.startswith("b2") else key
    if key in METHODS:
        return METHODS[key]
    for prefix in ("c3v", "c3", "c4", "c5"):
        if key.startswith((prefix + "-", prefix + "_")):
            return METHODS[prefix] + key[len(prefix):]
    return str(method)


def _format(value, digits=4):
    if value is None or value == "":
        return "—"
    number = float(value)
    if math.isinf(number):
        return "∞"
    if not math.isfinite(number):
        return "—"
    return f"{number:.{digits}f}"


def _int(value):
    return str(value) if value is not None else "—"


def _percent(value):
    return f"{float(value):.2%}" if value is not None else "—"


def _status(value):
    return {True: "通过", False: "未过", None: "—"}[value]


def _interval(stripe):
    ci = stripe.get("bca_95", {})
    low, high = ci.get("low"), ci.get("high")
    return f"[{_format(low)}, {_format(high)}]" if low is not None and high is not None else "—"


def _cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", "")


def _table(headers, rows):
    lines = ["| " + " | ".join(_cell(item) for item in headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(_cell(item) for item in row) + " |" for row in rows)
    return "\n".join(lines)


def _stripe_cells(stripe):
    return (_format(stripe.get("mean")), _interval(stripe),
            _int(stripe.get("extreme_count")), _format(stripe.get("box_mean_max")))


def _paired_values(first, second, *, digits=4, scale=1.0):
    return " / ".join(_format(float(value) / scale, digits) if value not in (None, "") else "—"
                      for value in (first, second))


def _first_paragraph(selected, cross, visual, complete):
    if selected is None:
        if complete:
            return ("路线 B 开发阶梯未过关。没有拟选 K4，种子 3030 未启动。"
                    "按止损规则交由 Claude 退回路线 A，并按现行评审安排恢复旧包盲评。")
        return "路线 B 正在进行开发评估。拟选 K4 尚未确定，种子 3030 尚未启动。"
    nominee = _label(selected)
    phase_pass = (cross or {}).get("passed")
    review = str((visual or {}).get("status", "")).lower()
    if phase_pass is False:
        return (f"开发数值门槛通过，拟选 K4 为 {nominee}。种子 3030 验真未过，路线 B 未过关，"
                "交由 Claude 审查当前结果。")
    if review in VISUAL_REJECTED:
        phase = "已通过" if phase_pass is True else "尚未完成"
        return f"拟选 K4 为 {nominee}，种子 3030 验真{phase}。原像素审查未过，路线 B 未过关。"
    if phase_pass is True and review in VISUAL_APPROVED:
        return f"路线 B 已过关。拟选 K4 为 {nominee}，种子 3030 验真与原像素审查均已通过。"
    if phase_pass is True:
        return f"开发数值门槛通过，拟选 K4 为 {nominee}。种子 3030 验真通过，路线 B 待 Claude 原像素审查。"
    return f"开发数值门槛通过，拟选 K4 为 {nominee}。种子 3030 验真尚未完成。"


def _stage_note(stage, method, gates):
    if method is None:
        return f"{stage} 待定。"
    failures = len(gates.get(method, {}).get("guard_failures", ()))
    note = f"{stage} 选为 {_label(method)}。"
    if failures:
        note += f"依规则选护栏违例较少者继续，记录 {failures} 个未过项。"
    return note


def _oracle_table(oracle, methods):
    headers = ("来源", "设定", "v1 均值", "BCa 95% CI", "v1 > 2.0", "盒均 max")
    rows = [("归档重建" if key == "full" else "Oracle", ORACLES.get(key, key), *_stripe_cells(stripe))
            for key, stripe in oracle.items()]
    rows.extend(("实测", _label(method), *_stripe_cells(summary.get("stripe", {})))
                for method, summary in methods.items())
    return _table(headers, rows)


def _main_table(methods):
    headers = (
        "方法", "v1 均值", "BCa 95% CI", "v1 > 2.0", "盒均 max",
        "七缝 SDR", "七缝 LPIPS", "M3 %", "M2", "CLIP / side CLIP",
        "ImageReward", "HPS v2", "M4", "秒 均值 / 最大", "GiB 均值 / 峰值", "数值过关",
    )
    rows = []
    for method, summary in methods.items():
        metrics = summary.get("means", {})
        rows.append((
            _label(method), *_stripe_cells(summary.get("stripe", {})),
            *(_format(metrics.get(field)) for field in
              ("non_native_7_sdr", "non_native_7_lpips", "bleed_fill_v2_pct", "cross_seam_edge_cont")),
            _paired_values(metrics.get("clip_score"), metrics.get("side_clip_score")),
            *(_format(metrics.get(field)) for field in ("image_reward", "hps_v2", "m4_repeat_score")),
            _paired_values(metrics.get("elapsed_seconds"), summary.get("elapsed_seconds_max"), digits=2),
            _paired_values(metrics.get("peak_memory_mib"), summary.get("peak_memory_mib_max"), digits=2, scale=1024),
            _status(summary.get("passed")),
        ))
    return _table(headers, rows)


def _guard_table(gates):
    rows = []
    for name, gate in gates.items():
        groups, p_values = gate.get("groups", {}), gate.get("paired_p", {})
        failures = [f"{check} (p={p_values[check]:.3g})" if check in p_values else check
                    for checks in gate.get("checks", {}).values() for check, passed in checks.items() if passed is False]
        rows.append((_label(name), *(_status(groups.get(group)) for group in GROUPS), "、".join(failures) or "—"))
    return _table(("方法", *GROUPS.values(), "未通过条目"), rows)


def _p_table(gates):
    rows = [(_label(name), field, f"{p:.5g}") for name, gate in gates.items()
            for field, p in gate.get("paired_p", {}).items()]
    return _table(("方法", "比较", "单侧 p"), rows)


def _side_cells(summary):
    percentiles = tuple("∞" if summary.get(field + "_state") == "positive_infinity"
                        else _format(summary.get(field)) for field in ("p10", "p50", "p90"))
    return (*percentiles, _percent(summary.get("blur_rate")))


def _side_tables(methods):
    headers = ("方法", "范围", "P10", "P50", "P90", "糊边率")
    aggregate = []
    details = []
    for method, row in methods.items():
        sides = row.get("sides", {})
        if sides:
            aggregate.extend((_label(method), label, *_side_cells(sides.get(key, {})))
                             for key, label in (("ring", "环带 8 侧"), ("all", "全 10 侧")))
            details.append(_details(f"{_label(method)} 逐折逐侧",
                                    _table(headers[1:], ((side, *_side_cells(sides.get("by_side", {}).get(side, {})))
                                                         for side in FOLDS))))
    return [_table(headers, aggregate), *details]


def _band_table(rows, order):
    values = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        if row.get("cohort", "test") != "test":
            continue
        band = row["band"]
        method, brief, seed = str(row["method"]).lower(), row["brief_id"], int(row["seed"])
        if band not in BANDS or not 11 <= int(brief.removeprefix("E01-")) <= 50 or seed not in (42, 1234, 2026):
            raise ValueError(f"Out-of-scope Task 41 alternate band row: {method}/{brief}/{seed}/{band}")
        cases = values[method, band]
        if seed in cases[brief]:
            raise ValueError(f"Duplicate Task 41 alternate band row: {method}/{brief}/{seed}/{band}")
        cases[brief][seed] = float(row["stripe_index"])

    def summary(method, band):
        boxes = [fmean(seeds.values()) for seeds in values.get((method, band), {}).values() if len(seeds) == 3]
        return f"{_format(fmean(boxes))} ({len(boxes)}/40)" if boxes else "—"

    methods = dict.fromkeys([str(name).lower() for name in order] + [method for method, _ in values])
    return _table(("方法", "0–2 / 6–9 mm", "0–4 / 10–14 mm", "0–3 / 12–15 mm"),
                  ((_label(method), *(summary(method, band) for band in BANDS)) for method in methods
                   if any((method, band) in values for band in BANDS)))


def _phase_table(cross, supplemental, selected):
    rows = []

    def append(scope, method, summary):
        stripe, means = summary.get("stripe", {}), summary.get("means", {})
        ring = summary.get("sides", {}).get("ring", {})
        q10, q50, q90, blur = _side_cells(ring)
        rows.append((scope, _label(method), _int(stripe.get("n_boxes")), *_stripe_cells(stripe),
                     _format(means.get("cross_seam_edge_cont")), f"{q10} / {q50} / {q90}", blur))

    if cross:
        append("3030", selected, cross.get("candidate", {}))
        append("3030", "b2_regional_m", cross.get("matched", {}))
    for scope, methods in (supplemental or {}).items():
        for method, summary in methods.items():
            append(SCOPE_NAMES.get(scope, scope), method, summary)
    table = _table(("批次", "方法", "盒数", "v1 均值", "BCa 95% CI", "v1 > 2.0", "盒均 max", "M2",
                    "环带 P10 / P50 / P90", "环带糊边率"), rows)
    if not cross:
        return [table]
    checks = cross.get("checks", {})
    failed = [key for key, passed in checks.items() if passed is False]
    phase_label = {True: "3030 验真通过。", False: "3030 验真未过。", None: "3030 验真尚未完成。"}[cross.get("passed")]
    return [table, phase_label, _details("3030 验真逐项", _table(("检查", "结果"),
                                                                ((key, _status(passed)) for key, passed in checks.items()))),
            *(["未通过检查为 " + "、".join(failed) + "。"] if failed else [])]


def _cap_table(rows, selected):
    if not rows:
        return ["盖面侧监测等待可用的归档来源。"]
    cohort_names = {"test": "开发集", **SCOPE_NAMES}
    output = []
    for row in rows:
        pending = row["missing"] > 0
        ratio = "∞" if row["p50_state"] == "positive_infinity" else _format(row["p50"])
        method = f"拟选 {_label(row['method'])}" if row["method"] == selected else _label(row["method"])
        output.append((cohort_names[row["cohort"]], method, f"{row['fold']}({row['face']})",
                       row["n"], "待齐" if pending else ratio,
                       "待齐" if pending else _percent(row["blur_rate"])))
    note = (
        "E/R 中位数按盒×种子逐折侧汇总，与任务 36 的逐侧表口径一致。"
        "糊边率为有定义观测中 E/R 严格小于 0.5 的比例。此表只作描述。"
    )
    return [note, _table(("批次", "方法", "盖面侧", "有效观测", "E/R 中位数", "糊边率"), output)]


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _source_paths(run, *, archive=None, two_sided=None):
    inputs = json.loads((run / "inputs.json").read_bytes())
    e02 = run.parents[2]
    if archive is None:
        matches = [path.parent for path in (e02 / "step2/k3/runs").glob("*/results-step2.csv")
                   if _sha256(path) == inputs["step2_results_sha256"]]
        if len(matches) != 1:
            raise FileNotFoundError("A unique archived K3 results ledger must match the ladder input")
        archive, = matches
    if _sha256(archive / "results-step2.csv") != inputs["step2_results_sha256"]:
        raise ValueError("Archived K3 results do not match the ladder input")
    if two_sided is None:
        candidates = (e02 / "two-sided-test/two-sided-test.csv",
                      Path("docs/experiments/E02/two-sided-test.csv"))
        two_sided = next((path for path in candidates if path.is_file()
                          and _sha256(path) == inputs["two_sided_sha256"]), None)
        if two_sided is None:
            raise FileNotFoundError("No Task 36 side ledger matches the ladder input")
    elif _sha256(two_sided) != inputs["two_sided_sha256"]:
        raise ValueError("The Task 36 side ledger does not match the ladder input")
    return archive, two_sided


def _details(title, body):
    return f"<details>\n<summary>{title}</summary>\n\n{body}\n\n</details>"


def _visual_section(visual, selected, complete):
    visual = visual or {}
    cases = visual.get("cases", ())
    status = str(visual.get("status", "")).lower()
    if status in VISUAL_APPROVED:
        caption = "原像素抽检已通过。"
    elif status in VISUAL_REJECTED:
        caption = "原像素抽检未通过。"
    elif cases:
        caption = f"已导出 {len(cases)} 盒，待 Claude 审查安静区、刻意留白和折线伪影。"
    elif selected is None and complete:
        caption = "开发阶段没有拟选 K4，原像素验收未启动。"
    else:
        caption = "原像素对比板待导出。"
    rows = []
    for case in cases:
        links = []
        for label, source in case.get("files", {}).items():
            if source:
                uri = str(source).replace(" ", "%20").replace("(", "%28").replace(")", "%29")
                links.append(f"[{label}]({uri})")
        rows.append((case["case"], " · ".join(links)))
    return [caption, *([_table(("盒 × 种子", "整版与原像素折线对照"), rows)] if rows else [])]


def write_report(path, *, oracle, references, gates, selected, c1, c2, multiband_rows,
                 cross=None, supplemental=None, visual=None, complete=False, cap_monitoring=None):
    """Write a Markdown snapshot from currently complete cohort summaries."""
    path = Path(path)
    run = path.parent.resolve()
    canonical = run.parent.name == "runs" and run.parent.parent.name == "ring-ladder"
    if cap_monitoring is None and canonical and (run / "inputs.json").is_file():
        from .e02_ring_ladder_cap_monitor import cap_monitor

        try:
            archive, two_sided = _source_paths(run)
        except FileNotFoundError:
            cap_monitoring = []
        else:
            cap_monitoring = cap_monitor(archive, two_sided, run / "ring-ladder-two-sided.csv", selected)
    methods = {**references, **gates}
    sections = [
        "# 任务 41 · 路线 B 环带递增阶梯",
        _first_paragraph(selected, cross, visual, complete),
        "开发集为 E01-011 至 E01-050 × 种子 42、1234、2026。指标使用 preflight 结果。"
        "每盒先对三种子取均值，再对 40 盒做汇总与 BCa 95% CI。H2 保持封存。",
        "## 表 0 · 开发集 Oracle 与实测",
        "Oracle 只调整环带八侧的能量，保留两盖侧实测值，并使用冻结的 v1 公式。"
        "计数列按盒×种子报告，盒均最大值按三种子均值报告。",
        _oracle_table(oracle, methods),
        "## 表 1 · 阶梯与对照锚点",
        _stage_note("C1*", c1, gates) + _stage_note("C2*", c2, gates)
        + "底座先比较接缝、双侧和语义资源护栏，再比较 v1 区间上界。"
        "配对比较以盒为单位，采用单侧 Wilcoxon。C1b 的附加比较以 C1a 为参照，检验退化方向。",
        _main_table(methods),
        _guard_table(gates),
        *([_details("配对单侧 Wilcoxon 结果", _p_table(gates))] if gates else []),
        "## 表 2 · 双侧 E/R 护栏",
        "分位数先按盒与折侧取三种子均值。糊边率使用每次观测中 E/R < 0.5 的判定，再等权汇总至盒。"
        "两条冻结盖侧分别核对 P50 是否达到 K3 同侧。",
        *_side_tables(methods),
        "## 表 3 · 换带稳健性检查",
        "括号内为已完成三种子配对的盒数。换带结果用于描述。",
        _band_table(multiband_rows, methods),
        "## 表 4 · 跨相位验真、DEV 与压力测试",
        "3030 的新增极端右尾按 v1 > 2.0 计。DEV 与压力测试只作描述。",
        *_phase_table(cross, supplemental, selected),
        *(["## 表 5 · 盖面侧 E/R 与糊边率", *_cap_table(cap_monitoring, selected)]
          if cap_monitoring is not None else []),
        "## 原像素对比板",
        *_visual_section(visual, selected, complete),
        "[逐盒结果](results-ring-ladder.csv) · [双侧能量](ring-ladder-two-sided.csv) · "
        "[换带结果](ring-ladder-multiband.csv) · [任务 36 双侧报告](TWO-SIDED-TEST.md)",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    temporary.replace(path)


def refresh_report(run, output, *, archive=None, two_sided=None):
    """Refresh a saved run's report without starting or resuming generation."""
    from .e02_ring_ladder_cap_monitor import cap_monitor
    from .e02_ring_ladder_stats import summarize_method

    archive, two_sided = _source_paths(run, archive=archive, two_sided=two_sided)
    decision = json.loads((run / "decision.json").read_bytes())
    if decision["run_id"] != run.name:
        raise ValueError("The decision belongs to another ladder run")
    sides = _read_csv(two_sided)
    results = _read_csv(archive / "results-step2.csv")
    references = {method: summarize_method(results, sides, method)
                  for method in ("full", "b2_regional_m", "b2_post")}
    methods = {"full", "b2_regional_m", *decision["gates"]}
    band_path = run / "ring-ladder-multiband.csv"
    bands = [row for row in _read_csv(band_path) if row["method"] in methods] if band_path.is_file() else []
    selected = decision["selected"]
    monitoring = cap_monitor(archive, two_sided, run / "ring-ladder-two-sided.csv", selected)
    write_report(
        output, oracle=json.loads((run / "oracle.json").read_bytes()), references=references,
        gates=decision["gates"], selected=selected, c1=decision["c1"], c2=decision["c2"],
        multiband_rows=bands, cross=decision["cross_phase"], supplemental=decision["supplemental"],
        visual=decision["visual"], complete=decision["development_complete"], cap_monitoring=monitoring,
    )


def main():
    parser = argparse.ArgumentParser(description="Render a saved Task 41 run on the CPU.")
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--two-sided", type=Path)
    args = parser.parse_args()
    refresh_report(args.run.resolve(), args.output, archive=args.archive, two_sided=args.two_sided)


if __name__ == "__main__":
    main()
