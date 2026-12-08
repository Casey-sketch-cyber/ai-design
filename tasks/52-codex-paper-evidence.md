# 任务 52：论文派生数字的证据文件（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-08
- 分支：`codex/paper-evidence`
- 沟通语言：中文（代码与注释用英文）

论文写作要求每个数字都来自已提交的结果文件。`docs/PAPER_STORY.md` 中有一些数字是从 CSV 临时算出来的，请用一个脚本统一生成，并提交输出。**只读已归档的 CSV，不生成新图像，不改任何已冻结的定义。**

## 要生成的内容

脚本：`code/dielinediff/paper_evidence.py`，一条命令复现：`python -m dielinediff.paper_evidence`。输出写到 `docs/experiments/E02/paper-evidence/`。

1. **双侧折线汇总**（来源 `two-sided-test.csv`，TEST 范围，7 个方法加 A1、A3、A10）。每个方法按两种口径各输出一遍，口径要在表头写明：
   - 口径 O：全部盒×种子观测直接取中位数；
   - 口径 B：先对每盒每侧的 3 个种子取均值，再取中位数。

   每种口径都输出环带 8 侧、盖面 2 侧、全部 10 侧的 E/R 中位数、P10、P90、糊边率（E/R < 0.5），以及逐折逐侧的中位数。文件为 `two-sided-summary.csv`。
2. **双侧 d 的盒级配对比较（探索性）**：K3 对每个基线以及 A1、A3、A10，计算盒级 d 的配对差（盒内先对种子取均值，N = 40），给出均值、Hodges–Lehmann 中位差、BCa 95% CI（沿用 `frozen_stats` 的实现）、Wilcoxon 双侧 p、胜/平/负盒数。**在文件和报告中都标明“exploratory, not pre-specified”。**糊边率也按同样方式比较。文件为 `two-sided-paired.csv`。
3. **任务 49 的带能量分解**（来源 `route-b2-screen.csv`、`route-b2-screen-quality.csv`，8 盒 × 种子 42）：对零强度和每个配置，按环带 8 侧（共 64 侧）输出：
   - v1；
   - E/R 中位数、P10、P90；
   - mean |log(E/R)|；
   - 相对零强度的 E、R 变化，RMS 和能量两种口径都给，并且各给中位数与均值；
   - ΔM4。

   文件为 `route-b2-band-decomposition.csv`。
4. **B–R 折的近折偏密**：K3 与 B2-regional-M 在 B–R 折两侧的 E/R 中位数、P90，以及 v1 的逐折贡献（每个盒×种子取最大值的折线是哪一条，统计各折所占比例）。文件为 `fold-dominance.csv`。
5. `docs/experiments/E02/paper-evidence/README.md`：逐个文件说明来源、口径和列含义，开头一段列出关键数字。

## 交付

- 代码、输出文件、README；更新 `docs/PROGRESS.md`；
- 在分支 `codex/paper-evidence` 上提交，推送并创建 PR，**不要自己合并**。
