"""Archive Task 32 DEV results, registered gates and native-pixel examples."""

import csv
from math import isclose, isfinite
import os
from pathlib import Path
from shutil import copyfile
from statistics import fmean

from PIL import Image, ImageDraw, ImageFont

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02 import VARIANTS, score_input
from .e02_capfix_eval import cap_six
from .e02_cap_seam_eval import (
    BLANK_MARGIN_BOXES, BRIEFS, CANDIDATES, CAP_FACES, DIAGNOSTIC_METHODS, METHODS, SEEDS, _index,
)
from .e02_matched_report import CHECKS, LABELS as _LABELS, _number, _rectangles, _table
from .e02_ring_k1_visual import _atlas_rgb, _topology
from .methods.v3_cap_seam_prompts import cap_local_side_wordwise
from .methods.v3_joint_cap_prompts import cap_local_side


REPORT = "CAP-SEAM.md"
RESULTS = "results-cap-seam.csv"
DECISION = "cap-seam-decision.json"
DIAGNOSIS = "cap-seam-stage0.json"
PROMPTS = "cap-seam-prompt-proof.json"
EXAMPLES = "cap-seam-examples"
DOCS = Path("docs/experiments/E02")
LABELS = {**_LABELS, "j0": "J0", "j1": "J1", "j3_g020": "J3 γ=0.20",
          "k1_noj3": "K1 γ=0", "k1_g030": "K1 γ=0.30", "s1": "S1", "s2": "S2"}
FIELDS = {
    "scope": "范围", "non_native_7_sdr": "七缝 SDR", "non_native_7_lpips": "七缝 LPIPS",
    "bleed_fill_pct": "原出血率 %", "bleed_fill_v2_pct": "M3 出血率 %",
    "stripe_index": "条带 v1", "clip_score": "CLIPScore", "top_seam_lpips": "顶缝 LPIPS",
    "bottom_seam_lpips": "底缝 LPIPS", "cap_6_lpips": "盖侧六缝 LPIPS",
    "cap_6_delta_e00": "盖侧 ΔE00", "cap_blurred_side_rate": "盖面侧糊边率",
    "cap_energy_0_3mm": "0–3 mm 能量", "visible_artifact": "原生折线伪影",
    "seconds_or_peak_mib": "逐盒耗时／显存",
}


def _phase_indexes(phase0_groups, groups, *, diagnostic_seed=1234,
                   diagnostic_methods=DIAGNOSTIC_METHODS, methods=METHODS):
    if set(phase0_groups) == {diagnostic_seed}:
        phase0_groups = phase0_groups[diagnostic_seed]
    if set(groups) != set(SEEDS):
        raise ValueError("Task 32 report needs both registered DEV seeds")
    indexes = {0: {diagnostic_seed: _index(phase0_groups, diagnostic_seed, diagnostic_methods)},
               1: {seed: _index(groups[seed], seed, methods) for seed in SEEDS}}
    sources = {}
    for phase_groups in indexes.values():
        for seed, cohorts in phase_groups.items():
            for method, cases in cohorts.items():
                for brief, (job, scores) in cases.items():
                    evidence = score_input(job)
                    key = (seed, method, brief)
                    if (read_json(job.score) != {"input": evidence, "variants": scores}
                            or (key in sources and sources[key] != evidence)):
                        raise ValueError(f"Task 32 source or metric record changed: {job.score}")
                    sources[key] = evidence
    return indexes, sources


def _seam_index(rows, source_keys):
    index = {key: {} for key in source_keys}
    for row in rows:
        key = (row["seed"], row["method"], row["brief_id"])
        name, value = row["seam"], row["lpips"]
        if key not in index or name != f"{row['face_a']}-{row['face_b']}" or not isfinite(value):
            raise ValueError(f"Unexpected Task 32 seam record {key}/{name}")
        previous = index[key].get(name)
        if previous is not None and not isclose(previous, value, abs_tol=2e-6, rel_tol=1e-5):
            raise ValueError(f"Conflicting LPIPS records for {key}/{name}")
        index[key][name] = value
    expected = next(iter(index.values())).keys()
    if len(expected) != 12 or any(values.keys() != expected for values in index.values()):
        raise ValueError("Task 32 needs all twelve registered seams of every source")
    return index


