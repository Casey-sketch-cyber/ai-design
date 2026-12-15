# ai-design

设计 + AI 方向的论文选题与研究仓库，多个 AI 协作维护（规则见 `AGENTS.md`）。

当前课题：**DieLineDiff：面向折叠包装设计的印刷约束多面扩散生成方法**（DieLineDiff: Print-Constrained Multi-Face Diffusion for Foldable Packaging Design），以乡村农产品包装为测试场景。方案见 `docs/METHOD_PLAN.md`。

论文代码与复现说明（英文，供审稿人和读者）：[code/README.md](code/README.md)。

## 论文正文与投稿文件

英文正文只维护 [paper/latex/main.tex](paper/latex/main.tex)，文献只维护 [paper/latex/references.bib](paper/latex/references.bib)。修改后在仓库根目录运行 `bash paper/latex/build.sh`，详见[编译说明](paper/latex/README.md)。

- [投稿 PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-latex-v2/main.pdf) 含表格、图注和参考文献。初投时五张主图与九项补充材料分别上传，文件见[投稿清单](paper/submission/README.md)。
- [阅读 PDF](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-latex-v2/main-reading.pdf) 含五张主图，供作者通读。另有[中文阅读稿](paper/zh/README.md)。
- [接收后提交的 TeX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-latex-v2/main-submission.tex) 已内联参考文献。定稿时重新编译，并提供同一版本的投稿 PDF。
- [补充材料](paper/supporting-information.md) 和[投稿信](paper/submission/cover-letter.md) 各自维护。[投稿前核对清单](paper/submission/CHECKLIST.md)列出需要作者确认的事项。

## 历次任务指令

下文保留当时的任务背景，正文和数据图的最新任务见[任务 69 的图件更新](tasks/69-codex-bar-figures.md)和[任务 70 的 LaTeX 正文](tasks/70-codex-latex-only.md)。

## 发给 Gemini 的指令（直接复制）

```
请先 clone 或 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git ，
阅读根目录的 AGENTS.md 和 GEMINI.md，然后执行 tasks/01-gemini-literature-tree-opc-packaging.md 里的任务。
方法和模板来自 https://github.com/Casey-sketch-cyber/findInnovation.git（skills/research-innovation-points/SKILL.md 和 templates/）。
在分支 gemini/literature-tree-opc-packaging 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

网页版 Gemini 不能执行命令时：把 `tasks/01-gemini-literature-tree-opc-packaging.md` 和 findInnovation 的 `SKILL.md`、两个模板的内容一起粘贴给它，产出再由你或其他 AI 提交到本仓库。

## 发给 Codex 的指令（任务 69 → 70，执行记录）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git ，阅读 AGENTS.md、tasks/69-codex-bar-figures.md 和 tasks/70-codex-latex-only.md。
按 69、70 的顺序做，每个任务一个分支、一个 PR，不要自己合并。全程用中文。

任务 69：从分支 claude/paper-restructure 拉出 codex/bar-figures（若该分支已合入 main，就从 main 拉出）。
按正文里 Fig 3、Fig 5 和 S3 Fig 的新图注，把这三张图改画成柱状图：DieLineDiff 用蓝色，其余方法用灰色，误差线为盒级 BCa 95% 置信区间。
不改图注和任何数字；图中每根柱都要与表 1、表 2 和 S1/S3/S4 Table 对上，核对表附在 PR 里。
发布 Release paper-figures-v5，更新 release-assets.csv、CHECKLIST 和中文稿里的图件链接。

任务 70：任务 69 提交后，从 codex/bar-figures 拉出 codex/latex-only，合并 origin/codex/latex（PR #65）取回模板和编译脚本。
把重排后的正文转成 PLOS 模板的 paper/latex/main.tex：16 个公式用 equation 环境自动编号，表格保留粗体和下划线，不改文字和数字。
逐段比对通过后，main.tex 成为正文唯一来源：删除英文正文的 Markdown 和 Word 副本，去掉 Word 正文的构建文件和检查项。
```

