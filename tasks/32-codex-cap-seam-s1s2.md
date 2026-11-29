# 任务 32：修复盖面提示词 bug，并一次性验收 S1/S2（盖侧非原生缝 LPIPS）

- 执行者：Codex
- 下达：Claude，2026-11-29
- 分支：`codex/cap-seam-s1s2`
- 前置：PR #31（Gemini 任务 31）已合并。先读 `docs/CAP_SEAM_LPIPS_GEMINI.md` 全文和 PR #31 中 Claude 的留言。**本任务书与 Gemini 文档不一致时，以本任务书为准。**
- 沟通语言：中文（代码、变量名、注释用英文）

## 0. 背景与纪律

- 种子 1234 上，K2 的七缝 LPIPS 输给提示词匹配基线 B2-regional-M（0.3670 对 0.3638）。94% 的退步来自 E01-001、003、007 三盒的 6 个盖面：相邻环带近缝处是留白纸边，K2 却在盖上凭空画出物体（Claude 已复核）。
- 同时发现一个 bug：`v3_joint_cap_prompts.py` 中的 `_FAR_SCENE` 按整个短语删除，把 DEV 10 条简报中 9 条的主体词清空成了 `local motifs from the adjacent artwork`（Claude 已复核）。
- 纪律：
  - 只用 DEV（E01-001 至 E01-010，种子 42、1234），**不碰 TEST 和压力测试集**；
  - 环带固定为 R0；冻结指标不改；
  - 阶段 0 只做诊断，不改参数；
  - 阶段 1 只有 S1、S2 两个候选，一次判定，不迭代；
  - 做完停下，提交 PR，等审查。

## 1. 阶段 0：种子 1234 的因果拆解（只诊断）

复用 R0 缓存，以及 J0、K2 的归档。在种子 1234 的 10 盒上补跑盖面阶段的 4 个中间点：

| 代号 | 提示词 | J3 γ |
| --- | --- | --- |
| J1 | J1 | 0 |
| J3_g020 | J1 | 0.20 |
| K1_noJ3 | K1 | 0 |
| K1_g030 | K1 | 0.30 |

把 20 个盖面分成两组报告：6 个“留白边带盖面”（E01-001、003、007 的顶盖和底盖）和其余 14 个。每组报告：顶缝、底缝、盖侧六缝 LPIPS，条带 v1，以及原像素对比。

## 2. 阶段 1：两个候选（种子 42、1234 各 10 盒）

### S1（三项改动一起）

**S1-0 `_FAR_SCENE` 词级修复（bug 修复）**
- 只删除远景构图词本身，不删含这些词的整个短语。例如：
  - `wildflower hillsides` → `wildflower`；
  - `mountain pepperbush branches` → `pepperbush branches`；
  - `autumn chestnut grove` → `autumn chestnut`。
- 删完为空的短语丢弃。只有所有短语都为空时，才用回退词。
- 写单元测试，并在报告中列出 DEV 10 条简报修复前后的文本。

**S1a 留白门控**
- 对每个盖，用已冻结环带计算 ρ_margin = 盖四边 0–5 mm 的平均切向纹理能量 ÷ 整条环带面内能量。
- **只用相对阈值**：ρ_margin < 0.15 时：
  - 正向提示词去掉 `uniform detail density`，改为 `continue the adjacent border tone and subtle local texture seamlessly across the surface`；
  - 负向词去掉 `plain background, empty area, blank space`，保留 K1 的去版式词和 `blurry`。
- 其他情况沿用 K2 的提示词。
- 报告每个盖的 ρ_margin，以及它是否触发门控。

**S1b 四边独立局部目标与平滑起坡**（替代 J3 的四边混池目标和 3 mm 硬阶跃）
- 对每条相邻冻结边 e，在盖面画布的冻结边带中计算潜空间高通标准差，目标取 σ_target,e = min(0–6 mm 带, 9–12 mm 带)。再按反距离平方权重 w_e ∝ (d_e + 3 mm)⁻² 插值，得到逐像素的目标图。
- 起坡权重 m(d)：
  - d ≤ 3 mm 时为 0，与原保护边界相同，贴边不动；
  - 3–7 mm 之间按升余弦平滑上升；
  - d ≥ 7 mm 时为 1。
- **起坡位置不得按 LPIPS 评测窗口来选，参数就此冻结。**

**S1c 定向上托**
- 把各向同性的高通残差拆成 h_x、h_y 两个方向分量，分别求它们的目标（同样按 S1b 分边插值；L/R 边带在盖面坐标中已旋转 90°）。
- 局部标准差低于目标时，按 m(d)·γ 只向上托，然后合并。
- γ = 0.40；第 6—22 步，stride = 2。与 K2 相同。

### S2 = S1 + 最近边带注意力偏置

- 在 SDXL 解码器 `up_blocks.1`、`up_blocks.2` 的自注意力中，第 4—20 步，对距边 ≤ 12 mm 的未知盖面 query 加一个 logit 偏置：只作用于**距它最近的那条冻结边带**的 key，B = 0.40 · exp(−d / 8 mm)；其余位置为 0。
- **不加 AdaIN 键值锚定。**
- 只有在 DEV 上证明放宽 `harmonic_fill` 容差后输出逐字节不变时，才可以放宽，否则不放宽。

## 3. 晋级线（种子 42 与 1234 必须同时满足）

1. **五条冻结关口全部通过**，比较对象包括 B2-regional-M：
   - 七缝 SDR 与 LPIPS、原出血与 M3，都严格优于 B2-regional、B2-post、B2-regional-M；
   - 条带 v1：种子 42 ≤ 1.2528，种子 1234 ≤ 1.3832；
   - CLIPScore 不低于下限；
   - 逐盒 ≤ 60 s，显存 ≤ 20 GiB。
2. **保护条款**：
   - 盖侧 ΔE00：种子 42 ≤ 4.3，种子 1234 ≤ 5.4；
   - 出血相对 K2 的退步不超过 1 个百分点；
   - 双侧描述量中，盖面侧的糊边率不高于 K2；
   - 0–3 mm 能量不低于 J0 的 90%。
3. **目视**：K2、S1、S2 三组的盖面放在**同一次判读中**，随机打乱并匿名后盲评，沿用 `docs/VISUAL_RUBRIC.md`。两个种子合计的标记盒数不多于 K2，且不新增伪影类型。
4. **选择**：两个候选都过时，选两个种子平均七缝 LPIPS 更低的一个；若两者相差小于 0.002，选 S1。

**止损**：两个候选都不过，停下，报告差在哪一项、哪几盒，不再在 DEV 上调参，由 Claude 和作者决定。

## 4. 交付物

1. 代码与配置；一条命令复现：`bash code/scripts/run_E02_cap_seam.sh`。
2. `docs/experiments/E02/CAP-SEAM.md`：
   - 第一段直接回答：是否晋级、选哪个；
   - 阶段 0 拆解表；
   - `_FAR_SCENE` 修复前后的文本；
   - ρ_margin 门控表；
   - 候选表与五关重判表（两个种子，含全部基线）；
   - 逐缝 LPIPS；
   - 原像素对比，必须包含 E01-001、003、007 的盖面（种子 1234）；
   - 耗时与显存。
3. `docs/experiments/E02/results-cap-seam.csv`。
4. 更新 `docs/PROGRESS.md`、`docs/DECISIONS.md`。

## 5. 结束

在分支 `codex/cap-seam-s1s2` 上提交，推送并创建 PR。**不要自己合并**。
