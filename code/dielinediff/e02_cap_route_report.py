"""Archive Task 33 routing, diagnostic contrasts and original-pixel evidence."""

import csv
from math import isclose
import os
from pathlib import Path
from shutil import copyfile
from statistics import fmean

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02 import VARIANTS
from .e02_capfix_eval import cap_six
from .e02_capgeom_eval import _value
from .e02_cap_seam_eval import BASELINES, BRIEFS, CAP_FACES, SEEDS
from .e02_cap_seam_report import (
    DOCS, FIELDS, LABELS as CAP_SEAM_LABELS, _board, _cell, _gate_tables,
    _phase_indexes, _seam_index, _seam_tables, _verdict,
)
from .e02_matched_report import _number, _rectangles, _table
from .e02_ring_k1_diagnostic import describe_energies, measure_box
from .e02_ring_k1_visual import _topology
from .methods.v3_cap_route import cap_local_side_v2
from .methods.v3_cap_seam_prompts import cap_local_side_wordwise
from .methods.v3_joint_cap_prompts import cap_local_side
from .metrics.physical import PhysicalEvaluator


REPORT = "CAP-ROUTE.md"
RESULTS = "results-cap-route.csv"
DIAGNOSIS = "cap-route-diagnosis.json"
PROMPTS = "cap-route-prompt-proof.json"
EXAMPLES = "cap-route-examples"
FOLD_SCALE = "cap-route-fold-scale-audit.json"
CANDIDATES = ("s3a", "s3b")
DIAGNOSTICS = ("k2", "k2_s10", "k2_s1b")
METHODS = ("j0", "k2", *CANDIDATES, *BASELINES)
LABELS = {**CAP_SEAM_LABELS, "s3a": "S3a", "s3b": "S3b",
          "k2_s10": "K2 + S1-0", "k2_s1b": "K2 + S1b"}
PHASES = {0: "单因素诊断", 1: "DEV 验收"}
DIAGNOSTIC_METRICS = ("stripe_index", "back_bottom_stripe_index", "non_native_7_lpips", "cap_6_lpips")
DIAGNOSTIC_LABELS = {**FIELDS, "back_bottom_stripe_index": "B–Btm 条带 v1"}


def _diagnosis(index):
    evaluators, per_box, means = {}, {brief: {} for brief in BRIEFS}, {}
    for method, cases in index.items():
        for brief, (job, scores) in cases.items():
            geometry = job.atlas.geometry
            if geometry not in evaluators:
                evaluators[geometry] = PhysicalEvaluator(geometry)
            measured = measure_box(evaluators[geometry], job.atlas.path)
            native = {side["face"]: side for side in measured["sides"] if side["fold"] == "B-Btm"}
            if set(native) != {"B", "Btm"}:
                raise ValueError("Task 33 diagnosis needs both native B-Btm sides")
            fold_v1 = fmean(side["frozen_v1_side"] for side in native.values())
            values = {**scores["preflight"], **cap_six(scores["preflight"])}
            checks = {"stripe_index": measured["frozen_v1"], "back_bottom_stripe_index": fold_v1}
            if any(not isclose(result, _value(scores[variant], field), rel_tol=1e-12, abs_tol=1e-12)
                   for variant in VARIANTS for field, result in checks.items()):
                raise ValueError(f"Task 33 diagnosis diverges from frozen v1 at {method}/{brief}")
            per_box[brief][method] = {
                **{field: _value(values, field) for field in DIAGNOSTIC_METRICS}, "native_sides": native,
            }
        rows = [cases[method] for cases in per_box.values()]
        bottom_sides = [row["native_sides"]["Btm"] for row in rows]
        near, reference = (fmean(side[field] for side in bottom_sides)
                           for field in ("near_energy", "reference_energy"))
        ratios = [side["energy_ratio"] for side in bottom_sides if side["energy_ratio"] is not None]
        means[method] = {
            **{field: fmean(row[field] for row in rows) for field in DIAGNOSTIC_METRICS},
            "bottom_near_energy": near, "bottom_reference_energy": reference,
            "bottom_mean_finite_ratio": fmean(ratios) if ratios else None,
            "bottom_n_finite_ratios": len(ratios), "bottom_pooled": describe_energies(near, reference),
        }
    return {"seed": 42, "variant": "preflight", "methods": list(index), "means": means, "per_box": per_box}