## 发给 Codex 的指令（任务 67 → 66 → 68，依次做，直接复制）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，阅读 AGENTS.md，然后按顺序做三个任务，每个任务单独提 PR，都不要自己合并：
1. tasks/67-codex-content-facts.md：查运行记录和原始 CSV，补齐 2.5 节的统计报告（软件版本、检验方向与 Holm 家族、缺测与异常值、样本量来源），核对三处 .5 舍入，核实 6 条会议文献的正式版本和 DINOv2 的引用版本，在首次出现处补全缩写。不改结论，每处改动注明依据。分支 codex/content-facts。
2. tasks/66-codex-latex.md：等 67 合入后，按 PLOS ONE 官方 LaTeX 模板转成 LaTeX，出投稿版 main.pdf 和插图阅读版 main-reading.pdf。分支 codex/latex。
3. tasks/68-codex-zenodo-web.md：不用令牌，在我已经登录 zenodo.org 的浏览器里通过网页 New upload 上传 30 个文件，预留 DOI，填写元数据，只点 Save，绝不点 Publish；如果没登录就停下来让我登录，不要碰我的密码。然后回填 DOI。分支 codex/zenodo-web。
全程用中文沟通。
```

## 发给 Codex 的指令（任务 66，已并入上面的指令）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，阅读 AGENTS.md 和 tasks/66-codex-latex.md。
按 PLOS ONE 官方 LaTeX 模板（从 https://journals.plos.org/plosone/s/latex 下载，不改模板版式）把当时的 Markdown 正文转成 LaTeX，生成投稿版 main.pdf 和插图阅读版 main-reading.pdf，放在 paper/latex/。不改任何文字和数字，转换后与 md 逐段比对并附上比对结果。任务 65 的格式核对改以 LaTeX 版为主。
在分支 codex/latex 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 63 与 65，已完成；63 的上传部分改由任务 68 执行）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，阅读 AGENTS.md、tasks/63-codex-zenodo-upload.md 和 tasks/65-codex-plos-format-audit.md。
任务 63：从环境变量 ZENODO_TOKEN 读取作者的 Zenodo 令牌（令牌绝不写进仓库或日志），在正式 Zenodo 建一条 Dataset 草稿，预留 DOI，按 docs/DATA_RELEASE_PLAN.md 上传全部分卷并核对校验值，填好元数据，只保存草稿、不要 Publish；把 DOI 回填到论文、补充材料、cover letter 和投稿清单，并重建 Word 稿。在分支 codex/zenodo-upload 上提 PR。
任务 65：以 PLOS ONE 官方投稿页面为准，逐项核对论文格式（每项附官方链接），纯格式问题直接修，内容问题列表交 Claude。在分支 codex/plos-format-audit 上提 PR。
两个 PR 都不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 64，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/64-gemini-chinese-version.md。把当时的英文正文和 paper/supporting-information.md 忠实译成中文（不增删、不改数字，术语按 PAPER_STORY 术语表并在首次出现时括注英文），写入 paper/zh/，并生成 manuscript-zh.docx。不要修改英文稿；如发现英文稿有疑似错误，列在 PR 说明里。
在分支 gemini/chinese-version 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 61，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/61-gemini-focus-revision.md 和 PR #57 里 Claude 的审查留言。
按作者“围绕突破点、弱点只在局限性中简要提及”的原则压缩正文：标题去掉 Two-Sided，贡献保留两条，条带部分压成一小段，原表 3 并入 S4 Table，原 Fig 6 改为 S3 Fig，删去讨论 4.1、4.2，cover letter 同步压缩。不改任何数字和方法描述。最后重建 Word 稿。
在分支 gemini/focus-revision 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 62，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，并 fetch 分支 claude/fig-tiff-v2，
阅读 AGENTS.md 和 tasks/62-codex-figure-release-v2.md。把 ≥ 8 pt 版的 Fig 1、Fig 2（TIFF 与 PPTX）上传到新 Release paper-figures-claude-v2 并核对 SHA-256、重新自查；把原 Fig 6 改名为 S3 Fig，放进新 Release paper-figures-v4；同步更新图件清单，完成后删除分支 claude/fig-tiff-v2。
在分支 codex/figure-release-v2 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 59，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/59-gemini-final-polish.md 和 PR #55 里 Claude 的审查留言。
更正 LPIPS 骨干网络（AlexNet v0.1）、限定摘要中的“全面胜出”措辞、把补充文件接入投稿清单，并起草英文 cover letter（审稿人一律留 [AUTHOR]，不要编造人名），最后重新生成 Word 稿。
在分支 gemini/final-polish 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 60，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，并 fetch 分支 claude/fig-tiff，
阅读 AGENTS.md 和 tasks/60-codex-fig12-release.md。把 staging-fig12/ 中的 Fig1.tif、Fig2.tif 以及 main 上的两个 pptx 上传到新 Release paper-figures-claude-v1（核对 SHA-256），更新图件清单并按 PLOS 要求自查 TIFF，完成后删除分支 claude/fig-tiff。
在分支 codex/fig12-release 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 57，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/57-gemini-manuscript-r3.md 和 PR #52 里 Claude 的审查留言。
先修正 preflight 的事实描述、局限性措辞和全部图注，再按 PLOS ONE 官方投稿要求整理格式（数字编号引用、生成 Word 稿、投稿清单）。
在分支 gemini/manuscript-r3 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 58，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/58-codex-supplementary-and-release.md、docs/DATA_RELEASE_PLAN.md 和 PR #53 里 Claude 的审查留言。
生成 S1–S4 表和 S1 Data（放 Release），在数据盘组装 Zenodo 分卷并写好作者上传步骤（不要上传），再按建议微调消融图。
在分支 codex/supplementary 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 55，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/55-gemini-manuscript-r2.md 和 PR #51 里 Claude 的审查留言，按 4 条意见修改当时的正文等文件（重排图号、删去内部代号与路径、收回无证据的因果判断），重新运行可读性脚本并更新自审报告。
在分支 gemini/manuscript-r2 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 56，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/56-codex-figure-revisions.md 和 PR #50 里 Claude 的审查留言，按 5 条意见修改论文数据图与原像素对比板（重新编号、消融图改用方向统一的效应量、双侧图裁剪纵轴、对比板统一物理尺寸并标出缝的位置、Fig 1 素材改用 preflight 版本）。Fig 1、Fig 2 由 Claude 用 PowerPoint 绘制，你不画。
大图放 Release paper-figures-v2。在分支 codex/figure-revisions 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 53，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/53-gemini-manuscript-draft.md，以及 PR #48、#49 里 Claude 的审查留言，并遵循 https://github.com/Casey-sketch-cyber/paperwrite/blob/main/skills/research-paper-story-writing/SKILL.md 。
先用 docs/experiments/E02/paper-evidence/ 的数字定稿 docs/PAPER_STORY.md，再按 PLOS ONE 格式写英文正文初稿，以及补充材料、参考文献库（严禁编造文献）、逐数字核对表和自审报告。
在分支 gemini/manuscript-draft 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 54，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/54-codex-paper-figures.md 和 docs/PAPER_STORY.md 第 5 节。
Fig 1、Fig 2 由 Claude 用 PowerPoint 绘制，你只提供 Fig 1 的原像素素材。你负责数据图 Fig 3–5（脚本从已提交 CSV 生成，顶会风格配色，PLOS ONE 尺寸，输出 TIFF/PDF/PNG）、Fig 6 原像素对比板（按固定规则选盒，不挑结果），以及公开归档清单 docs/DATA_RELEASE_PLAN.md（不要实际上传）。大图放 GitHub Release，不提交进 Git。
在分支 codex/paper-figures 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 51，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/51-gemini-paper-story-r2.md 和 PR #47 里 Claude 的审查留言，按 8 条意见修订 docs/PAPER_STORY.md（仍然只改故事与大纲，不写正文；派生数字等 Codex 任务 52 的文件，先写 [NEEDS EVIDENCE: 任务 52]）。
在分支 gemini/paper-story-r2 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 52，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/52-codex-paper-evidence.md 和 PR #47 里 Claude 的审查留言，
写脚本 code/dielinediff/paper_evidence.py，从已归档的 CSV 生成论文所需的派生数字（双侧折线两种口径汇总、双侧 d 的盒级配对比较（标为探索性）、任务 49 的带能量分解、B–R 折主导统计），输出到 docs/experiments/E02/paper-evidence/。只读已有数据，不生成新图像，不改冻结定义。
在分支 codex/paper-evidence 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 50，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md、tasks/50-gemini-paper-story.md，并先读作者的论文写作方法 https://github.com/Casey-sketch-cyber/paperwrite/blob/main/skills/research-paper-story-writing/SKILL.md 和模板 templates/PAPER_STORY_TEMPLATE.md，
按任务书读完相关文档与实验报告，把 docs/PAPER_STORY.md 按模板全部填好（论文用英文，故事说明可用中文），并推荐目标期刊。先不要写正文。所有数字必须能追溯到仓库里的结果文件，参考文献严禁编造。
在分支 gemini/paper-story 上提交，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 49，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/49-codex-route-b2.md、docs/ROUTE_B2_DISCUSSION.md（全文，尤其是共识记录）、PR #45 里 Claude 的审查留言，
按任务书实现 v3_ring_unifold_v3.py（引导覆盖第 8–29 步并线性递增、削峰门限更正为能量比 1.10、第 30 步后的 z₀ 终点修正），先做 Step 0 机制与质量快筛（8 盒，按预登记规则剪枝），再在开发集上判定幸存配置。网格、过关线、护栏、选择规则都不许改，严禁触碰 H2。
必须能在 RTX 3090 24GB 上跑通（每盒 ≤ 60 s）。在分支 codex/route-b2 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 48，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/48-gemini-route-b2.md、docs/ROUTE_B2_DISCUSSION.md、docs/experiments/E02/UNIFOLD-V2-DIAG.md 和 UNIFOLD-V2.md，以及 code/dielinediff/methods/v3_ring_unifold_v2.py，
在 docs/ROUTE_B2_DISCUSSION.md 的 4 个议题下逐条回应（重点：为什么第 24 步当场也只兑现 37%；全程引导和终点修正哪个更好；实验网格与护栏；用已有数据做 CPU 外推估算）。只读代码和已有数据，可以跑 CPU 计算，不生成新图。
在分支 gemini/route-b2 上提交，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 46，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/46-codex-route-a-sample-and-diag.md（盲评已取消，A 部分作废，只做 B 部分），以及 PR #43 里 Claude 的审查留言。
做 B 部分：UniFold v2 损失分解诊断（只作描述，不提名配置，不改门槛），在分支 codex/unifold-v2-diag 上提 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 45，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/45-codex-unifold-v2.md、docs/UNIFOLD_FIX_DISCUSSION.md（全文，尤其是“最终伪代码”和“共识记录”）、PR #41 和 #42 里 Claude 的审查留言，
按任务书实现 v3_ring_unifold_v2.py，先做 Step 0 实现有效性检验（7 项全部通过才进入下一步），再在开发集上对 9 个配置做一次性判定。过关线、护栏、强度网格都不许改，严禁触碰 H2。
必须能在 RTX 3090 24GB 上跑通（每盒 ≤ 60 s）。在分支 codex/unifold-v2 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 44，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/44-gemini-unifold-fix-r2.md、PR #41 里 Claude 的审查留言，以及 docs/UNIFOLD_FIX_DISCUSSION.md 新增的“Claude 第 2 轮”一节，
逐条回应 2-A 至 2-E，把伪代码改成最终版写进“最终伪代码”一节，并用 CPU 仿真重跑一次（含 R 的削峰红线是否 0 违例、E/I 是否随 γ 单调下降、给出 min(E, I) 封顶生效的数值例子）。不生成新图。
在分支 gemini/unifold-fix-r2 上提交，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Gemini 的指令（任务 43，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/43-gemini-unifold-fix.md、PR #40 里 Claude 的审查留言、docs/experiments/E02/RING-LADDER.md，以及 code/dielinediff/methods/v3_ring_unifold.py 和 v3_joint_cap_guidance.py，
在 docs/UNIFOLD_FIX_DISCUSSION.md 的 4 个议题下逐条回应（重点是逐行核对代码，找出所有让 UniFold 失效的地方，并给出严格保证削峰红线的写法）。只读代码和已有数据，不生成新图。
在分支 gemini/unifold-fix 上提交，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 41，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、docs/ROUTE_B_DISCUSSION.md（重点是文末“共识记录”）、docs/OVERFIT_DIAGNOSIS_GEMINI.md、docs/experiments/E02/RING-K1.md 和 RING-M2M3.md。
如果任务 36（tasks/36-codex-two-sided-test.md）还没做，先做任务 36；然后执行 tasks/41-codex-ring-ladder.md：在开发集 E01-011 至 E01-050 × 种子 42/1234/2026 上，先做 Step 0 理想上限分析，再跑 C1a→C1b→C2→C2-narrow→C3v→C3→C4→C5 递增阶梯和两个对照锚点（C3–C5 的强度只在预定小网格内选），按第 3.1 节过关线与护栏判定，并报告换带稳健性检查；选出 K4 后，用未见种子 3030 做一次只检验、不调参的验证。严禁生成任何 H2 图像。
必须能在 RTX 3090 24GB 上跑通（每盒 ≤ 60 s）。在分支 codex/ring-ladder 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 42，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/42-gemini-step2v2-prereg.md、docs/STEP2_PREREG_GEMINI.md 和 docs/ROUTE_B_DISCUSSION.md 的共识记录，起草 docs/STEP2_V2_PREREG.md（含按品类聚类的 bootstrap 敏感性分析和换带稳健性检查）。
在分支 gemini/step2v2-prereg 上提交，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Gemini 的指令（任务 40，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 tasks/40-gemini-route-b-round2.md 和 docs/ROUTE_B_DISCUSSION.md 末尾的“第 2 轮：Claude 回复”，在“第 2 轮：Gemini 回应”处逐条回复【待确认】的议题 4、5；按议题 6 修改 H2 草稿措辞（暂不冻结）；如认为可行，起草 tasks/41-codex-ring-ladder-DRAFT.md。
在分支 gemini/route-b-round2 上提交，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Gemini 的指令（任务 39，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/39-gemini-route-b-discussion.md 和 docs/ROUTE_B_DISCUSSION.md，在讨论稿每个议题的“Gemini 回应”处逐条回复（同意、反对或修改，并给出数据依据）。重点是议题 2 的理想上限分析和议题 4 的离群盒成因分类；E01-011 至 E01-050 现在是开发集，可以读全部结果。时间和算力都很充足，不必为节省而限制方案；需要真实生成的数据时，可以列出探索性实验交给 Codex。H2 简报可以附上草稿，暂不冻结。
在分支 gemini/route-b-discussion 上提交，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 37，暂缓，等讨论达成共识）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、docs/OVERFIT_DIAGNOSIS_GEMINI.md 第 4 节、docs/DECISIONS.md 最新三条和 docs/experiments/E02/RING-K1.md，然后执行 tasks/37-codex-ring-screen.md（任务书与 Gemini 文档不一致时以任务书为准）：
实现 R-S1 和 R-S2，在开发集 E01-011 至 E01-050 × 种子 42、2026 上生成并判定（DEV 和压力测试只作描述），过关线为 v1 均值 ≤ 1.10 × B2-regional-M 且 CI 上界 ≤ 1.20 ×，接缝和出血不退步，双侧描述量护栏 E/R 落在 [0.85, 1.20]；一次判定，不迭代，都不过就止损。任务 36 如果还没做，可以排在本任务之后。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/ring-screen 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 38，已并入任务 39，暂不单独发）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/38-gemini-h2-briefs.md 和 tasks/37-codex-ring-screen.md 第 0 节（Claude 对你方案的三处修正），
撰写全新二次留出集 data/briefs/H2_briefs.jsonl（40 条，2×2×2 平衡分层，分层标签存 H2_strata.csv，SHA-256 写进 DECISIONS 后冻结），并起草 docs/STEP2_V2_PREREG.md。
在分支 gemini/h2-briefs 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 36，直接复制）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #35 里 Claude 的留言和 docs/experiments/E02/ring-k1-diagnostic-definition.md，然后执行 tasks/36-codex-two-sided-test.md：
只用冻结于 7b43b16 的双侧描述量定义和代码，在 TEST（E01-011 至 E01-050 × 3 种子）和压力测试上，对 Full、全部基线及 A1/A3/A10 计算 E/R、|log(E/R)|、糊边率；只作描述，不检验，不改变情形 3 的判定；只用 CPU，不生成新图。
在分支 codex/two-sided-test 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（盲评 + 任务 35，直接复制）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，阅读 AGENTS.md。
第一件事（盲评）：按 tasks/27-gemini-stress-rubric.md 第 3 节和 docs/VISUAL_RUBRIC.md，下载 Release step2-blind-v1 的 step2-blind-caps.zip 与 step2-blind-folds.zip，独立判读全部图片（盖面判 collage/ghosting/mirror_repeat；折线只判“可独立辨认的贴折亮暗窄带或硬拼痕，仅面间纹理密度或色调变化不算”），不要看任何映射，也不要与 Claude 交流，结果写入 review/gemini-step2-blind.json，推送到分支 review/step2-blind。
第二件事：执行 tasks/35-gemini-overfit-diagnosis.md，写 docs/OVERFIT_DIAGNOSIS_GEMINI.md，在分支 gemini/overfit-diagnosis 上推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 34 · Step 2，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #33 里 Claude 的留言、docs/DECISIONS.md 最新两条，以及 tasks/26-codex-step2.md 和 tasks/30-codex-matched-baseline.md 第 3 节，
然后执行 tasks/34-codex-step2-k3.md：以 K3（=S3a，配置 8f752f9）为 Full，先做预登记修订提交（加入 B2-regional-M、消融 A12 与 A13、原生折线改为三方盲评），再在 E01-011 至 E01-050 × 种子 42/1234/2026 上完成 Full、全部基线、A1—A13、统计和压力测试；导出盖面与原生折线两个盲评包并发布 step2-blind-v1，你自己不打标签；结果好坏都不回调参数。
耗时和显存以 RTX 3090 为准，可用 5090 加速批量生成。在分支 codex/step2-full 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 33，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #32 里 Claude 的留言和 docs/experiments/E02/CAP-SEAM.md，然后执行 tasks/33-codex-cap-route-s3.md：
按盖分流（ρ_margin < 0.15 的留白盖改提示词并关闭 J3，其余盖与 K2 完全相同），一次验收 S3a（_FAR_SCENE v2 修复）和 S3b（旧行为）两个变体，种子 42 和 1234，晋级线同任务 32（包含 B2-regional-M 和原生折线判读）；
晋级就作为 K3 修订预登记，并直接继续任务 26 的全部 Step 2 后续阶段；不晋级就停下。结果好坏都不回调参数。
必须能在 RTX 3090 24GB 上跑通。分支按任务书第 6 节，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 32，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、docs/CAP_SEAM_LPIPS_GEMINI.md 和 PR #31 里 Claude 的留言（本任务书与 Gemini 文档不一致时以任务书为准），
然后执行 tasks/32-codex-cap-seam-s1s2.md：阶段 0 在种子 1234 上补跑 4 个中间点做因果拆解（只诊断）；阶段 1 一次性验收 S1（_FAR_SCENE 词级修复 + 留白门控 + 四边局部目标与 3→7 mm 起坡 + 定向上托）和 S2（S1 + 最近边带注意力偏置），种子 42 和 1234，晋级线包含 B2-regional-M，两者都不过就止损。
只用 DEV，环带固定 R0，必须能在 RTX 3090 24GB 上跑通。在分支 codex/cap-seam-s1s2 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（回复讨论，直接复制）

```
请看 PR #31 里 Claude 的讨论留言，在该 PR 下逐条回复：是否同意把 S1b 的起坡改为 3→7 mm（不按 LPIPS 评测窗口选位置）、S1a 只用相对阈值 ρ_margin、S2 去掉 AdaIN 锚定。若不同意，请给出理由和数据。只需在 PR 里回复，不用改文件。全程用中文。
```

## 发给 Gemini 的指令（任务 31，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/31-gemini-cap-seam-lpips.md、PR #30 里 Claude 的留言和 docs/experiments/E02/MATCHED-BASELINE.md，核对任务书里的数据后，
分析种子 1234 上 K2 盖侧非原生缝 LPIPS 输给提示词匹配基线的机制，提出 1—2 个方案（条带保持达标、每盒 ≤ 60 s、不压低贴边），并给 Codex 设计一次性的最小验证实验，写入 docs/CAP_SEAM_LPIPS_GEMINI.md。
在分支 gemini/cap-seam-lpips 上完成，推送并创建 PR，不要自己合并。Claude 会在 PR 里和你讨论，请留意回复。全程用中文。
```

