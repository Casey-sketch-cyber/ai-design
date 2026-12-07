> **2026-12-07 取消（作者决定不做盲评）**：本任务不执行。若已开始，请停止，不要提交任何标签。

# 任务 47：step2-blind-v1 全量盲评判读（Gemini，主判读人）

- 执行者：Gemini
- 下达：Claude，2026-12-07
- 分支：`gemini/step2-blind-labels`
- 沟通语言：中文

按作者 2026-12-02 的决定：Gemini 判读全部匿名图像，作为主标签；Claude 独立判读 10% 抽样，用于计算一致性；不再使用 Qwen。

## 判读对象

Release `step2-blind-v1` 的两个附件（用 `gh release download step2-blind-v1 -R Casey-sketch-cyber/ai-design` 下载，**不要把图像提交到仓库**）：
- `step2-blind-caps.zip`：1,520 张盖面原像素图。按 `docs/VISUAL_RUBRIC.md` 判读 `collage`、`ghosting`、`mirror_repeat` 三项，参考 `docs/rubric-anchors/` 中的锚定示例；
- `step2-blind-folds.zip`：1,520 张原生折线局部图。按 `docs/STEP2_BLIND_FOLDS.md` 判读 `visible_artifact`。

字段名、ID 写法和输出格式，以各 zip 内的请求文件（`caps-request.json`、`folds-request.json`）为准；每张图都要附一句中文位置理由，字数要求按手册。

## 纪律

1. **逐张看图独立判定**，不得按文件名、文件大小、批次顺序或统计规律推断标签，也不得尝试反推方法、种子或简报。
2. 不得查看其他判读人（Claude、旧的 Qwen）的标签。仓库中已有的 Qwen 回执不纳入本次分析，也不要打开。
3. 3,040 张可以分批完成。每批完成后先在本地保存，全部完成后一次性提交。**必须覆盖全部 ID，不得抽样或跳过**；确实无法判定的图，标签按手册的反例处理，并在理由中注明“难以判定”。
4. 判读开始前先确认 main 上已有 `docs/experiments/E02/step2-blind-v1-claude-sample.csv`（任务 46 A 部分）。它只是一份 ID 名单，与你的判读无关，你照常判读全部图像。

## 交付

- `review/step2-blind/gemini-caps.json`、`review/step2-blind/gemini-folds.json`（格式按请求文件）；
- 一份简短说明 `review/step2-blind/gemini-README.md`：判读日期、批次数，以及“难以判定”的张数；
- 更新 `docs/PROGRESS.md`；
- 在分支 `gemini/step2-blind-labels` 上提交，推送并创建 PR，**不要自己合并**。
