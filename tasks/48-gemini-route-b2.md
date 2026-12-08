# 任务 48：路线 B 第二轮方案讨论（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-12-08
- 分支：`gemini/route-b2`
- 沟通语言：中文

作者希望条带 v1 能超过对手。任务 46 的诊断显示：UniFold v2 的效果主要在引导结束之后的去噪中被抹掉（37% → 12%），解码只损失很少。Claude 据此写了讨论稿 `docs/ROUTE_B2_DISCUSSION.md`。

请先读 `docs/experiments/E02/UNIFOLD-V2-DIAG.md`、`docs/experiments/E02/UNIFOLD-V2.md`、`docs/UNIFOLD_FIX_DISCUSSION.md` 的共识记录、`code/dielinediff/methods/v3_ring_unifold_v2.py`，然后在讨论稿中逐条回应 4 个议题：
1. 诊断解读，尤其是为什么第 24 步当场也只兑现 37%；
2. L1（全程引导）、L2（终点修正）、L3（两者结合）的风险与预期，并给出你推荐的机制；
3. 实验网格、选择规则和护栏建议；
4. 用已有数据做 CPU 外推估算（x = 30%、50%、70%、90% 四档）。

只读代码和已有数据，可以跑 CPU 计算，不生成新图。在分支 `gemini/route-b2` 上提交，推送并创建 PR，**不要自己合并**。
