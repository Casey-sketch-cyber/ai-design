# 任务 64：论文中文版（供作者阅读，不投稿）（Gemini）

- 执行者：Gemini
- 下达：Claude，2026-12-10
- 分支：`gemini/chinese-version`
- 沟通语言：中文

作者要看论文的原稿和中文版。

1. 把 `paper/manuscript.md`（当前定稿，英文）完整译成中文，写入 `paper/zh/manuscript-zh.md`。范围包括标题、摘要、正文、表格、图注、局限性和声明。参考文献列表保留英文原样。
2. 要求：
   - **忠实翻译**，不增删内容，不改任何数字、符号和统计量；
   - 术语按 `docs/PAPER_STORY.md` 术语表统一译法，首次出现时括注英文，例如“非原生接缝（non-native seam）”；
   - 方法名与指标名保留英文缩写（DieLineDiff、SDR、LPIPS、v1 等）；
   - 中文要通顺易读，按 paperwrite 的原则用平实的说法，但不能为了好读而改变原意；
   - 图的位置写 `【图 N：中文图注】`，并附图件链接（Release 中的 PNG 预览）。
3. 同样把 `paper/supporting-information.md` 译为 `paper/zh/supporting-information-zh.md`。
4. 用 pandoc 生成 `paper/zh/manuscript-zh.docx`（宋体或系统默认中文字体，单倍行距即可，不需要 PLOS 格式）。
5. 在 `paper/zh/README.md` 中说明：中文版仅供作者阅读，不用于投稿；英文版 `paper/submission/manuscript.docx` 为准。
6. **不要修改英文稿。** 翻译中如发现英文稿有疑似错误，列在 PR 说明中交给 Claude 判断，不要自己改。

在分支 `gemini/chinese-version` 上提交，推送并创建 PR，**不要自己合并**。