def _prompt_proof(experiment, indexes):
    if tuple(brief["id"] for brief in experiment.briefs) != BRIEFS:
        raise ValueError("Task 33 prompt proof needs the ten frozen DEV briefs")
    repaired = {}
    for brief in experiment.briefs:
        source = brief["side_prompt"]
        repaired[brief["id"]] = {"input": source, "k2": cap_local_side(source),
                                 "v1": cap_local_side_wordwise(source), "v2": cap_local_side_v2(source)}
    per_cap, decisions = {}, {}
    root = Path(experiment.output)
    source_proofs = {phase: read_json(root / f"{kind}-source-proof.json")
                     for phase, kind in ((0, "diagnostic"), (1, "candidate"))}
    for phase, phase_groups in indexes.items():
        applicable = DIAGNOSTICS[1:] if phase == 0 else CANDIDATES
        for seed, cohorts in phase_groups.items():
            for method in applicable:
                for brief, (job, _) in cohorts[method].items():
                    details = read_json(job.atlas.metadata)["details"]
                    records = details["cap_route_prompts"]
                    if set(records) != set(CAP_FACES):
                        raise ValueError(f"Incomplete routing proof for {seed}/{method}/{brief}")
                    for face in CAP_FACES:
                        row = records[face]
                        rho = row["rho_margin"]
                        triggered = rho is not None and rho < 0.15
                        applied = phase == 1 and triggered
                        key = f"{seed}/{method}/{brief}/{face}"
                        if (row["triggered"] is not triggered or row["gate_applied"] is not applied
                                or row["gamma"] != (0.0 if applied else 0.40)):
                            raise ValueError(f"Recorded gate differs from the registered route for {key}")
                        route_key = seed, brief, face
                        if decisions.setdefault(route_key, (rho, triggered)) != (rho, triggered):
                            raise ValueError(f"Frozen R0 gate differs across methods for {route_key}")
                        sdedit = details["caps"][face]["sdedit"]
                        source = source_proofs[phase][f"{method}/{brief}-{seed}"]["caps"][face]
                        if source["route"] != row:
                            raise ValueError(f"Recorded route and source proof differ for {key}")
                        per_cap[key] = {**row, "guidance": sdedit.get("guidance"),
                                        "source_proof": {name: value for name, value in source.items()
                                                         if name != "route"}}
    registration = read_json(Path(experiment.output) / "candidate-registration.json")
    return {"repair": repaired, "caps": per_cap, "candidate_registration": registration}


def _write_csv(path, indexes, sources, seams, prompt, diagnosis, decision):
    rows = []
    for phase, phase_groups in indexes.items():
        for seed, cohorts in phase_groups.items():
            per_box = (diagnosis["per_box"] if phase == 0
                       else decision["candidates"][CANDIDATES[0]]["seeds"][str(seed)]["per_box"])
            for method, cases in cohorts.items():
                for brief, (job, metrics) in cases.items():
                    key = seed, method, brief
                    measures = per_box[brief][method]
                    sides = measures.get("native_sides", measures.get("cap_sides", {}))
                    shared = {"phase": phase, "seed": seed, "method": method, "brief_id": brief,
                              **sources[key], "score_sha256": file_hash(job.score)}
                    shared.update({f"seam_{name}_lpips": value for name, value in seams[key].items()})
                    for face, side in sides.items():
                        for field in ("near_energy", "reference_energy", "energy_ratio", "energy_ratio_state",
                                      "frozen_v1_side", "blurred"):
                            shared[f"{face}_{field}"] = side[field]
                    for face in CAP_FACES:
                        proof = prompt["caps"].get(f"{seed}/{method}/{brief}/{face}")
                        if proof is not None:
                            for field in ("rho_margin", "triggered", "gate_applied", "gamma", "guidance_mode"):
                                shared[f"{face}_{field}"] = proof[field]
                    for variant in VARIANTS:
                        scores = metrics[variant]
                        rows.append({**shared, "variant": variant, **scores, **cap_six(scores)})
    columns = list(dict.fromkeys(key for row in rows for key in row))
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def _export_examples(experiment, indexes, sources, output):
    size, _, faces, geometry_sha = _topology(experiment)
    topology = read_json(Path(experiment.geometry) / "topology.json")
    rectangles = {**{face: faces[face] for face in CAP_FACES}, **_rectangles(topology)}
    output.mkdir(parents=True, exist_ok=True)
    examples = {}
    for seed, briefs in ((42, ("E01-003",)), (1234, ("E01-001", "E01-003", "E01-007"))):
        cohorts = {method: indexes[1][seed][method] for method in ("k2", *CANDIDATES)}
        for brief in briefs:
            path = output / f"{brief}-seed-{seed}.png"
            headline = f"{brief} / seed {seed} / native pixels 1:1"
            examples[f"{seed}/{brief}"] = _board(
                path, headline, cohorts, seed, brief, rectangles, size, geometry_sha, sources, labels=LABELS,
            )
    write_json(output / "manifest.json", {"geometry_sha256": geometry_sha, "native_scale": 1, "examples": examples})
    return examples


