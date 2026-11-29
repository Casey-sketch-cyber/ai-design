"""Package the Task 30 DEV gate, prompt audit and frozen texture diagnostics."""

import csv
from hashlib import sha256
from io import BytesIO
from math import isclose, isfinite
import os
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw, ImageFont

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02 import BENCHMARK_BASELINES, VARIANTS, score_input
from .e02_ring_k1_diagnostic import BRIEFS, SEEDS, measure_box, summarize_boxes
from .e02_visual import _native_creases
from .metrics.physical import PIXELS_PER_MM, STRIPE_MM, STRIPE_REFERENCE_OFFSET_MM, PhysicalEvaluator


MATCHED = "b2_regional_m"
METHODS = ("k2", *BENCHMARK_BASELINES, MATCHED)
COLUMNS = ("b2_regional", MATCHED, "k2")
EXAMPLES = ("E01-004", "E01-009")
FACES = ("L", "F", "R", "B", "T", "Btm")
LABELS = {
    "k2": "K2", "b2": "B2", "b2_post": "B2-post", "b2_regional": "B2-regional",
    "b3": "SyncMVD", "b4": "Paint3D", MATCHED: "B2-regional-M",
}
FIELDS = {
    "non_native_7_sdr": "七缝 SDR",
    "non_native_7_lpips": "七缝 LPIPS",
    "bleed_fill_pct": "原出血 %",
    "bleed_fill_v2_pct": "M3 出血 %",
    "stripe_index": "条带 v1",
    "clip_score": "CLIPScore",
    "elapsed_seconds": "耗时 s",
    "peak_memory_mib": "显存 MiB",
}
CHECKS = {
    "seven_folded_seams": "1 七缝",
    "bleed": "2 双出血",
    "fold_stripe": "3 条带／目视",
    "clip": "4 CLIPScore",
    "runtime": "5 耗时／显存",
}
REPORT = "MATCHED-BASELINE.md"
DECISION = "matched-baseline-decision.json"
PROMPTS = "matched-baseline-prompts.json"
DUAL = "matched-baseline-dual"
BOARDS = "matched-baseline-examples"
DOCS = Path("docs/experiments/E02")


def _sources(groups):
    if set(groups) != set(SEEDS):
        raise ValueError("Task 30 requires both registered DEV seeds")
    sources = {}
    for seed in SEEDS:
        if set(groups[seed]) != set(METHODS):
            raise ValueError(f"Task 30 source methods are incomplete or unexpected for seed {seed}")
        for method in METHODS:
            entries = groups[seed][method]
            if sorted(job.atlas.brief["id"] for job, _ in entries) != list(BRIEFS):
                raise ValueError(f"Task 30 requires one source per DEV brief for {method}/{seed}")
            for job, variants in entries:
                atlas = job.atlas
                if atlas.seed != seed or atlas.method != method:
                    raise ValueError(f"Source method/seed differs from its group: {atlas.identifier}")
                identity = score_input(job)
                if read_json(job.score) != {"input": identity, "variants": variants}:
                    raise ValueError(f"Frozen dual-side input is not the archived score: {job.score}")
                sources[seed, method, atlas.brief["id"]] = (atlas, variants, identity, file_hash(job.score))
    return sources


def _prompt_check(proof, sources):
    expected = {f"{seed}/{brief}" for seed in SEEDS for brief in BRIEFS}
    if (proof["protocol"] != "e02-k2-matched-prompts-v1" or proof["all_equal"] is not True
            or proof["n_faces"] != 120 or proof["n_strings"] != 240 or set(proof["pairs"]) != expected):
        raise ValueError("Prompt evidence does not cover each Task 30 DEV face")
    for seed in SEEDS:
        for brief in BRIEFS:
            item = proof["pairs"][f"{seed}/{brief}"]
            _, _, original, _ = sources[seed, "k2", brief]
            _, _, matched, _ = sources[seed, MATCHED, brief]
            if (item["k2_run_sha256"] != original["run_sha256"]
                    or item["matched_run_sha256"] != matched["run_sha256"]
                    or item["matched_raw_sha256"] != matched["atlas_sha256"]
                    or set(item["faces"]) != set(FACES)):
                raise ValueError(f"Prompt evidence source mismatch at {brief}/{seed}")
            for face in FACES:
                encoded = item["faces"][face]
                original_text = encoded["k2"]
                if (encoded["matched"] != original_text or set(original_text) != {"positive", "negative"}
                        or any(len(value) != 64 or set(value) - set("0123456789abcdef")
                               for value in original_text.values())):
                    raise ValueError(f"Prompt SHA-256 mismatch at {brief}/{seed}/{face}")


