"""Publish the Step 2 K3 tables and original-pixel case comparisons."""

from collections import defaultdict
import json
import os
from pathlib import Path
from statistics import fmean

from .analysis import step2_k3_stats as k3
from .analysis import step2_stats as phase0


METHOD_NAMES = {
    "full": "Full（K3）", "b2": "B2", "b2_post": "B2-post", "b2_regional": "B2-regional",
    "b2_regional_m": "B2-regional-M", "b3": "SyncMVD", "b4": "Paint3D",
    **{key: key.upper() for key in k3.ABLATIONS},
}
METRIC_NAMES = {
    "non_native_7_sdr": "七缝 SDR", "non_native_7_lpips": "七缝 LPIPS", "bleed_fill_v2_pct": "M3 出血 %",
    "stripe_index": "全盒条带 v1", "seam_sdr": "原口径 SDR", "seam_lpips": "原口径 LPIPS",
    "bleed_fill_pct": "原出血 %", "clip_score": "CLIPScore", "hps_v2": "HPS v2",
    "image_reward": "ImageReward", "cap_6_delta_e00": "盖侧六缝 ΔE00", "cap_6_lpips": "盖侧六缝 LPIPS",
    "wrap_lb_delta_e00": "L–B ΔE00", "cross_seam_edge_cont": "M2 边缘延续", "m4_repeat_score": "M4 重复",
    "oog_pct": "超色域 %", "glue_ink_pct": "禁墨覆盖 %", "roundtrip_delta_e00": "印刷往返 ΔE00",
    "elapsed_seconds": "秒/盒", "peak_memory_mib": "峰值 MiB", "blind_collage_flag": "盖面贴片标记",
    "front_top_stripe_index": "F–T 条带 v1", "back_bottom_stripe_index": "B–Btm 条带 v1",
}
QUALITY_FIELDS = (*phase0.PRIMARY, "bleed_fill_pct", "clip_score", "hps_v2",
                  "image_reward", "elapsed_seconds", "peak_memory_mib")
_SUBSETS = {"conflict": "几何/工艺冲突", "other": "其余简报", "continuous": "连续", "non_continuous": "非连续"}
_DOMAINS = {"caps": "盖面", "folds": "原生折线"}


def _method(value):
    return METHOD_NAMES.get(value, value)


def _metric(value):
    return METRIC_NAMES.get(value, value)


def _number(value, decimals=4):
    if value is None:
        return "—"
    if 0 < abs(value) < 10 ** -decimals:
        return f"{value:.2g}"
    return f"{value:.{decimals}f}"


def _interval(value):
    if not value or value.get("low") is None or value.get("high") is None:
        return "—"
    return f"[{_number(value['low'])}, {_number(value['high'])}]"


def _yes(value):
    return {True: "通过", False: "未过", None: "待数据"}[value]


def _cell(value):
    return str(value).replace("|", "¦").replace("\n", " ").replace("\r", "")


def _table(headers, rows):
    heads = "| " + " | ".join(_cell(item) for item in headers) + " |"
    separator = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(_cell(item) for item in row) + " |" for row in rows]
    return "\n".join((heads, separator, *body))


def _contrasts(entries, *, ablation=False):
    rows = []
    for row in entries:
        intervals = row.get("bca_95", {})
        names = [_method(row["method"]), _method(row["reference"]), _metric(row["metric"]), row["variant"]]
        if ablation:
            direction = {"increase": "增", "decrease": "减", None: "无方向"}
            names.append(direction[row["expected_ablation_minus_full"]])
        if row["status"] == "complete":
            counts = row["win_tie_loss"]
            wins = (f"{counts['win']}/{counts['tie']}/{counts['loss']}" if counts["win"] is not None
                    else f"+{counts['greater']}/{counts['tie']}/−{counts['less']}")
            data = [row["n"], _number(row["method_mean"]), _number(row["reference_mean"]),
                    _number(row["mean_difference"]), _interval(intervals.get("mean")),
                    _number(row["hodges_lehmann"]), _interval(intervals.get("hodges_lehmann")),
                    _number(row["rank_biserial_at_zero"]), wins, _number(row["wilcoxon"]["p"]),
                    _number(row["wilcoxon_p_holm"]), _number(row["sign_flip_p_holm"])]
        else:
            data = ["待数据", *("—",) * 11]
        if ablation:
            supports = row.get("holm_supports_expected_direction")
            data.append("—" if supports is None else "支持" if supports else "未达显著")
        rows.append((*names, *data))
    header = ["方法", "参照", "指标", "口径"]
    if ablation:
        header.append("消融预期方向")
    header.extend(("盒数", "方法均值", "参照均值", "均值差", "均值差 BCa 95% CI", "HL", "HL BCa 95% CI",
                   "秩双列相关", "胜/平/负", "Wilcoxon p", "Wilcoxon Holm p", "置换 Holm p"))
    if ablation:
        header.append("是否支持预期")
    return _table(header, rows)