def _prompt_proof(experiment, stage1):
    if tuple(brief["id"] for brief in experiment.briefs) != BRIEFS:
        raise ValueError("Prompt repair reporting requires the ten registered DEV briefs")
    repaired = {
        brief["id"]: {"input": brief["side_prompt"], "before": cap_local_side(brief["side_prompt"]),
                      "after": cap_local_side_wordwise(brief["side_prompt"])}
        for brief in experiment.briefs
    }
    per_cap = {}
    for seed, cohorts in stage1.items():
        for method in CANDIDATES:
            for brief, (job, _) in cohorts[method].items():
                details = read_json(job.atlas.metadata)["details"]
                records = details["cap_seam_prompts"]
                if set(records) != set(CAP_FACES):
                    raise ValueError(f"Incomplete cap prompt evidence for {method}/{seed}/{brief}")
                for face in CAP_FACES:
                    text = records[face]
                    if type(text["triggered"]) is not bool or text["triggered"] != (text["rho_margin"] is not None and text["rho_margin"] < 0.15):
                        raise ValueError(f"Incorrect relative-margin gate for {method}/{seed}/{brief}/{face}")
                    sdedit = details["caps"][face]["sdedit"]
                    per_cap[f"{seed}/{method}/{brief}/{face}"] = {
                        **text, "guidance": sdedit.get("guidance"), "boundary_attention": sdedit.get("boundary_attention"),
                    }
    return {"repair": repaired, "caps": per_cap}


def _write_csv(path, indexes, sources, seams, prompt, decision):
    rows = []
    for phase, phase_groups in indexes.items():
        for seed, cohorts in phase_groups.items():
            per_box = decision["candidates"]["s1"]["seeds"][str(seed)]["per_box"] if phase == 1 else {}
            for method, cases in cohorts.items():
                for brief, (job, metrics) in cases.items():
                    key = seed, method, brief
                    measures = per_box.get(brief, {}).get(method, {})
                    shared = {"phase": phase, "seed": seed, "method": method, "brief_id": brief,
                              **sources[key], "score_sha256": file_hash(job.score)}
                    shared.update({f"seam_{name}_lpips": value for name, value in seams[key].items()})
                    if "cap_sides" in measures:
                        for face, side in measures["cap_sides"].items():
                            for field in ("near_energy", "reference_energy", "blurred"):
                                shared[f"{face}_{field}"] = side[field]
                    if phase == 1 and method in CANDIDATES:
                        for face in CAP_FACES:
                            text = prompt["caps"][f"{seed}/{method}/{brief}/{face}"]
                            shared[f"{face}_rho_margin"] = text["rho_margin"]
                            shared[f"{face}_triggered"] = text["triggered"]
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


def _board(path, headline, cohorts, seed, brief, rectangles, size, geometry_sha, sources, *, labels=LABELS):
    gap, line = 12, 23
    width = max(rect[2] - rect[0] for rect in rectangles.values())
    height = gap + line * 2 + sum(rect[3] - rect[1] + line + gap for rect in rectangles.values())
    board = Image.new("RGB", (gap + len(cohorts) * (width + gap), height), "white")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=15)
    draw.text((gap, 4), headline, fill="black", font=font)
    hashes, windows = {}, {}
    for col, (method, cases) in enumerate(cohorts.items()):
        job, _ = cases[brief]
        identity = sources[seed, method, brief]
        if identity["geometry_sha256"] != geometry_sha:
            raise ValueError("Task 32 native crop geometry differs from the bound atlas")
        raw_sha256 = identity["atlas_sha256"]
        atlas = _atlas_rgb(job.atlas.path, raw_sha256, size)
        hashes[method] = raw_sha256
        x, y = gap + col * (width + gap), gap + line * 2
        draw.text((x, line + 4), labels[method], fill="black", font=font)
        windows[method] = {}
        for face, rect in rectangles.items():
            draw.text((x, y), face, fill="black", font=font)
            y += line
            crop = atlas.crop(rect)
            board.paste(crop, (x, y))
            windows[method][face] = [x, y, x + crop.width, y + crop.height]
            y += crop.height + gap
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    board.save(temporary, format="PNG", optimize=True)
    temporary.replace(path)
    return {"file": path.name, "sha256": file_hash(path), "raw_sha256": hashes,
            "atlas_rectangles": rectangles, "board_windows": windows}


