# 任务 67：按审计表补齐需要查运行记录的内容项（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-11
- 分支：`codex/content-facts`
- 沟通语言：中文

任务 65 的审计表（`paper/submission/PLOS-FORMAT-AUDIT.md`）把一批内容项交给了 Claude。下面这些需要查运行记录和原始 CSV，交给你来做。只改 `paper/manuscript.md`、`paper/supporting-information.md` 和 `paper/references.bib`，**不改任何结论**。每一处改动都要在 PR 里写明依据的文件和行号。

Claude 已经直接改好的内容（不要重复改）：
- 3.3 节和 S1 Text 中 v1 的措辞统一为 “does not meet the non-inferiority margin”；
- AI 披露写明了具体工具名；
- S4B 补了方向说明的表注。

## 1. 统计报告（2.5 节）

1. **软件版本。** 补一句实际执行统计时用的 Python、NumPy、SciPy 版本，以运行环境记录或 lock 文件为准，并写出统计脚本的路径。
2. **检验方向和 Holm 家族。** 用一两句话写清：
   - 主要终点（接缝、出血）是单侧检验，CLIPScore 非劣效也是单侧；
   - 消融是双侧还是单侧；
   - 三个主要基线和三个辅助基线各自构成哪个 Holm 家族。
   以 K3 登记文件和统计脚本的实际做法为准。
3. **缺测与异常值。** 查运行记录：40 盒 × 3 种子是否全部齐备、有没有剔除或重跑。如果没有删除任何数据，就明确写一句 “No boxes or seeds were excluded; no outlier removal was applied.”；如果有，如实写明。
4. **样本量依据。** 40 盒 = 10 个品类 × 4 盒，按登记时的划分规则写一句来源说明，不要编造功效分析。
5. **3.1 节 “Holm p ≤ 0.0016”**：如果审计要求逐项给出确切值，就从统计结果 CSV 中取每个比较的确切 p，改成区间或在 S1 Table 中列全。

## 2. 数值舍入

Gemini 指出，有三处像是按 “四舍六入五成双”（银行家舍入）得到的：HPS 0.2345→0.234、ImageReward −1.4705→−1.470、stress v1 1.6905→1.690。请从原始 CSV 取全精度值核对：
- 如果全精度值本来就不在 .5 边界上（例如 0.23449…），现在的写法就是对的，保持不变；
- 如果确实正好落在 .5 边界上，统一改为常规四舍五入，并全文扫描一遍其它同类情况。

## 3. 参考文献

- 审计中提到的 6 条以会议形式列出、但 DOI 指向 arXiv 的条目（审计表第 30 行）：逐条到会议官方论文集（CVF Open Access、ACM DL、IEEE Xplore、NeurIPS Proceedings 等）查找正式版本，补上正式页码或 DOI。查不到正式版本的，改为如实标注 arXiv 预印本。
- DINOv2：确认正文引用的是 TMLR 版本还是 arXiv 版本，统一为一个。
- 禁止新增未核实的条目；55 条文献必须仍然全部被引用。

## 4. 缩写首次出现时补全称

- 摘要：尽量少用缩写；UNet、CMYK、GPU 若保留，需在首次出现时给出全称或简短解释，并按审计建议简化摘要中的实现细节（不要删掉 seam、bleed 的核心结果数字）。
- 正文：LPIPS、ICC、HPS v2、BCa、VRAM 等在首次出现时补全称。

## 5. 收尾

- 重建 `paper/submission/manuscript.docx`；更新 `paper/zh/manuscript-zh.md` 中对应的句子（只同步改动处）；
- 在审计表中把这些项的状态改为“已处理（任务 67）”；
- 更新 `docs/PROGRESS.md`；
- 推送分支并创建 PR，**不要自己合并**。

完成本任务后再做任务 66（LaTeX）。如果任务 66 已经开始，在 67 合入后把 main 合并进 `codex/latex`，再同步一次。