def _groups(rows):
    scores = defaultdict(list)
    seen = set()
    for row in rows:
        scope, key = k3.row_scope(row)
        if key in seen:
            raise ValueError(f"Duplicate Task 34 report row: {key}")
        seen.add(key)
        method, variant, _, seed = key
        scores[scope, method, variant, seed].append(row)
    return scores


def _mean(entries, field):
    numbers = [value for row in entries if (value := phase0._score(row, field)) is not None]
    return fmean(numbers) if numbers else None


def _means_table(groups, scope, methods, seeds):
    return _table(("方法", "种子", "盒数", *(_metric(field) for field in QUALITY_FIELDS)), (
        (_method(method), seed, len(entries), *(_number(_mean(entries, field)) for field in QUALITY_FIELDS))
        for method in methods for seed in seeds
        if (entries := groups[scope, method, "preflight", seed])
    ))


def _seed_tables(stats):
    strata = stats["strata"]
    by_seed = []
    for seed, baselines in strata["by_seed"].items():
        for baseline, fields in baselines.items():
            for field, contrast in fields.items():
                by_seed.append((seed, _method(baseline), _metric(field), _number(contrast.get("method_mean")),
                                _number(contrast.get("reference_mean")), _number(contrast.get("median_difference")),
                                _number(contrast.get("mean_difference")),
                                _number(contrast.get("descriptive_wilcoxon", {}).get("p"))))
    variance = []
    for baseline, fields in strata["paired_seed_variance"].items():
        for field, record in fields.items():
            values = record.get("paired_difference_variance_partition", {})
            variance.append((_method(baseline), _metric(field), _number(values.get("between_box_variance")),
                             _number(values.get("within_box_seed_variance")),
                             _number(values.get("within_box_seed_fraction"))))
    return (
        _table(("种子", "Full 参照", "指标", "Full 均值", "参照均值", "配对差中位数", "配对差均值",
                "描述性 Wilcoxon p"), by_seed),
        _table(("Full 参照", "指标", "盒间方差", "盒内种子方差", "盒内占比"), variance),
    )


def _subgroup_table(stats):
    data = []
    fields = (*phase0.PHYSICAL, "stripe_index", "clip_score", "image_reward", "blind_collage_flag")
    for label, subset in stats["strata"]["by_subset"].items():
        for key, results in subset["comparisons"].items():
            method, baseline = key.split("/")
            values = [_number(results.get(field, {}).get("mean_difference")) for field in fields]
            data.append((_SUBSETS[label], len(subset["brief_ids"]), _method(method), _method(baseline), *values))
    return _table(("分层", "盒数", "方法", "参照", *(_metric(field) for field in fields)), data)


def _texture_table(stats):
    data = []
    for method, values in stats["cap_ring_texture_ratios"].items():
        for face, item in values["caps"].items():
            quantiles = item.get("quantiles", {})
            data.append((_method(method), "顶盖" if face.startswith("top") else "底盖",
                         _number(item.get("mean")), _number(quantiles.get("0.25")), _number(quantiles.get("0.5")),
                         _number(quantiles.get("0.75")), _number(quantiles.get("0.9")),
                         _number(quantiles.get("1")), item.get("n_seed_box_pairs", "—"),
                         item.get("n_distinct_briefs", "—"),
                         values["any_cap_over_two_distinct_briefs"] if values["complete"] else "—"))
    return _table(("方法", "面", "均值", "P25", "P50", "P75", "P90", "最大",
                   "超过 2 倍盒种子数", "超过 2 倍简报数", "任一盖超过 2 倍简报数"), data)