def _export_examples(experiment, indexes, sources, output):
    size, _, faces, geometry_sha = _topology(experiment)
    topology = read_json(Path(experiment.geometry) / "topology.json")
    output.mkdir(parents=True, exist_ok=True)
    examples = {}
    seed = 1234
    for phase, methods, briefs, rectangles in (
        (0, DIAGNOSTIC_METHODS, ("E01-003", "E01-004"), _rectangles(topology)),
        (1, ("k2", *CANDIDATES), BLANK_MARGIN_BOXES, {face: faces[face] for face in CAP_FACES}),
    ):
        cohorts = {method: indexes[phase][seed][method] for method in methods}
        for brief in briefs:
            path = output / f"phase-{phase}-{brief}-seed-{seed}.png"
            headline = f"{brief} / seed {seed} / phase {phase} / native pixels 1:1"
            examples[f"{phase}/{seed}/{brief}"] = _board(
                path, headline, cohorts, seed, brief, rectangles, size, geometry_sha, sources,
            )
    write_json(output / "manifest.json", {"geometry_sha256": geometry_sha, "native_scale": 1, "examples": examples})
    return examples


def _verdict(value):
    return "待判读" if value is None else "通过" if value else "未过"


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def _stage0_table(diag):
    fields = diag["fields"]
    rows = []
    for name, entry in diag["strata"].items():
        label = "留白边带" if name == "blank_margin" else "其余"
        for method in diag["methods"]:
            rows.append((label, entry["n_caps"], LABELS[method],
                         *(_number(entry["methods"][method][field]) for field in fields)))
    return _table(("盖面组", "盖数", "方法", *(FIELDS[field] for field in fields)), rows)


def _gate_tables(decision, *, candidate_order=CANDIDATES, labels=LABELS):
    candidates = decision["candidates"]
    score_fields = ("non_native_7_sdr", "non_native_7_lpips", "bleed_fill_pct", "bleed_fill_v2_pct",
                    "stripe_index", "clip_score", "cap_6_lpips", "cap_6_delta_e00")
    means, gates, limits, protection, failures = [], [], [], [], []
    for seed in SEEDS:
        scope = candidates[candidate_order[0]]["seeds"][str(seed)]
        for method, data in scope["means"].items():
            boxes = [case[method] for case in scope["per_box"].values()]
            means.append((seed, labels[method], *(_number(data[field]) for field in score_fields),
                          _number(data["elapsed_seconds"], 2),
                          _number(max(box["elapsed_seconds"] for box in boxes), 2),
                          _number(max(box["peak_memory_mib"] for box in boxes), 0)))
        for method in candidate_order:
            row = candidates[method]["seeds"][str(seed)]
            checks = row["checks"]
            gates.append((seed, labels[method], *(_verdict(checks[key]["passed"]) for key in CHECKS),
                          _verdict(row["protected_passed"])))
            limits.append((seed, labels[method], _number(checks["fold_stripe"]["threshold"]),
                           _verdict(checks["fold_stripe"]["visual_passed"]), _number(checks["clip"]["minimum"])))
            for field, check in row["protection"].items():
                protection.append((seed, labels[method], FIELDS[field], _number(check["value"], 6),
                                   _number(check["limit"], 6), _verdict(check["passed"])))
            for item in row["failures"]:
                field = FIELDS.get(item["metric"], item["metric"])
                affected = [box["brief_id"] for box in item["adverse_boxes"]]
                failures.append((seed, labels[method], field, labels.get(item.get("comparison"), item.get("comparison")) or "—",
                                 _number(item.get("value"), 6), _number(item.get("limit"), 6), "、".join(affected) or "—"))
    return [
        ("候选与基线", _table(("种子", "方法", *(FIELDS[field] for field in score_fields),
                             "平均 s", "最慢盒 s", "峰值 MiB"), means)),
        ("冻结五关", _table(("种子", "候选", *CHECKS.values(), "保护条款"), gates)),
        ("条带与 CLIPScore 下限", _table(("种子", "候选", "条带 v1 上限", "原像素折线判读", "CLIPScore 下限"), limits)),
        ("保护条款", _table(("种子", "候选", "指标", "实测", "阈值", "结论"), protection)),
        ("未过项及逐盒差距", _table(("种子", "候选", "未过指标", "参照", "实测", "阈值", "涉及盒"), failures)
         if failures else "本次数值关口和保护条款均通过。"),
    ]


def _seam_tables(indexes, seams, *, labels=LABELS, phase_names=None):
    names = sorted(next(iter(seams.values())))
    for phase, phase_groups in indexes.items():
        for seed, cohorts in phase_groups.items():
            methods = tuple(cohorts)
            rows = ((name, *(_number(fmean(seams[seed, method, brief][name] for brief in BRIEFS))
                              for method in methods)) for name in names)
            phase_name = f"阶段 {phase}" if phase_names is None else phase_names[phase]
            yield f"{phase_name}、种子 {seed} 的逐缝 LPIPS", _table(
                ("缝", *(labels[method] for method in methods)), rows,
            )