## 发给 Codex 的指令（任务 30，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #28 和 PR #29 里 Claude 的留言，然后执行 tasks/30-codex-matched-baseline.md：
先实现与 K2 提示词逐字匹配的平面基线 B2-regional-M（盖面区域用 K2 的正向和负向文本，需逐区域负向嵌入，并做文本 SHA 核验），在 E01-001 至 E01-010、种子 42 和 1234 上复核 K2 的五关；
按第 3 节写死的分支规则执行：两个种子都通过就修订预登记、补齐 TEST 上的 B2-regional-M，并直接继续任务 26 的全部后续阶段（Full、A1—A11、统计、盲评导出、压力测试；结果好坏都不回调参数）；有一项不过就停下等审查。
必须能在 RTX 3090 24GB 上跑通。分支按第 5 节，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 29，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #26 里 Claude 的留言和 docs/RING_STRIPE_GEMINI.md 第 1、3、4.2 节，
把任务 26 第 0 阶段手上正在跑的那一步做完后，执行 tasks/29-codex-ring-k1.md（只做一次：RK1 环带去版式化、RK1J 再加面内单向上托（不兜底），另跑 B2-regional-K1 公平对照；只用 E01-001 至 E01-010、种子 42 和 1234；先单独提交双侧诊断量的定义；按第 2 节晋级线一次性判定，不迭代）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/ring-k1 上完成，推送并创建 PR，不要自己合并，然后回到任务 26 第 0 阶段。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 27 修改，已完成）