def _runtime_table(groups):
    data = []
    for method in k3.METHODS:
        entries = [row for seed in k3.SEEDS for row in groups["test", method, "preflight", seed]]
        seconds = [value for row in entries if (value := phase0._score(row, "elapsed_seconds")) is not None]
        peak = [value for row in entries if (value := phase0._score(row, "peak_memory_mib")) is not None]
        data.append((_method(method), len(entries), _number(fmean(seconds) if seconds else None, 2),
                     _number(max(seconds) if seconds else None, 2), _number(fmean(peak) if peak else None, 1),
                     _number(max(peak) if peak else None, 1)))
    return _table(("方法", "盒种子对", "平均秒/盒", "最慢秒/盒", "平均峰值 MiB", "最高峰值 MiB"), data)


def _proof_lines(provenance):
    rows = []
    for key, title in (("metrics_commit", "指标冻结提交"), ("phase0_commit", "第 0 阶段预登记提交"),
                       ("first_full_test", "首张 Full TEST 启动证据"), ("hardware", "硬件与跨卡核查"),
                       ("dedup_dev", "DEV 去重逐字节验证"), ("dedup_test", "TEST 正负词冲突核对")):
        if key not in provenance:
            continue
        value = provenance[key]
        detail = (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
                  if isinstance(value, (dict, list, tuple)) else str(value))
        rows.append(f"- {title} `{detail.replace(chr(96), '')}`")
    return rows


def _opening(success):
    passed, tier = success["passed"], success["tier"]
    if tier == 3:
        return "**主终点未成立，属于情形 3。** 停止进入 S2，按预登记报告留出集未过项。"
    if tier == 2:
        return "**主终点成立，属于情形 2。** 保留全部 40 盒的主分析并报告冲突子集的局部退化。"
    if tier == 1:
        return "**主终点成立，属于情形 1。** 主表使用 40 盒的三种子配对结果，种子分层列出波动。"
    return ("**主终点已有不合格项，待数据齐备后确认处置级别。**" if passed is False
            else "**主终点与三级处置级别待冻结数据齐备后判定。**")


def _tier_evidence(success):
    items = []
    for record in success.get("tier_evidence", []):
        baseline = _method(record["baseline"])
        if record["kind"] == "keyword_case_clip_below_margin":
            items.append(f"- {record['brief_id']} 相对 {baseline} 的 CLIPScore 差值为 "
                         f"{record['mean_difference']:+.4f}，低于 −0.05。")
        else:
            items.append(f"- 相对 {baseline} 的 {_metric(record['metric'])} 出现方向反转。冲突子集配对差 "
                         f"{record['conflict_mean_difference']:+.4f}，其余盒配对差 "
                         f"{record['other_mean_difference']:+.4f}。")
    return items


def _signed(value, decimals=4):
    return f"+{_number(value, decimals)}" if value > 0 else _number(value, decimals)


def _tier3_ablation_lines(stats):
    rows = {(record["method"], record["metric"]): record
            for record in stats["ablations"]["tests"] if record["status"] == "complete"}

    def get(method, *fields):
        return tuple(rows.get((method, field)) for field in fields)

    def delta(record, decimals=4):
        return _signed(record["mean_difference"], decimals)

    def adjusted(record):
        return _number(record["wilcoxon_p_holm"])

    lines = []
    stripe, color, lpips = get("a9", "stripe_index", "cap_6_delta_e00", "cap_6_lpips")
    if all((stripe, color, lpips)):
        lines.append(f"- **A9 去掉 K1 去版式提示词**。盖侧六缝 ΔE00 {delta(color)}（Holm p={adjusted(color)}），"
                     f"盖侧六缝 LPIPS {delta(lpips)}（p={adjusted(lpips)}），"
                     f"全盒条带 v1 {delta(stripe)}（p={adjusted(stripe)}）。")
    stripe, top, bottom = get("a10", "stripe_index", "top_native_reference_energy_9_12",
                              "bottom_native_reference_energy_9_12")
    if all((stripe, top, bottom)):
        supported = all(record["holm_supports_expected_direction"] for record in (stripe, top, bottom))
        conclusion = "三个量的变化支持 J3 上托减轻条带。" if supported else ""
        lines.append(f"- **A10 去掉 J3**。全盒条带 v1 {delta(stripe)}，均值差 BCa 95% CI "
                     f"{_interval(stripe['bca_95']['mean'])}（Holm p={adjusted(stripe)}）。"
                     f"顶、底盖 9–12 mm 参考带能量分别变化 {delta(top, 6)}、{delta(bottom, 6)}"
                     f"（Holm p 分别为 {adjusted(top)}、{adjusted(bottom)}）。{conclusion}")
    top, bottom, runtime = get("a11", "top_native_edge_energy_0_3", "bottom_native_edge_energy_0_3",
                               "elapsed_seconds")
    if all((top, bottom, runtime)):
        lines.append(f"- **A11 加入 SEGA**。顶、底盖 0–3 mm 贴边能量变化分别为 "
                     f"{delta(top)}、{delta(bottom)}（Holm p 分别为 {adjusted(top)}、{adjusted(bottom)}）。"
                     f"单盒耗时 {delta(runtime)} 秒（Holm p={adjusted(runtime)}）。")
    seven, six, stripe = get("a12", "non_native_7_lpips", "cap_6_lpips", "stripe_index")
    if all((seven, six, stripe)):
        lines.append(f"- **A12 去掉留白门控**。七缝及盖侧六缝 LPIPS 分别变化 {delta(seven)}、{delta(six)}"
                     f"（Holm p 分别为 {adjusted(seven)}、{adjusted(six)}）。"
                     f"全盒条带 v1 差为 {delta(stripe)}（Holm p={adjusted(stripe)}）。")
    stripe, back, front = get("a13", "stripe_index", "back_bottom_stripe_index", "front_top_stripe_index")
    if all((stripe, back, front)):
        lines.append(f"- **A13 将词级 v2 用于未触发的盖**。全盒、B–Btm、F–T 的条带 v1 分别变化 "
                     f"{delta(stripe)}、{delta(back)}、{delta(front)}"
                     f"（Holm p 分别为 {adjusted(stripe)}、{adjusted(back)}、{adjusted(front)}）。")
    return lines