def _margin_table(prompt):
    rows = []
    for seed in SEEDS:
        for brief in BRIEFS:
            for face in CAP_FACES:
                left, right = (prompt["caps"][f"{seed}/{method}/{brief}/{face}"] for method in CANDIDATES)
                route = lambda record: ("留白" if record["gate_applied"] else "K2") + f"／{record['gamma']:.2f}"
                rows.append((seed, brief, face, _number(left["rho_margin"], 6), route(left), route(right)))
    return _table(("种子", "盒", "盖", "ρ_margin", "S3a 路由／γ", "S3b 路由／γ"), rows)


def _diagnosis_tables(diagnosis):
    means = []
    baseline = diagnosis["means"]["k2"]
    for method, values in diagnosis["means"].items():
        measured = [_number(values[field]) for field in DIAGNOSTIC_METRICS]
        gaps = [_number(values[field] - baseline[field], signed=True) for field in DIAGNOSTIC_METRICS[:2]]
        means.append((LABELS[method], *measured, *gaps, _number(values["bottom_near_energy"], 6),
                      _number(values["bottom_reference_energy"], 6), _number(values["bottom_pooled"]["energy_ratio"]),
                      _number(values["bottom_mean_finite_ratio"]), values["bottom_n_finite_ratios"]))
    measurements = _table(("方法", *(DIAGNOSTIC_LABELS[field] for field in DIAGNOSTIC_METRICS),
                           "全盒条带 Δ", "B–Btm 条带 Δ", "底盖贴边能量", "底盖参考能量",
                           "底盖合并能量比", "底盖有限比值均值", "有限比值盒数"), means)
    rows = []
    for brief, cases in diagnosis["per_box"].items():
        for method, values in cases.items():
            side = values["native_sides"]["Btm"]
            rows.append((brief, LABELS[method], _number(values["stripe_index"]),
                         _number(values["back_bottom_stripe_index"]), _number(side["near_energy"], 6),
                         _number(side["reference_energy"], 6), _number(side["energy_ratio"])))
    by_box = _table(("盒", "方法", "全盒条带 v1", "B–Btm 条带 v1",
                     "底盖贴边能量", "底盖参考能量", "底盖能量比"), rows)
    return measurements, by_box


def _diagnosis_note(diagnosis):
    reference, text_only, shape_only = (diagnosis["means"][method] for method in DIAGNOSTICS)
    field = "stripe_index"
    text_gap = text_only[field] - reference[field]
    shape_gap = shape_only[field] - reference[field]
    outcome = ("本批单因素对照支持 S1b 带来较大的条带退步。"
               if shape_gap > max(text_gap, 0) else
               "本批单因素对照中，S1b 的全盒条带升幅没有超过词级修复和零。")
    return (
        f"相对 K2，原词级修复和替换 S1b 目标及起坡后的全盒条带 v1 变化分别为 "
        f"{text_gap:+.4f} 和 {shape_gap:+.4f}。{outcome}"
        "完整对照中同时记录 B–Btm 条带与底盖贴边、参考带能量。"
    )


def _native_tables(decision):
    summaries, marked = [], []
    for method in CANDIDATES:
        for seed in SEEDS:
            scope = decision["candidates"][method]["seeds"][str(seed)]
            review = scope["visual_review"]
            flags = [(brief, row["notes"]) for brief, row in review["samples"].items() if row["visible_artifact"]]
            summaries.append((seed, LABELS[method], len(review["samples"]), len(flags),
                              _verdict(scope["checks"]["fold_stripe"]["visual_passed"])))
            marked.extend((seed, LABELS[method], brief, _cell(notes)) for brief, notes in flags)
    return [
        _table(("种子", "候选", "原像素判读盒数", "标记盒数", "原生折线判读"), summaries),
        _table(("种子", "候选", "标记盒", "判读意见"), marked) if marked else "本批原生折线无标记盒。",
    ]