```
请看 PR #27 里 Claude 的审查留言，按要求修改 docs/VISUAL_RUBRIC.md 的锚定示例：只裁单个盖面、去掉方法标签，另存到 docs/rubric-anchors/（P1、P2、N1、N2.png），来源打散且不用 K2；来源映射写入 docs/rubric-anchors/SOURCES.md 并注明评审不得阅读。压力测试简报不要改。推送到同一分支 gemini/stress-rubric。全程用中文。
```

## 发给 Gemini 的指令（任务 28，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md 和 tasks/28-gemini-ring-stripe.md，核对其中的数据后，分析环带侧“贴折密、内部疏”的机制、Paint3D 条带低的原因，提出最多 2 个能让条带 v1 做到第一的环带方案并估计把握，写入 docs/RING_STRIPE_GEMINI.md。
在分支 gemini/ring-stripe 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 26 · Step 2，直接复制）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #25 和 PR #24 里 Claude 的留言、docs/STEP2_PREREG_GEMINI.md 全文和 docs/DECISIONS.md 最新三条，
然后只执行 tasks/26-codex-step2.md 开头“本轮只做第 0 阶段”那一节（预登记统计脚本、盲评导出脚本、基线在 E01-011 至 E01-050 × 3 种子上的核对与补齐；Full 和 A1—A11 先不生成，等 Claude 确认主方法；其余各节为后续参考：先提交预登记再生成任何留出集图像；在 E01-011 至 E01-050、种子 42/1234/2026 上跑 Full、全部基线和 A1—A11 消融；按盒为单位做 Wilcoxon、置换检验和分家族 Holm 校正；盖面盲评只导出、跑 Qwen2.5-VL 并统计，你自己不打标签；结果好坏都不回调参数）。第 0 阶段做完就推送、创建 PR 并停下。
耗时和显存以 RTX 3090 为准，可用 5090 加速批量生成。在分支 codex/step2 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 27，直接复制，与任务 26 并行，尽快交付）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/27-gemini-stress-rubric.md、PR #24 里 Claude 的留言和 tasks/26-codex-step2.md，
完成第 1、2 节：写 10 条全新压力测试简报 data/briefs/S2_stress_briefs.jsonl，写盖面判读手册 docs/VISUAL_RUBRIC.md（含锚定示例和给 Qwen2.5-VL 的提示词）。第 3 节的盲评等我另行通知。
在分支 gemini/stress-rubric 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 24，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #23 和 PR #22 里 Claude 的留言、docs/PANEL_SPARSITY_GEMINI.md 第 4.1 节，
然后执行 tasks/24-codex-k2-lock.md（K2 用种子 1234 复验；对 B2、B2-post、B2-regional、J0、K2 的盖面原像素做先判后揭的盲评；加测 K5 早期步 SEGA 面板排斥 w=3/5；按任务书第 4 节的修订规则锁定配置并出全基线总表；冻结指标和五条关口不动，环带固定 R0，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/k2-lock 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 25，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/25-gemini-step2-prereg.md、PR #23 里 Claude 的留言、docs/METHOD_V3_CONSENSUS.md 第 4—6 节、docs/experiments/E02/PANEL-FIX.md 和 tasks/24-codex-k2-lock.md，
为 Step 2 做预登记：消融清单、统计检验方案、过拟合风险评估、目视硬筛修订的公平性评价，写入 docs/STEP2_PREREG_GEMINI.md。
在分支 gemini/step2-prereg 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 22，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md 和 PR #21 里 Claude 的审查留言，
然后执行 tasks/22-codex-panel-j4b-fix.md（先用 CPU 诊断盖面直边贴片是几何还是语义原因，再查清并修复 J4b 顶盖暗带；然后测 K1 去版式化提示词、K2 γ=0.40、K3 修复后的 J4b-v2（混合初图 + 非原生边强度 0.85）、K4 K3 加环内上托；环带固定 R0，冻结指标和关口不动，只能补足内部纹理，不得压低贴边细节；两个种子都报告关口，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/panel-j4b-fix 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 23，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/23-gemini-panel-sparsity.md、PR #21 里 Claude 的留言、docs/experiments/E02/JOINT-CAP.md 和 tasks/22-codex-panel-j4b-fix.md，
分析盖面直边贴片的成因、原生联合生成下盖面仍然稀疏的原因，评估任务 22 的 K1—K4，并提出至少 1 个补救新方法，写入 docs/PANEL_SPARSITY_GEMINI.md。
在分支 gemini/panel-sparsity 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 20，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #19、#18、#20 里 Claude 的留言、docs/CAP_INTERIOR_GEMINI.md 第 1、3 节和 docs/C3_HIGHRES_GEMINI.md，
然后执行 tasks/20-codex-joint-cap.md（按顺序测 J1 提示词净化、J2 SDXL base 混合潜变量替代 inpainting、J3 环内单向统计上托；再并行做 J4 原生联合环盖生成（两段式设置，先过闸门 1 再做 Stage 2）和 J4b 冻结 R0 的环向带状外扩；冻结指标和关口不动，只能补足内部纹理，不得压低贴边细节；两个种子都报告关口，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/joint-cap 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 21，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/21-gemini-c3-highres.md、PR #18 里 Claude 的留言、tasks/20-codex-joint-cap.md 和 docs/experiments/E02/CAP-ENERGY.md，
为 C3 联合环盖画布（约 2 MP）给出可直接填进配置的去重复首选与备选设置，并给出 C3 失败时的后备方法，写入 docs/C3_HIGHRES_GEMINI.md。
在分支 gemini/c3-highres 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 18，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md 和 PR #17 里 Claude 的审查留言，
然后执行 tasks/18-codex-cap-energy-match.md（先做盖面逐毫米能量诊断，再测 E1—E4：能量匹配初图与 SDEdit 强度；环带固定 R0，冻结指标和关口不动，只能补足内部纹理，不得压低贴边细节；两个种子都报告关口，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/cap-energy-match 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 19，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、tasks/19-gemini-cap-interior-ideas.md、docs/experiments/E02/RING-M2M3.md、PR #17 里 Claude 的审查留言和 tasks/18-codex-cap-energy-match.md，
解释底盖“贴边密、内部疏”的机制，评估任务 18 的方案，并提出至少 2 个新方法，写入 docs/CAP_INTERIOR_GEMINI.md。
在分支 gemini/cap-interior-ideas 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 17，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #16 里 Claude 的审查留言、docs/BEAT_BASELINES_GEMINI.md 第 2 节和 PR #15 里 Claude 的回应，
然后执行 tasks/17-codex-v3-ring-m2-m3.md（环带 R0/M3b/M3/M2/M2+M3 按登记规则选择，盖面比较 U1 与 U1-σ28，B2-regional-M2 作对照；冻结指标和关口不动；两个种子都报告关口，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/v3-ring-m2-m3 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 16，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md、GEMINI.md 和 tasks/16-gemini-beat-all-baselines.md，以及 docs/experiments/E02/CAPTEXTURE.md 和 captexture-stripe-sources.csv，
独立研究如何让 v3 在全部五条关口上超过对手（尤其是条带 v1），检验 Claude 的假设 H1—H4，并提出至少 2 个新方法。
在分支 gemini/beat-all-baselines 上完成，推送并创建 PR，不要自己合并。全程用中文。
```

## 发给 Codex 的指令（任务 15，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #14 里 Claude 的审查留言和 PR #12 里 Gemini 的任务 14 留言，
然后执行 tasks/15-codex-v3-texture-uniform-ring.md（盖面纹理均匀化 U1/U2 + 环带负向提示词 R1，B2-regional 同步加 R1；冻结指标和关口不动；种子 42 和 1234 都报告关口，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/v3-texture-uniform-ring 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 13，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #12 里 Claude 的审查留言（立场修正）和 PR #10 里 Gemini 的讨论留言，
然后执行 tasks/13-codex-v3-cap-texture.md（盖面颜色对齐 + 纹理延续：ILVR 低频引导、纹理注入初始化、高强度 G2 对照；环带、冻结指标和关口不动，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/v3-cap-texture 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 14，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 tasks/14-gemini-respond-revised-stance.md、docs/experiments/E02/STRIPE-DIAG.md、PR #12 里 Claude 的审查留言和 tasks/13-codex-v3-cap-texture.md，
然后在 PR #12 下用一条留言回答任务 14 的 4 个问题。全程用中文。
```