def _tier3_lines(stats, groups):
    """Compare the registered failure to DEV and the held-out ablations without re-testing."""
    success = stats["success"]
    if success["tier"] != 3:
        return []
    outcomes = (success["primary_superiority"], success["legacy_corroboration"], success["clip_noninferiority"])
    passed = [f"{sum(p is True for p in family.values())}/{len(family)}" for family in outcomes]
    lines = ["## 情形 3 诊断", "",
             f"七缝及 M3 优效比较 {passed[0]} 项通过，原口径验证 {passed[1]} 项通过，"
             f"CLIPScore 护栏 {passed[2]} 项通过。", ""]
    stripe = stats["stripe_guard"]
    if stripe["passed"] is False:
        interval = stripe["full_mean_bca_95"]
        threshold, mean = stripe["threshold"], stripe["full_mean"]
        best = stripe["best_baseline"]
        paired = stripe["paired_gap_sensitivity"]
        lines.extend((
            f"条带 v1 非劣未过。Full 为 {_number(mean)}（BCa 95% CI {_interval(interval)}），"
            f"最佳基线 {_method(best)} 为 {_number(stripe['baseline_means'][best])}，"
            f"冻结的 {stripe['factor']:.1f} 倍门槛为 {_number(threshold)}。"
            f"Full 均值超出 {_number(mean - threshold)}，区间上界超出 {_number(interval['high'] - threshold)}。"
            f"盒级配对敏感性分析中，Full 减放大后的基线均值差为 {_signed(paired['mean'])}"
            f"（BCa 95% CI {_interval(paired['bca_95'])}）。", "",
        ))
    table = []
    seed_deltas, lpips_reversals = {}, []
    for seed, refs in stats["strata"]["by_seed"].items():
        matched = refs[k3.MATCHED_BASELINE]
        test_v1, test_lpips = matched["stripe_index"], matched["non_native_7_lpips"]
        dev = groups["dev", "full", "preflight", int(seed)]
        dev_v1, dev_lpips = (_mean(dev, field) for field in ("stripe_index", "non_native_7_lpips"))
        if dev_v1 is None or dev_lpips is None or test_v1["status"] != "complete" or test_lpips["status"] != "complete":
            continue
        seed_deltas[seed] = test_v1["mean_difference"]
        if test_lpips["mean_difference"] > 0:
            lpips_reversals.append(seed)
        table.append((seed, _number(dev_v1), _number(test_v1["method_mean"]),
                      _signed(test_v1["method_mean"] - dev_v1), _number(test_v1["reference_mean"]),
                      _signed(test_v1["mean_difference"]), _number(dev_lpips),
                      _number(test_lpips["method_mean"]), _number(test_lpips["reference_mean"])))
    if table:
        lines.extend(("下表按种子并列 DEV 的 10 盒和 TEST 的 40 盒，跨集合差值作描述。", "",
                      _table(("种子", "DEV v1", "TEST v1", "TEST−DEV v1", "匹配基线 TEST v1",
                              "TEST v1 配对差", "DEV 七缝 LPIPS", "TEST 七缝 LPIPS", "匹配基线 TEST 七缝 LPIPS"),
                             table), ""))
    if len(seed_deltas) == len(stats["seeds"]) and all(value > 0 for value in seed_deltas.values()):
        largest = max(seed_deltas, key=seed_deltas.__getitem__)
        lines.extend((f"三个 TEST 种子的条带 v1 均高于匹配基线。种子 {largest} 的差值最大。", ""))
    if lpips_reversals:
        seeds = "、".join(lpips_reversals)
        lines.extend((f"种子 {seeds} 的七缝 LPIPS 高于匹配基线。主优效结论使用 40 个三种子盒均值。", ""))
    ablations = _tier3_ablation_lines(stats)
    if ablations:
        lines.extend(("以下为消融减 Full 的 TEST 盒级均值差，p 值均来自登记家族的 Holm 校正。", "",
                      *ablations, ""))
    return lines


