# 任务 27：压力测试简报与盖面判读手册（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-11-29
- 分支：`gemini/stress-rubric`
- 前置：PR #24、#25 已合并。先读 PR #24 中 Claude 的留言和 `tasks/26-codex-step2.md`。
- 并行：Codex 在做任务 26（Step 2）。**本任务要尽快交付**，因为 Codex 的压力测试和盲评都依赖它。
- 沟通语言：中文

## 1. 压力测试简报 `data/briefs/S2_stress_briefs.jsonl`

写 10 条全新简报：
- **字段与 `data/briefs/E01_briefs.jsonl` 完全一致**：`id` 从 `S2-001` 到 `S2-010`，其余字段为 `category`、`region_style`、`main_color`、`product_name_zh`、`front_prompt`、`side_prompt`、`top_prompt`、`continuous`。
- 按 `docs/STEP2_PREREG_GEMINI.md` 第 3.4 节的思路设计：
  - 品类选用 E01 中没有的，例如冷链水产、地方酒饮、酱醋调味、药食同源礼盒；
  - 视觉语域选用 E01 中没有的，例如极简几何色块、现代扁平插画、印章篆刻、高对比边框礼盒；
  - 其中至少 3 条主动包含 `border`、`frame`、`grid`、`panel` 一类词，用于检验负向词去重规则。
- 主色用 sRGB 十六进制写法，不得与 E01 的主色重复；连续与非连续各 5 条。
- **写完提交后不得修改。** 不要查看任何方法在这些简报上的输出，因为还没有生成。

## 2. 判读手册 `docs/VISUAL_RUBRIC.md`

1. 定义三类伪影：`collage`（直边截断的贴片或卡片）、`ghosting`（偏移重影）、`mirror_repeat`（镜像复制）。正例和反例都要写清楚。按 `STEP2_PREREG_GEMINI.md` 第 4.2 节第 2 条处理合法的几何题材：竹编、窗棂、瓦墙、边框礼盒这类题材本身的连续几何构图，不判为 collage。
2. 锚定示例：从仓库已有的 DEV 图中选 2 张 collage 正例和 2 张合法几何或无伪影的负例，给出仓库内的图片路径。
   - 注意：DEV 里没有几何题材，负例可以取无伪影的自然题材。
3. 判读输出格式（JSON），每张图一条：`{"id": ..., "collage": bool, "ghosting": bool, "mirror_repeat": bool, "reason": "一句话"}`。
4. 给 Qwen2.5-VL 的提示词全文，与人读版内容一致。

## 3. 第二阶段（等 Codex 发布盲评包之后）

Codex 发布 GitHub Release `step2-blind-v1` 后：
- 下载 `step2-blind-caps.zip`，按判读手册**独立**判读全部图片，不与 Claude 交流；
- 把结果写入 `review/gemini-step2-blind.json`，提交到分支 `review/step2-blind`，推送即可，不需要另开 PR。

这一阶段等用户另行通知再开始。

## 4. 结束

第 1、2 节完成后：更新 `docs/PROGRESS.md`，在分支 `gemini/stress-rubric` 上提交，推送并创建 PR。**不要自己合并**。