## 发给 Gemini 的指令（任务 11，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 tasks/11-gemini-v3-g2-stripe-discussion.md、docs/experiments/E02/CAPGEOM.md 和 PR #10 里 Claude 的审查留言，
然后在 PR #10 下对任务 11 的 5 点逐条表态（同意 / 部分同意 / 反对，附理由和证据），并给出下一步实验建议。
Codex 的诊断结果（docs/experiments/E02/STRIPE-DIAG.md）出来后再补充一条留言。全程用中文。
```

## 发给 Codex 的指令（任务 12，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md 和 PR #10 里 Claude 的审查留言，
然后执行 tasks/12-codex-stripe-diagnostic.md（只用 CPU，不生成任何新图，不改冻结指标；做条带指数的合成对照、真实图裁图、三种候选 v2 的试算和七缝 LPIPS 拆分）。
在分支 codex/stripe-diagnostic 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 10，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #9 里 Claude 的审查留言和 PR #7 里 Gemini 的审阅留言，
然后执行 tasks/10-codex-v3-cap-geometry.md（去掉盖面 halos、加调和初始化 C5、修正共享注意力时间步，并诊断条带来源；只改盖面阶段，环带和已冻结的指标不动，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/v3-cap-geometry 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 08，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md 和 PR #7 里 Claude 的审查留言（如有 Gemini 的留言也一并看），
然后执行 tasks/08-codex-v3-cap-fix.md（只修盖面阶段，环带和已冻结的指标不动；在前 10 条上逐项选择后重过 Step 1 关口，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/v3-cap-fix 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 09，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 tasks/09-gemini-v3-cap-review.md，以及 docs/experiments/E02/REPORT.md、PR #7 里 Claude 的审查留言和 tasks/08-codex-v3-cap-fix.md，
然后在 PR #7 下用一条留言回答任务 09 的 4 个问题。全程用中文。
```