def _qwen_format_lines(path):
    public_summary = path.parent / "qwen-format-summary.json"
    if not public_summary.is_file():
        return []
    value = json.loads(public_summary.read_bytes())
    if (not isinstance(value, dict) or set(value) != set(_DOMAINS)
            or any(not isinstance(row, dict) or set(row) != {"recovered", "unresolved"}
                   or any(type(count) is not int or count < 0 for count in row.values()) for row in value.values())):
        raise ValueError("Expected only public nonnegative Qwen recovery counts by domain")
    counts = "，".join(f"{label}恢复 {value[domain]['recovered']} 条、未解析 {value[domain]['unresolved']} 条"
                       for domain, label in _DOMAINS.items())
    return [f"Qwen 回执格式审计记录了{counts}。 [回执格式修订](../../STEP2_QWEN_SERIALIZATION_ERRATUM.md)"]


def _blind_lines(blind, *, with_packet_links=True):
    data = blind or {}
    status = data.get("status", "awaiting_reviews")
    if status == "complete":
        result = ["盖面与原生折线的三套判读已冻结，揭盲汇总与一致性结果见两域数据。"]
    else:
        result = ["盖面与原生折线盲评尚未完成。匿名映射由数据盘保管，主终点按冻结数值口径判定。"]
    if with_packet_links and data.get("release_url"):
        result.append(f"[匿名判读包]({data['release_url']})")
    missing = data.get("missing_reviewers")
    if missing:
        if isinstance(missing, dict):
            details = "，".join(f"{_DOMAINS.get(domain, domain)}待 {', '.join(names)}"
                                for domain, names in missing.items() if names)
        else:
            details = "、".join(missing)
        if details:
            result.append(f"待收判读为 {details}。")
    result.append("留出集盲评包括 Full、B2-regional、B2-regional-M、B2-post、A9 和 A12，"
                  "Claude 与 Gemini 独立判读，Qwen 提供全套判读并作分歧仲裁。")
    packets = data.get("packets") or {}
    if packets:
        result.extend(("", _table(("范围", "匿名图片数", "映射 SHA-256"), (
            (_DOMAINS.get(domain, domain), info.get("n", info.get("n_images", "—")),
             info.get("mapping_sha256", "—"))
            for domain, info in packets.items() if isinstance(info, dict)
        ))))
    if status == "complete":
        for domain, detail in (data.get("domains") or {}).items():
            result.extend(("", f"### {_DOMAINS.get(domain, domain)}", ""))
            result.extend(_blind_domain_lines(detail))
        result.extend(("", "[两域统计、逐种子结果和判读一致性数据](step2-blind-review.json)"))
    return result


