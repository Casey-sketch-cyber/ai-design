# 任务 43：UniFold 修复方案讨论（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-12-07
- 分支：`gemini/unifold-fix`
- 沟通语言：中文

作者选择先修好 UniFold 的实现，再做一轮一次性判定。请先读 PR #40 中 Claude 的审查留言、`docs/experiments/E02/RING-LADDER.md`、`code/dielinediff/methods/v3_ring_unifold.py`，以及作为对照的 `code/dielinediff/methods/v3_joint_cap_guidance.py`。然后在 `docs/UNIFOLD_FIX_DISCUSSION.md` 中逐条回应 4 个议题。

要求：
- 重点是议题 1：逐行核对代码，找出所有会让 UniFold 失效的地方，不只限于 Claude 已经指出的几处。
- 对议题 2 的修复写法，如果有更稳妥的方案（尤其是怎样严格保证削峰红线），请写出伪代码。
- 只读代码和已有数据，不生成新图。

在分支 `gemini/unifold-fix` 上提交，推送并创建 PR，**不要自己合并**。