def _write_csv(path, rows):
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def _diagnostics(sources, dest):
    evaluators, boxes, sides = {}, [], []
    summary = {str(seed): {} for seed in SEEDS}
    for seed in SEEDS:
        for method in METHODS:
            cohort = []
            for brief in BRIEFS:
                atlas, variants, identity, score_sha = sources[seed, method, brief]
                if atlas.geometry not in evaluators:
                    evaluators[atlas.geometry] = PhysicalEvaluator(atlas.geometry)
                result = measure_box(evaluators[atlas.geometry], atlas.path)
                for variant in VARIANTS:
                    if not isclose(result["frozen_v1"], variants[variant]["stripe_index"],
                                   rel_tol=1e-12, abs_tol=1e-12):
                        raise ValueError(f"Recalculated frozen v1 differs for {method}/{seed}/{brief}/{variant}")
                if file_hash(atlas.path) != identity["atlas_sha256"]:
                    raise ValueError(f"An atlas changed during the frozen measurement: {atlas.path}")
                binding = {"seed": seed, "method": method, "brief_id": brief, "score_sha256": score_sha,
                           "raw_sha256": identity["atlas_sha256"], "geometry_sha256": identity["geometry_sha256"]}
                sides.extend({**binding, **row} for row in result.pop("sides"))
                cohort.append({**binding, **result})
            boxes.extend(cohort)
            summary[str(seed)][method] = summarize_boxes(cohort)
    dest.mkdir(parents=True, exist_ok=True)
    _write_csv(dest / "boxes.csv", boxes)
    _write_csv(dest / "sides.csv", sides)
    write_json(dest / "summary.json", {
        "descriptive_only": True, "n_boxes": len(boxes), "n_sides": len(sides),
        "definition_sha256": file_hash(Path(__file__).with_name("e02_ring_k1_diagnostic.py")),
        "pixels_per_mm": PIXELS_PER_MM, "near_mm": [0, STRIPE_MM],
        "reference_mm": [STRIPE_REFERENCE_OFFSET_MM, STRIPE_REFERENCE_OFFSET_MM + STRIPE_MM],
        "denominator_floor": None, "blur_ratio_threshold": 0.5, "summary": summary,
    })
    return summary


def _rectangles(topology):
    chart = topology["image"]
    scale = float(chart["pixels_per_mm"])
    depth = round(12 * scale)
    width = round(28 * scale)
    folds = (("F", "T"), ("B", "Btm"))
    rectangles = {}
    for face, neighbor, ((x0, y0), (x1, y1)) in _native_creases(topology):
        group = next((pair for pair in folds if {face, neighbor} == set(pair)), None)
        if group is None:
            continue
        if y0 != y1 or x0 == x1:
            raise ValueError("Expected a horizontal crease for each registered lid")
        left, right = sorted((x0, x1))
        edge_width = min(width, right - left)
        mid = left + (right - left - edge_width) // 2
        rect = (mid, y0 - depth, mid + edge_width, y0 + depth)
        if not (0 <= rect[0] < rect[2] <= chart["width"] and 0 <= rect[1] < rect[3] <= chart["height"]):
            raise ValueError("Example rectangle is outside the original atlas")
        rectangles["-".join(group)] = rect
    names = tuple("-".join(pair) for pair in folds)
    if set(rectangles) != set(names):
        raise ValueError("Task 30 native example creases are missing")
    return {name: rectangles[name] for name in names}


def _board(sources, seed, brief, topology, geometry_sha, rectangles, path):
    chart = topology["image"]
    size = chart["width"], chart["height"]
    gap, line = 12, 22
    width = max(rect[2] - rect[0] for rect in rectangles.values())
    height = gap + line * 2 + sum(rect[3] - rect[1] + line + gap for rect in rectangles.values())
    canvas = Image.new("RGB", (gap + len(COLUMNS) * (width + gap), height), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=14)
    ink = (29, 43, 56)
    draw.text((gap, 5), f"{brief} / seed {seed} / native atlas pixels 1:1", fill=ink, font=font)
    raw_hashes, windows = {}, {}
    for col, method in enumerate(COLUMNS):
        atlas, _, identity, _ = sources[seed, method, brief]
        payload = Path(atlas.path).read_bytes()
        if sha256(payload).hexdigest() != identity["atlas_sha256"] or identity["geometry_sha256"] != geometry_sha:
            raise ValueError(f"Native example input changed: {atlas.path}")
        raw_hashes[method] = identity["atlas_sha256"]
        x = gap + col * (width + gap)
        draw.text((x, line + 4), LABELS[method], fill=ink, font=font)
        y = gap + line * 2
        windows[method] = {}
        with Image.open(BytesIO(payload)) as source:
            if source.size != size or source.mode != "RGB":
                raise ValueError(f"Native example pixels have unexpected dimensions/mode: {atlas.path}")
            for fold, rect in rectangles.items():
                draw.text((x, y), fold, fill=ink, font=font)
                y += line
                crop = source.crop(rect)
                canvas.paste(crop, (x, y))
                windows[method][fold] = [x, y, x + crop.width, y + crop.height]
                y += crop.height + gap
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    canvas.save(temporary, format="PNG", optimize=True)
    temporary.replace(path)
    return {"file": path.name, "sha256": file_hash(path), "raw_sha256": raw_hashes, "board_windows": windows}