def _blind_domain_lines(detail):
    result = []
    rows = detail.get("report_rows", [])
    if rows:
        result.extend((_table(("范围", "种子", "口径", "方法", "盒数", "标记盒", "Wilson 95% CI"), (
            (row.get("cohort", "TEST"), row.get("seed") or "盒级汇总", row["counting"], _method(row["method"]),
             row["n"], row["marked"], _interval(row["wilson_95"]))
            for row in rows
        )), ""))
    mcnemar = detail.get("mcnemar_rows", [])
    if mcnemar:
        result.extend((_table(("种子", "口径", "Full 参照", "盒数", "仅 Full 阳性", "仅参照阳性", "精确 McNemar p"), (
            (row.get("seed") or "盒级汇总", row["counting"], _method(row["reference"]),
             row["n"], row["full_only"], row["reference_only"], _number(row["p_exact"]))
            for row in mcnemar
        )), ""))
    agreement = detail.get("agreement_rows", [])
    if agreement:
        result.extend((_table(("范围", "判读者对", "图片数", "原始一致率", "Cohen κ", "Gwet AC₁", "正类一致率", "负类一致率"), (
            (row.get("scope", "TEST"), row["pair"], row["n"], _number(row["raw_agreement"]),
             _number(row["kappa"]), _number(row["gwet_ac1"]), _number(row["positive_agreement"]),
             _number(row["negative_agreement"]))
            for row in agreement
        )), ""))
    return result or ["该域的 Wilson 区间、配对 McNemar 和评审一致性按逐种子与盒级口径归档。"]