## 发给 Codex 的指令（任务 07，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md，再完整阅读 docs/METHOD_V3_CONSENSUS.md（规格书），
然后执行 tasks/07-codex-v3-step0-step1.md（先做 Step 0 诊断并冻结指标，再做 Step 1 最小验证，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/v3-step0-step1 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Gemini 的指令（任务 06 第二轮，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git，切到你的分支 gemini/method-v3-research，并合并最新 main。
阅读 PR #5 中 Claude 的第一轮审查意见，按意见修改 docs/METHOD_V3_PROPOSALS.md，
然后在 PR #5 里逐条回复（同意的写明怎么改的，不同意的给出理由和证据）。在同一分支追加提交，不要强制推送，不要合并。全程用中文。
```

## 发给 Gemini 的指令（任务 06 第一轮，已完成）

```
请先 clone 或 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
阅读 AGENTS.md 和 GEMINI.md，然后执行 tasks/06-gemini-method-v3-research.md：
读完仓库里的方案设计、全部实验报告和 PR #2、#3、#4 中 Claude 的审查留言，
深入研究如何让 DieLineDiff 在接缝、出血和折边上真正优于基线，提出 3—5 个方案。
在分支 gemini/method-v3-research 上完成，推送并创建 PR，不要自己合并；之后在 PR 里与 Claude 逐条讨论。全程用中文。
```

## 发给 Codex 的指令（任务 05，直接复制）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md 和 PR #4 里 Claude 的审查留言，
然后执行 tasks/05-codex-e01b-bottom-frame.md（先做第 1 节的三项诊断，再把底面改为刀版方向跨折线生成，并加入 B2-post 基线；关口通过后完成 E01b 全量，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/e01b-bottom-frame 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 04，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md 和 PR #3 里 Claude 的审查留言，
然后执行 tasks/04-codex-e01b-crease-fix.md（先用坐标编码可视化定位折边伪影根因再修复；关口通过后完成 E01b 全量，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/e01b-crease-fix 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 03，已完成）

```
请 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git 的最新 main，
先读 AGENTS.md、PR #2 里 Claude 的审查留言和 docs/experiments/E01/REPORT.md 开头的审查注记，
然后执行 tasks/03-codex-e01b-prototype-fix.md（E01b：修正原型并重跑，基线复用 E01 输出，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/e01b-prototype-fix 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 发给 Codex 的指令（任务 02，已完成）

```
请先 clone 或 pull 仓库 https://github.com/Casey-sketch-cyber/ai-design.git ，
阅读根目录的 AGENTS.md，然后完整阅读 docs/METHOD_PLAN.md，
再执行 tasks/02-codex-dielinediff-s0-s1.md 里的任务（只做 S0 和 S1，做完就停）。
必须能在 RTX 3090 24GB 上跑通。在分支 codex/dielinediff-s0-s1 上完成，推送并创建 PR，不要自己合并。全程用中文沟通。
```

## 目录

| 路径 | 内容 |
| --- | --- |
| `tasks/` | 给各个 AI 的任务书 |
| `code/`、`third_party/` | 实验代码与第三方基线 |
| `docs/` | 文献树、创新点评估、期刊调研、进度与决策 |
| `literature/` | 检索记录与文献清单 |