def _s3a_disadvantage(decision):
    outcome = decision["candidates"]["s3a"]
    gaps = [f"种子 {seed} 的 {FIELDS.get(row['metric'], row['metric'])}"
            for seed, scope in outcome["seeds"].items() for row in scope["failures"]]
    if not outcome["visual"]["passed"]:
        gaps.append("同批盖面盲评")
    return "S3a 未过项为" + "、".join(dict.fromkeys(gaps)) + "。"


def _render(diagnosis, decision, prompt, examples, indexes, seams, fold_scale=None):
    selected = decision["selected"]
    if selected is None:
        opening = "**S3a、S3b 均未晋级，保留 K2。** 本次为最后一次 DEV 验收，后续由 Claude 以 K2 启动 Step 2。"
    else:
        opening = f"**{LABELS[selected]} 晋级为 K3。** 两个 DEV 种子的五关、保护条款及同批盖面盲评均满足预登记条件。"
        if selected == "s3b":
            opening += _s3a_disadvantage(decision)
        elif decision["candidates"]["s3b"]["eligible"]:
            opening += "两档均合格，按预登记选择包含词级修复 v2 的 S3a。"
    triggered = {
        seed: sum(prompt["caps"][f"{seed}/s3a/{brief}/{face}"]["gate_applied"]
                  for brief in BRIEFS for face in CAP_FACES)
        for seed in SEEDS
    }
    regular = [row for row in prompt["caps"].values() if row["mode"] in CANDIDATES and not row["gate_applied"]]
    identical = sum(row["source_proof"]["rgb_equal_k2"] for row in regular)
    diagnostic_means, diagnostic_boxes = _diagnosis_tables(diagnosis)
    frozen = prompt["candidate_registration"]["commit"]
    lines = ["# E02 · S3 按盖分流验收", "", opening, "",
             f"候选实现和配置在首图生成前冻结于 `{frozen}`。"
             "种子 42、1234 和各自前十盒均属 DEV，确证性比较使用留出集。", "",
             "## 相对留白门控", "",
             "门控沿用任务 32 的 ρ_margin，阈值为 0.15。触发盖沿用 S1a 的边缘底色提示词，"
             "删去三个反留白短语并关闭 J3。其余盖沿用 K2 的提示词和各向同性 J3，"
             "以四边 9–12 mm 混池作为目标，3 mm 内硬保护，γ 为 0.40。", "",
             f"种子 42 有 {triggered[42]}/20 个盖触发，种子 1234 有 {triggered[1234]}/20 个盖触发。",
             f"两档共 {identical}/{len(regular)} 个未触发的盖与 K2 原像素一致。",
             "", _margin_table(prompt), "", f"[逐盖提示词、门控和采样证据]({PROMPTS})", "",
             "## 远景词修复 v2", "",
             "S3a 的留白盖使用词级修复 v2。在任务 32 词级删除之后，逐个短语反复剥除首尾的 "
             "of、on、over、in、with、the、a、an、and。空短语丢弃，短语全空时沿用回退词。"
             "S3b 的留白盖使用 K2 的整短语删除。下表展示十份简报的文本处理结果。", "",
             _table(("DEV 盒", "原侧面词", "K2 旧行为", "任务 32 v1", "S3a v2"),
                    ((brief, *(_cell(row[field]) for field in ("input", "k2", "v1", "v2")))
                     for brief, row in prompt["repair"].items())), "",
             "## 种子 42 的单因素诊断", "",
             "K2 + S1-0 只替换任务 32 的词级修复。K2 + S1b 只替换目标及起坡。"
             "两组均为归因对照，与晋级判定独立。", "", _diagnosis_note(diagnosis), "",
             "能量来自原条带 v1 的 4 px/mm 切向差平方。底盖贴边为 0–3 mm，参考为 9–12 mm。"
             "合并能量比先对每带取十盒同权均值再相除，有限比值均值先对逐盒比值求平均。", "",
             diagnostic_means, "", diagnostic_boxes, "",
             f"[逐盒诊断与 B–Btm 两侧能量]({DIAGNOSIS})", ""]
    for title, body in _gate_tables(decision, candidate_order=CANDIDATES, labels=LABELS):
        lines.extend((f"## {title}", "", body, ""))
    lines += ["## 原生折线原像素判读", ""]
    if fold_scale is not None:
        identity = fold_scale["formal_review_identity"].values()
        marked = sum(len(row["marked_panels"]) for row in identity)
        marked_exact = sum(len(row["marked_exact_k2_panels"]) for row in identity)
        lines += [f"首轮尺度核对中，{fold_scale['n_exact_panels']} 张板与已审查的 K2 逐字节一致，"
                  f"其中 {fold_scale['n_discordant_exact_panels']} 张的标记不同。借助历史原像素正负锚图，"
                  "另一位独立评审统一判读全部 40 张。正式关口以可独立辨认的贴折亮暗窄带或硬拼痕为准。"
                  f"正式标记的 {marked} 张板中，有 {marked_exact} 张和历史 K2 板逐字节一致。"
                  f" [判读尺度核对]({FOLD_SCALE})", ""]
    for table in _native_tables(decision):
        lines.extend((table, ""))
    blind = decision["blind"]
    lines += ["## 同批盖面盲评", "",
              "同一批 120 张盖面原像素图来自 K2、S3a、S3b，图片顺序混洗且去方法标签。"
              "盒级标记跨两个种子合并。", "",
              _table(("方法", "标记盒数／20", "标记盖数／40", "伪影类型"),
                     ((LABELS[method], row["marked_boxes"], row["marked_caps"], "、".join(row["types"]) or "—")
                      for method, row in blind["methods"].items())), "",
              "[完整关口和保护记录](cap-route-decision.json) · [盖面盲评回执](cap-route-blind-receipt.json)"
              " · [原生折线判读回执](cap-route-native-fold-reviews.json)", ""]
    for title, body in _seam_tables(indexes, seams, labels=LABELS, phase_names=PHASES):
        lines.extend((f"## {title}", "", body, ""))
    lines += [f"[逐盒双口径、逐缝 LPIPS 与运行时间 CSV]({RESULTS})", "", "## 原像素对比", "",
              "每列为同一盒的一种方法，展示完整顶底盖和 F–T、B–Btm 原生折线局部，裁切保留原像素。", ""]
    lines.extend(f"![{key} 原像素对比]({EXAMPLES}/{entry['file']})\n" for key, entry in examples.items())
    lines += [f"[原图哈希、裁切与板内坐标]({EXAMPLES}/manifest.json)", "", "## 复现", "",
              "```bash", "bash code/scripts/run_E02_cap_route.sh", "```", ""]
    return "\n".join(lines)


