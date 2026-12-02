# 任务 36：在 TEST 上按预登记定义计算双侧折线描述量（只用 CPU、只作描述）

- 执行者：Codex
- 下达：Claude，2026-12-02
- 分支：`codex/two-sided-test`
- 前置：PR #35 已合并。先读 PR #35 中 Claude 的留言，以及 `docs/experiments/E02/ring-k1-diagnostic-definition.md`。
- 沟通语言：中文（代码、变量名、注释用英文）

## 0. 纪律

- **只用冻结于 `7b43b16` 的定义和代码**（`code/dielinediff/e02_ring_k1_diagnostic.py`）。该定义早于所有 TEST 图像，所以在 TEST 上计算属于预登记的描述性分析。不得修改定义、阈值或聚合方式。
- **只作描述**，不做显著性检验，也不改变 Step 2 情形 3 的判定。报告第一段要写明这一点。
- 不生成新图像，只读已有的 TEST 归档（preflight 口径）。

## 1. 计算

**范围**：E01-011 至 E01-050 × 种子 42、1234、2026，压力测试 S2-001 至 S2-010 × 种子 7777 单独列出。

**方法**：Full（K3）、B2、B2-post、B2-regional、B2-regional-M、SyncMVD、Paint3D，以及消融 A1、A3、A10。

1. 每条原生折线、每一侧的近折能量 E（0–3 mm）、参考能量 R（9–12 mm）、E/R、`d = |log(E/R)|`、糊边标志（E/R < 0.5）。
2. 盒级：`d` 取各折各侧的均值，糊边率取各折各侧中糊边的比例。先对 3 个种子取均值，再按方法汇总：均值、中位数、P25、P75。
3. 按折线（F-T、B-Btm、F-L、F-R、B-R）和面侧分别列出 E/R 的中位数，格式同 PR #35 中 Claude 的复核表。
4. 画一张箱线图：横轴为方法，纵轴为 log(E/R)，按折线分面，标出 0 线，即“跨折纹理均匀”的位置。

## 2. 交付物

1. `docs/experiments/E02/TWO-SIDED-TEST.md`：
   - 第一段：声明本报告只作描述，不改变情形 3 的判定；写明定义提交 `7b43b16`；
   - 汇总表；
   - 逐折逐侧表；
   - 箱线图；
   - 压力测试单列。
2. `docs/experiments/E02/two-sided-test.csv`。
3. 更新 `docs/PROGRESS.md`。

## 3. 结束

在分支 `codex/two-sided-test` 上提交，推送并创建 PR。**不要自己合并**。
