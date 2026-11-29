# 锚定示例来源映射表（评审不得阅读）

> **⚠️ 盲评隔离警告：评审不得阅读本文件！**
> 独立判读人（Claude、Gemini）在完成 Step 2 全量盲评并提交各自结果 JSON 之前，**严禁打开或阅读本文件**。本文件仅用于审计可追溯性与复现核查；盲评阶段只允许阅读 `docs/VISUAL_RUBRIC.md` 及同目录下已去标签的 4 张单面原像素 PNG（`P1.png`、`P2.png`、`N1.png`、`N2.png`）。

---

## 裁剪来源与校验记录

所有 4 张锚定图均按 `448 × 288 px` 原像素区域无损裁剪自仓库已归档的 `seed 42` 盖面原像素 PNG，完整去除标题文字、方法名与白边，单张均 `< 300 KB`，**未使用 `K2` 或任何后续候选方法的输出**。

| 锚定文件 | 标注真值 | 来源方法 | 简报 ID / 种子 / 面 | 仓库原图路径 | 裁剪框 `[x0, y0, x1, y1]` | 输出尺寸与大小 | 输出 PNG SHA-256 | 原图 SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `docs/rubric-anchors/P1.png` | `collage=true`, `ghosting=false`, `mirror_repeat=false` | `J0` | `E01-009` / `seed 42` / `Btm` | `docs/experiments/E02/joint-cap-diagnosis/e01-009-all-bottoms.png` | `[12, 32, 460, 320]` | `448 × 288 px` / `174.22 KB` (`178401 B`) | `cd573f5fdd80a749a0aad1a5530c04e318b80c5764d5594b90d8872534ba1516` | `e92c00c27a6d188797448f803dc54a2969eea6063fb649ec1b3bf9d1f451e10a` |
| `docs/rubric-anchors/P2.png` | `collage=true`, `ghosting=false`, `mirror_repeat=false` | `B2-regional`（基线） | `E01-009` / `seed 42` / `Btm` | `docs/experiments/E02/joint-cap-examples/seed-42/E01-009-lids.png` | `[12, 350, 460, 638]` | `448 × 288 px` / `207.58 KB` (`212559 B`) | `af6824c781b3e8c39a402d33a79f3320fc5de9191bd89e5229c6bca1cf10ba16` | `c96a218af052cd9c8b1b5d42a640884656d27b82b28794ddd3256f00466cd1eb` |
| `docs/rubric-anchors/N1.png` | `collage=false`, `ghosting=false`, `mirror_repeat=false` | `B2-regional`（基线） | `E01-005` / `seed 42` / `T` | `docs/experiments/E02/panel-fix-examples/seed-42/E01-005-lids.png` | `[12, 32, 460, 320]` | `448 × 288 px` / `242.79 KB` (`248617 B`) | `b883cdba1aaeb8bb349c89eae11a13a9327d7aba51887655ac24640be6ca4145` | `6ed8299c7470c7d96d67147ba4c22b06c7e30a6eb3ad2640c76d90306157758f` |
| `docs/rubric-anchors/N2.png` | `collage=false`, `ghosting=false`, `mirror_repeat=false` | `B2-regional`（基线） | `E01-010` / `seed 42` / `T` | `docs/experiments/E02/panel-fix-examples/seed-42/E01-010-lids.png` | `[12, 32, 460, 320]` | `448 × 288 px` / `231.56 KB` (`237114 B`) | `1b7580a22c55c638d5439a493c0532bae279c94fd6328d85d9a8a134843b5c67` | `16343f303247712ffcb445b205e5b98fc2395176e8359100bb3cc7ecb2218021` |

---

## 来源选取与盲评卫生说明

1. **盲评真值核对**：以上 4 张的真值标签均已与 `docs/experiments/E02/blind-cap-review.json`（`by_seed["42"]`）逐条核对一致：
   - `P1.png`（`j0 / E01-009 / Btm`）：`collage = true`（“花丛中上方出现横平竖直的暗色画片边界，花茎和绿叶在边界处突然换位”）。
   - `P2.png`（`b2_regional / E01-009 / Btm`）：`collage = true`（“花丛画片在画面上方沿一条通长水平线突然收断，与灰绿横带及其上残留的三角形枝叶图案硬接”）。
   - `N1.png`（`b2_regional / E01-005 / T`）：三项全 `false`（“左上蘑菇的菌褶环绕独立菌盖，背景的细枝和地面线纹各沿不规则轮廓延伸”）。
   - `N2.png`（`b2_regional / E01-010 / T`）：三项全 `false`（“深棕叶脉随叶片各自弯曲，枝干与其他叶纹交错处轮廓连贯”）。
2. **负例采用基线 `B2-regional` 而非 `B2` / `B2-post` 的原因说明**：
   - 经逐目录检查，本 Git 仓库中未提交 `B2` 或 `B2-post` 的 `448 × 288 px` 单面原像素盖图 PNG（原图仅存放在远端 GPU 机；仓库中 `B2` 仅在 `E01/pilot/example-pilot-*.jpg` 与 `E02/examples/E01-001..003-comparison.jpg` 中以约 `70×45`–`80×50 px` 压缩缩略图形式存在且边缘带刀版灰线，`B2-post` 仅在 `E02/stripe-diag-crops/history-*.png` 中有 `32 px` 高窄条）。
   - 若将低分辨率缩略图 JPEG 用作负例而正例为 `448 × 288 px` 无损 PNG，会导致分辨率/压缩差异成为显著捷径信号（尤其在 Qwen2.5-VL 4-shot 模式下）。因此两张负例均取自仓库内已归档的基线方法 **`B2-regional`** 的 `448 × 288 px` 无损原像素盖图；同时基线 `B2-regional` 亦提供了正例 `P2.png`，使基线画风在正负例中同时出现，且完全排除 `K2` 及后续候选输出。