def _margin_tables(prompt):
    rows = []
    for seed in SEEDS:
        for brief in BRIEFS:
            for face in CAP_FACES:
                evidence = [prompt["caps"][f"{seed}/{method}/{brief}/{face}"] for method in CANDIDATES]
                rows.append((seed, brief, face, *(
                    f"{_number(record['rho_margin'], 6)}／{'触发' if record['triggered'] else '常规'}"
                    for record in evidence)))
    return _table(("种子", "盒", "盖", "S1 比值／路由", "S2 比值／路由"), rows)


def _attention_note(prompt):
    traces = [item["boundary_attention"] for item in prompt["caps"].values() if item["boundary_attention"]]
    active = sorted({layer for trace in traces for layer in trace["active_layers"]})
    steps = sorted({step for trace in traces for step in trace["steps_one_based"]})
    blocks = sorted({".".join(layer.split(".")[:2]) for layer in active})
    return (
        f"S2 的边带偏置以各盖实际 SDEdit 第 4–20 步为准。{len(traces)} 个盖记录了配置，"
        f"实际自注意力执行位置为 {', '.join(blocks) or '—'} 的 {len(active)} 层，"
        f"执行步为 {', '.join(map(str, steps)) or '—'}。当前 SDXL inpaint 的 up_blocks.2 为 UpBlock2D。"
    )


def _render(diag, decision, prompt, examples, indexes, seams):
    complete, selected = decision["complete"], decision["selected"]
    if not complete:
        opening = "**待判读。** 冻结数值已汇总，盖面盲评与原生折线判读回执齐备后确定晋级。"
    elif selected is None:
        opening = "**S1、S2 均未晋级。** 按任务书结束 DEV 验收，由 Claude 和作者决定后续。"
    else:
        opening = f"**{LABELS[selected]} 晋级。** 已按两个 DEV 种子的完整五关、保护条款和同批盖面盲评判定。"
    blank = diag["strata"]["blank_margin"]["methods"]
    prompt_gap = blank["k1_noj3"]["cap_6_lpips"] - blank["j0"]["cap_6_lpips"]
    full_gap = blank["k2"]["cap_6_lpips"] - blank["j0"]["cap_6_lpips"]
    diagnosis_note = (f"留白组中，K1 关闭 J3 时相对 J0 的盖侧六缝 LPIPS 增量为 {prompt_gap:+.4f}，"
                      f"K2 相对 J0 为 {full_gap:+.4f}。")
    if full_gap > 0:
        diagnosis_note += f"前一个增量占后一个增量的 {100*prompt_gap/full_gap:.1f}%。"
    registration = prompt.get("candidate_registration")
    freeze_note = f"候选实现和配置以 `{registration['commit']}` 在生成前冻结。" if registration else ""
    lines = ["# E02 · 盖侧非原生缝 S1/S2 验收", "", opening, "",
             "这两个种子都已用于开发。确证性比较使用留出集。", "", freeze_note, "",
             "## 阶段 0 的归因对照", "",
             "种子 1234 复用 R0、J0 和 K2 归档。四个中间点沿用旧提示词及任务书列出的引导强度。"
             "E01-001、003、007 的六个盖组成留白边带组，其余 14 个盖单列。",
             "", _stage0_table(diag), "", diagnosis_note, "", f"[阶段 0 逐盒分组与数据]({DIAGNOSIS})", "",
             "## 盖面提示词修复", "",
             "从简报侧面提示词按词移除远景构图词。短语为空时丢弃，所有短语均为空时使用原回退词。",
             "", _table(("DEV 盒", "原侧面词", "修复前", "修复后"),
                        ((brief, _cell(row["input"]), _cell(row["before"]), _cell(row["after"]))
                         for brief, row in prompt["repair"].items())), "",
             "## 相对留白门控与采样证据", "",
             "以同任务 29 的 4 px/mm RGB 切向差平方计纹理能量。分子对盖的四条邻边等权，"
             "取邻边 0–5 mm 带。分母在环带侧面各边排除 5 mm 后按像素合并。0/0 记为 0。"
             "只在 ρ_margin 小于 0.15 时替换满铺词并移除反留白的三个负向短语。",
             "", _margin_tables(prompt), "",
             "S1 先分别取得四条冻结边带的 0–6 mm 和 9–12 mm 高通标准差。取各方向、各边的较小者，"
             "按反距离平方插值。起坡为 3–7 mm 升余弦。γ 为 0.40，引导使用原 J3 的完整 DDIM 索引 "
             "6、8、10、12、14、16、18、20、22。",
             "", _attention_note(prompt), "", f"[逐盖门控、编码与采样证据]({PROMPTS})", ""]
    for title, body in _gate_tables(decision):
        lines.extend((f"## {title}", "", body, ""))
    blind = decision["blind"]
    lines += ["## 同批盖面盲评", ""]
    if blind["complete"]:
        lines += ["同一名独立 Codex 图像评审按随机顺序判读 K2、S1、S2 的 120 个匿名原像素盖。"
                  "盒级标记跨两个种子合并。",
                  "", _table(("方法", "标记盒数／20", "标记盖数／40", "伪影类型"),
                             ((LABELS[method], row["marked_boxes"], row["marked_caps"],
                               "、".join(row["types"]) or "—") for method, row in blind["methods"].items())), ""]
    else:
        lines += ["同批盖面盲评回执待齐。", ""]
    if complete:
        lines += [f"[完整关口、保护与判读记录]({DECISION}) · [匿名盖面回执](cap-seam-blind-receipt.json)"
                  " · [原生折线回执](cap-seam-native-fold-reviews.json)", ""]
    for title, body in _seam_tables(indexes, seams):
        lines.extend((f"## {title}", "", body, ""))
    lines += [f"[双口径逐盒、逐缝与运行时间 CSV]({RESULTS})", "", "## 原像素对比", "",
              "阶段 0 在两个分组各展示一个盒，逐列裁取 F–T 与 B–Btm 的原生折线条带。"
              "阶段 1 展示种子 1234 的 E01-001、003、007，每列分别为 K2、S1、S2 的顶底盖。",
              "所有裁图均保留原像素比例。", ""]
    for key, image in examples.items():
        lines += [f"![{key} 原像素对照]({EXAMPLES}/{image['file']})", ""]
    lines += [f"[原图哈希、裁切与板内坐标]({EXAMPLES}/manifest.json)", "", "## 复现", "",
              "```bash", "bash code/scripts/run_E02_cap_seam.sh", "```", ""]
    return "\n".join(lines)