def package(experiment, decision, diagnostic_groups, groups, per_seam, *, docs=DOCS):
    """Write the complete verdict and native examples for the registered DEV roster."""
    if (decision["protocol"] != "e02-cap-route-dev-v1" or decision["complete"] is not True
            or decision["selected"] not in (None, *CANDIDATES)
            or decision["passed"] != (decision["selected"] is not None)
            or set(decision["candidates"]) != set(CANDIDATES)):
        raise ValueError("Task 33 package needs the completed registered DEV verdict")
    root = Path(experiment.output)
    indexes, sources = _phase_indexes(diagnostic_groups, groups, diagnostic_seed=42,
                                     diagnostic_methods=DIAGNOSTICS, methods=METHODS)
    seams = _seam_index(per_seam, sources)
    diagnosis = _diagnosis(indexes[0][42])
    prompt = _prompt_proof(experiment, indexes)
    examples = _export_examples(experiment, indexes, sources, root / EXAMPLES)
    _write_csv(root / RESULTS, indexes, sources, seams, prompt, diagnosis, decision)
    write_json(root / DIAGNOSIS, diagnosis)
    write_json(root / PROMPTS, prompt)
    audit = root / "fold-custody/calibration.json"
    if not audit.is_file() and docs is not None:
        audit = Path(docs) / FOLD_SCALE
    fold_scale = read_json(audit) if audit.is_file() else None
    temporary = root / f".{REPORT}.{os.getpid()}.tmp"
    rendered = _render(diagnosis, decision, prompt, examples, indexes, seams, fold_scale=fold_scale)
    temporary.write_text(rendered, encoding="utf-8")
    temporary.replace(root / REPORT)
    artifacts = (REPORT, RESULTS, DIAGNOSIS, PROMPTS, f"{EXAMPLES}/manifest.json",
                 *(f"{EXAMPLES}/{row['file']}" for row in examples.values()))
    if fold_scale is not None:
        write_json(root / FOLD_SCALE, fold_scale)
        artifacts += (FOLD_SCALE,)
    if docs is not None:
        for name in artifacts:
            target = Path(docs) / name
            if target.resolve() != (root / name).resolve():
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(root / name, target)
    return artifacts