def _examples(experiment, sources, dest):
    topology_path = Path(experiment.geometry) / "topology.json"
    topology = read_json(topology_path)
    geometry_sha = file_hash(topology_path)
    rectangles = _rectangles(topology)
    dest.mkdir(parents=True, exist_ok=True)
    examples = {}
    for seed in SEEDS:
        for brief in EXAMPLES:
            path = dest / f"{brief}-seed-{seed}.png"
            examples[f"{seed}/{brief}"] = _board(sources, seed, brief, topology, geometry_sha, rectangles, path)
    write_json(dest / "manifest.json", {
        "geometry_sha256": geometry_sha, "columns": list(COLUMNS), "native_scale": 1,
        "native_atlas_rects": {key: list(value) for key, value in rectangles.items()}, "examples": examples,
    })
    return examples


def _table(headings, rows):
    row = lambda values: "| " + " | ".join(map(str, values)) + " |"
    return "\n".join((row(headings), row(["---"] * len(headings)), *(row(values) for values in rows)))


def _number(value, digits=4, *, signed=False):
    if value is None:
        return "—"
    if not isfinite(value):
        raise ValueError("Nonfinite numerical report value")
    return format(value, f"{'+' if signed else ''}.{digits}f")


def _pass(value):
    return "通过" if value else "未过"