def package(experiment, diag, decision, phase0_groups, groups, per_seam, *, docs=DOCS):
    """Write measured artifacts to the data disk and publish only a completed verdict."""
    if (decision["protocol"] != "e02-cap-seam-dev-v1" or not isinstance(decision["complete"], bool)
            or decision["selected"] not in (None, *CANDIDATES) or decision["passed"] != (decision["selected"] is not None)
            or (not decision["complete"] and decision["selected"] is not None)
            or diag["seed"] != 1234 or tuple(diag["methods"]) != DIAGNOSTIC_METHODS):
        raise ValueError("Invalid Task 32 DEV report inputs")
    root = Path(experiment.output)
    root.mkdir(parents=True, exist_ok=True)
    indexes, sources = _phase_indexes(phase0_groups, groups)
    seams = _seam_index(per_seam, sources)
    prompt = _prompt_proof(experiment, indexes[1])
    registration = root / "candidate-registration.json"
    if registration.is_file():
        prompt["candidate_registration"] = read_json(registration)
    examples = _export_examples(experiment, indexes, sources, root / EXAMPLES)
    _write_csv(root / RESULTS, indexes, sources, seams, prompt, decision)
    write_json(root / DIAGNOSIS, diag)
    write_json(root / PROMPTS, prompt)
    completed = decision["complete"]
    report = REPORT if completed else "CAP-SEAM-PREVIEW.md"
    verdict = DECISION if completed else "cap-seam-preview.json"
    rendered = _render(diag, decision, prompt, examples, indexes, seams)
    temporary = root / f".{report}.{os.getpid()}.tmp"
    temporary.write_text(rendered, encoding="utf-8")
    temporary.replace(root / report)
    write_json(root / verdict, decision)
    artifacts = (report, RESULTS, verdict, DIAGNOSIS, PROMPTS, f"{EXAMPLES}/manifest.json",
                 *(f"{EXAMPLES}/{row['file']}" for row in examples.values()))
    if completed and docs is not None:
        for name in artifacts:
            target = Path(docs) / name
            if target.resolve() != (root / name).resolve():
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(root / name, target)
    return artifacts