def write_report(path, stats, rows, *, provenance, blind=None, examples=()):
    """Write the public report from frozen outputs and mathematically match the JSON verdict."""
    path = Path(path)
    groups = _groups(rows)
    success = stats["success"]
    stripe = stats["stripe_guard"]
    first, n = stats["seeds"], stats["n_registered_boxes"]
    lines = ["# E02 Step 2 · K3 留出集正式对比", "", _opening(success), "",
             "## 预登记与复现", "",
             f"- 任务 34 预登记修订提交 `{stats['preregistration_commit']}`。",
             f"- K3 实现提交 `{stats['implementation_commit']}`。",
             f"- Full 配置 SHA-256 `{stats['full_configuration_sha256']}`。",
             f"- 正式统计单位为独立简报盒，N = {n}。每盒先对种子 {', '.join(map(str, first))} 取均值。",
             f"- 推断沿用冻结的配对 Wilcoxon、{stats['resamples']:,} 次配对符号翻转和盒级 BCa 重抽样。",
             "- 复现命令为 `bash code/scripts/run_E02_step2.sh`。", *_proof_lines(provenance), "",
             "## 留出集覆盖与汇总", "",
             _table(("方法", "raw 行数", "preflight 行数"), (
                 (_method(method), counts["raw"], counts["preflight"])
                 for method, counts in stats["input_scope"]["score_rows_by_method_and_variant"].items()
             )), "",
             _means_table(groups, "test", ("full", *k3.STRIPE_BASELINES), k3.SEEDS), "",
             "## 主终点", "",
             f"正式主家族有 {stats['primary']['size']} 项，原接缝/原出血口径另有 "
             f"{stats['legacy_corroboration']['size']} 项。差值均为 Full 减参照。", "",
             _contrasts(stats["primary"]["tests"]), "", "### 原口径验证", "",
             _contrasts(stats["legacy_corroboration"]["tests"]), "", "### 条带 v1 非劣", "",
             _table(("最佳基线", "最佳基线均值", "1.2× 上限", "Full 均值", "Full 均值 BCa 95% CI", "判定"), ((
                 _method(stripe.get("best_baseline", "—")),
                 _number(stripe.get("baseline_means", {}).get(stripe.get("best_baseline"))),
                 _number(stripe.get("threshold")), _number(stripe.get("full_mean")),
                 _interval(stripe.get("full_mean_bca_95")), _yes(stripe["passed"]),
             ),)), "", "### CLIPScore 非劣护栏", "",
             _table(("参照", "均值差", "均值差 BCa 95% CI", "边界", "判定"), (
                 (_method(row["reference"]), _number(row.get("mean_difference")),
                  _interval(row.get("bca_95", {}).get("mean")), _number(stats["clip_margin"], 2),
                  _yes(success["clip_noninferiority"][row["reference"]]))
                 for row in stats["clip_guard"]["tests"]
             )), "",
             *_tier_evidence(success), "", *_tier3_lines(stats, groups), "## 次终点与辅助基线", ""]
    for name, title in (("preference", "审美与偏好代理"), ("mechanisms", "分缝和机制"), ("print", "印刷"),
                        ("resources", "运行开销")):
        lines.extend((f"### {title}", "", _contrasts(stats["secondary"][name]["tests"]), ""))
    lines.extend(("B2-regional-M 的次终点为描述性结果。", "",
                  _table(("指标", "Full 均值", "B2-regional-M 均值", "差值"), (
                      (_metric(field), _number(row.get("method_mean")), _number(row.get("reference_mean")),
                       _number(row.get("mean_difference")))
                      for family in stats["matched_baseline_descriptive"].values() for field, row in family.items()
                  )), "", "### B2、SyncMVD、Paint3D 辅助表", "", _contrasts(stats["auxiliary"]["tests"]), "",
                  "## A1–A13 消融", "",
                  "消融差值为各消融减 Full。双侧检验沿用第 0 阶段。缺测项保留在登记家族内。", "",
                  _contrasts(stats["ablations"]["tests"], ablation=True), "",
                  "## 种子分层、冲突子集和盖面能量", "",
                  "分层结果用于描述。盒间方差从盒均值的方差中扣除三分之一的盒内种子方差。", ""))
    seed, variance = _seed_tables(stats)
    lines.extend((seed, "", variance, "", _subgroup_table(stats), "", _texture_table(stats), "",
                  "## DEV 展示与负词回归", "",
                  _means_table(groups, "dev", ("full",), k3.SEEDS), "",
                  "## 主题压力测试", "",
                  "种子 7777 的压力测试仅报告描述统计。", "",
                  _means_table(groups, "stress", k3.STRESS_METHODS, (7777,)), "",
                  "## 盖面与原生折线盲评", "", *_blind_lines(blind), "", *_qwen_format_lines(path), "",
                  "## RTX 3090 耗时与显存", "", _runtime_table(groups), ""))
    if examples and (blind or {}).get("status") == "complete":
        lines.extend(("## 原像素案例", ""))
        for example in examples:
            if not example.get("path"):
                continue
            lines.extend((f"![{_cell(example['caption'])}]({example['path']})", ""))
    elif examples:
        lines.extend(("原像素案例已归档于数据盘，保留至盲评封存后公开。", ""))
    lines.extend(("[逐盒双口径数据](results-step2.csv) · [统计核对记录](step2-stats.json)", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text("\n".join(lines), encoding="utf-8")
    temporary.replace(path)
    return path


def _case_specs(stats, rows):
    """Select observed adverse pairs in fixed metric order after formal inference."""
    test = {}
    for row in rows:
        scope, (method, variant, brief, seed) = k3.row_scope(row)
        if scope == "test" and variant == "preflight":
            test[method, brief, seed] = row
    checks = []
    for field, direction in phase0.PHYSICAL.items():
        for baseline in k3.PRIMARY_BASELINES:
            if stats["success"]["primary_superiority"][f"{field}/{baseline}"] is False:
                checks.append((field, baseline, direction))
    if stats["success"]["stripe_noninferiority"] is False:
        checks.append(("stripe_index", stats["stripe_guard"]["best_baseline"], "less"))
    for baseline, passed in stats["success"]["clip_noninferiority"].items():
        if passed is False:
            checks.append(("clip_score", baseline, "greater"))
    fallback = [(field, baseline, direction) for field, direction in phase0.PHYSICAL.items()
                for baseline in k3.PRIMARY_BASELINES]
    used, cases = set(), []
    for field, baseline, direction in (*checks, *fallback):
        candidates = []
        for brief in k3.BRIEFS:
            if brief in used:
                continue
            for seed in k3.SEEDS:
                full = phase0._score(test.get(("full", brief, seed), {}), field)
                ref = phase0._score(test.get((baseline, brief, seed), {}), field)
                if full is None or ref is None:
                    continue
                delta = full - ref
                adverse = delta if direction == "less" else -delta
                if adverse > 0:
                    candidates.append((-adverse, brief, seed, delta))
        if candidates:
            _, brief, seed, delta = min(candidates)
            cases.append((brief, seed, baseline, field, delta))
            used.add(brief)
        if len(cases) == 4:
            break
    return cases


def _crop_rectangles(topology):
    from .e02_visual import _native_creases

    faces = topology["faces"]
    output = {name: tuple(faces[name]["rect"]) for name in ("T", "Btm")}
    for face, neighbor, ((x0, y0), (x1, y1)) in _native_creases(topology):
        if {face, neighbor} not in ({"F", "T"}, {"B", "Btm"}):
            continue
        if y0 != y1:
            raise ValueError("Expected both registered cap folds to lie horizontally")
        panel = "F" if "F" in (face, neighbor) else "B"
        side = faces[panel]["rect"]
        pixels_per_mm = (side[3] - side[1]) / topology["box_mm"]["height"]
        radius = round(15 * pixels_per_mm)
        output["F–T" if panel == "F" else "B–Btm"] = (min(x0, x1), y0 - radius, max(x0, x1), y0 + radius)
    if set(output) != {"T", "Btm", "F–T", "B–Btm"}:
        raise ValueError("Case examples require both cap faces and both native cap folds")
    return output


def _source_crops(source):
    from PIL import Image
    from .e01b import file_hash
    from .e02_k2_lock_blind import _native_image

    raw = Path(source["raw_path"])
    top_path = Path(source["geometry"]) / "topology.json"
    topology = json.loads(top_path.read_bytes())
    actual = file_hash(raw)
    if actual != (source.get("atlas_sha256") or source.get("raw_sha256")):
        raise ValueError(f"Original image changed at {source['method']}/{source['brief_id']}/{source['seed']}")
    geometry_hash = file_hash(top_path)
    if source.get("geometry_sha256") and source["geometry_sha256"] != geometry_hash:
        raise ValueError("Original geometry changed before case export")
    with Image.open(raw) as image:
        size = image.size
    expected_size = (topology["image"]["width"], topology["image"]["height"])
    if size != expected_size:
        raise ValueError("Native image differs from its bound topology size")
    rectangles = _crop_rectangles(topology)
    if not all(0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1] for x0, y0, x1, y1 in rectangles.values()):
        raise ValueError("An example crop extends outside its native image")
    crops = {face: _native_image(raw, rect) for face, rect in rectangles.items()}
    if file_hash(raw) != actual or file_hash(top_path) != geometry_hash:
        raise ValueError("Native source changed during case export")
    return crops, rectangles, actual, geometry_hash


def _board(path, title, sources):
    from PIL import Image, ImageDraw, ImageFont
    from .e01b import file_hash

    tiles = [_source_crops(item) for item in sources]
    names = ("T", "Btm", "F–T", "B–Btm")
    width = max(image.width for crops, _, _, _ in tiles for image in crops.values())
    heights = {name: max(crops[name].height for crops, _, _, _ in tiles) for name in names}
    gap, label = 12, 22
    y0 = gap + 2 * label
    board = Image.new("RGB", (gap + 2 * (width + gap), y0 + sum(y + gap + label for y in heights.values())), "white")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default()
    draw.text((gap, 5), title, fill="black", font=font)
    records = {}
    for i, (source, (crops, rects, raw_sha, geometry_sha)) in enumerate(zip(sources, tiles, strict=True)):
        x, y = gap + i * (width + gap), y0
        method = source["method"]
        draw.text((x, label + 4), ("Full (K3)" if method == "full" else _method(method)), fill="black", font=font)
        windows = {}
        for name in names:
            crop = crops[name]
            draw.text((x, y), name.replace("–", "-"), fill="black", font=font)
            top = y + label
            board.paste(crop, (x, top))
            windows[name] = [x, top, x + crop.width, top + crop.height]
            if board.crop(windows[name]).tobytes() != crop.tobytes():
                raise ValueError("Case board did not preserve original crop pixels")
            y += label + heights[name] + gap
        records[method] = {"raw_sha256": raw_sha, "geometry_sha256": geometry_sha,
                           "atlas_rectangles": rects, "board_windows": windows}
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    board.save(temporary, format="PNG", optimize=True)
    temporary.replace(path)
    return {"sha256": file_hash(path), "sources": records}


def export_failure_examples(directory, stats, rows, inventory):
    """Archive up to four 1:1 case boards privately until the blind review is sealed."""
    from .e01 import write_json

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    sources = {}
    for row in inventory:
        if str(row["brief_id"]) not in k3.BRIEFS:
            continue
        key = row["method"], row["brief_id"], int(row["seed"])
        if key in sources:
            raise ValueError(f"Nonunique original source for Task 34 example {key}")
        sources[key] = row
    output = []
    for brief, seed, baseline, field, delta in _case_specs(stats, rows):
        name = f"{brief}-{seed}-{baseline}-{field}.png"
        metadata = _board(directory / name, f"{brief} / seed {seed} / native pixels 1:1",
                          [sources["full", brief, seed], sources[baseline, brief, seed]])
        output.append({
            "brief_id": brief, "seed": seed, "reference": baseline, "metric": field, "difference": delta,
            "path": f"{directory.name}/{name}", "caption": f"{brief} · 种子 {seed} · {_metric(field)}",
            **metadata,
        })
    write_json(directory / "manifest.json", {"native_scale": 1, "cases": output})
    return output