def _report(decision, proof, dual, examples):
    seeds = [decision["seeds"][str(seed)] for seed in SEEDS]
    branch = decision["branch"]
    opening = ("**走 A。** K2 在两个 DEV 种子上都通过加入 B2-regional-M 后的五条关口。"
               "按任务书修订 Step 2 预登记并继续后续阶段。" if branch == "A" else
               "**走 B。** K2 在加入 B2-regional-M 后至少有一条关口未通过。"
               "按任务书在 DEV 复核处停止，Full 及消融留待 Claude 决定。")
    notes = proof["source_notes"]
    sample = proof["pairs"]["42/E01-001"]["faces"]
    lines = [
        "# E02 · B2-regional-M 提示词匹配基线", "", opening, "",
        "## 提示词 SHA-256 核验", "",
        "用 E01-001 至 E01-010 与种子 42、1234 作 DEV 复核。K2 使用任务 24 的归档结果。"
        "B2-regional-M 沿用原 B2-regional 的平面刀版、ControlNet、30 步 DDIM、区域权重、LUT 与印前复位。",
        "", notes["lateral"], "", notes["caps"], "", notes["pooled"] + " K2 双盖沿用自身的 pooled 条件和盖面处理流程。", "",
        f"{len(proof['pairs'])} 个归档对共核验 {proof['n_faces']} 个面和 {proof['n_strings']} 个正负向输入。"
        "每个面的两项 SHA-256 都一致。下表列出种子 42 的 E01-001。 "
        f"[全部文本核验]({PROMPTS})", "",
        _table(("面", "K2 与匹配基线的正向 SHA-256", "K2 与匹配基线的负向 SHA-256"),
               ((face, f"`{sample[face]['k2']['positive']}`", f"`{sample[face]['k2']['negative']}`")
                for face in FACES)), "",
        "## 冻结五关重判", "",
        "每个种子以同一批 10 盒的 preflight 分数取均值。七缝 SDR、LPIPS 和两种出血指标各自与 "
        "B2-regional、B2-post、B2-regional-M 严格比较。条带 v1 数值上限取六组基线最低均值的 1.2 倍。"
        "原像素折线判读沿用任务 24 的指纹绑定记录。", "",
        _table(("种子", *CHECKS.values(), "通过数"),
               ((entry["seed"], *(_pass(entry["checks"][name]["passed"]) for name in CHECKS),
                 f"{sum(item['passed'] for item in entry['checks'].values())}/5") for entry in seeds)), "",
        _table(("种子", "配置", *FIELDS.values()),
               ((entry["seed"], LABELS[method],
                 *(_number(entry["means"][method][key], 2 if key in ("elapsed_seconds", "peak_memory_mib") else 4)
                   for key in FIELDS)) for entry in seeds for method in METHODS)), "",
        _table(("种子", "条带最佳基线", "数值上限", "原像素判读", "CLIPScore 下限", "耗时上限 s", "显存上限 MiB"),
               ((entry["seed"], LABELS[entry["checks"]["fold_stripe"]["baseline"]],
                 _number(entry["checks"]["fold_stripe"]["threshold"]),
                 _pass(entry["checks"]["fold_stripe"]["visual_passed"]),
                 _number(entry["checks"]["clip"]["minimum"]),
                 _number(entry["checks"]["runtime"]["seconds_limit"], 2),
                 _number(entry["checks"]["runtime"]["peak_mib_limit"], 2)) for entry in seeds)), "",
        f"[完整逐盒及关口记录]({DECISION})", "",
    ]
    failures = [(entry["seed"], case) for entry in seeds for case in entry["failures"]]
    if failures:
        lines += [
            "### 失利项与逐盒差距", "",
            _table(("种子", "关口", "指标", "参照", "K2", "参照均值", "上／下限", "不利盒"),
                   ((seed, CHECKS[case["check"]], FIELDS.get(case["metric"], case["metric"]),
                     LABELS.get(case["comparison"], case["comparison"] or "—"),
                     _number(case["k2_mean"]), _number(case["comparison_mean"]),
                     _number(case["threshold"]),
                     "、".join(row["brief_id"] for row in case["adverse_boxes"]) or "—")
                    for seed, case in failures)), "",
        ]
    lines += [
        "## 同一平面基线的提示词差值", "",
        "差值为 B2-regional-M 减 B2-regional。出血率用百分点。", "",
        _table(("种子", *FIELDS.values()),
               ((entry["seed"], *(_number(entry["matched_vs_original"][key],
                 2 if key in ("elapsed_seconds", "peak_memory_mib") else 4, signed=True) for key in FIELDS))
                for entry in seeds)), "",
        "## 双侧纹理描述量", "",
        "沿用任务 29 的冻结定义。取每条原生折的两侧，比较 0–3 mm 与 9–12 mm 带的纹理能量。"
        "先在盒内汇总，再对盒等权。能量比小于 0.5 记糊边。描述量与五关判定独立。", "",
        _table(("种子", "配置", "盒均绝对对数比", "糊边侧率 %", "糊边侧／有效侧", "双零侧", "无限距侧"),
               ((seed, LABELS[method],
                 "∞" if row["mean_d_state"] == "positive_infinity" else _number(row["mean_d"]),
                 _number(100 * row["mean_blurred_side_rate"], 1) if row["mean_blurred_side_rate"] is not None else "—",
                 f"{row['n_blurred_sides']}/{row['n_valid_sides']}", row["n_undefined_sides"], row["n_infinite_sides"])
                for seed, methods in dual.items() for method, row in methods.items())), "",
        f"[逐盒诊断]({DUAL}/boxes.csv) · [逐侧诊断]({DUAL}/sides.csv) · [汇总和定义哈希]({DUAL}/summary.json)", "",
        "## 原像素示例", "",
        "固定展示 E01-004、E01-009 的两个种子。每列直接裁自原图，依次展示 F–T、B–Btm 原生折线两侧。"
        "折线位于各裁图中心。", "",
    ]
    for name, example in examples.items():
        lines.extend((f"![{name} 的两条盖面原生折线]({BOARDS}/{example['file']})", ""))
    lines.extend((f"[原图哈希和裁图坐标]({BOARDS}/manifest.json)", "", "## 复现", "",
                  "```bash", "bash code/scripts/run_E02_matched_baseline.sh", "```", ""))
    return "\n".join(lines)


def package(experiment, groups_by_seed, decision, prompt_proof, *, docs=DOCS):
    """Verify and write complete DEV-only report artifacts before copying to the PR."""
    if (decision["protocol"] != "e02-matched-baseline-dev-v1" or decision["complete"] is not True
            or decision["branch"] not in ("A", "B")
            or (decision["branch"] == "A") != decision["passed"]
            or set(decision["seeds"]) != {str(seed) for seed in SEEDS}):
        raise ValueError("Task 30 needs a completed gate decision before reporting")
    sources = _sources(groups_by_seed)
    _prompt_check(prompt_proof, sources)
    output = Path(experiment.output)
    output.mkdir(parents=True, exist_ok=True)
    dual = _diagnostics(sources, output / DUAL)
    examples = _examples(experiment, sources, output / BOARDS)
    rendered = _report(decision, prompt_proof, dual, examples)
    write_json(output / DECISION, decision)
    write_json(output / PROMPTS, prompt_proof)
    temporary = output / f".{REPORT}.{os.getpid()}.tmp"
    temporary.write_text(rendered, encoding="utf-8")
    temporary.replace(output / REPORT)
    artifacts = (REPORT, DECISION, PROMPTS, f"{DUAL}/boxes.csv", f"{DUAL}/sides.csv", f"{DUAL}/summary.json",
                 f"{BOARDS}/manifest.json", *(f"{BOARDS}/{row['file']}" for row in examples.values()))
    if docs is not None:
        root = Path(docs)
        for name in artifacts:
            target = root / name
            if target.resolve() != (output / name).resolve():
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(output / name, target)
    return artifacts
