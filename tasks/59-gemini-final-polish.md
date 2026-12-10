# 任务 59：投稿前收尾（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-12-09
- 分支：`gemini/final-polish`
- 沟通语言：中文；论文与 cover letter 用英文

1. **事实更正**：S1 Text 中 LPIPS 写成了 VGG 骨干，冻结实现是 `lpips.LPIPS(net="alex", version="0.1")`（`code/dielinediff/metrics/learned.py:62`）。改为 AlexNet（LPIPS v0.1），并检查全文与补充材料中的其他 LPIPS 描述。
2. **摘要措辞**：“It statistically outperforms all six planar and multi-view baselines” 改为明确限定在 seam 与 bleed 指标上（例如 “on the primary seam and bleed metrics”），与表 1 一致。
3. **补充文件接入**：把任务 58 的 `S1_Table.xlsx`–`S4_Table.xlsx`、`S1_Data.zip`（Release `paper-supplement-v1`）和 Fig 5 v3（Release `paper-figures-v3`）写进 `paper/submission/CHECKLIST.md` 和 `paper/submission/README.md`，列出每个投稿文件的来源和 SHA-256。Fig 1、Fig 2 的 TIFF 由 Codex 在任务 60 中放进 Release `paper-figures-claude-v1`，届时补上。
4. **Cover letter**：起草 `paper/submission/cover-letter.md`（英文，一页以内）。内容包括：研究问题与贡献，契合 PLOS ONE 范围的理由，数据与代码的可用性（Zenodo DOI 写 `[AUTHOR: DOI]`），声明未在别处投稿、无利益冲突、无资助。**不写建议或回避的审稿人**（作者决定不提供）。署名用通讯作者 Zhantu Liang 及其两个单位（见 `paper/manuscript.md` 作者信息），邮箱留 `[AUTHOR: e-mail]`。遵循 paperwrite 的写作原则。
5. **作者信息**：Claude 已把作者、单位、资助（无）、利益冲突（无）、CRediT 贡献写进 `paper/manuscript.md` 和 `paper/submission/CHECKLIST.md`（2026-12-10）。请保留这些内容不变，Word 稿中作者上标要正确显示。
6. 重新生成 `paper/submission/manuscript.docx`，重跑可读性脚本，更新 `paper/self-review.md`。

在分支 `gemini/final-polish` 上提交，推送并创建 PR，**不要自己合并**。
