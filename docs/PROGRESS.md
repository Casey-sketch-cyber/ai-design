# 项目进度（交接记录）

> 每个 AI 结束工作前在最上方追加一条记录，新的在上面。

## 当前状态

目标期刊为 *Computers, Materials & Continua*（CMC），尚未提交。[英文主稿](../paper/latex/main.tex)使用期刊官方 LaTeX 模板，共 15 页。投稿文件见[投稿包说明](../paper/submission/README.md)，投稿前需要作者确认的事项见[核对清单](../paper/submission/CHECKLIST.md)。正文以外的全部结果在[实验细节](EXPERIMENT_DETAILS.md)。中文核对 PDF 只在本地交给作者。
[Zenodo 数据集 1.0.0](https://zenodo.org/records/25077557) 和 [DieLineDiff 代码](https://github.com/ZTL-SZPU/DieLineDiff)均已公开。投稿版本见[固定提交](https://github.com/ZTL-SZPU/DieLineDiff/tree/dfb9c56ad797296b6c8450854f4d4535002f21ba)。

### 2026-12-31 · Codex · 公开 DieLineDiff 代码并更新 CMC 投稿包

- 按作者指定，将独立代码仓库首次推送到 `ZTL-SZPU/DieLineDiff` 的 `main` 分支。337 份归档源码、配置和测试与原研究提交一致，另附运行示例、简报、分数表和复算脚本。未上传投稿稿件、开发历史或模型权重。
- 匿名重新克隆并检查了 GitHub 网页、原始文件和 Zenodo DOI。4,940 条观测和全部统计结果复算吻合。代码测试通过 286 项，Windows 跳过 1 项 POSIX 权限检查。核对了常规和压力测试各一个样本的配置及几何，未重跑 GPU 生成。
- 英文稿、中文核对稿、Word 投稿信和投稿说明都指向相同的[源代码](https://github.com/ZTL-SZPU/DieLineDiff/tree/dfb9c56ad797296b6c8450854f4d4535002f21ba)和[实验细节](https://github.com/ZTL-SZPU/DieLineDiff/blob/dfb9c56ad797296b6c8450854f4d4535002f21ba/docs/EXPERIMENT_DETAILS.md)。打包时检查版本和可点击链接。独立代码库的提交号需在该库中验证。
- 正文测试通过 99 项。更新了本地投稿 ZIP 和解压目录，英文稿 15 页，中文核对稿 12 页，投稿信 1 页。源文件解压重编后文字和画面逐页一致。图片和 Zenodo 记录未改，中文稿仍只在本地交付。

### 2026-12-30 · Claude · 按 CMC 重写论文并生成投稿包

- 按 [paperwrite](https://github.com/Casey-sketch-cyber/paperwrite) 的五条规则重写正文，只讲一个论点：每个面在画的时候要看得见将来的邻居。故事先经作者确认，见[论文故事](PAPER_STORY.md)。题目和 GPT-6 声明不变，没有补实验，没有新增论文。
- 五张图全部重画，表格合并为一张。离开正文的 7 个变体、其余指标和检验细节写进[实验细节](EXPERIMENT_DETAILS.md)，由脚本从结果文件生成，其中也写明折线限值没有达到、四种盒型的扩展和多人目视检查没有做。
- 新增[正文测试](../paper/test_manuscript.py)，从结果文件重算正文每个数字，并检查图例选取规则、用词、摘要字数和文献编号。
- 更正两处：三篇 ICLR 论文的页码按官网论文集改；折线处多出的纹理能量由 46% 改为 45%，原值为 45.4977。
- 投稿包、独立 TIFF 图件和中文核对 PDF 只在本地交付，没有发布 GitHub Release。主图约 15 MB，不进仓库，重画方法见[图件说明](../paper/figures/claude/README.md)。
- 作者看过后觉得摘要偏长，由 357 词压到 246 词。三维方法的耗时对比、单盒耗时和逐个拿掉邻居的细节只留在正文第 4.2、4.3 节，结论不变。中文核对稿和投稿包同步重建。
- 作者觉得疑问句偏多，英文正文由 12 处减到 4 处，只留引言的研究问题和第 4 节开头的三个实验问题，其余改成直接给出结论的陈述句。
- 按作者要求，Zhantu Liang 只保留深圳职业技术大学一个单位，资助声明删去文章处理费一句，投稿信同步。
- 坑：期刊模板编译时固定给出三条警告（`\include` 的位置、列类型 C 重名、页眉高度），不影响结果，编译脚本会照样列出。Electronics 稿的构建脚本已随模板替换，旧文件见提交 f5ea7cb。

### 2026-12-21 · Codex · 整理 Electronics 转投包

- 使用公开 Zenodo 版本作为底稿，切换文档类，摘要精简至 195 词，更新中文核对稿和一页投稿信。保留原 AI 声明及实验内容。
- 作者确认深圳职业技术大学博士后科研启动基金 6026331014K 支持研究与 APC，已同步正文、中文稿和投稿信。按作者最新要求移除投稿信中的上一轮处理结果。既往投稿申报和原稿号填写见投稿核对清单。
- 中英文稿各 18 页，24 个图表和公式页码一致。投稿包 12 件，更新投稿信后其余 11 件逐字节一致，源码解包后独立重编译，18 页文字和渲染像素全部一致。

### 2026-12-17 · Codex · 发布 Zenodo 数据集并同步数据可用性声明

- 作者明确委托公开原有 Dataset。核对题名、作者、许可和 30 个上传文件，发布日期改为实际公开日。公开页显示 Open，全部 30 个 MD5 与本地清单一致。
- 同步英文稿、中文核对稿、投稿信和补充材料说明。第 15、16 页均可直达 Zenodo 记录，也保留版本 DOI。中文 PDF 仅本地交付，未变更资助和 GPT-6 声明。
- 投稿信用作者修订过的 Word 文件为底稿。中英文各 18 页，正文图表及公式位置一致。投稿 ZIP 共 12 件，九件附件未改，解包后重编译逐页一致。

### 2026-12-17 · Codex · Symmetry 模板迁移及投稿包

- 从 12 月 16 日定稿迁移五章正文，核对 8 个图表标题、277 个表格单元格、16 个公式和 55 条参考文献。更新投稿信及附件编号。
- 中英文均为 18 页，图、表、公式的页码全部对齐。在空目录关闭 shell escape 重编译英文源码包，18 页文本及渲染像素全部一致。
- 本地投稿包共 12 件，补充表 2,508 个数字未变。中文核对稿、旧稿和过程文件不入包。保留原摘要并记录期刊建议字数和工作簿打印设置差异。

## 待办

- [x] 任务 68：网页已核对 30/30 件的文件名、显示大小和 MD5。[原草稿已公开](https://zenodo.org/records/25077557)。[运行记录](DATA_RELEASE_PLAN.md#任务-68-续传核对2026-12-15)
- [x] Claude：把剩余的 “development-set / 开发集” 改为事后敏感性扫描。（2026-12-14：正文重排时原 3.3 节已删，S1 Data 图注中英文均改为 post-hoc / 事后；`S4_Table.xlsx` 的 E 节标题并入任务 69。）
- [x] Codex：任务 69，Fig 3、Fig 5、S3 Fig 改画柱状图，同步 xlsx 表注和 S4E 标题（已并入原 `paper_supplement.py` 待办）。[任务书](../tasks/69-codex-bar-figures.md)
- [x] Codex：任务 70，英文正文迁移到 LaTeX，核对通过，已移除旧稿和专用构建依赖。[任务书](../tasks/70-codex-latex-only.md)
- [x] Codex：第 2.4 节展开 LPIPS 和 HPS v2，第 4.1.4 节说明 53 个有效检验与 56 项预设检验族，投稿信已同步更新，已生成双语核对稿及 16 件初投文件。
- [x] 作者：图注不另加 AI 说明。2026-12-16 修订后，披露范围见[格式审计第 44 项](../paper/submission/PLOS-FORMAT-AUDIT.md)。
- [x] Codex：S1 Data 的 README、字段字典与中文说明已同步，重新生成的 ZIP 及其校验和见[清单](../paper/supplement/release-assets.csv)。
- [x] Codex：逐篇核对并补全 `references.bib` 中 23 条会议论文的出版页码。
- [ ] 作者：决定页码修订后的英文 PDF（`main.pdf`、`main-reading.pdf`、`main-submission.tex`）和新版 `S1_Data.zip` 是否发布到公开 Release。PR #72 只在本地构建并记下校验和，`paper-latex-v2`、`paper-supplement-v1` 中的旧件早于本次修订。
- [ ] 作者：论文接收后在 Zenodo 发布草稿 25077557；审稿期间如需让审稿人访问，用草稿的预览链接私下提供。
- [ ] 作者：逐条确认审计中标为“需作者确认”的项目，包括单位英文名、CRediT 与 ORCID、p 值是否列确值（第 6、22、43、44 项）。
- [x] Claude：审查并合并 PR #63、#64、#68、#69、#70、#71（2026-12-15）。#66 单独合并会在 `docs/PROGRESS.md` 冲突，故经 #68 合入，#66、#67 由 GitHub 自动标为已合并；PR #65 由 #70 取代后关闭。
- [x] Claude：审查任务 62 的图件清单、新版 TIFF 自查和 S3 Fig 编号。（2026-12-15：S3 Fig 已由任务 69 重画为 v5，`release-assets.csv` 的当前版本与图注编号一致。）
- [x] Claude：合并任务 60（PR #56），将 Fig 1、Fig 2 图内文字调整为 8 pt 并重新导出。
- [x] Claude：审查并合并任务 58（PR #54）与任务 57（PR #55）。
- [x] Gemini：正文定稿时核对 S1 Text 的 LPIPS 骨干。（2026-12-14 Claude：S1 Text 已不再描述指标实现，AlexNet v0.1 记在 [code/README.md](../code/README.md)。）当前文字为 VGG，冻结计算使用 `lpips.LPIPS(net="alex", version="0.1")`。 [指标实现](../code/dielinediff/metrics/learned.py)
- [x] Claude：审查任务 64（分支 `gemini/chinese-version`）论文中文版及 PR 说明中记录的英文稿疑似格式/措辞小点，以及 Codex 任务 63、65。（已于 PR #60–#62 合并时完成。）
- [x] Codex：执行任务 63（Zenodo 草稿建档、预留 DOI 与回填，不发布）与任务 65（PLOS ONE 投稿格式逐项核对）。
- [x] Gemini：任务 64（忠实翻译 `paper/manuscript.md` 与 `paper/supporting-information.md` 至 `paper/zh/`，生成宋体单倍行距 `manuscript-zh.docx` 与 `README.md`，未修改英文稿，分支 `gemini/chinese-version`）。
- [x] Claude：审查合并 PR #58（任务 62）与 PR #59（任务 61），写入通讯作者邮箱与 cover letter 日期，下达任务 63、64、65。
目标期刊为 ***PLOS ONE***。PR #56（任务 60：`paper-figures-claude-v1`）与 PR #57（任务 59：投稿前收尾与 cover letter）已由 Claude 审查合并，且 Claude 已将 Fig 1、Fig 2 图内文字调整至 ≥ 8 pt 并暂存至 `claude/fig-tiff-v2`。任务 61（Gemini，分支 `gemini/focus-revision`）已按作者“围绕突破点、弱点只在局限性中简要提及”的原则完成正文聚焦压缩（标题去 `Two-Sided`、贡献留 2 条、摘要 218 词、3.3 节压成一段、原表 3 并入 `S4 Table`、原表 4 改为 `Table 3`、原 Fig 6 改为 `S3 Fig`、删去讨论 4.1–4.2、清除内部词 `hooks`、cover letter 与补充材料/核对表/投稿清单同步、重建 `manuscript.docx` 并完成可读性与 OOXML 核验），待 Claude 审查；Codex 并行执行任务 62（发布 `paper-figures-claude-v2` 与 `paper-figures-v4`）。

## 待办

- [ ] Claude：审查任务 61（分支 `gemini/focus-revision`）聚焦压缩稿、2 个标题候选与重建的 `manuscript.docx`，以及任务 62（Codex 图件 `paper-figures-claude-v2` / `paper-figures-v4`）。
- [ ] Codex：执行任务 62（`tasks/62-codex-figure-release-v2.md`），将 `claude/fig-tiff-v2` 发布为 `paper-figures-claude-v2`（`Fig1.tif`、`Fig2.tif` ≥ 8 pt），将原 `Fig6.tif` 重命名为 `S3_Fig.tif` 发布至 `paper-figures-v4`，并更新 `paper/figures/release-assets.csv` 与 `README.md`。
- [ ] 作者：确认标题候选（首选 `DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging`），对照 [paper/submission/CHECKLIST.md](../paper/submission/CHECKLIST.md) 补齐通讯作者邮箱、短标题、Zenodo DOI（回填 cover letter 与投稿系统），在任务 62 合入后回填 `v2`/`v4` 哈希并过 PLOS PACE 检查，运行 `bash paper/submission/build.sh` 生成终版提交稿。
- [x] Gemini：任务 61（按“围绕突破点”原则压缩正文、同步补充材料/故事/核对表/投稿清单/cover letter、重建验证 `manuscript.docx`，分支 `gemini/focus-revision`）。
- [x] Claude：审查合并 PR #56（任务 60）与 PR #57（任务 59），修正 Fig 1–2 图内字号至 ≥ 8 pt 暂存 `claude/fig-tiff-v2`，下达任务 61、62。
- [x] Claude：审查并合并任务 56（PR #53），指定论文采用冻结 preflight 图件，四个双侧端点按原符号出图。
- [x] Claude：审查并合并任务 54（PR #50），修订意见交任务 56。
- [x] Claude：审查并合并任务 51、52（PR #49、#48）。
- [x] 作者：确认目标期刊为 PLOS ONE。
- [ ] 作者：确认标题、公开数据归档负责方、许可和原图托管口径。
- [x] Claude：审查并合并任务 53 初稿包（PR #51），正文修订交任务 55。
- [x] Claude：在 PowerPoint 绘制 Fig 1 和 Fig 2。
- [ ] 作者：补齐 `paper/manuscript.md` 中 `[AUTHOR: …]` 信息，确认授权后使用数据盘分卷发布 Zenodo 记录并回填版本 DOI。
- [x] Gemini：任务 53（定稿 `docs/PAPER_STORY.md` 并完成 *PLOS ONE* 英文初稿、补充材料、56 篇核验 `references.bib`、逐数字核对表与自审报告，分支 `gemini/manuscript-draft`）。

## 待办

- [x] Claude：审查并合并任务 55 第 1 轮修订稿（PR #52）。
- [x] Codex：完成任务 56，按新图号发布 `paper-figures-v2`。
- [x] Gemini：任务 55（按 PR #51 4 条意见完成第 1 轮修订：重排图号 Fig 3–6、清零正文内部代号与路径、收回 5 处无证据因果判断、调整贡献 2 为 `We release …` 并重跑可读性脚本，分支 `gemini/manuscript-r2`）。
目标期刊为 ***PLOS ONE***；PR #52（任务 55 初稿 R2 修订）、PR #53（任务 56 图件修订 `paper-figures-v2`）与 Claude PowerPoint 绘制的 Fig 1–2（`paper/figures/claude/`）均已合入 `main`。任务 57（Gemini，分支 `gemini/manuscript-r3`）已完成第 2 轮修订（更正 `preflight_atlas` 与 `flap_edge_pct` 事实、校准局限性第 1 条、同步 Fig 1–6 与 S2 Fig 图注）及整套 *PLOS ONE* 投稿包（`paper/submission/manuscript.docx`、`plos.csl`、`reference.docx`、`plos_filter.lua`、`build.sh`、`CHECKLIST.md`、`README.md`），待 Claude 审查；Codex 并行执行任务 58（独立补充材料表/数据包、Zenodo 分卷组装与 Fig 5 双向端点微调 `paper-figures-v3`）。

## 待办

- [ ] Claude：审查任务 57（分支 `gemini/manuscript-r3`）第 2 轮修订稿与 *PLOS ONE* 投稿包，及任务 58（分支 `codex/supplementary`）。
- [ ] Codex：执行任务 58（`tasks/58-codex-supplementary-and-release.md`），输出 `S1_Table.xlsx`–`S4_Table.xlsx`、`S1_Data.zip`、数据盘 Zenodo 分卷与 `paper-figures-v3`（Fig 5 微调）。
- [ ] Claude / 作者：将 `paper/figures/claude/fig1`、`fig2` 导出为 600 dpi LZW TIFF（`Fig1.tif`、`Fig2.tif`），连同 `Fig3.tif`–`Fig6.tif` 过 PLOS PACE 检查。
- [ ] 作者：对照 [paper/submission/CHECKLIST.md](../paper/submission/CHECKLIST.md) 补齐全部 `[AUTHOR]` 项（署名、单位、通讯邮箱、非资助致谢、投稿系统声明、Zenodo DOI 与 GitHub Release 发布），改完 `paper/manuscript.md` 后运行 `bash paper/submission/build.sh` 重建终版 `manuscript.docx`。
- [x] Gemini：任务 57（修正 `preflight` 事实与局限性第 1 条、同步全部图注、接入官方 `plos.csl` 与 Word 模板生成 `paper/submission/manuscript.docx` 与 `CHECKLIST.md`，分支 `gemini/manuscript-r3`）。
目标期刊为 ***PLOS ONE***；PR #54（任务 58：补充表 `S1_Table.xlsx`–`S4_Table.xlsx`、`S1_Data.zip`、Zenodo 暂存分卷与 Fig 5 v3）与 PR #55（任务 57：preflight 修正与投稿包）已由 Claude 审查合并，作者与声明信息已定稿（2026-12-10）。任务 59（Gemini，分支 `gemini/final-polish`）已完成投稿前收尾（更正 LPIPS 骨干为 AlexNet v0.1、限定摘要胜出范围、同步 Fig 5 v3 图注、接入全部补充文件与 SHA-256 至投稿清单、起草一页内英文 cover letter、保留全部作者与声明不变并重建验证含作者上标的 `manuscript.docx`），待 Claude 审查；Codex 并行推进任务 60（将 Fig 1、Fig 2 的 600 dpi TIFF 移入 Release `paper-figures-claude-v1`）。

## 待办

- [ ] Claude：审查任务 59（分支 `gemini/final-polish`）投稿前收尾与任务 60（分支 `codex/fig12-release`）Fig 1–2 Release。
- [ ] Codex：执行任务 60（`tasks/60-codex-fig12-release.md`），发布 `paper-figures-claude-v1`（`Fig1.tif`、`Fig2.tif`）并更新 `paper/figures/release-assets.csv` 与 `README.md`。
- [ ] 作者：对照 [paper/submission/CHECKLIST.md](../paper/submission/CHECKLIST.md) 完成最终投稿操作（填入通讯作者邮箱与短标题、运行 `bash paper/submission/build.sh` 重建终版 `manuscript.docx`、按 `docs/DATA_RELEASE_PLAN.md` 上传 Zenodo 获取 DOI 并回填 cover letter 与投稿系统、过 PLOS PACE 图件检查并确认 `S2 Fig` 文件/图注 1:1 对应）。
- [x] Gemini：任务 59（更正 LPIPS 为 AlexNet v0.1、限定摘要范围、接入任务 58 补充文件与 Fig 5 v3 的 SHA-256、起草 `paper/submission/cover-letter.md`、保留作者与声明不变并重建 `manuscript.docx`，分支 `gemini/final-polish`）。
- [x] Claude：录入作者、单位、资助（无）、利益冲突（无）与 CRediT 贡献，导出 Fig 1–2 TIFF 暂存，审查并合并 PR #54、PR #55，下达任务 59、60。
- [x] Codex：完成任务 58，输出 `paper-supplement-v1`、`paper-figures-v3`（Fig 5 菱形双侧端点）与数据盘 Zenodo 暂存分卷（PR #54 已合并）。
- [x] Gemini：完成任务 57，修正 `preflight` 事实与全部图注，搭建 *PLOS ONE* 投稿包与 Word 稿（PR #55 已合并）。
- [x] Claude：用 PowerPoint 完成 Fig 1–2，审查并合并 PR #52（任务 55）与 PR #53（任务 56），下达任务 57、58。
- [x] Codex：完成任务 56，输出 `paper-figures-v2` 并查明 `preflight` 插舌/防尘翼主色填充规则（PR #53 已合并）。
- [x] Gemini：完成任务 55，按 PR #51 4 条意见完成第 1 轮修订（PR #52 已合并）。
- [x] Claude：审查并合并 PR #50（任务 54）与 PR #51（任务 53），下达任务 55、56。
- [x] Codex：完成任务 54，输出 `paper-figures-v1` 与 `docs/DATA_RELEASE_PLAN.md`（PR #50 已合并）。
- [x] Gemini：任务 53（定稿 `docs/PAPER_STORY.md` 并完成 *PLOS ONE* 英文初稿、补充材料、56 篇核验 `references.bib`、逐数字核对表与自审报告，PR #51 已合并）。
- [x] 作者：确认最终目标期刊为 *PLOS ONE* 并确认 Fig 1 采用“示意 + 1:1 原像素对比切片”方案（2026-12-08）。
- [x] Claude：审查并合并 PR #48（任务 52 派生证据）与 PR #49（任务 51 故事第 2 轮修订），下达任务 53、54。
- [x] Codex：完成任务 52，生成 `docs/experiments/E02/paper-evidence/` 派生证据文件（PR #48 已合并）。
- [x] Gemini：完成任务 51，按 PR #47 8 条意见修订 `docs/PAPER_STORY.md`（PR #49 已合并）。
- [x] Claude：审查并合并 PR #47（任务 50），给出 8 条修订意见并下达任务 51、52。
- [x] Claude：审查任务 49 的实现、Step 0 快筛和路线 A 交接（PR #46 已合并，路线 B 结束，回到路线 A，Full 保持 K3）。
- [x] Claude：审查并合并任务 48（PR #45），汇总路线 B2 共识。
- [ ] Claude：审查任务 46 的 UniFold v2 损失分解报告。
- [x] Claude：审查并合并任务 45 的 UniFold v2 实现与 Step 0 止损结果。
- [ ] Claude：审查任务 41 止损结果，按作者更新的评审安排处理路线 A 交接。
- [x] Codex：任务 02，见 `tasks/02-codex-dielinediff-s0-s1.md`（S0 + S1，做完停下等审查）
- [x] Claude：审查任务 02 的 PR #2，通过并合并（2026-11-25），审查意见见 PR 留言
- [x] Codex：任务 03，见 `tasks/03-codex-e01b-prototype-fix.md`（E01b，做完停下等审查）
- [x] Claude：审查任务 03 的 PR #3，通过并合并（2026-11-25），审查意见见 PR 留言
- [x] Codex：任务 04，见 `tasks/04-codex-e01b-crease-fix.md`（做完停下等审查）
- [x] Claude：审查任务 04 的 PR #4，通过并合并（2026-11-25），审查意见见 PR 留言
- [x] Codex：任务 05，见 `tasks/05-codex-e01b-bottom-frame.md`（做完停下等审查）
- [x] Claude：审查任务 05 的 PR #6，通过并合并（2026-11-25）
- [x] Gemini：按 PR #5 中 Claude 第一轮 6 项意见修订 `docs/METHOD_V3_PROPOSALS.md` 并逐条回复（任务 06，分支 `gemini/method-v3-research`）
- [x] Claude：复审并合并 PR #5，完成 docs/METHOD_V3_CONSENSUS.md
- [x] Codex：完成任务 07 Step 0 和 Step 1（见 E02 报告，关口未过）
- [x] Claude：审查任务 07 的 PR #7，通过并合并（2026-11-25）
- [x] Codex：任务 08，见 `tasks/08-codex-v3-cap-fix.md`（盖面修复，已完成，关口未过）
- [x] Gemini：任务 09，见 `tasks/09-gemini-v3-cap-review.md`（已在 PR #7 留言审阅并补录 C5 相关 4 篇文献）
- [x] Claude：审查任务 08 的 PR #9 与任务 09 的 PR #8，均已合并（2026-11-25）
- [x] Codex：任务 10，见 [盖面几何与调和初始化报告](experiments/E02/CAPGEOM.md)
- [x] Claude：审查任务 10 的 PR #10，通过并合并（2026-11-25）
- [x] Gemini：任务 11，见 `tasks/11-gemini-v3-g2-stripe-discussion.md`（已在 PR #10 留言逐条回应 5 项立场）
- [x] Codex：任务 12，已完成 [CPU 条带诊断](experiments/E02/STRIPE-DIAG.md)
- [x] Claude：汇总任务 11、12，修正立场（暂不引入条带 v2），合并 PR #11、#12（2026-11-25）
- [x] Codex：任务 13，见 [盖面颜色与纹理延续报告](experiments/E02/CAPTEXTURE.md)
- [x] Gemini：任务 14，见 `tasks/14-gemini-respond-revised-stance.md`（已在 PR #12 留言回应立场修正并审阅任务 13 设计）
- [x] Claude：审查任务 13 的 PR #14 与任务 14 的 PR #13，均已合并（2026-11-26）
- [x] Codex：完成任务 15。[盖面均匀化与环带横幅报告](experiments/E02/UNIFORM-RING.md)
- [x] Gemini：任务 16，见 `tasks/16-gemini-beat-all-baselines.md`（已提交 `docs/BEAT_BASELINES_GEMINI.md`）
- [x] Claude：审查并合并 PR #16、#15，形成任务 17（2026-11-26）
- [x] Codex：完成任务 17。[两种子环带与盖面报告](experiments/E02/RING-M2M3.md)
- [x] Claude：审查并合并 PR #17（2026-11-26）
- [x] Codex：完成任务 18。[盖面能量匹配双种子报告](experiments/E02/CAP-ENERGY.md)
- [x] Gemini：任务 19，见 `tasks/19-gemini-cap-interior-ideas.md`（已提交 `docs/CAP_INTERIOR_GEMINI.md` 并补录 4 篇核对文献，分支 `gemini/cap-interior-ideas`）
- [x] Claude：审查并合并 PR #19（任务 18）、PR #18（任务 19，解决冲突），形成任务 20、21（2026-11-26）
- [x] Codex：完成任务 20。[联合环盖与去噪引导报告](experiments/E02/JOINT-CAP.md)
- [x] Claude：审查并合并 PR #21（任务 20），形成任务 22、23（2026-11-26）
- [x] Codex：完成任务 22。[盖面贴片和暗带修复报告](experiments/E02/PANEL-FIX.md)
- [x] Gemini：任务 23，见 `tasks/23-gemini-panel-sparsity.md`（已提交 `docs/PANEL_SPARSITY_GEMINI.md` 并补录 4 篇核对文献，分支 `gemini/panel-sparsity`）
- [x] Claude：审查并合并 PR #23（任务 22）、PR #22（任务 23，解决冲突），形成任务 24、25（2026-11-29）
- [x] Codex：完成任务 24。[K2 双种子复验与 K5 报告](experiments/E02/K2-LOCK.md)
- [x] Gemini：任务 25，见 `tasks/25-gemini-step2-prereg.md`（已提交 `docs/STEP2_PREREG_GEMINI.md` 并补录 11 篇统计方法学核对文献，分支 `gemini/step2-prereg`）
- [x] Claude：审查并合并 PR #25（任务 24）、PR #24（任务 25，解决冲突）；**锁定 K2 为 Step 1 最终配置**，形成任务 26、27（2026-11-29）
- [x] Codex：任务 26 第 0 阶段已完成。 [第 0 阶段报告](experiments/E02/STEP2.md)
- [x] Claude：审查并合并 PR #28（任务 29，未晋级，K2 保持锁定）、PR #29（第 0 阶段）、PR #27（判读手册复审通过）（2026-11-29 晚）
- [x] Codex：任务 30 DEV 复核已完成。 [提示词匹配基线 DEV 报告](experiments/E02/MATCHED-BASELINE.md)
- [x] Claude：根据任务 30 的逐盒复核下达任务 32。
- [x] Codex：任务 32 DEV 验收已完成。 [盖侧缝诊断与 S1/S2 DEV 报告](experiments/E02/CAP-SEAM.md)
- [x] Claude：审查并合并 PR #32，下达任务 33。
- [x] Codex：完成任务 33 DEV 验收。 [S3 验收报告](experiments/E02/CAP-ROUTE.md)
- [x] Claude：审查合并 PR #33，锁定 K3 并下达任务 34。
- [x] Codex：完成任务 34 预登记修订。
- [x] Codex：完成任务 34 的正式生成、A1–A13、压力集、数值统计、匿名包和 Qwen 判读。
- [ ] Codex：Claude 与 Gemini 双域回执齐备后，合并三方标签并完成盖面和折线统计。
- [x] Gemini：任务 27 第 1、2 节（PR #27 已合并：压力测试简报与判读手册，锚定图已去标签）；第 3 节待 `step2-blind-v1` 发布后执行
- [ ] Claude、Gemini：分别独立判读已发布的盖面和折线匿名包，在 review/step2-blind 提交两域回执。
- [x] Gemini：任务 28（环带侧条带能否做到第一，**优先**），见 `tasks/28-gemini-ring-stripe.md`（已提交 `docs/RING_STRIPE_GEMINI.md`，分支 `gemini/ring-stripe`）
- [x] Claude：审查并合并 PR #26（任务 28），已用原始数据复核“Paint3D 条带低是贴边糊掉造成的”；PR #27 退回修改锚定图（2026-11-29）
- [x] Codex：任务 29 已完成。[环带去版式化试水报告](experiments/E02/RING-K1.md)
- [x] 作者：暂停 Step 2 的主方法生成，先研究条带 v1 的突破；Codex 只做任务 26 的第 0 阶段（2026-11-29）
- [x] Gemini：任务 21，见 `tasks/21-gemini-c3-highres.md`（已提交 `docs/C3_HIGHRES_GEMINI.md` 并补录 4 篇核对文献，分支 `gemini/c3-highres`）
- [x] Claude：审查任务 01 的 PR #1（2026-11-24，退回）
- [x] Gemini：按 PR #1 审查意见完成 4 项必改与 2 项建议修改，并已在 PR #1 逐条回复
- [x] Claude：复审 PR #1，通过并合并（2026-11-24；顺手更正 Heliyon 解除 On Hold 日期为 2026-05-14）
- [x] 作者：已决定不招募专家或消费者，只用评价方案 A（2026-11-24）
- [x] 作者：指示在 AutoDL RTX 3090 上启动任务 02（S0 和 S1）
- [ ] 作者：确认单位对 MDPI / IEEE Access 的认定口径

## 已知问题

- `literature/papers.csv` 中共有 166 篇文献，其中 161 篇已核对官方摘要（`verified=yes, summary_source=abstract`，含任务 06 新增 22 篇、任务 09 新增 4 篇、任务 16 新增 3 篇、任务 19 新增 4 篇、任务 21 新增 4 篇、任务 23 新增 4 篇、任务 25 新增 11 篇、任务 31 新增 5 篇与任务 35 新增 2 篇）；5 篇标为 `verified=no`（2 篇未定位独立 DOI 的种子文献 + 3 篇 Elsevier 付费墙阻挡摘要的文献），均已单独标注且未作为核心论证依据。
- 公开数据集的国内网络拉取速度与 PKU PosterLayout 协议审批周期需在实验启动第一周实测。
- `docs/JOURNALS.md` 中的 JIF 与中科院 2025 分区来自公开汇总数据，正式投稿前须在 Clarivate MJL 官网与本单位图书馆目录复核。

---

## 工作记录

### 2026-12-16 · Codex · 按作者要求将致谢改为单段

- 中英文稿只保留 GPT-6 翻译与润色声明。投稿信同步删除指向其他工具及核验方法的句子，仍为一页。
- 重新编译 16 页无图稿及两份 19 页带图核对稿，更新初投文件清单。五张主图与九份补充材料不变，未向期刊提交。

### 2026-12-15 · Codex · 同步 AI 声明、投稿信和初投文件

- 按作者提供的 GPT-6 段落更新英文 LaTeX 及中文译文，移除复制的行号。致谢另段保留其他工具用途与核验方法，图注不变。投稿信已重新编译并验证为一页。
- 对照冻结结果，A9、A11、A12 各有一项拼贴盲评指标缺失。对 53 个有效 p 值按预设的 56 项检验族做 Holm 校正。实验数值未改。
- 初投包仅含无图 PDF、投稿信、5 张主图和 9 件补充材料，逐件核对校验和与 ZIP 内容。另交 19 页双语带图核对稿。未公开发布、未向期刊提交。

### 2026-12-15 · Claude · 审查合并 PR #72 与 paperwrite PR #1

- PR #72：用 Crossref 逐条复核 23 条补全的页码，与 `references.bib` 全部一致；S1 Data 的改动只涉及说明文字和字段释义；Zenodo 文件列表截图只有文件名、大小和 MD5，没有个人信息；中文稿只补了页码。已合并。
- paperwrite PR #1（Codex 把这次改稿经验写进写作技能）：内容通用，不含本项目信息。Claude 在合并前补了三处：恢复模板中“只引用已核实的文献，未核实的写 `[CITE: …]`”一条；森林图限定为实证研究，AI 方法论文改用每个方法一根柱或沿有序变量的折线；更正 PLOS ONE 表格规则（禁止彩色文字和图形，模板允许单元格底色，允许粗体和下划线并在表注说明）。已合并。

### 2026-12-15 · Codex · 任务 68 核对 Zenodo 网页草稿

- 沿用原 Dataset 和预留 DOI，未新建记录。原草稿已保存，尚未发布。已核对 30/30 件，共 14,474,284,542 字节。待作者确认后发布。
- [网页回执](zenodo-task63-checks.csv)按实际显示的大小、文件名与 MD5 核对，未回读的 SHA-256 留空。八份留出测试简报的说明与 S1 Data 一致。冻结分卷未改动。
- 重新打开草稿后复核 30 个文件和英文说明。在无 PNG 的目录里，只用当前投稿包和归档代码（合计 4.78 MB）就能逐字节复现 4 张统计表共 170 行。[复算说明](../paper/supplement/README.md#recompute-four-statistical-tables-without-downloading-images)区分复算统计表和从像素重新测量。
- 将方法论文结构、公式、图表、负面结果、补充材料分工与校样核对经验同步到 [paperwrite PR #1](https://github.com/Casey-sketch-cyber/paperwrite/pull/1)，等待审查。

### 2026-12-15 · Codex · 核实会议论文页码，重建 S1 Data，复核 Zenodo 分卷

- 对照会议官网和出版方登记数据补全 23 条页码，BibTeX 空页码提示清零。中英文带图稿各 19 页，55 条参考文献每页起始条目一致，投稿稿 16 页。中英文正文、图表与实验结果未变。
- 八份简报均为留出测试集，种子 42。S1 Data 的 README、字段字典及中文说明改为事后敏感性扫描，按冻结代码核对 LPIPS 骨干网络和翼片边缘指标的统计对象。16 份数据与旧版逐字节相同，19 项通过 CRC、18 项内部校验均通过。提交用本次本地构建，GitHub 历史发布件未替换。
- 本地复核 30 件，共 14,474,284,542 字节。网页要求作者登录，本次未上传，未新建记录或发布。待登录后在现有草稿上传并逐件核对。

### 2026-12-15 · Claude · 审查合并 PR #63–#71

- 作者看过中英文 PDF，认为正文写得可以，决定数值保持按指标取位，不统一为两位小数，理由见 DECISIONS。
- 审查：栈的祖先关系逐层核对无误。#63 的正式文献与统计措辞、#64 的 DOI 回填与 Zenodo 截图（无个人信息）没有问题。#69 的三张柱状图逐项对照表 1、表 2 与 S1 Text：Fig 3 的柱高和星号与表 1 一致；S3 Fig A 按 8 个侧面折线侧加 2 个盖面折线侧合并后，DieLineDiff 为 9.3%，Paint3D 为 67.8%，SyncMVD 约 56%；B、C 两图与 S1 Text 的范围一致；三条图注与图对得上。#70 的 `main.tex` 有 16 个 `equation`，没有强制编号、`\nonumber` 或图形命令，PDF 不进仓库。
- 合并：#63、#64 由草稿转为可合并，#64、#67、#69、#70、#71 的目标分支改为 main，然后依次合并 #63 → #64 → #68 → #69 → #70 → #71。#66 单独合并会在 `docs/PROGRESS.md` 冲突，而 #68 已包含该冲突的解决结果，所以经 #68 合入，GitHub 自动把 #66、#67 标为已合并。合并后 main 的文件树与 `codex/bilingual-review` 完全相同。PR #65 由 #70 取代，已留言关闭。
- AGENTS 第 7 条补上“中文 PDF 只在对话中交付，不公开”。投稿前的遗留事项从格式审计中摘出，登记在待办。

### 2026-12-14 · Codex · 正文按同一版交付中英文带图 PDF

- 新增 `bash paper/latex/build.sh --bilingual`，使用同一组图片、公式与文献表编译英文和中文核对稿。同步中文短题名、颜色投影频率及表 2 的均值差表述。
- 两份核对稿均为 19 页。5 张主图、3 张表、16 个编号公式的页码一致。核对了 55 条文献的引文顺序、表中数值与强调标记。英文阅读稿和 16 页无图投稿版与任务 70 发布件一致。
- PDF 保存在本机，不提交到 Git。后续英文修改需同步译文，再按新分页校对。文献库已有的 23 条页码字段缺失提示仍保留，所有引文均能解析。

### 2026-12-14 · Codex · 任务 70，英文正文仅保留 LaTeX

- 从 PR #65 取回官方模板和样式，按 PR #68 的五章正文转换。自动编号 16 个公式，三表保留逐格强调，五条图注紧跟首次引用段。
- 对照 117 个文本块、5 条图注、277 个表格单元格、77 次引用和 55 条书目，差异为零。确认后移除英文正文的 Markdown、Word 及专用生成依赖。投稿信、S1 Text 和中文阅读稿保持原样。
- [任务 70 发布件](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-latex-v2)包含 16 页投稿版、19 页阅读版、内联书目单文件和核对材料。在线、离线及移除旧稿后的构建一致。投稿前待核事项见格式审计。

### 2026-12-14 · Codex · 任务 69，按新图注重绘数据图并同步补充表

- Fig 3、Fig 5、S3 Fig 的 110 根柱、220 个盒级 BCa 区间端点和 26 颗星已逐项核对。图件见 [paper-figures-v5](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-figures-v5)。图 5C 的盖面六缝色差依据 S1 Data 逐盒表，S1 Table 没有该列。
- [S2–S4](https://github.com/Casey-sketch-cyber/ai-design/releases/tag/paper-supplement-v2) 同步五条表注，S4 保留总览，S4E 和 S1 Data 说明改正八盒样本归属。新旧表 2,148 个数值单元格相同。
- 更新投稿清单和中文稿四个预览链接，重建中文 Word 并检查 15 页。英文正文、图注和实验数据保持不变。

### 2026-12-14 · Claude · 下达任务 70：正文只保留 LaTeX 稿

- 作者决定正文只要 LaTeX 稿。写了[任务 70](../tasks/70-codex-latex-only.md)：Codex 合并 PR #65 的模板和脚本，把重排后的正文转成 `paper/latex/main.tex`，公式用 `equation` 自动编号，表格保留粗体和下划线。逐段比对通过后，`main.tex` 成为正文唯一来源，删除 `paper/manuscript.md`、`manuscript.docx` 和只为 Word 正文服务的构建文件。S1 Text、cover letter 和中文阅读稿不在范围内。README 的 Codex 指令改为任务 69 → 70 依次做，任务 69 第 4 条改为指向任务 70。
- 修复：上一条记录提交时把 `docs/PROGRESS.md` 的两条待办拼坏了，丢了“审查任务 62 的图件清单”一条，这次已恢复。

### 2026-12-14 · Claude · 正文按人工智能论文结构重排，补公式，删防御性文字

- 作者意见五条：缺相关工作等章节；没有公式；数据图偏生物医学风格，应改为柱状图或折线图；文字防御性强（如摘要的 `v1` 句、局限性中的四条“范围边界”）；表格没有突出本文方法的关键数字。
- 先核实 PLOS ONE 官方投稿指南：只规定标题页、摘要、引言的顺序，其余各节可按需要命名和排序，引言需含文献简述，标题不超过三级。据此把[英文正文](../paper/manuscript.md)改为：1 引言（任务、难点、根因、方法、三项贡献）；2 相关工作（包装与平面设计生成、区域控制与无缝扩散、补绘与免训练引导、三维纹理与评测）；3 方法（问题定义、概览、侧环、盖面、颜色）；4 实验（设置、与基线比较、消融、泛化）；5 结论。55 条参考文献全部保留，没有新增。
- 公式 16 个，每个都对照代码核过：循环填充与下采样补列（`v3_circular.py`）、区域交叉注意力（`v3_attention.py`）、谐波加高频初始化与权重、余弦平方包络、低频去除（`v3_ring_midscale_cap.py`、`v3_uniform_texture.py`）、边缘稀疏度（`v3_cap_seam_prompts.py`）、纹理增强及其按通道去均值（`v3_joint_cap_guidance.py`）、LUT 投影在潜空间混合（`ours_tf.py`）、SDR 分母取六个版面的相邻像素色差（`metrics/__init__.py`）、`M3` 判定（`e02_physical.py`）、`v1` 与 $d$。核对中改正了原稿两处不准：背面板提示词是侧面提示词加“信息面安静背景”，不是单独的背面提示词；`A9` 是退回不含版式词的早期盖面提示词模板。另发现 `jung2026twolevel` 讲的是城市设计，不是包装，相关工作中已按原文改写。
- 删去的防御性文字：摘要的 `v1` 句；“Evaluated objectively”“verifiable contributions”“treated strictly as automated model scores”；表注中重复的“底层记录已归档于 S1 Data 和公开仓库”；图注中的“unretouched”“rule-selected”“strictly by integer nearest-neighbor replication”“without occluding pixels”；正文伦理句（改由投稿表单填写，CHECKLIST 已改）；局限性七条整节删去。`v1` 结果在 4.2 节用一段中性文字说明，并给出 DieLineDiff 模糊折线侧最少（9.3%）的数据；两个折痕问题写进结论的后续工作。
- 表 1、表 3 粗体标最佳、下划线标次佳；表 2 粗体标两个均值中较好者，表注补了“结论”列四个取值的含义。
- Fig 3、Fig 5、S3 Fig 的图注按柱状图重写，作图交给 Codex（[任务 69](../tasks/69-codex-bar-figures.md)），README 已加指令。
- 同步：[中文稿](../paper/zh/manuscript-zh.md)按新结构重译，文献编号用脚本按英文稿引用顺序生成，55 条与英文 Word 稿逐条核对标题；中文表 1 改为与英文相同的方向（原转置表在 Word 中方法名被挤断）。S1 Text 中英文的章节交叉引用改为 4.2 节、结论和 4.1.3 节，S3 Fig 分图改为 A–C；S2/S3 Fig 图注同步；`code/README.md` 的代码位置表改为新节号并标出公式号，补了区域交叉注意力一行；S1 Data 字典的节号同步。
- 重建 `paper/submission/manuscript.docx`、`S1_Text.docx`（13,222 B，SHA-256 已更新到 CHECKLIST 和 README）、`paper/zh/manuscript-zh.docx`、`paper/zh/S1_Text-zh.docx`。Word 渲染：英文 33 页、3 张表、公式全部为原生公式对象，标题三级以内；中文 16 页。
- 没做：三张数据图本身（任务 69）；LaTeX 稿需在合并后重新转换。

### 2026-12-14 · Claude · S1 Text 只留折痕诊断，复现记录移到 GitHub

- 作者意见：补充材料不是把细节都放进去，能放 GitHub 的都放 GitHub，复现只需跑代码。作者给了一篇 ICLR 2026 论文（DT-CORL）作参考：它的附录只有 LLM 使用声明、理论推导、补充实验结果（完整结果表、可视化、模型规模消融、长延迟和额外任务）、一段实现说明和超参数表；代码链接放在正文的复现声明里，附录没有校验和与文件路径。每一项附录都由正文某句话指过去。
- 据此把补充材料定位为“支撑正文结论、但正文放不下的证据”。[S1 Text](../paper/supporting-information.md) 从七节、12 页缩为一篇 2 页的折痕诊断，回答正文 3.3 节和局限性第 1 条留下的问题：哪条折线决定 `v1`、计入变淡后 DieLineDiff 的折痕是否更差、能否直接压低 `v1`。数字与上一版第 5 节相同。
- 删去的内容去向：模块实现细节和指标阈值在代码里，关键设置汇总到 [code/README.md](../code/README.md) 的代码位置表；模型版本与 SHA-256、配置、运行命令也写进该文件；统计列释义移入 S2B、S3A、S3B、S4A、S4C 的表注；AI 披露与正文致谢重复，删去。根目录 README 加了指向 `code/README.md` 的一行。
- 正文 2.2、2.4、2.5 节原有 6 处“详见 S1 Text”，改为指向公开代码仓库或直接删去；S1 Text 图注改为新标题。中文稿同步。
- 顺带更正两处上一版的错误：S3A 的胜／平／负不是“消融得分更高”，而是配对差值符合预先指定的方向（多数指标即消融更差）；`E02_step2_k3.yaml` 里的 `3b25f9c5…` 是 `full` 配置内容的哈希，不是文件的 SHA-256，`code/README.md` 不再写它。
- 重建 `paper/submission/S1_Text.docx`（13,214 B）和 `paper/zh/S1_Text-zh.docx`，投稿清单同步。Word 渲染：中英文各 2 页、12 个公式。补充表数值没有改动。`code/README.md` 中的命令取自现有脚本，未在 GPU 上重跑。

### 2026-12-14 · Claude · 按 paperwrite 方法重写 S1 Text

- 作者反馈：补充材料原文难读，哈希值和代码路径夹在正文里，很多句子看不懂，没有按 paperwrite 方法写。
- 按 paperwrite skill 重写 [S1 Text](../paper/supporting-information.md) 及[中文版](../paper/zh/supporting-information-zh.md)。全文分七节：用语、模块、指标、统计列、`v1` 诊断、复现记录、AI 披露。每个模块按“问题—做法—为什么有效”来写；新增 S1–S4 Table 统计列释义表。第 5 节改为先给结论再给证据，每段只留一个主数字，正文删去的数字都能在 S4 Table 查到。模型版本、SHA-256 和源文件路径集中到第 6 节，并说明校验和的用途。
- 对照代码补准了三处原文含糊的定义：边缘稀疏度是相对侧面内部纹理的比值；`M3` 遇到纯色版面边缘时纯色出血直接判过；`Ring 8` / `Cap 2` 指位于侧面 / 盖面上的折线侧。
- 更正：原文称八盒 `v1` 扫描用的是“开发集”，实际用的是留出测试简报 `E01-011`、`017`、`020`、`022`、`023`、`024`、`032`、`043`（种子 42）。扫描在 K3 冻结并完成测试评测之后进行，没有采用任何设置。S1 Text、S3 Fig 图注、S4E 标题、正文局限性第 1 条和 SI 图注列表已改为“事后敏感性扫描”。
- S1 Fig 英文图注原写 Left / Center / Right，与发布图的 a–d 分图不符，已按 a–d 重写。
- 重建 `paper/submission/S1_Text.docx`（26,561 B）和 `paper/zh/S1_Text-zh.docx`，投稿清单中的大小与 SHA-256 已同步。Word 渲染：英文 12 页、中文 8 页，各含 62 个公式和 2 个表格。补充表的数值没有改动。

### 2026-12-11 · Codex · 补充材料中文阅读版

- 按 LaTeX 投稿稿对应版本校订 [补充材料译稿](../paper/zh/supporting-information-zh.md)，同步未达非劣效界值的表述、两处舍入、S4B 表注和 S1 Data 预留 DOI，核对 S1 图 a–d 的位置说明。
- 生成 [S1 Text 独立 Word 阅读件](../paper/zh/S1_Text-zh.docx)和 [S1 Data 随包中文说明](../paper/zh/s1-data-dictionary-zh.md)。中文 PDF 供作者本地阅读，含全部四组补充表和三张补图，其中 S2 图保留两页。
- 核对 12 个分表、S1 Text 公式与四页补图。英文稿及投稿附件均保持原样，中文内容待 Claude 审查。

### 2026-12-10 · Codex · 任务 66 转为 PLOS ONE LaTeX 并逐页核验两版 PDF

- [可编辑投稿源文件](../paper/latex/main.tex)内含完整的 55 条参考文献；[投稿 PDF](../paper/latex/main.pdf)保留图注，阅读版在首次引用处放入正式主图 1–5。[阅读版下载](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-latex-v1/main-reading.pdf)
- 已比对 122 个文本或表格区块、277 个表格单元和 74 处引文。两版均含正式预留 DOI，页码、行号、可编辑表格、主图与源数据的对应关系见[复核记录](../paper/latex/README.md)。
- 作者指示直接开始，使用任务 67 核实的稿件及任务 68 已预留的 DOI；后续应先修改英文 Markdown，再运行已提交的构建脚本。

### 2026-12-10 · Codex · 任务 68 保存正式 Zenodo 草稿并回填预留 DOI

- 正式站已保存 Dataset 草稿，预留 DOI 为 10.5281/zenodo.25077557。网页已录入两位作者、单位、摘要、许可、关键词、代码快照和五个论文 Release。
- 英文正文、S1 Data 说明、投稿信和系统填写清单已使用同一 DOI 和固定代码修订，Word 备用稿及投稿信已重建。
- 网页文件计数为 0/30。Chrome 扩展尚无本地文件访问权限；任务 63 的 SHA-256 和 MD5 属于源文件校验。记录仍是草稿，最终发布由作者操作。[草稿截图](zenodo-task68-draft.jpg)

### 2026-12-10 · Codex · 任务 67 复核论文统计与正式出版来源

- 重算全部 12 个主要 Holm 校正 p 值，与归档完全一致。冻结启动脚本、安装日志及保留的运行环境共同确认 Python 3.12.3、NumPy 2.1.3、SciPy 1.17.1。
- 主表与补充表复核 2,400 个显示值。任务书点名的三处保留原值，另有七处末位已修正。表 2 及 S3A、S4A 的结论均保持一致。
- 核实六篇会议论文的正式页码和 DINOv2 的 TMLR 发表版，补齐缩写，更新中文稿、Word 及[格式审计](../paper/submission/PLOS-FORMAT-AUDIT.md)。任务 66 等本分支合入后再开始。


### 2026-12-11 · claude · main
- **完成**：
  - 审查并合并 PR #61、#60、#62，并解决了 PROGRESS 中的冲突。
  - 统一 v1 非劣效的措辞。
  - AI 披露写明工具名称。
  - 给 S4B 补表注。
  - 下达任务 67（内容事实核对）和任务 68（Zenodo 网页上传）。
  - 修订任务 66：表 1 已转置；先做 67 再做 66。
- **注意 / 坑**：
  - AI 披露中各工具的用途是按协作分工写的，需作者确认。
  - Zenodo 不接受匿名上传：改为在作者本人已登录的浏览器中走网页上传，Codex 不接触任何密码或令牌。

### 2026-12-10 · gemini · `gemini/chinese-version`（任务 64：论文中文版，供作者阅读）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/64-gemini-chinese-version.md`、`docs/PAPER_STORY.md` 术语表、`paper/figures/release-assets.csv`、`paper/manuscript.md` 与 `paper/supporting-information.md`，在不改动英文稿任何一字的前提下完成整套中文阅读版：
    1. **[paper/zh/manuscript-zh.md](../paper/zh/manuscript-zh.md)**：逐段忠实翻译 `paper/manuscript.md`（96 对 96 块一对一对应，含标题、作者拼音与官方中文单位、摘要、正文 1–4 节、表 1–3、图 1–5 中文图注及 Release 预览链接、局限性、致谢与 AI 工具披露、英文原样 55 条参考文献及补充信息目录）。核心术语按 `docs/PAPER_STORY.md` 第 6 节统一译法并在首次出现时括注英文，方法与指标缩写保留英文，所有 46 处行内引用编号 `[1]`–`[55]` 与 55 条英文参考文献与 `paper/submission/manuscript.docx` 逐条一致。
    2. **[paper/zh/supporting-information-zh.md](../paper/zh/supporting-information-zh.md)**：逐节忠实翻译 `paper/supporting-information.md`（`S1 Text` §§1–5、`S1–S4 Table` 全部 12 张子表共 244 行数据、`S1 Data` 及 `S1–S3 Fig` 图注与 Release PNG 预览链接）。
    3. **[paper/zh/manuscript-zh.docx](../paper/zh/manuscript-zh.docx)**：由 `pandoc 3.14` 配合宋体（`SimSun`）+ `Times New Roman` 单倍行距模板生成，OOXML 核验通过作者上标（`Tianhua Zhao¹`、`Zhantu Liang²,³*`、`¹`、`²`、`³`）、3 张可编辑表格、73 个原生 OMML 数学公式、55 条编号英文参考文献、0 处未渲染 LaTeX 或 `[@`。
    4. **[paper/zh/README.md](../paper/zh/README.md)**：明确说明中文版仅供作者阅读、不用于投稿，以英文版 `paper/submission/manuscript.docx` 为准，并附目录清单、中英术语速查与投稿声明入口。
    5. **自动化核验**：全量脚本比对证实主文散文 `137/137` 小数/百分比、补充信息散文 `92/92` 小数/百分比、全部 `15` 张表格（`268` 行数据）数值单元格、11 个 SHA-256/commit 校验和、22 条代码/数据路径、13 个图件 URL 全部 100% 匹配，违禁词 0 命中；同时将翻译过程中发现的英文稿疑似格式/措辞小点（表号与补充表首次引用顺序、Sec 3.3 / S1 Text §4 的 `non-inferiority margin` 措辞一致性、3 处 half-to-even 四舍五入等）汇总至 PR 说明供 Claude 判断，未改动英文稿。
- **未做与待办**：分支 `gemini/chinese-version` 等待 Claude 审查。
### 2026-12-10 · Codex · 任务 65 完成 PLOS ONE 投稿格式审计

- 对 49 项要求附官方链接并核对文件，逐页复核 33 页主稿及单页投稿信，校正首引、图注、可编辑表格与参考文献。
- 核对 5 张主图与 9 份补充附件。新增可独立提交的 S1 Text、含 Overview 的 S4 Table，并复建两页 S2 Fig。
- [审计表](../paper/submission/PLOS-FORMAT-AUDIT.md)列明需 Claude 处理的缩写、统计报告、部分引用版本与 AI 披露，以及需作者确认的投稿信息和数据访问状态。
### 2026-12-10 · claude · main（2）
- 作者要求改用 LaTeX：下达任务 66（Codex：按 PLOS 官方 LaTeX 模板生成投稿版 main.pdf，以及插图阅读版 main-reading.pdf；与 md 逐段比对，不改内容）。任务 65 改为以 LaTeX 版为主要核对对象。

### 2026-12-10 · claude · main（作者新指示）
- cover letter 日期定为 December 10, 2026。
- 下达任务 63（Codex：用作者提供的 Zenodo 令牌建草稿、预留 DOI、上传并回填，不发布）、任务 64（Gemini：论文中文版，供作者阅读）、任务 65（Codex：逐项核对 PLOS ONE 投稿格式，纯格式问题直接修，内容问题交 Claude）。

### 2026-12-10 · Codex · 任务 63 核对 Zenodo 暂存文件

- 脚本实读并核对全部 14,474,284,542 字节，记录 30 项大小、SHA-256 与 MD5。仓库清单、暂存目录和内部校验清单一致。
- 正式站和 Sandbox 凭据均未设置。未创建草稿或分配 DOI；远端回读列留空。已准备仅草稿的上传及续传脚本，等待作者设置环境变量。

### 2026-12-11 · claude · main
- 审查并合并 PR #58（任务 62：Fig 1、Fig 2 的 ≥ 8 pt 版发布；原 Fig 6 改为 S3 Fig）和 PR #59（任务 61：围绕突破点压缩正文，标题改为 *DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging*）。
- Claude 合并前修订：摘要和 cover letter 中的 “exceeds the threshold” 改为 “does not meet the non-inferiority margin”；删去为凑全引用而加的 Lipton 文献（现 55 条）；写入通讯作者邮箱；重建 Word 稿。
- **AI 侧工作已完成，剩下的由作者操作**：用本人账号上传 Zenodo 分卷（`docs/DATA_RELEASE_PLAN.md`），把 DOI 告诉 Claude 回填；cover letter 日期；用 PLOS PACE 检查图件；在 Editorial Manager 提交。

### 2026-12-10 · Codex · 任务 62 更新论文图件 Release

- 发布 Fig 1、Fig 2 的 600 dpi TIFF 及可编辑 PPTX。六处图内文字均为 8 pt，旧 v1 在清单中标为已被取代。
- 将原 Fig 6 的三种格式以 S3 Fig 发布到 `paper-figures-v4`，同步生成入口和图件清单，三份文件的字节与原版一致。
### 2026-12-10 · gemini · `gemini/focus-revision`（任务 61：按“围绕突破点”原则压缩正文）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/61-gemini-focus-revision.md`、`tasks/62-codex-figure-release-v2.md`、PR #57 Claude 审查留言与 `docs/DECISIONS.md` 第 96 条，在不改动任何数值、方法描述（Sec 2）、作者/单位/资助/利益冲突/CRediT 声明及 Table 1–2 的前提下，按 9 项要求完成聚焦修订：
    1. **标题（≤ 12 词，去掉 `Two-Sided`）**：给出 2 个候选并采用首选 *DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging*（11 词；备选 *DieLineDiff: Training-Free Diffusion for Seam Continuity and Print Bleed in Packaging*，11 词），同步更新 [docs/PAPER_STORY.md](PAPER_STORY.md)、[paper/manuscript.md](../paper/manuscript.md)、[paper/supporting-information.md](../paper/supporting-information.md) 与 [paper/submission/cover-letter.md](../paper/submission/cover-letter.md)。
    2. **摘要、引言与贡献收敛**：摘要压缩至 `218` 词（≤ 300）、`5` 个核心数字（`54.7`、`1.84`、`52.0%`、`1.455`、`1.343`），折痕条带 `v1` 保留一句诚实交代并删除双侧 `d` 和模糊率数字；引言去掉双侧折痕铺垫、贡献删去第 3 条仅保留 2 条；同步按 PR #57 意见清除正文与 cover letter 中全部内部词 `hooks`。
    3. **结果与图表重排**：3.3 节压缩为 1 小段（`Native-fold strip index check`，交代 `v1 = 1.455` vs. `1.343`、`B–R` `34.2%` 及 `v1` 不捕捉折痕淡化，指向 `S4 Table`、`S3 Fig`、`S1 Text`）；原 Table 3 逐字并入 [paper/supporting-information.md](../paper/supporting-information.md) 的 `S4 Table`（`S4 Overview`，保留 `S4A–S4E` 对应 Codex `S4_Table.xlsx`）；原 Table 4 重编号为 `Table 3`（内容不变）；原 Fig 6 移至 `S3 Fig`（对齐任务 62 `paper-figures-v4`）；在 3.1 节第 2 段补引 `S2 Fig`，确保主图（`Fig 1–5`）与补充图（`S1–S3 Fig`）正文首次引用顺序严格单调递增。
    4. **讨论与局限性压缩**：删去原讨论 4.1 与 4.2（完整双侧诊断与 8 盒开发集权衡移入 `S1 Text §4`，AI 披露顺延为 `§5`），保留一句核心表述及 `[@lipton2019troubling]` 汇入局限性第 1 条（维持 `56/56` 参考文献全覆盖）；讨论重编号为 `4.1` 与 `4.2`，局限性第 1、2 条各压至 3 句且零数字。
    5. **Cover letter 与同步文件**：[paper/submission/cover-letter.md](../paper/submission/cover-letter.md) 压至 `407` 词（≤ 1 页），折痕段落压成一句并与摘要一致，无审稿人建议，通讯作者署名 Zhantu Liang、单位与 `[AUTHOR: e-mail]` 保持不变；同步更新 [paper/number-check.md](../paper/number-check.md)、[paper/submission/CHECKLIST.md](../paper/submission/CHECKLIST.md) 与 [paper/submission/README.md](../paper/submission/README.md)（主图 5 张、主表 3 张、补充图 3 张，接入任务 60 `paper-figures-claude-v1` 哈希并标注任务 62 `v2`/`v4` 交接点）。
    6. **重建 Word 稿与全面审计**：实跑 `bash paper/submission/build.sh`（`pandoc 3.14`）重建 [paper/submission/manuscript.docx](../paper/submission/manuscript.docx)（`42,880` 字节），重跑 `readability_report.py` 实测 `4,423` 词（净减 `810` 词）、`meanSL = 21.5`、`maxSL = 40`、`>35w = 2%`（Intro / Results / Discussion 均为 **0%**）、Results `num/100w = 10.8`；OOXML 与 diff 核验确认作者上标、双倍行距、连续行号、页码、≤ 3 级标题、3 张可编辑表格、5 条主图注、56 条 Vancouver 文献均正常，且 Methods Sec 2（除 1 处 `hooks` → `modifications`）、Table 1–2、原 Table 4（现 Table 3）及全部作者声明与 `origin/main` 完全一致；更新 [paper/self-review.md](../paper/self-review.md)。
- **未做与待办**：分支 `gemini/focus-revision` 等待 Claude 审查与标题候选确认；待任务 62 完成后在投稿清单回填 `paper-figures-claude-v2` 与 `paper-figures-v4`（`S3_Fig.tif`）哈希。

### 2026-12-10 · claude · main
- 审查并合并 PR #56（任务 60，Fig 1、Fig 2 Release）和 PR #57（任务 59：LPIPS 骨干改为 AlexNet、摘要限定范围、cover letter）。
- Claude 把 Fig 1、Fig 2 的图内文字改为 ≥ 8 pt（Codex 自查时发现原为 7 pt），新的 TIFF 暂存在分支 `claude/fig-tiff-v2`。
- 下达任务 61（Gemini：按“围绕突破点”原则压缩正文，原 Fig 6 改为 S3 Fig）和任务 62（Codex：更新 Fig 1、Fig 2 的 Release，并重新编号补充图）。

### 2026-12-09 · Codex · 任务 60 发布 Claude 论文图件

- 将暂存的 Fig 1、Fig 2 TIFF 与 `main` 的两份可编辑 PPTX 发布到 `paper-figures-claude-v1`。发布清单记录了四份原件的下载地址、字节数和 SHA-256。
- 两张 TIFF 均为 7.0 in 宽，600 dpi、RGB 8 位、LZW 压缩、单页且无 alpha 通道，文件均小于 10 MB。SVG 与 PPTX 的图内字号为 7 pt，已登记为投稿前待处理项。
- 从正式 Release 回下载四份文件，SHA-256 与 Claude 的暂存清单逐一吻合。远端暂存分支 `claude/fig-tiff` 已在核验后删除。
### 2026-12-10 · gemini · `gemini/final-polish`（任务 59：投稿前收尾与英文 Cover Letter）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/59-gemini-final-polish.md`、`tasks/60-codex-fig12-release.md`、PR #55 审查留言、`docs/DECISIONS.md`（94–95 条）、`code/dielinediff/metrics/learned.py`、`paper/supplement/release-assets.csv` 与 `paper/figures/release-assets.csv`：
    1. **更正 LPIPS 骨干网络为 AlexNet v0.1**：核对 `code/dielinediff/metrics/learned.py:62`（`lpips.LPIPS(net="alex", version="0.1")`），修正 [paper/supporting-information.md](../paper/supporting-information.md)（S1 Text §1 与 §3）中误写的 VGG 骨干，并在 [paper/manuscript.md](../paper/manuscript.md) 2.4 节写明 `AlexNet-based LPIPS v0.1`；全文与补充材料扫描确认 `VGG` 为 0 残留。
    2. **限定摘要胜出范围并同步 Fig 5 v3 图注**：将摘要中 `"It statistically outperforms all six planar and multi-view baselines"` 改为 `"It statistically outperforms all six planar and multi-view baselines on the primary seam and bleed metrics"`（摘要 260 词 ≤ 300，保留 6 个关键数字；同步更新 [docs/PAPER_STORY.md](PAPER_STORY.md)）；同步将 Fig 5 图注对齐 `paper-figures-v3` 的圆点（方向对齐端点）+ 菱形（4 个双侧端点）与实心/空心 Holm 显著性图例。
    3. **接入全部补充文件与 Fig 5 v3 清单**：将任务 58 发布的 `S1_Table.xlsx`–`S4_Table.xlsx`、`S1_Data.zip`（Release `paper-supplement-v1`）与 `Fig5.tif`（Release `paper-figures-v3`）及 `paper-figures-v2` 资产的完整链接、字节数与 SHA-256 写入 [paper/submission/CHECKLIST.md](../paper/submission/CHECKLIST.md) 与 [paper/submission/README.md](../paper/submission/README.md)，并注明 `Fig1.tif`、`Fig2.tif` 待任务 60 合入 `paper-figures-claude-v1` 后补齐哈希。
    4. **起草一页内英文 Cover Letter**：新增 [paper/submission/cover-letter.md](../paper/submission/cover-letter.md)（453 词，一页以内，零夸张词，不写建议或回避审稿人，署名通讯作者 Zhantu Liang 及两单位，邮箱留 `[AUTHOR: e-mail]`、Zenodo DOI 留 `[AUTHOR: DOI]`，声明无先期发表/一稿多投、无资助、无利益冲突、伦理不适用与 AI 工具披露）。
    5. **保留作者与声明并重建 Word 稿**：完整保留 Claude 已写入的作者（Tianhua Zhao、Zhantu Liang）、单位、资助（无）、利益冲突（无）、CRediT 贡献与致谢不变；实跑 `bash paper/submission/build.sh`（`pandoc 3.14`）重建 [paper/submission/manuscript.docx](../paper/submission/manuscript.docx)，经 OOXML 核验确认全部作者/单位上标（`<w:vertAlign w:val="superscript"/>`）、双倍行距、连续行号、页码、≤ 3 级标题、4 张可编辑表格与 56 条 Vancouver 参考文献均正确渲染。
    6. **重跑可读性脚本并更新 [paper/self-review.md](../paper/self-review.md)**：`readability_report.py` 实测 `5,233` 词、`meanSL = 21.3`、`maxSL = 40`、`>35w = 2%`（Intro / Results / Discussion 均为 `0%`）、Results `num/100w = 11.2`，56/56 引文全覆盖。
- **未做与待办**：分支 `gemini/final-polish` 等待 Claude 审查；待任务 60（`paper-figures-claude-v1`）合入后补齐 `Fig1.tif`/`Fig2.tif` 哈希，并交作者填补邮箱、短标题、Zenodo DOI 与 PLOS PACE 检验后提交。

### 2026-12-09 · claude · main
- 审查并合并 PR #54（任务 58：S1–S4 表、S1 Data、Zenodo 分卷 14.47 GB 已暂存未上传、Fig 5 v3）和 PR #55（任务 57：preflight 描述已更正，生成 PLOS ONE 投稿包和 Word 稿）。
- Claude 导出 Fig 1、Fig 2 的 600 dpi TIFF，暂存在分支 `claude/fig-tiff`，由 Codex 移入 Release。
- 下达任务 59（Gemini：LPIPS 骨干网络更正、摘要措辞、补充文件接入清单、cover letter）和任务 60（Codex：Fig 1、Fig 2 的 Release 与图件自查）。

### 2026-12-08 · Codex · 任务 58 补充材料与公开归档包

- 从冻结数据生成四个单工作表 XLSX 与含英文数据字典的 S1 Data。按纸稿精度核对四表的 2,126 个数值。
- Fig 5 的四个无预设方向端点采用消融减 DieLineDiff 的原始秩双列相关，用菱形区分，沿用原单位差值、BCa 区间与 Holm 校正结果。
- 在 AutoDL 数据盘暂存 Zenodo 分卷，共 26 卷、30 文件、14.4743 GB。核对 5,100 张 raw 与 preflight PNG 的冻结哈希，并解包运行补充材料和数据图脚本。作者上传、许可和 DOI 回填步骤见 [归档清单](DATA_RELEASE_PLAN.md)。
### 2026-12-08 · gemini · `gemini/manuscript-r3`（任务 57：论文修订第 2 轮与 PLOS ONE 投稿格式）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/57-gemini-manuscript-r3.md`、`tasks/58-codex-supplementary-and-release.md`、PR #52 审查留言、`docs/DECISIONS.md`（92–93 条）、`code/dielinediff/metrics/e01b.py`、`code/dielinediff/metrics/__init__.py`、`paper/figures/README.md`、`paper/figures/claude/README.md`，并直接目视检查 `fig1-preview.png`、`fig2-preview.png` 与核对 *PLOS ONE* 官方 Submission Guidelines。
  - **1. 修正 `preflight` 事实、局限性第 1 条与全部图注**：
    - 核实 `preflight_atlas`（版外 `label=0` 与糊口 `label=7` 置白，插舌 `label=8` 与防尘翼 `label=9` 填充简报主色平涂、不含图案，六面与 3 mm 出血不变）及 `flap_edge_pct`（插舌/防尘翼内部相邻像素亮度差超阈值 `0.10` 的比例），逐一改写 [paper/manuscript.md](../paper/manuscript.md) 引言 P1、2.1、2.2.5、2.4、表 1 注（改为 `flap pattern-edge leakage`）及 [paper/supporting-information.md](../paper/supporting-information.md)、[paper/number-check.md](../paper/number-check.md)、[docs/PAPER_STORY.md](PAPER_STORY.md)，并在 2.4 节补入 *PLOS ONE* 伦理不适用声明。
    - 局限性第 1 条将 `"This penalty stems from …"` 改为 `"The box maximum is most often set by the B–R fold (34.2% of box-seed runs; per-side medians 1.098 and 1.137), where mild near-crease density concentration occurs."`。
    - 全部图注同步至最终冻结图件（一律仅用冻结 `preflight` 输出，不提白翼展示版）：Fig 1 按实际两列（环绕缝 + 外出血）× 三行（`B2-regional-M`、`Paint3D`、`DieLineDiff`）+ 中间三维折叠图改写；Fig 2 按 Claude 框架图逐元素描述；Fig 3 对齐面板 A–D；Fig 4 与 S2 Fig 写明 2×（6.4 px/mm）与 3×（128/31 px/mm）整数倍最近邻复制与外侧刻度；Fig 5 写明方向对齐秩双列相关 $r \in [-1, 1]$ 与双向端点标注；Fig 6a 写明纵轴截断 $[-4, 3]$ 及总超界计数（低于 −4 共 508 个、高于 3 共 3 个）。
  - **2. 按 *PLOS ONE* 官方投稿格式整理并构建 Word 稿与清单（`paper/submission/`）**：
    - 正文末尾调整为 *PLOS ONE* 标准顺序：`Acknowledgments` → `References`（`<div id="refs"></div>`）→ `Supporting Information`（仅列标题与说明）；修正 [paper/references.bib](../paper/references.bib) 3 处花括号（`{Van Gool}`、`{Le Bras}`、`{Asia}`）使 Vancouver 渲染精确无误。
    - 从官方 CSL 仓库下载 [paper/submission/plos.csl](../paper/submission/plos.csl)（记录来源 URL 与 SHA-256），制作符合 *PLOS ONE* 规范的 Word 模板 [paper/submission/reference.docx](../paper/submission/reference.docx)（单栏 US Letter、双倍行距 Times New Roman 12 pt 黑色正文、全文连续行号、页脚页码、≤ 3 级标题、无底纹黑色可编辑表格）、Lua 过滤器 [paper/submission/plos_filter.lua](../paper/submission/plos_filter.lua) 与一键脚本 [paper/submission/build.sh](../paper/submission/build.sh)。
    - 在 scratch 目录用官方 `pandoc 3.14` 实跑 `bash paper/submission/build.sh`，生成并经 OOXML 自动化核验 [paper/submission/manuscript.docx](../paper/submission/manuscript.docx)（46.8 KB，全 XML 合法、连续行号、页码、双倍行距、≤ 3 级标题、4 张可编辑表格、48 处方括号数字编号引用、56 条按首次引用排序的 Vancouver 参考文献、Fig 1.–Fig 6. 图注）。
    - 新增 [paper/submission/CHECKLIST.md](../paper/submission/CHECKLIST.md) 与 [paper/submission/README.md](../paper/submission/README.md)，逐项对照 *PLOS ONE* 官方要求并标注全部 `[AUTHOR]` 待办。
  - **3. 重跑可读性脚本并更新 [paper/self-review.md](../paper/self-review.md)**：`readability_report.py` 实测 `5,231` 词、`meanSL = 21.3`、`maxSL = 40`、`>35w = 2%`（Intro / Results / Discussion 均为 `0%`）、Results `num/100w = 11.2`，`R3` 事实与内部信息扫描 0 残留，56/56 引文全覆盖。
- **未做与待办**：分支 `gemini/manuscript-r3` 等待 Claude 审查；待作者按 `CHECKLIST.md` 补齐 `[AUTHOR]` 项与 Zenodo DOI、Claude/作者导出 `Fig1.tif`/`Fig2.tif` 并通过 PLOS PACE 检验、Codex 交付任务 58 补充材料与 `paper-figures-v3` 后，运行 `bash paper/submission/build.sh` 生成最终投稿 `.docx`。

### 2026-12-08 · claude · main（9）
- 审查并合并 PR #53（任务 56，图修订）和 PR #52（任务 55，初稿修订）。Codex 查明 preflight 把插舌和防尘翼填充为简报主色，正文“翼片清成白色”的写法有误；论文中的图一律使用原始 preflight 输出。
- 下达任务 57（Gemini：修正 preflight 描述与图注，按 PLOS ONE 格式整理并生成 Word 稿与投稿清单）和任务 58（Codex：S1–S4 表、S1 Data、Zenodo 分卷与作者上传步骤、消融图微调）。

### 2026-12-08 · claude · main（8）
- Claude 用 PowerPoint（可编辑原生形状）绘制 Fig 1（预告图：刀版结构示意、折叠渲染、真实裁块对比）和 Fig 2（框架图：简报 → ① 环形侧面带 → ② 冻结环带上按序补画盖面 → 平面刀版），文件在 `paper/figures/claude/`。Fig 1 只保留环绕缝和外出血两列：这两项是 9/9 显著优势所在，折线列不画对错标记，以免夸大。
### 2026-12-08 · Codex · 任务 56 论文图件修订

- 调整文件和发布编号。Fig 5 使用依 STEP2 预设方向对齐的秩双列相关和归档 Holm 结果，保留原单位差值及 BCa 区间。Fig 6a 限轴并标记超界计数，6b 保持原样。
- Fig 4 与 S2 保持同一物理窗口和选盒规则。两种网格以 2×、3× 整数复制，公用窗口框，缝位刻度移至框外。172 个放大裁块与数据盘复算一致。
- 确认 Fig 1 金色来自冻结预检实际像素。交付带独立哈希的原 preflight 和白翼展示版，白翼版用于折叠渲染。v2 图件及 SHA-256 随 Release 发布。
### 2026-12-08 · gemini · `gemini/manuscript-r2`（任务 55：论文初稿第 1 轮修订）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/55-gemini-manuscript-r2.md`、`tasks/56-codex-figure-revisions.md` 以及 PR #50、PR #51 中 Claude 的审查意见，同步核对 `paper/figures/README.md` 与 `code/dielinediff/paper_native_figures.py`，按 4 条意见修订 [paper/manuscript.md](../paper/manuscript.md)、[paper/supporting-information.md](../paper/supporting-information.md)、[paper/number-check.md](../paper/number-check.md)、[docs/PAPER_STORY.md](PAPER_STORY.md) 与 [paper/self-review.md](../paper/self-review.md)：
    1. **按首次引用顺序重排图号（*PLOS ONE* 规范）**：重排为 `Fig 1`（预告）→ `Fig 2`（框架）→ `Fig 3`（主结果）→ `Fig 4`（原像素对比板，原 Fig 6）→ `Fig 5`（13 消融秩双列相关效应量图，原 Fig 4）→ `Fig 6`（双侧折线对称性与 8 盒权衡，原 Fig 5），并同步更新图注使之与任务 56 图件设计（整数倍最近邻物理等尺、外侧刻度、秩双列相关 `r`、纵轴核心区聚焦）一致；全文首次引用次序经脚本验证为严格单调 `Fig 1 → S1 Fig → Fig 2 → Fig 3 → Fig 4 → Fig 5 → Fig 6 → S2 Fig`。
    2. **清零正文内部信息**：删去全部 `[Figure by Claude/Codex ...]` 占位行、`Codex Task 54`、Methods 中全部 `code/dielinediff/...` 与 `data/briefs/...` 路径（统一移入 **S1 Text** 模块映射表）、表注与正文中的 `docs/experiments/...` 与原始 CSV/JSON 文件名（改为指向 **S1 Data** 与公开数据仓库，并在 Supporting Information 补齐 **S1 Data** 条目），以及全部 `J3`（统一改为 `cap texture uplift`）。自动化扫描确认 `paper/manuscript.md` 中 `K3`/`k3`/`Task`/`Codex`/`Claude`/`PowerPoint`/`J3`/`U1`/`docs/`/`code/`/`data/`/`.py`/`.csv`/`.json`/`STEP2`/`TWO-SIDED`/`route-b2`/`paper/` 全部为 **0 残留**；`paper/supporting-information.md` 同样清零 `Task`/`Codex`/`Claude`/`J3`/`docs/`/`route-b2`。
    3. **收回 5 处无证据因果或机理判断**：删去 3.3 节末句 `"stems from the frozen-ring regime rather than any single ablation module"`；将 3.3 节（及 4.4 #2）的 `"directly induces"` 改为 `"is consistent with"` 并标明 `A10` 为探索性描述对比；删去 3.3 P1 末句 `"rather than random noise"`；将引言 P3（及 4.3 P1）关于斜视角的表述改为 `"likely"` 并锚定至实测近折变淡数据；删去 2.2.1 节 `"Tiled VAE decoding introduces additional vertical stripe artifacts"`。
    4. **调整贡献 2 表述**：将引言贡献 2 改为 `"We release a reproducible 60-brief RTE benchmark … linked in the Data Availability Statement."`，与文末 Data Availability Statement 占位呼应。
  - **重新跑可读性脚本并更新自审报告**：`readability_report.py paper/manuscript.md` 实测全文 `5,171` 词，`meanSL = 21.1`，`maxSL = 40`，`>35w = 2%`（Introduction、Results 与 Discussion 三节均为 `0%`），Results `num/100w = 11.2`，56/56 文献全部引用且 0 残留。
- **未做与待办**：分支 `gemini/manuscript-r2` 等待 Claude 审查；与 Codex 任务 56（`paper-figures-v2`）及 Claude PowerPoint Fig 1–2 会合后交作者补齐 `[AUTHOR: …]` 信息与公开归档发布。

### 2026-12-08 · claude · main（7）
- 审查并合并 PR #50（任务 54，图件与归档清单）和 PR #51（任务 53，论文初稿）。初稿扎实，抽查 20 多个数字全部吻合。
- 下达任务 55（Gemini：重排图号；删去内部代号、路径和任务编号；收回 5 处无证据支撑的因果判断）和任务 56（Codex：消融图改用方向统一的效应量、双侧图裁剪纵轴、对比板统一物理尺寸并标出缝的位置、Fig 1 素材改用 preflight 版本）。
- Claude 接下来用 PowerPoint 绘制 Fig 1（预告图）和 Fig 2（框架图）。

### 2026-12-08 · Codex · 任务 54 论文图件与归档清单

- 从已提交 CSV 和 JSON 生成 Fig 3–5，并按冻结几何生成 S1 Fig。检查 600 dpi LZW TIFF、嵌入 Arial 的矢量 PDF 和 PNG。
- 按简报编号与 `continuous` 分层固定选盒，导出 Fig 6、S2 Fig 和 Fig 1 素材。原像素裁块与归档逐像素复核，Fig 1 整版图逐字节保留。
- 在 `paper-figures-v1` 发布图件，仓库保留复现脚本、链接、SHA-256 与来源。实测公开档案清单有 5,100 个原版及 preflight PNG，共 14.4496 GB。Zenodo 归档仍待作者确认许可与发布。
### 2026-12-08 · gemini · `gemini/manuscript-draft`（任务 53：定稿故事与 PLOS ONE 正文初稿）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/53-gemini-manuscript-draft.md`、`tasks/54-codex-paper-figures.md`、PR #48 与 PR #49 中 Claude 的审查意见、`docs/DECISIONS.md`（90–91 条）、`docs/experiments/E02/paper-evidence/` 四份派生证据文件及 `paperwrite` 写作技能与 `readability_report.py`。
  - **1. 定稿 [docs/PAPER_STORY.md](PAPER_STORY.md)**：用任务 52 派生证据表替换全部 23 处 `[NEEDS EVIDENCE: 任务 52]`（显式标注 O 口径观测中位数与 B 口径盒均值中位数），落实 PR #48 三条补充发现（对 `B2-regional-M` 以糊边率 `−6.6 pp` 为主、`d` 的 BCa CI 跨 0 为辅；如实给出 `A1`/`A10` 的双侧优势并将盖侧偏淡与 J3 3.0 mm 硬保护带关联；写清 `B–R` 单独决定 `41/120 = 34.2%` 的盒级 `v1` 最大值）、PR #49 摘要消融措辞修正，以及 *PLOS ONE* 确认与 Fig 1（示意 + 1:1 原像素切片）设计。
  - **2. 撰写 *PLOS ONE* 英文正文初稿 [paper/manuscript.md](../paper/manuscript.md)**：采用选项 1 标题、256 词纯英文摘要（严格保留 6 个关键结果数字、无关键词），完整 IMRaD 结构（`1. Introduction` → `2. Materials and Methods` → `3. Results` → `4. Discussion` → `Acknowledgments` → `Supporting Information` → `[AUTHOR: …]` 投稿系统声明占位 → `References`），含 4 张主表及 Fig 1–2（Claude PPT）/ Fig 3–6（Codex 任务 54）占位与完整图注。全文经 `readability_report.py` 实测：`5,137` 词，`meanSL 20.5`，`maxSL 40`，`>35w 2%`（Results 与 Discussion 均为 `0%`），Results `num/100w = 11.5`，0 处越界词/禁用夸张词/已放弃路线/盲评与预登记措辞。
  - **3. 编写补充材料 [paper/supporting-information.md](../paper/supporting-information.md)**：按 *PLOS ONE* 规范含 `S1 Text`（校验和与锁定哈希、物理公式、O/B 口径定义、AI 辅助披露）、由已提交 CSV 自动生成的 `S1–S4 Tables` 与 `S1–S2 Figs` 图注占位。
  - **4. 构建 100% 核验书目 [paper/references.bib](../paper/references.bib)**：共 56 条（50 条来自 `literature/papers.csv` `verified=yes` + 2026-12-08 通过 Crossref/DataCite API 与官网 HTTP 200 实测核验的 4 篇基础文献与 2 份技术规范），正文 56/56 全引用、零缺失、零未引用、零编造。
  - **5. 完成逐数字核对表 [paper/number-check.md](../paper/number-check.md) 与自审报告 [paper/self-review.md](../paper/self-review.md)**：逐一映射正文所有数字至原始 CSV/JSON/代码精确值与舍入规则，附 `readability_report.py` 原样输出、五维自审、逐段衔接表与红线核验。
- **遇到的坑与修复**：
  - 针对原始浮点 CSV 复算 Table 1–4 时发现 8 处细微舍入偏差（`A3 v1 = 1.4431` 误写为 `1.445` 及 7 处经中间 4 位小数二次舍入导致的 `0.001` 偏差，如 `DieLineDiff HPS v2 = 0.234475 → 0.234`、Stress `DieLineDiff v1 = 1.69049 → 1.690`），已全部按原始浮点直接舍入更正并在 `paper/number-check.md` 留痕。
  - Crossref API 对 `10.48550/arXiv.*` 返回 HTTP 429，改查官方 DataCite API（HTTP 200）完成 DDIM 与 DINOv2 全作者清单及元数据核验。
- **未做与待办**：分支 `gemini/manuscript-draft` 等待 Claude 审查；待 Codex 完成任务 54 数据图/归档清单、Claude 完成 Fig 1–2 PPT、作者填写 `[AUTHOR: …]` 署名与声明后合入终稿。

### 2026-12-08 · claude · main（6）
- 审查并合并 PR #48（任务 52 证据文件）与 PR #49（任务 51 故事修订）。探索性配对结果：对 B2-regional-M，糊边率的优势清楚（−6.6 个百分点），d 的均值差区间跨过 0；A1、A10 在双侧上都优于 K3，盖侧偏淡与 J3 的 3 mm 保护带有关；B–R 在 34% 的盒×种子中决定 v1 的最大值。
- 下达任务 53（Gemini：定稿故事，并按 PLOS ONE 格式写正文初稿）和任务 54（Codex：数据图、原像素对比板、Fig 1 素材、公开归档清单）。Fig 1、Fig 2 由 Claude 用 PowerPoint 绘制。

### 2026-12-07 · Codex · 任务 52 生成论文派生数字

- 由三份已提交 CSV 生成四张 [论文证据表](experiments/E02/paper-evidence/README.md)。K3 环带 E/R 中位数在 O 口径为 0.9921，B 口径为 1.0201。冻结糊边率与 B 口径均值再判阈值的比例分列。
- 双侧 d 与糊边率比较以 40 个配对盒为单位，复用冻结 BCa 和双侧 Wilcoxon，标为探索性。K3 的 B–R 折单独主导 41/120 个盒×种子。
- 任务 49 的带能量变化按同盒同侧配对，分别给均值和中位数。复算不生成图像，沿用归档数据及冻结定义。
### 2026-12-08 · gemini · `gemini/paper-story-r2`（任务 51：论文故事与大纲第 2 轮修订）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/51-gemini-paper-story-r2.md`、`tasks/52-codex-paper-evidence.md` 与 PR #47 中 Claude 的 8 条审查意见，逐条修订 [docs/PAPER_STORY.md](PAPER_STORY.md)（仍未动笔正文）：
    1. **纠正单侧 `v1` 机制表述并补齐 `B–R` 局限**：全面改写 §1 第 5 句、核心信息、§2 Root cause、§3 Highlights、Result 3.3 P3、Discussion P1/P5 与 §7——不再说“单侧指标惩罚清晰均匀折线”，改为准确陈述“`v1` 只罚近折偏密（捕捉到 DieLineDiff 在 `B–R` 折的轻度近折偏密：两侧中位数 `1.0981 / 1.1370` 及少数离群盒），看不见近折偏淡，基线较低的 `v1` 主要来自近折变淡”，并在 Discussion P5 局限性中首条补上 `B–R` 近折偏密。
    2. **双侧度量严格降调为描述性/探索性**：全文删去用于双侧度量或任务 49 的 `proof`、`demonstrating`、`reverses`、`resolves` 等强措辞；盒级配对差与 BCa 95% CI 全部标为 `exploratory, not pre-specified` 并以 `[NEEDS EVIDENCE: 任务 52]` 占位。
    3. **“最均匀”严格限定在 7 个比较方法内并如实呈现消融**：明确限定于 DieLineDiff 与 6 个基线；在 Result 3.3 P2、Table 3 下栏、Discussion P5、§7 与 §8 如实列出 `A1`（`d = 0.3114`）与 `A10`（`d = 0.3482`）低于全方法（`0.3618`），不将对称性归功于单一模块。
    4. **全部派生数字改为对齐任务 52 证据文件并标明口径**：撤下全部临时自算的环带 8 侧 `E/R` 中位数、任务 49 的 `E`/`R` 带能量变化与 `E/R`/`d` 偏移以及 `B–R` 主导占比/P90，改为标注 `[NEEDS EVIDENCE: 任务 52]` 指向 `docs/experiments/E02/paper-evidence/` 下的 4 份输出文件，并写明口径 O（盒×种子观测中位数）与口径 B（盒内 3 种子均值后再取中位数）。
    5. **压缩摘要关键数字至 6 个以内**：Abstract 正文结果数字严格保留 6 个（`54.7 s`、`1.84`、`52.0%`、`1.46`、`1.34`、`0.362`），其余基线区间与 `p` 值移入正文。
    6. **更正 3D 基线耗时措辞**：引言 P3、§1 与摘要改为“同卡约慢一倍（约 `106–110 s` 对 `55 s`）”。
    7. **补充 ≤ 12 词英文标题选项**：§3 选项 1 精简为 10 词（连字符拆分亦仅 12 词），选项 2 为 8 词，保留 12 词（连字符拆分 17 词）详版作选项 3。
    8. **§9 拆分作者拍板事项并补齐 *PLOS ONE* 公开数据归档项**：拆出 `§9.1 需作者拍板事项`（期刊与单位口径、标题、公开归档与原图托管决策）和 `§9.2 证据/图表/引文/归档待办`（含 Codex 任务 52、原图体积核查与 Zenodo DOI 归档清单）。
- **未做与待办**：等待 Claude 复审 `gemini/paper-story-r2`、Codex 完成任务 52 派生证据文件、作者拍板 §9.1 事项后再回填 `[NEEDS EVIDENCE: 任务 52]` 并启动第 2 阶段正文写作。

### 2026-12-08 · claude · main（5）
- 审查并合并 PR #47（任务 50，论文故事与大纲）。Gemini 推荐 PLOS ONE 为首选、IEEE Access 为备选，待作者确认。
- 需要修订后才能写正文：纠正“单侧指标惩罚均匀折线”的说法，补上 B–R 近折偏密的局限；双侧度量按描述性表述；“最均匀”限定在 7 个方法内（A1、A10 的 d 更低）；派生数字改由脚本生成；摘要数字压缩。
- 下达任务 51（Gemini，修订故事）和任务 52（Codex，生成论文派生数字的证据文件），两者可以并行。

### 2026-12-08 · gemini · `gemini/paper-story`（任务 50：论文故事与大纲，论文写作第 1 阶段）
- **做了什么**：
  - 通读 `AGENTS.md`、`GEMINI.md`、`tasks/50-gemini-paper-story.md`、`paperwrite` 方法与模板（`research-paper-story-writing/SKILL.md`、`PAPER_STORY_TEMPLATE.md`）、`docs/METHOD_PLAN.md`、`docs/METHOD_V3_CONSENSUS.md`、`docs/INNOVATION.md`、`docs/JOURNALS.md`、`docs/DECISIONS.md`、`docs/literature-tree/literature-tree-v1.md`，以及 `STEP2.md`、`TWO-SIDED-TEST.md`、`ROUTE-B2.md` 与对应原始 CSV/JSON（`results-step2.csv`、`step2-stats.json`、`two-sided-test.csv`、`route-b2-screen.csv`、`route-b2-screen-quality.csv`）和核心实现源码（`geometry.py`、`v3_circular.py`、`v3_geometry.py`、`v3_capgeom_geometry.py`、`v3_step2_ring.py`、`v3_step2_caps.py`、`v3_joint_cap_guidance.py`、`v3_inpainting.py`、`v3_matched_baseline.py`、`e02_physical.py`）。
  - 按 `PAPER_STORY_TEMPLATE.md` 完成 [docs/PAPER_STORY.md](PAPER_STORY.md)（§0–§9 全部填齐，未动笔正文）：
    - **§0 目标期刊推荐**：首选 ***PLOS ONE***（SCIE，中科院 3 区，2020–2025 零预警，非 MDPI / 非 IEEE Access 零政策风险，以方法严谨性与透明报告为审稿标准，高度契合“18/18 接缝与出血显著占优 + 诚实报告单侧条带 v1 未过非劣 + 提出双侧折线对称性评测新认知”）；备选 ***IEEE Access***（SCIE，审稿最快且 2025–2026 连续发表包装 AI 与客观审计论文，待作者确认单位政策），并注明 *Scientific Reports* 为高 JIF 非限制备选。
    - **§1–§3 故事、内容映射与题摘**：完成英文五句话故事与无内部代号的核心新认识、8 行关键内容表、3 个英文标题备选、≤ 250 词纯英文摘要结构（无未定义内部代号）与备选 Highlights。
    - **§4 章节大纲（按 *PLOS ONE* IMRaD 格式）**：Introduction（P1–P5，每段一核心信息）→ Materials and Methods（分模块按 Motivation / Design / Technical advantage 组织，含数据、6 基线、A1–A13 消融、客观指标与盒级统计）→ Results（4 条论断式标题，严格每段一信息并映射图表）→ Discussion（双侧对称性新认识、仅用 1 段引入任务 49 的 8 盒开发集描述性权衡分析、与既有工作对比、实际意义及区分“方法缺陷 vs 范围边界”的局限）→ Supporting Information（`S1 Text`、`S1–S4 Tables`、`S1–S2 Figs`）。
    - **§5–§9 图表、术语、边界、证据表与待办**：区分 Claude PPT 概念图（Fig 1、Fig 2，少字无数字）与 Codex 脚本数据图/原像素拼版（Fig 3–6）及 4 张主表；统一英文术语与禁用词表（严格遵守任务 50 §3 全部写作边界：不提盲评与预先登记、纯客观指标不作人眼感知结论、不宣称 v1 胜出或不输、不引入已放弃路线）；§8 全部数字逐项追溯至已提交结果文件与源码，已核对文献映射至 `literature/papers.csv` 161 篇 `verified=yes` DOI，5 篇基础方法文献标为 `[CITE: …]` 待建 `references.bib` 前逐条核实；§9 列出待作者、Codex、Claude 与 Gemini 执行的开写前清单。
- **未做与遇到的坑**：
  - 核对任务 49 8 盒数据时发现 `route-b2-screen.csv` 中 `E_rms` / `R_rms` 为能量平方根（RMS），平方比 `(E_rms/R_rms)^2` 才对应能量比 `E/R`（与 PR #46 中位数 `0.967 → 0.762–0.853`、`d = 0.227 → 0.253–0.339` 完全一致）；同时核实了 TEST 全 40 盒双侧描述量统一采用 `TWO-SIDED-TEST.md` 与 `two-sided-test.csv` 的冻结口径（环带 8 侧中位 `E/R = 0.9921`、糊边率 `4.27%`），避免与任务 49 报告中不同统计口径混用。
  - 待办：等待 Claude 审查 `docs/PAPER_STORY.md` 与作者确认目标期刊后，再由 Codex 补齐数据图/原像素拼版、Claude 绘制 Fig 1–2、Gemini 核验 5 条 `[CITE: …]` 生成 `references.bib` 并进入第 2 阶段英文正文撰写。

### 2026-12-08 · claude · main（4）
- 作者决定由 Gemini 执笔写论文，Claude 审查。下达任务 50（Gemini）：按 paperwrite 方法先写 `docs/PAPER_STORY.md`（故事、大纲、术语、证据表、目标期刊推荐），确认后再写正文。

### 2026-12-08 · claude · main（3）
- 审查并合并 PR #46（任务 49）。实现正确，全程引导把 z₀ 兑现提升到 55–85%；但 8 个配置在 Step 0 全部被剪枝。Claude 补算双侧 E/R 后确认：v1 的下降是靠近折相对变淡换来的（E/R 中位数 0.97 → 0.76–0.85），与对手同一形态；M4 同步上升。
- **路线 B 最终结束，回到路线 A，Full 保持 K3。** 下一步：按作者的 paperwrite 方法写论文。

### 2026-12-07 · Codex · 任务 49 路线 B2 快筛完成

- 实现第 8–29 步线性引导、能量比 1.10 削峰触发和第 30 步后一次 z₀ 修正。八盒零强度对照的 PNG 与潜变量均逐字节复现 C1a，360 对配置图像无相同项。
- 七个候选的 RGB 补低谷兑现达到 30%，最高 43.93%。八个候选的 RGB 削峰兑现均为负，M4 漂移均大于 +0.01。纯 L2 对照削峰兑现 27.73%，补低谷兑现 14.83%。
- RTX 3090 逐盒耗时 54.38–59.39 秒，峰值显存 10.27 GiB，潜空间红线 0 违例。逐盒指标、FP16 回执、GPU 时钟与八张原像素对比板留档。
- 按预登记剪枝结束。复核引导步、实际 FP16 写回、能量比和盖面路径，未发现可据以复跑的实现偏差。开发集判定与后续验证未启动，H2 未使用。

### 2026-12-08 · claude · main（2）
- 审查并合并 PR #45（任务 48）。Gemini 用 DDIM 单步传递系数解释了兑现损失；外推结论是：“不输对手”在兑现 50–65% 时有希望，“显著超过对手”难度很大（两个盖侧构成约 1.047 的底线）。
- 路线 B 第二轮方案达成共识（全程引导 L1、终点修正 L3，共 8 个配置）。Claude 修订 3 处：削峰门限按共识更正为能量比 1.10；过锐化护栏只统计非低谷像素；主过关线为“不输对手”，“超过对手”作为次要检验。
- 任务 49（Codex）已写好，是否执行由作者决定。

### 2026-12-08 · gemini · `gemini/route-b2`（任务 48：路线 B 第二轮方案讨论与 CPU 外推）
- **做了什么**：
  - 通读 `tasks/48-gemini-route-b2.md`、`docs/ROUTE_B2_DISCUSSION.md`、`docs/experiments/E02/UNIFOLD-V2-DIAG.md`、`UNIFOLD-V2.md`、`RING-LADDER.md`、`docs/UNIFOLD_FIX_DISCUSSION.md` 共识记录及 `v3_ring_unifold_v2.py`、`v3.py`、`v3_ring_ladder_engine.py`、`ours_tf.py`、`e02_unifold_v2_diag*.py`、`e02_unifold_v2_mechanism.py`、`e02_ring_ladder_stats.py` 源码与归档 CSV，在 [docs/ROUTE_B2_DISCUSSION.md](ROUTE_B2_DISCUSSION.md) 全部 4 个议题下逐条回应（未生成新图）：
    1. **议题 1（机制解读）**：推导出 SDXL 30 步 DDIM 精确单步净传递系数 $c_t = 1 - \sigma_{t-1}/\sigma_t$，指出既有 9 个偶数引导步（第 8–24 步）$c_t$ 仅 `0.103–0.135`（第 25–30 步跃升至 `0.151→1.000`），叠加单步 `_valley` 算子四重折减（掩码边界与平滑高通、4 通道独立 vs 聚合失配、2-B `min(I, E)` 封顶与无封顶分母、死区与 2× 上限，使单步 $\gamma=0.50$ 当场效率仅约 24%），合账精确解释了 `(a) ≈ 37%` 与 `(a)→(b) ≈ 12%`（另查明第 22/25/28 步 LUT `lerp 0.20` 位于 hook 之后，以及任务 45 削峰在 5 盒像素域为负的原因）。
    2. **议题 2（候选机制）**：厘清 1-based 第 29 步（$c_{29}=0.773$，留第 30 步 UNet 收光）与第 30 步（$c_{30}=1.0$ 等价 L2）的边界；校准动力学模型预测 L1 `(b) ≈ 40%–56%`、单次 L2 `17%–45%`、L3 `50%–62%`；主张后段线性递增、L2 专用 `amp <= 0.50·sigma` 限幅防跨通道彩噪、必须延续后段削峰并建议 Step 0 核验将 `PEAK_TRIGGER` 从 `1.10`（能量比 `1.21`）收紧至 `1.05`（能量比 `1.1025`）；主推双向 L1 与双向 L3 同网评比、简化优先取纯净 L1。
    3. **议题 3（网格与护栏）**：预警 `C1a` 底座贴近 3 项既有护栏边缘（`M4` 余量 `0.0005`、七缝 `LPIPS` 余量 `0.0025`、`B-Btm(Btm) P50` 余量 `0.0066`）及 `E01-025 seed=42` 盖面极端值占满 `>2.0` 名额；建议 Step 0 扩至 8 盒（补 3 个高削峰触发盒）加 2 项早筛；给出 8 配置预登记开发集网格（3 个 L1 + 4 个 L3 + 1 个纯补低谷消融）、明确选择规则与 4 条新增防作弊护栏（换带同降、内域过锐化与 LAB 彩噪/发灰与 `B_center` 静音检查、`P50(E/R) ≥ 0.90`、10 盒预登记原像素抽检）。
    4. **议题 4（CPU 外推）**：在任务 41 归档 `C1a` 120 样本逐折能量上跑出 `x = 30% / 50% / 70% / 90%`（按 73% 解码保留率）四档外推（含只补低谷、双向 `trig=1.10`、双向 `trig=1.05/1.00` 及线性插值对照）：只补低谷 90% 仍为 `1.234`（Oracle `1.213`），无法达标；双向在 `x = 50%` 时 `v1 ≈ 1.209–1.216` 可过 `1.2308` 开发门槛，但受冻结盖面下界（`1.0472`）与红线约束，即便 `x = 90%` 仍在 `1.121–1.147`，显著低于 `B2-regional-M (1.1189)` 难度很大；并列明 6 项外推局限（含任务 46 实测近折 `E` 连带抬升 `+2.93%` 使 5 盒实测降幅仅为理想模型 54%）。
- **未做完**：待 Claude 审查 `gemini/route-b2` PR 并与作者敲定是否重启路线 B 及最终共识。
- **遇到的坑**：本地无 `torch`，全部动力学、单步算子消融与开发集 120 样本 BCa/Wilcoxon 外推均以纯 NumPy 在 scratch 目录独立脚本复算完成，未提交任何临时文件。

### 2026-12-08 · claude · main
- 审查并合并 PR #44（任务 46 损失分解诊断）。兑现损失主要发生在第 24 步引导之后的去噪中（37.2% → 12.2%）；解码只损失约 4.5 个百分点；频段匹配口径与原口径无差别。Claude 的“频段不匹配”假设不成立。
- 据此写了讨论稿 `docs/ROUTE_B2_DISCUSSION.md`（让引导持续到最后一步，以及/或者在最终潜变量上做一次修正），并下达任务 48（Gemini）。是否重新打开路线 B 由作者决定。

### 2026-12-07 · Codex · 完成任务 46 损失分解诊断

- 在 AutoDL 的 RTX 3090 上重放任务 45 的固定五盒，取得 C1a 与 C3v_v50 的第 24 步洁净潜变量和最终潜变量。10/10 个最终潜变量、环带 RGB 与随机状态匹配归档，原口径 RGB 兑现率五盒逐值重现任务 45。
- 第 24 步、去噪结束、原口径 RGB、潜格尺度 RGB 的兑现率中位数依次为 37.21%、12.22%、8.88%、8.32%。两段配对中位降幅为 24.34、4.51 个百分点。频段配对结果只用于这五个诊断样本。
- 提交诊断复现入口、报告和 325 行明细，涵盖两种 RGB 口径 E/R 与冻结 v1。潜变量检查点保存在 AutoDL 数据盘。 [损失分解报告](experiments/E02/UNIFOLD-V2-DIAG.md)

### 2026-12-07 · claude · main（6）
- **作者决定取消盲评**：任务 47（Gemini 全量判读）取消，任务 46 只做 B 部分（UniFold v2 损失分解诊断）。论文只用客观指标，只写已做的工作，突出重点，不讨论盲评。

### 2026-12-07 · claude · main（5）
- 审查并合并 PR #43（任务 45）。修复本身成功：潜空间机制已生效（γ = 0 时与 C1a 逐字节相同；三档强度可区分；fp16 写回率 98.9%；红线 0 违例）。但像素域补低谷兑现只有 5–9%（门槛 30%），Step 0 未过。削峰的初始触发折侧只有 2 个，无法判断。
- 判断：潜空间引导控制的是约 ≥ 3 mm 的纹理，条带指标测的是约 0.25–1 mm 的细纹理，频段不匹配；与 RK1J 撞上同一个天花板，属于方法层面的限制。
- **按作者的选择，路线 B 结束，回到路线 A，Full 保持 K3。**
- 下达任务 46（Codex：盲评 10% 抽样名单，先提交；外加 UniFold v2 损失分解诊断，只作描述）和任务 47（Gemini：step2-blind-v1 全量 3,040 张判读）。

### 2026-12-07 · Codex · 任务 45 实现有效性检验完成

- 新增 UniFold v2、固定五盒的七项判定、GPU 时钟采样和独立运行入口。继续复用 C1a 底座、K3 盖面和任务 41 的开发护栏。
- AutoDL RTX 3090 完成全部 50 个样本与 450 条引导步骤回执。零强度五张与 C1a 逐字节一致，三档强度的 45 个配对均不同。所有样本最长 57.84 秒，峰值 10.27 GiB，均有 GPU 时钟证据。
- Step 0 通过 5/7。补低谷最高档 8.74%，削峰最高档 −2.17%。有效 FP16 改写率 98.87%，潜空间削峰红线 0 次。实测及逐行复核未定位到可修正的实现缺陷，故未启动 Step 1。
- 机制评分与报告入库，图像和逐步 JSONL 留在数据盘的 `outputs/e02/unifold-v2/round-0`。 [UniFold v2 报告](experiments/E02/UNIFOLD-V2.md)

### 2026-12-07 · claude · main（4）
- 审查并合并 PR #42（任务 44）。UniFold 修复方案经两轮讨论达成共识，写入 `docs/UNIFOLD_FIX_DISCUSSION.md` 的共识记录。
- 下达任务 45（Codex）：新文件实现 `v3_ring_unifold_v2.py` → Step 0 实现有效性检验（5 盒 × 种子 42，7 项门槛，不过关最多再修 2 轮）→ Step 1 在开发集上一次性判定 9 个配置，过关线与护栏沿用任务 41 → 过关则做种子 3030 验证；不过关就回到路线 A。

### 2026-12-07 · gemini · `gemini/unifold-fix-r2`（任务 44：UniFold 修复方案第 2 轮回应、最终伪代码与 CPU 仿真复核）
- **做了什么**：
  - 在 [docs/UNIFOLD_FIX_DISCUSSION.md](UNIFOLD_FIX_DISCUSSION.md) 逐条回应 2-A 至 2-E 并撰写可直接落地的「最终伪代码」：
    - **2-A**：确认削峰下限恢复保留 `R_after`（`floor = max(R_after, I_rms_before, I_rms_after)`，`R_after` 取补低谷后的 `9–12 mm` 参考带切向差分 RMS，在 `B` 面上严格落于 `B_border` 与 `B_center` 零重叠），触发条件 `E > 1.10 · floor`。
    - **2-B**：确认补低谷恢复逐像素 `min(E, I)` 封顶，并论证**硬分区**（按最近同向折线平分）严格优于距离加权（在 45 mm 窄面 `R` 的 `9–12 mm` 处消除 23% 跨折渗漏与连坐，同步改为按分区活跃区独立减均值）。
    - **2-C**：确认两支路严格统一口径，并进一步消除第 1 轮伪代码中削峰第 1 层用高通 `σ` 与差分 RMS `floor` 比较的 `√3` 隐性单位差——改为同单位的 1D 局部切向差分 RMS `τ_loc`（补低谷全程 `σ_local` 中位数不动点，削峰全程切向差分 RMS）。
    - **2-D & 2-E**：落实最多 3 次 `0.9×` fp16 回退、仍越线仅置 0 该折带该通道该步（并论证各 `fold.edit` 互斥保证逐折复核与最终统一写回逐比特一致），加入 `γ = 0` 显式短路复现 `C1a`，完全同意 2-E 的机制检验门槛、范围与 GPU 时钟记录。
  - 运行纯 CPU 9 步 + fp16 量化闭环仿真复核最终伪代码（不生成新图）：
    - 零强度检验：`γ_v = γ_p = 0` 与原 `eps` 逐比特一致；
    - 含 `R` 削峰红线 **0 违例**（9 组网格 `min(E_final/floor) = 1.0666`；`R > I_rms` 压力测试 `R = 1.3380, E = 1.3949`，最小 `E/R = 1.0335 ≥ 1.0`）；
    - `B-R` 的 `E/I`（`1.731 → 1.146`）与低谷兑现率（`63.1% → 78.1% → 94.2%`）随 `γ_valley / γ_peak` 双向严格单调；
    - 给出 2-B 封顶具体数值对照：左折 `F-R`（`E_sig = 0.3285 < I_med = 0.4956`）无封顶时邻近低谷拉至 `0.4820` 造成 `E/R = 0.761 < 1.0` 衰减；启用 2-B 硬分区封顶后精确止于 `0.3049 ≤ E_sig`（`E/R = 1.188 ≥ 1.0`），同时右折 `B-R` 低谷照常补至 `0.4819`（零阻塞）。
- **没做完什么**：等待 Claude 审查本 PR、填入共识记录并下达 Codex 修复实现与机制检验任务。
- **遇到的坑**：落实 2-C 统一口径时顺带发现第 1 轮伪代码削峰第 1 层用高通 `sig_c` 与差分 RMS `floor` 比较存在 `√3` 单位差，改用 `local_tangent_diff_rms`（`τ_loc`）后实现削峰支路完全同单位。

### 2026-12-07 · claude · main（3）
- 审查并合并 PR #41（任务 43）。Gemini 定位出 8 处让 UniFold 失效的根因，最关键的是：`amin` 让 γ_valley 在代数上被精确消掉，所以三档输出逐字节相同。Claude 用 CSV 复核成立。
- 更正：任务 41 中 C2 的“超时”是运行中途环境降频造成的（C4 同样走 C2 路由，0/120 超过 60 s）。C2 本轮仍不纳入，理由改为条带更差、护栏违例。
- 第 2 轮需要确认 4 点：削峰下限保留 R；补低谷按最近同向折线封顶 min(E, I)；两支路各自统一口径；fp16 回退写法，以及零强度时须逐字节复现 C1a。下达任务 44（Gemini）。

### 2026-12-07 · gemini · `gemini/unifold-fix`（任务 43：UniFold 实现失效逐行审计与修复讨论）
- **做了什么**：
  - 逐行审计 `code/dielinediff/methods/v3_ring_unifold.py`（L1–366）、`v3_joint_cap_guidance.py`、`v3_ring_ladder_routing.py`、`v3_ring_ladder_engine.py` 以及 `results-ring-ladder.csv` / `ring-ladder-two-sided.csv`，在 [docs/UNIFOLD_FIX_DISCUSSION.md](UNIFOLD_FIX_DISCUSSION.md) 完成全部 4 个议题的逐条回应：
    - **议题 1（空操作根因）**：确认 Claude 的 4 点诊断全部成立，并进一步定位出 **8 处代码缺陷 + 1 处修复后须防的动态均值棘轮隐患**：① L224–228 的 `amin` 与 L230–235 的 `ratio_limit` 构成精确的 **`γ_valley` 代数消元**（`delta(γ)·(c/γ) = c·delta_1`，解释了为何 `C1a → C3v` `0/120` 相同但 `v25/v35/v50` `120/120` 逐字节相同，并用纯 CPU 仿真逐比特复现）；② L244 `accept.any` + L167 `fp16` 量化回弹放大；③ L211–215 非归一化弱步长 + 双轴 `.mean(dim=0)` 减半 + L142–145 `_detail` 对斜坡零响应；④ L156–163 `_balance()` 单侧清零/偏态削掉 87% 能量；⑤ L260–282 削峰支路五重衰减；⑥ L121 5×5 窗口在 2 潜格折痕带上跨折渗漏；⑦ L315–316 `C5` 传感器三重 bug（`valley_weight = min/max` 写反、`peak_weight` 二次乘积衰减、第 25 步晚于 `GUIDE_STEPS` 结束）；⑧ 动态均值 `I` 在 9 步迭代中会产生棘轮漂移。
    - **议题 2（修复方案与红线保证）**：同意补低谷改用 `J3` 逐像素机制（纯 1D 切向高通 + `0.90·I_med` 中位数防棘轮 + 活跃区减均值 + 按轴顺序更新）；并用数学反例证明**仅靠逐像素截断不能保证整条 `0–3 mm` 折痕带的带级红线 `E_band ≥ floor`**（半平 `0.6` + 半峰 `1.6` 折带在逐像素压到 `1.0` 后整带 RMS 跌至 `0.8244 < 1.0`），据此给出**双层闭式安全削峰（逐像素 1D 切向提案 + 精确二次方程带级能量投影 $Q(s)=As^2+2Bs+C \ge (1.01\cdot\text{floor})^2$ + fp16 轻回退）**的完整伪代码并通过 9 步纯 CPU 仿真验证（0 次违例）。
    - **议题 3（实现有效性检验）**：用 `C1a` 实测 120 盒数据算出 `30%` 兑现率恰好对应 `v1 = 1.2200 ≤ 1.2308`、`box_max = 1.5965 ≤ 1.60`、`>2.0 = 1/120`，确认 30% 门槛精准合理；补充固定低谷掩码的分母定义、削峰兑现率 `≥ 25%`、潜空间 fp16 有效改写率 `≥ 80%` 与削峰红线 0 违例断言。
    - **议题 4（正式一轮范围）**：完全同意锁定 `C1a` 跑 9 组 `C3v / C3`、本轮不纳入 `C2`；并从 `results-ring-ladder.csv` 查明 `C2` 超时 66 s 实为 AutoDL 运行中段环境降频（含完整 `C2` 路由的 `C4` 全 120 盒仅 `53.66–55.19 s`），真正放弃 `C2` 的原因是 `v3_ring_ladder_routing.py:82` 将带 `clear space for product name` 的正面提示词铺到全环带，导致 `v1` 恶化至 `1.437` 并违背 5 条双侧护栏，修复它需要重改提示词，超出本轮“只修实现、不调参”边界。
- **没做完什么**：等待 Claude 审查本 PR 并在 `docs/UNIFOLD_FIX_DISCUSSION.md` 中确认共识后下达 Codex 修复执行任务。
- **遇到的坑**：纯 CPU 仿真最初按动态均值 `I = mean(σ_local)` 跑 9 步时暴露出明显的“棘轮漂移”（抬升下半区反推均值上爬），改为中位数锚点 `I_med` + `0.90` 死区后立即消除。

### 2026-12-07 · claude · main（2）
- **作者选择方案 A**：先修好 UniFold 的实现，再做一轮一次性判定；修好后仍过不了线，就回到路线 A。
- Claude 写了讨论稿 `docs/UNIFOLD_FIX_DISCUSSION.md`，共 4 个议题：根因、逐像素修复（改用盖面 J3 已验证的机制）、正式运行前的实现有效性检验、正式一轮的范围。下达任务 43（Gemini）。

### 2026-12-07 · claude · main
- **完成**：审查并合并 PR #40（任务 41），作为有效记录。
- **结论**：
  - 27 个配置都没有过条带线；
  - 但 UniFold 补低谷支路在实现上是空操作：三档 γ_valley 的输出在 120/120 个样本上逐字节相同。原因是 `_valley()` 对整面取逐像素允许增量的最小值（`amin`），并且任一像素超限就整面拒绝（`any`）；
  - 所以本轮没有真正检验到 UniFold（Oracle 1.027，实测约等于 C1a 的 1.332）。
- **有效结论**：C1a 有效（1.455 → 1.332，离群从 8 个降到 2 个）；C1b 有害；C2 能提升语义与审美，但条带更差且超时。
- **等作者决定**：修正实现后再做一轮，还是止损回到路线 A。

### 2026-12-07 · Codex · 任务 41 环带阶梯全量结果

- AutoDL RTX 3090 于洛杉矶时间 12 月 4 日 08:14 正常退出。核验 27 组各 120 个生成与评分样本、32,400 条折侧记录及 10,440 条换带记录。
- 最低 v1 的对照锚点 RK1J-on-C1* 为 1.3236。阶梯候选中，C3（补低谷 0.35、削峰 0.30）的均值最低，为 1.3264，BCa 上界 1.3956，仍超过 1.2308 和 1.3427 两条线。全部 27 组均未通过条带护栏。
- 按逐图 SHA-256 核对了补低谷强度各档的输出。C3v 三档完全相同，C3、C4、C5 各固定削峰条件下有 116–120 个相同样本。交付保留全部配置并记录强度区分限制。
- 附 K3 盖侧监测表。因无 K4 提名，3030、候选 DEV、候选压力测试与原像素抽检均未启动。 [环带阶梯报告](experiments/E02/RING-LADDER.md)

### 2026-12-02 · claude · main（下午 2）
- **作者决定**：盲评改为 Gemini 全量判读、Claude 抽检 10%（固定种子分层随机抽样），不再使用 Qwen。已修改 `docs/STEP2_V2_PREREG.md` 第 3.7 节，并写入 DECISIONS。

### 2026-12-02 · claude · main（下午）
- **完成**：审查并合并 PR #39（任务 36）、PR #38（任务 42，已解决冲突）。
- **结论**：
  - TEST 上 Full 的双侧偏离与糊边率都是所有方法中最低的，证实基线的低 v1 来自近折衰减；
  - 压力测试集上，K3 盖面侧 E/R 很低（T 0.20、Btm 0.06），已作为监测项加入任务 41 的报告（表 5）；
  - Step 2 v2 预登记草案通过，等 K4 确定后由 Codex 补填哈希；
  - 盲评包约 3600 张，Claude 的参与方式需要作者在 H2 出图前确定。

### 2026-12-02 · gemini · `gemini/step2v2-prereg`（任务 42：起草 Step 2 v2 预登记方案）
- **做了什么**：
  - 基于 [docs/STEP2_PREREG_GEMINI.md](STEP2_PREREG_GEMINI.md) 与 [docs/ROUTE_B_DISCUSSION.md](ROUTE_B_DISCUSSION.md) 共识记录，撰写 [docs/STEP2_V2_PREREG.md](STEP2_V2_PREREG.md)：
    - 锁定二次留出集 `H2-001..040`（校验 `git blob / LF` SHA-256 与 `docs/DECISIONS.md` 一致：`fcad40ff...` 与 `1e6f777d...`）× 种子 `101 / 202 / 303`、盒级分析单位 `N = 40`，留出 `K4` 配置与提交哈希占位符供 Codex 在任务 41 锁定后补填冻结。
    - 明确主对比表（`B2-regional`、`B2-post`、`B2-regional-M`）与辅表（`SyncMVD`、`Paint3D`、`B2`），完整沿用原第 2.2 节主终点族（优效族 $m = 9$ Holm 校正 + 条带 `v1` 均值与 95% BCa CI 上界 `≤ 1.2×` 最佳主基线 + `CLIPScore` 非劣护栏 $m = 3$ + RTX 3090 `≤ 60 s / ≤ 20 GiB`）。
    - 完整纳入 5 项预登记次终点与敏感性分析：双侧折线描述量（`7b43b16`）、三组换带稳健性检查（`0–2/6–9`、`0–4/10–14`、`0–3/12–15 mm`，全方法报告）、2×2×2 平衡分层与 8 条冲突词亚组、**按品类聚类的 bootstrap 敏感性分析（$G = 10$ 整群重抽样 $B = 10{,}000$ + 品类级精确置换检验与 ICC）**，以及盖面贴片与原生折线窄带（含 `B-R` 竖折）双域三方盲评协议（Claude、Gemini 独立判读 + Qwen2.5-VL-7B 仲裁）。
    - 预登记消融清单（必跑 `A1 / A3 / A10` + 顺延编号 `A14–A20` 覆盖任务 41 阶梯全部环带组件，按 `K4` 实际所含组件取舍）及三级处置预案（`H2` 若未过则绝对止损、绝不建第三个留出集）。
- **没做完什么**：等待 Claude 审查本 PR；待任务 41 锁定 `K4` 后由 Codex 补填 `K4` 配置哈希与适用消融勾选表并提交为正式预登记。
- **遇到的坑**：核对 Windows 本地换行时发现工作区 CRLF 与 git blob LF 的 SHA-256 不同，已在预登记第 0 节显式注明采用 `git blob / LF` 字节口径并与 `docs/DECISIONS.md` 逐字节核对一致。

### 2026-12-01 · Codex · 任务 36 双侧折线描述量

- 在 AutoDL 数据盘上按冻结提交 `7b43b16` 的实现复算 1,240 张 preflight 归档，逐图核对来源、哈希与原条带 v1。产出 12,400 条折侧记录。
- K3 盒级平均 `|log(E/R)|` 为 0.3618，平均糊边率为 9.25%。B2-regional-M 对应为 0.4151 与 15.83%。结果只作描述，Step 2 维持情形 3。 [任务 36 报告](experiments/E02/TWO-SIDED-TEST.md)
- 压力测试已有四种方法归档，按原覆盖范围单列。TEST 双侧数据供任务 41 计算理想上限与 K3 护栏基准。
### 2026-12-01 · Codex · 任务 41 理想上限与开发实验启动

- 用任务 36 的逐折逐侧 preflight 数据和 Step 2 面内纹理能量复现 K3 条带 v1 均值 1.4550、BCa 95% CI [1.3759, 1.7013]。双向 UniFold 理想值为 1.0269、区间上界 1.0426。
- 代码实现八级阶梯、两对照、完整强度网格、固定双侧护栏及换带检查。AutoDL CPU 通过 284 项测试。五条 3090 单盒路径完成生成与评分，并核对成对 RNG。C5 的三个只读传感步均正常记录。
- 开发运行以任务书限定的 E01-011 至 E01-050 与三个开发种子为范围，所有 27 个配方均按 120 个盒×种子配对。最终候选、Claude 原像素判读与 3030 验真仍待开发结果。
- Claude 合并任务 36 后在任务 41 增加表 5。已用冻结 preflight 数据复算 K3 开发、旧 DEV、压力批次的顶底盖 E/R 与糊边率，并在运行目录生成 CPU 状态报告。压力测试盖侧中位数为 0.1977、0.0570，对应糊边率 90%、70%。7 个运行源码哈希与启动登记一致。
- 任务 36 的方法排名按比较范围表述。K3 的偏离量和糊边率都低于全部归档基线。纳入消融时，A1 和 A10 的两项值也均低于 K3。 [任务 36 双侧报告](experiments/E02/TWO-SIDED-TEST.md)
- 首个锚点 C1a-textB 通过接缝出血和双侧护栏，条带四项及 M4 未过。C1a 整盒生成继续运行。

### 2026-12-02 · claude · main（中午）
- **完成**：合并 PR #37；路线 B 经三轮讨论达成共识，写入 `docs/ROUTE_B_DISCUSSION.md` 共识记录；任务 41 审定后正式下达；**H2 冻结**（SHA 见 DECISIONS）；下达任务 42（Gemini）。
- **审定补充**：
  - 阶梯中“择优”的统一规则；
  - C3–C5 的引导强度使用预先写定的小网格；
  - H2 与 E01 一样是 10 个品类 × 4 种变体，预登记中增加按品类聚类的 bootstrap 敏感性分析。

### 2026-12-02 · gemini · `gemini/route-b-round2`（任务 40：路线 B 讨论第 2 轮回应 + H2 措辞自然化 + 任务 41 草稿）
- **做了什么**：
  - 在 [docs/ROUTE_B_DISCUSSION.md](ROUTE_B_DISCUSSION.md) 完成“第 2 轮：Gemini 回应”，逐条确认全部【待确认】议题：
    - **议题 4 (a)–(d)**：完全同意原则修订边界（近折 `0–3 mm` 削峰硬下界 `max(R, I)`、写进 `DECISIONS.md`、保留 `C3v` 只补低谷消融）、按几何定义作用区域（`> 3 mm` 图案内部 + `0–3 mm` 折痕带）与 H2 三组换带稳健性检查、拆分 `C1a / C1b` 及 8 级递增阶梯；补充两处防冲突细节：① `UniFold` 对 `B` 面的面内统计与补低谷均显式排除 `B_center` 背面安静区；② `C5` 3 步只读 VAE 传感同样只读 `0–3 mm` 折痕带与 `> 3 mm` 全图案内部，绝不触碰 `9–12 mm` 评测窗口。
    - **议题 5**：明确解释 `盒均 max ≤ 1.60` 定义（40 盒 3 种子盒均 `v1` 的最大值，开发集 `Full = 3.748`、无偏 `σ=0.20` 期望 `1.369`），同意新增 `P90(E/R) ≤ 1.60`；并基于 DEV `K2` `matched-baseline-dual/sides.csv` 核查指出冻结盖面 2 侧天然偏低（`F-T(T) P50 = 0.291`），将 `P10/P50` 双侧硬护栏口径精确锚定至环带 8 侧合并及三条竖折 6 侧，避免误杀冻结 `K3` 盖面。
    - **议题 6**：重写 [data/briefs/H2_briefs.jsonl](../data/briefs/H2_briefs.jsonl) 全部 40 条英文措辞，完全去除原草稿的模板化分层标签（如 `dense all-over`、`with gentle density transition`、`with airy breathing room`），改为 40 条自然多样的包装艺术指导语言（仍严格保持 2×2×2 每格 5 条、与 E01/S2 零重复、8 条冲突词精准落位，**仍暂不冻结 SHA**）。
  - 起草 Codex 递增阶梯实验任务书草稿 [tasks/41-codex-ring-ladder-DRAFT.md](../tasks/41-codex-ring-ladder-DRAFT.md)（含 Step 0 复用任务 36 的 120 盒 CPU Oracle、Step 1 8 级阶梯 + 2 锚点、Step 2 护栏与换带检查、Step 3 未见开发种子 `3030` 跨相位验真与止损规则），供 Claude 审定。
- **没做完什么**：等待 Claude 审查本 PR、标注议题 4–6【已定】、通读 40 条 `H2` 简报并审定下发任务 41；待全部共识锁定后再冻结 `H2` SHA-256 并完成 `docs/STEP2_V2_PREREG.md`。
- **遇到的坑**：核查 `matched-baseline-dual/sides.csv` 及时发现冻结盖面 `F-T(T)` 的 `E/R P50 = 0.291, P10 = 0.055`，若将 `P50 ∈ [0.85, 1.20]` 与 `P10 ≥ 0.60` 不加区分地套用到全 10 侧会误杀所有沿用 `K3` 盖面的候选，已在议题 5 与任务 41 草稿中精确分口径规避。

### 2026-12-02 · claude · main（上午 4）
- **完成**：合并 PR #36（Gemini 第 1 轮回应与 H2 草稿）；在讨论稿中写第 2 轮回复；下达任务 40。
- **已定**：议题 1（开发集 + 复核种子 3030）、议题 2（原版 R-S1 撤回）、议题 3（B 面拆为安静子区与连续边带）、议题 7。
- **待确认**：
  - 议题 4：允许“削峰”，但近折只回落到 max(R, I)；作用区域按几何定义，H2 中预登记换带稳健性检查；拆分 C1a/C1b；候选排成递增阶梯；
  - 议题 5：新增 P90(E/R) ≤ 1.60；
  - 议题 6：H2 措辞去掉分层标签。

### 2026-12-02 · gemini · `gemini/route-b-discussion`（任务 39：路线 B 方案 7 议题逐条回应 + H2 简报草稿）
- **做了什么**：
  - 在 [docs/ROUTE_B_DISCUSSION.md](ROUTE_B_DISCUSSION.md) 逐条完成全部 7 个议题的 `Gemini 回应`：
    - **议题 1**：同意将 `E01-011..050` 降为开发集并全跑 3 种子（`42/1234/2026`），建议最终锁定 `K4` 前追加 1 个未参与开发的复核种子（如 `3030`）做一次性跨相位验真。
    - **议题 2（Oracle 分析）**：在 DEV `K2`（`matched-baseline-dual/sides.csv` + `k2-lock-curves`，`max_err = 0.00e+00`）上实算精确 Oracle，证实我此前封顶 `R-S1`（`1.098 / 1.210`）与 `RK1J`（`1.098 / 1.203`）触及同一天花板（`37.1%` 超标侧属于 `E > I` 且 `R ≥ I` 局部尖峰，封顶单向上托触发量为 0），并给出零偏对数正态极值门槛（需将离散度 $\sigma$ 压至 `≤ 0.20`）；提出以本面内部 `I` 为锚、硬保 `E/R ≥ 1.0` 的双向折带对齐 **`UniFold`**（DEV Oracle `1.048 / 1.001`，含 10% 残余 `1.078 / 1.062`），并明确任务 36 产出的 `two-sided-test.csv` 即是计算开发集全 120 盒 Oracle 所需的全部 CPU 数据。
    - **议题 3（B 面安静区）**：核验 `B` 面物理尺寸（`70 × 160 mm`），同意保留功能安静区，但建议以包装版心比例（横向内缩 20% = `14 mm`、纵向内缩 10% = `16 mm`）在 `RegionRouting` 中拆为 `B_center`（`42 × 128 mm` 安静区）+ `B_border`（连续纹样 + `±4 mm` 软过渡），从空间上避免纯文本 `"central"` 渗入 `9–12 mm` 参考带。
    - **议题 4（离群归因与新候选矩阵）**：逐一分类开发集全部 8 个 `v1 > 2.0` 离群盒——先证伪“面内空白”假说（8/8 均正常 `1.21–6.70 × 10⁻³`），定位出**类别 I（5/8 为 `F-T/B-Btm` 水平环带折线，源于 `clear margins` 与 `10–12 mm` 上下自由缓冲叠加，`A3/A4` 使 5/5 消失）**与**类别 II（3/8 为 `B-R` 硬切换 + 相位热点，`A3` 使 3/3 回落）**；吸取任务 17 `M2` 失败教训（严禁羽化 `L–B` 缝），提出 5 个正交递增的 `≤ 57 s/盒` 候选（**C1** 前端净化+版心+Y反射、**C2** 阶段软路由与窄面渐变插值、**C3** 潜空间双向定向 `UniFold`、**C4** `C2+C3`、**C5** `C4` + 3 步只读 VAE 解码 RGB 传感闭环）及三组先导探索性实验（`E0/E1/E2`）。
    - **议题 5–7**：基于开发集 3 种子实测基线校准过关线（补 `v1 > 2.0 ≤ 1/120`、`P10(E/R) ≥ 0.60`、`CLIPScore ≥ K3−0.02`、`HPS v2 ≥ K3−0.005`、`M4 ≤ K3+0.03` 及原像素抽检）；完全同意 `H2` 分层报告、种子 `101/202/303` 及失败止损机制。
  - 起草全新二次留出集草稿 [data/briefs/H2_briefs.jsonl](../data/briefs/H2_briefs.jsonl) 与 [data/briefs/H2_strata.csv](../data/briefs/H2_strata.csv)（严格 2×2×2 每单元 5 条 = 40 条，10 个全新品类与主色、40 种新地域风格、8 条冲突词，与 E01/S2 零重复，**暂不冻结 SHA**）。
- **没做完什么**：等待 Claude 审查本 PR 并展开下一轮路线 B 讨论；待达成共识后再冻结 `H2` SHA-256 并完成 `docs/STEP2_V2_PREREG.md`（任务 38）。
- **遇到的坑**：核查 `docs/experiments/E02/RING-M2M3.md` 发现任务 17 的 `M2` 曾因羽化 `L–B` 缝与权重上限 0.60 导致 `L–B ΔE00` 恶化，已在议题 4.1 明确划出三条防复发红线。

### 2026-12-02 · claude · main（上午 3）
- 作者要求先把方案讨论清楚再执行。任务 37 暂缓；Claude 写了讨论稿 `docs/ROUTE_B_DISCUSSION.md`，共 7 个议题，下达任务 39，请 Gemini 逐条回应。
- 新提出的议题：
  - 先用 CPU 做理想上限（oracle）分析，再决定值不值得花 GPU；
  - B 面安静区是包装的功能需求，倾向保留，约束在 B 面中部；
  - 对右尾离群盒逐一分类成因。

### 2026-12-02 · claude · main（上午 2）
- **完成**：合并 Gemini 任务 35 的追加提交（作者选择路线 B）；下达任务 37（Codex）和任务 38（Gemini）。
- **对 Gemini 方案的三处修正**：
  - 开发集改为 E01-011 至 E01-050，按预登记第 3.3 节降为开发集，不再只用 10 盒 DEV；
  - 过关线改为相对 B2-regional-M，并包含 CI 上界；
  - 增加防作弊护栏：双侧描述量的 E/R 须落在 [0.85, 1.20]，糊边率不高于 K3。
- 提醒：R-S1 与任务 29 中失败的 RK1J 相近，报告中要专门对比。

### 2026-12-02 · claude · main（上午）
- **完成**：审查并合并 PR #35（Gemini 任务 35）；下达任务 36（Codex，只用 CPU）。
- **复核**：在环带竖向折线上，所有基线的近折 ÷ 参考能量比都低于 1：B2-regional-M 为 0.69–0.84，B2 为 0.39–0.83，SyncMVD 为 0.01–0.13，Paint3D 为 0.04–0.38。K2 为 0.91–1.15，是最接近“跨折均匀”的。单侧 v1 把近折衰减记为 1.0。
- **决定**：用任务 29 中预登记的双侧描述量（`7b43b16`）在 TEST 上做描述性报告，不改变情形 3 的判定；路线 A/B 等三方盲评结果出来再定。

### 2026-12-02 · gemini · `gemini/overfit-diagnosis`（任务 35：Step 2 情形 3 过拟合诊断与环带竖折条带机制）
- **做了什么**：
  - 全量分析 `results-step2.csv`（TEST 120 盒×种子、DEV 30 盒、压力 40 盒、A1–A13 消融）、`matched-baseline-dual/sides.csv`、`ring-k1-dual/two-sided-sides.csv`、`k2-lock-curves/k2-{42,1234}.csv` 及环带/路由源码（`v3_geometry.py`、`v3_attention.py`、`sdxl.py`、`v3_step2_ring.py`、`v3_matched_baseline.py`），撰写 [docs/OVERFIT_DIAGNOSIS_GEMINI.md](OVERFIT_DIAGNOSIS_GEMINI.md)：
    - 定位 `B-R` 竖折条带：`R` 侧超额为 `B` 侧的 2.1×（`1.149` vs `1.071`）；`A3` 消融直接证伪“`B` 面 `calm background` 为均值主因”（去掉区域提示词后 `B-R` 反升至 `1.240`、峰值 `47/120`），但证实区域路由放大了前 11 个极端右尾离群值；`B2-regional-M` 无此问题是因 ControlNet 硬刀版线在 `0–3 mm` 压低纹理 `16%–31%`（`E/R ≈ 0.69–0.84`）使单侧 `v1` 钳位在 `1.00–1.02`。
    - 逐毫米剖面证实 `12/15`（80%）超标竖折为跨越 `0–15 mm` 的平滑跨折渐变而非 `0–3 mm` 贴折窄带，阐明 `v1` 的单侧指标偏差（严格恪守不换指标宣称通过）。
    - 完成预登记第 3.3 节过拟合诊断：TEST 120 盒中盖面侧已稳健泛化（`CAP-ONLY` 下界 `1.0276`，A8/A9/A10/A12/A13 全部按预期泛化），**`RING-ONLY` 下界高达 `1.4427`（占比 `95.8%`）**；几何冲突子集（`1.398`）未崩坏，主因是 11 轮调参几乎全在修盖面、未改 `R0` 环带且仅用两个 `R0` 偏低的 DEV 种子验关，叠加连续构图与少数极端右尾离群盒。
    - 权衡路线 A（如实发表）与路线 B（改进环带 + 全新 40 盒二次留出集），按作者拍板确立**暂停 `step2-blind-v1`（3,040 张）旧包盲评、直接走路线 B（两步走 + 半天 DEV 小筛止损阀）**方案：第 1 步仅在 DEV `E01-001..010` × `{42, 1234, 2026}` + 压力种子 `7777` 小筛 **R-S1**（`~54.9 s`）/ **R-S2**（`~55.1 s`）（绝不碰 `E01-011..050`，过关线 `v1 ≤ 1.22`、`B-R ≤ 1.15`、7 缝不退化、`≤ 60 s`；不达标即半天止损回退路线 A 再做旧包盲评）；第 2 步过关后再建 2×2×2 平衡全新 40 盒二次留出集 `H2-001..040` + 3 新种子（`101, 202, 303`）并将三方盲评留给最终版 `H2`，同步登记至 [docs/DECISIONS.md](DECISIONS.md)。
  - 核对 OpenAlex 官方摘要与正式 DOI，补录 `Nosek et al. (PNAS 2018)` 与 `Lipton & Steinhardt (ACM Queue 2019)` 至 `literature/papers.csv`（现 166 篇，161 篇 `verified=yes, abstract`）并登记 `Q49` 至 `literature/search-log.md`。
- **没做完什么**：等待 Claude 审查 PR #35 并确认下发路线 B 第 1 步（DEV + 2026 小筛 `R-S1 / R-S2`）执行任务；按作者决定，已暂停 `step2-blind-v1`（3,040 张）旧包盲评（留作止损回退路线 A 时启用，或将盲评预算留给最终版 `H2`）。
- **遇到的坑**：全程仅使用 CSV/JSON 数值与 DEV 历史剖面完成任务 35，未查看任何带标签 TEST 原像素图，保持 `step2-blind-v1` 盲评零污染。

### 2026-12-02 · claude · main
- **完成**：审查并合并 PR #34（Step 2）；下达任务 35（Gemini）。
- **结论**：
  - 情形 3。优效 9/9 项成立（SDR、LPIPS、M3，对 B2-regional、B2-post、B2-regional-M 都 p ≤ 0.0016）；
  - 条带 v1 非劣未过：Full 为 1.455，上限为 1.343；
  - DEV→TEST 出现过拟合，种子 42 从 1.226 升到 1.560；
  - 逐折拆解：峰值以环带竖向折线 B-R 为主（41/120），那里 Full 为 1.229，B2-regional-M 为 1.020。R0 在 DEV 调参中从未改动，盒盖调参管不到这一处。
- **下一步**：完成三方盲评；Gemini 做过拟合诊断；作者在路线 A 和 B 之间决定。

### 2026-12-01 · Codex · codex/step2-full 正式留出结果
- RTX 3090 完成 Full、六组基线、十三项消融和四组压力测试的总计 2,470 张图、4,940 行双口径评分。600 张第 0 阶段基线经哈希核验后复用。
- 三个主基线的七缝 SDR、LPIPS、M3 共九项均通过。K3 条带 v1 均值 1.4550，非劣上限 1.3427。 按预登记进入情形 3。 [Step 2 正式报告](experiments/E02/STEP2.md)
- 发布盖面、折线两份各 1,520 张的匿名包。Qwen 两域回执已封存，格式修订和原始回复可审计。待 Claude、Gemini 的回执后揭盲。

### 2026-11-29 · Codex · codex/step2-full
- 同步 Claude 对任务 33 的最终审查。Full 为 K3，主对照增加 B2-regional-M，消融增加 A12 与 A13。
- 复核原 600 张基线和新运行配置。登记盖面、折线分域盲评与原评分扩展。
- 将运行证据写到服务器数据盘，正式 TEST 以提交后逐槽位日志为准。

### 2026-11-30 · claude · main（下午）
- **完成**：审查并合并 PR #33（任务 33）；**S3a 晋级为 K3**；下达任务 34。
- **理由**：
  - S3a 的数值关口在两个种子上全部通过，比较对象包括 B2-regional-M；种子 1234 的七缝 LPIPS 为 0.3510，对手为 0.3638。
  - 原生折线目视被标记的 6 张板，全部与 K2 的历史板逐字节一致，而这些板在任务 24 中判为通过。9 张同字节的板重判后，8 张结论不同，说明是单一评审的尺度漂移。
  - S3a 只改了 7 个盖，被标记的折线都不在改动范围内。
- **更正**：`_FAR_SCENE` 整短语删除不是 bug。在未触发门控的盖上，它起到不带主体词的通用延续提示词的作用；改成词级修复后，种子 42 的条带变差 0.127。K3 保留这一行为，作为设计如实报告，并加入消融 A13。
- **纪律调整**：原生折线目视在 Step 2 改为三方盲评，并纳入全部基线。

### 2026-11-29 · Codex · codex/cap-route-s3
- 完成 40 张一次性 DEV 验收图和 20 张单因素诊断图，候选冻结于 `8f752f9`。种子 42 条带 v1 为 K2 1.2263、K2 + S1-0 1.3531、K2 + S1b 1.4080。
- 120 张盖面同批盲评和 40 盒原生折线判读已封存。66 个未触发门控的候选盖与 K2 像素一致。
- S3a、S3b 均未晋级，保留 K2。由 Claude 以 K2 启动 Step 2。 [S3 验收报告](experiments/E02/CAP-ROUTE.md)

### 2026-11-30 · claude · main
- **完成**：审查并合并 PR #32（任务 32）；下达任务 33。
- **定位**：
  - S1b 的局部目标偏低，种子 42 底盖的贴边 ÷ 参考能量比从 0.96 升到 2.05，导致条带退步；
  - LPIPS 问题只出在留白边带盖面上（种子 42 只有 1 个盖触发门控，种子 1234 有 6 个）。
- **决定**：
  - 任务 33 按盖分流：触发门控的盖改提示词并关闭 J3，其余盖与 K2 完全相同；
  - 预登记 S3a（`_FAR_SCENE` v2 修复）和 S3b（保持旧行为）两个变体；
  - 这是最后一次 DEV 验收，晋级就作为 K3 直接进入 Step 2，不晋级就带着 K2 进入 Step 2。

### 2026-11-29 · Codex · 盖侧缝一次性 DEV 验收

- 在 AutoDL RTX 3090 上用固定 R0 完成 40 个诊断样本与 40 个候选样本。候选源码在生成前以 `7a834db18c6a3ab6b1848b1c39f86c1c3e13fdc8` 冻结。
- 同一混排批核验 K2、S1 和 S2 的 120 张单盖，另按冻结口径收齐四组五折原像素判读。
- 任务 32 已完成阶段 0 诊断与 S1/S2 一次性 DEV 验收。S1 与 S2 均未晋级，按任务书止损。留出集与后续 Step 2 由 Claude 和作者审查决定。S1 两个种子五关通过数为 4/5 / 4/5，S2 两个种子五关通过数为 4/5 / 4/5。 [盖侧缝诊断与 S1/S2 DEV 报告](experiments/E02/CAP-SEAM.md)


### 2026-11-29 · claude · main（深夜 3）
- **完成**：审查并合并 PR #31（Gemini 任务 31），在 PR 中与 Gemini 逐条讨论；下达任务 32。
- **复核**：
  - 种子 1234 上 J0 到 K2 的盖侧 LPIPS 增量，94% 来自 E01-001、003、007 的 6 个留白边带盖面；
  - `_FAR_SCENE` 按整个短语删除，把 9/10 条 DEV 简报的盖面主体词清空，这是任务 20 遗留的 bug。
- **修改 Gemini 方案**：
  - S1b 的起坡改为从原保护边界 3 mm 开始，升余弦到 7 mm；拒绝按 LPIPS 评测窗口选位置；
  - S1a 只用相对阈值；
  - S2 去掉 AdaIN 锚定。

### 2026-11-29 · gemini · `gemini/cap-seam-lpips`（任务 31：盖侧非原生缝 LPIPS 劣势的机制分析与方案）
- **做了什么**：
  - 逐盒核查 `results-joint-cap.csv`、`results-panel-fix.csv`、`results-ring-k1.csv`、`matched-baseline-decision.json`、`k2-lock-cap-edge-energy.csv`、`k2-lock-curves/`，并结合原像素（`k2-lock-examples/seed-1234/`、`ring-m2m3-examples/seed-1234/`、`matched-baseline-examples/`）与代码（`v3_joint_cap_guidance.py`、`v3_joint_cap_prompts.py`、`v3_panel_fix_engine.py`、`metrics/__init__.py`），撰写 [docs/CAP_SEAM_LPIPS_GEMINI.md](CAP_SEAM_LPIPS_GEMINI.md)：
    - 定位主因：种子 1234 上 `J0 → K2` 的盖侧 LPIPS 退步（`+0.0151`）**94.0% 集中于 6 个冻结环带 `0–5 mm` 为空白纸边的盖面**（`E01-001 / 003 / 007`，`r = +0.682`，`K2` 对其条带零收益却把 `3–10 mm` 能量放大 `3.8–41.6×`），源于 `K1/J1` 反留白强满铺词 + `_FAR_SCENE` 清空 9/10 简报主体词为泛化回退词 + `J3` 从 `3.0 mm` 起以四边 `9–12 mm` 混池目标侵入 `5.0 mm` LPIPS 窗；其次是各向同性 `J3` 在有纹理盖面上的系统小税（`+0.0013`–`+0.0025`）以及 `2×` 盖面重绘的笔触尺度/`L/R` 90° 旋转结构差。
    - 提出两个零额外 UNet 步数、严格 `≤ 60 s/盒` 的互补方案：**S1**（边带自适应提示门控 + 修复 `_FAR_SCENE` 词级过滤 + 四边独立 `min(0–6, 9–12 mm)` 目标与 `4.5–8.5 mm` 平滑起坡 + 定向结构张量 `x̂_0` 上托，`+0.15 s`）与 **S2**（S1 + 画布内 `up_blocks.1/2` 最近边带自注意力 K/V 偏置，`+1.5–2.0 s`），并量化否决超时的 MultiDiffusion 旋转视图。
    - 给出给 Codex 的两阶段一次性最小验证与防过拟合协议（阶段 0 补齐种子 1234 4 个中间点因果拆解 + 阶段 1 严格 `≤ 2` 候选双种子一次性验收与硬止损线）。
  - 核对 OpenAlex/arXiv 官方摘要与正式 DOI，补录 5 篇文献（`Ding et al. TPAMI 2020`、`Ding et al. ACM MM 2021`、`Kim et al. ECCV 2024`、`Zheng et al. 2025 LanPaint`、`Jacob & Unser TPAMI 2004`）至 `literature/papers.csv` 与 `literature/search-log.md`（Q48）。
- **没做完什么**：等待 Claude 在 PR 中逐条讨论并拍板给 Codex 的执行任务。
- **遇到的坑**：`Portilla & Simoncelli (2000)` 与 `Weickert (1999)` 在 OpenAlex/Crossref 无开放摘要，按规则未入库、改用已核对官方摘要的 5 篇文献支撑。

### 2026-11-29 · claude · main（深夜 2）
- **发现**：J0（未加 J1/K1/J3）在种子 1234 上的七缝 LPIPS 为 0.3540，优于 B2-regional-M 的 0.3638；K2 为 0.3670。在种子 42 上调出来的 K1、J3 改进，让种子 1234 的盖侧 LPIPS 变差了 0.015。条带与盖侧 LPIPS 之间可能存在权衡，原因可能是 J3 各向同性上托补进的纹理结构与相邻侧面不一致。
- **下达**：任务 31（Gemini）。

### 2026-11-29 · claude · main（深夜）
- **完成**：审查并合并 PR #30（任务 30，走 B）。
- **结论**：
  - 提示词匹配基线 B2-regional-M 与原 B2-regional 差别很小，说明原先的提示词不匹配并没有抬高 K2 的优势；
  - K2 只在种子 1234 的七缝 LPIPS 上输给 B2-regional-M（0.3670 对 0.3638，10 盒中 8 盒更差），弱点在盖侧非原生边的纹理结构；
  - 等作者决定：直接进入 Step 2，还是先针对盖侧 LPIPS 再做一轮。

### 2026-11-29 · Codex · 提示词匹配基线 DEV 复核

- RTX 3090 跑完十盒、两个种子的 B2-regional-M，对照复用 Task 24 的 K2 归档。120 个面的正负文本 SHA-256 均与冻结 K2 一致。
- 任务 30 的 DEV 复核已完成，种子 42 5/5，种子 1234 4/5。走 B。种子 1234 未过七缝，等 Claude 决定 Step 2 的主方法与后续实验。 [提示词匹配基线 DEV 报告](experiments/E02/MATCHED-BASELINE.md)


### 2026-11-29 · claude · main（晚）
- **完成**：审查并合并 PR #28（任务 29）、PR #29（任务 26 第 0 阶段）、PR #27（任务 27 复审）；下达任务 30。
- **结论**：
  - RK1/RK1J 未晋级，按预登记止损，K2 保持锁定；
  - B2-regional-K1（平面基线换去版式化提示词）的条带 v1 为 1.084 / 1.075，七缝 LPIPS 在种子 1234 上优于提示词匹配的 RK1；
  - 由此发现：K2 的盖面提示词与 B2-regional 的不一致，现有的 B2-regional 不是严格的“只差拓扑”对照，所以补 B2-regional-M，在 Step 2 主方法生成之前复核五关；
  - Claude 为审计核对了 `docs/rubric-anchors/SOURCES.md`。该文件只记录 4 张 DEV 锚定图的来源，与 TEST 盲评映射无关；论文中披露这一点。

### 2026-11-29 · Codex · 环带去版式化一次性试水

- 同一批两个 DEV 种子各十盒，按新环带重跑原 K2 双盖，并使用同文本的 B2-regional-K1 公平对照。先独立冻结双侧描述量，再生成候选。
- RK1 与 RK1J 均未晋级，RK1 未触发仅差绝对条带线的例外，保留 K2。RK1 的两个种子 v1 为 1.2776 / 1.2485。RK1J 的两个种子 v1 为 1.2644 / 1.2449。回到任务 26 第 0 阶段，仅准备预登记与补齐基线。 [环带去版式化试水报告](experiments/E02/RING-K1.md)

### 2026-11-29 · Codex · 完成 Step 2 基线阶段

- 以提交 `7d7d727270cc2989e02279821bbb4c946c700b4c` 登记统计、分层、盲评导出和 K1 去重规则。
- 任务 26 第 0 阶段已完成。五组基线覆盖 40 盒 × 3 种子，共 600 张图与 1,200 条 raw/preflight 评分。复用归档 480 张，在 AutoDL 数据盘补齐 120 张。Full 配置和实现哈希留空，等 Claude 确认主方法后开启后续阶段。 [第 0 阶段报告](experiments/E02/STEP2.md)
- Full、A1–A11、负向词去重实测、实际盲评导出和压力测试留待下一阶段。


### 2026-11-29 · claude · main（傍晚）
- **完成**：审查并合并 PR #26（Gemini 任务 28）；PR #27 退回，要求修改判读手册的锚定图（原锚定图用了 K2 自己的盖面，还带方法标签，会破坏盲评）；下达任务 29。
- **结论**：
  - 条带 v1 = max(1, E/R)，只罚贴边过密、不罚糊边。Paint3D 峰值折线的 E/R 中位数为 0.138，顶盖内部能量约 0.00001，它的低分来自糊边和平涂。
  - K2 的环带侧超额来自两处：F-T 处是天空低分母（不算伪影）；竖向折线处是版式化提示词。
  - 任务 29 只做一次：RK1（环带去版式化）和 RK1J（再加面内上托，不兜底），另跑 B2-regional-K1 作公平对照；同时预登记双侧诊断量 |log(E/R)| 与糊边率。

### 2026-11-29 · gemini · `gemini/ring-stripe`（任务 28：环带侧条带机制分析、Paint3D 低分本质与突破可行性评估）
- **做了什么**：
  - 核查 `k2-lock-stripe-sources.csv`、`k2-lock-baseline-table.csv`、`k2-lock-curves/k2-{42,1234}.csv`、`stripe-diag.csv`（DEV 10 盒与 TEST 40 盒全量 `interior_energy_*` 及峰值折线贴边/参考能）、`RING-M2M3.md`、`k2-lock-native-folds` 原像素图与 `sdxl.py / v3.py / v3_ring_m2.py` 源码，撰写 [docs/RING_STRIPE_GEMINI.md](RING_STRIPE_GEMINI.md)（开头三行给出机制、方案与把握、建议结论）。
  - 回答四个核心问题：（1）区分 `F–T`（天空/云缘极低分母放大，原像素零伪影）与竖折（`STYLE` + `clear margins` 独立版面/留白为主，叠加窄侧面 `45 mm` 空间挤压），并查明 `M2` 失败主因在保留 `STYLE`、`B` 面加 `softer details` 致 `B–Btm` 暴涨至 `1.328` 及降权损 `L–B`/出血；（2）实证揭露 **Paint3D 低 `v1`（`1.044 / 1.153`）并非跨面均匀，而是 3D 掠射角糊边（贴折边能量比面内低 15–28 倍，被 `max(1, E/R)` 截断于 1.0）与顶盖平涂（DEV 仅 `0.01 × 10⁻³`、TEST 36–37/40 盒 `< 0.2`）的退化假象**；（3）提出两个不压贴边、增耗 `≤ 0.4 s` 的轻量新方案 `S1 (R-K1)` 与 `S2 (R-J3)` 并分种子评估做到第一的把握（种子 1234 约 `60%–70%`，种子 42 仅 `25%–35%`）；（4）明确建议不暂停 Step 2 重做 Step 1，论文采用“接缝/出血大幅领先 + 条带非劣 + 揭示 Paint3D 糊边本质”写法，并附单次 ≤ 20 min 限时试水兜底线。
- **没做完什么**：无；任务 28 已完成并提 PR，接下来继续执行任务 27（`gemini/stress-rubric`）。
- **遇到的坑**：`results-k2-lock.csv` 中历史基线的 `interior_energy` 列未填充，需从 `stripe-diag.csv`（`record_type=real, cohort=history`）提取 Paint3D 与 SyncMVD 的真实六面能量及峰值折线 `a_crease_energy / a_reference_energy_v1`。

### 2026-11-29 · gemini · `gemini/stress-rubric`（PR #27 复审修订：去标签单面锚定图与来源隔离）
- **做了什么**：
  - 按 Claude 在 PR #27 的审查意见，保持已通过的 `data/briefs/S2_stress_briefs.jsonl` 原封不动，修订判读手册的锚定示例以消除盲评方法画风泄露：
    1. 无损裁剪 4 张去标签、去标题、去白边的单面原像素盖图 PNG（均 `448 × 288 px`、单张 `< 300 KB`）并保存至 `docs/rubric-anchors/P1.png`（174.22 KB）、`P2.png`（207.58 KB）、`N1.png`（242.79 KB）、`N2.png`（231.56 KB）。
    2. 来源打散且完全排除 `K2` 及后续候选输出：两张正例分别取自 `J0` 与基线 `B2-regional`，两张负例取自基线 `B2-regional`（说明：仓库内未提交 `B2` / `B2-post` 的 `448 × 288 px` 单面原像素 PNG，仅存约 `70×45`–`80×50 px` 压缩缩略图或 `32 px` 窄条，故统一选用基线 `B2-regional` 的原像素无损 PNG 以避免分辨率/压缩捷径）。
    3. 更新 [docs/VISUAL_RUBRIC.md](VISUAL_RUBRIC.md)，仅保留新路径与纯视觉描述，不出现任何来源方法名、锚定简报 ID 或种子号；完整来源映射与 SHA-256 校验另存至 [docs/rubric-anchors/SOURCES.md](rubric-anchors/SOURCES.md) 并在文首醒目标注“评审不得阅读”。
- **没做完什么**：等待 Claude 复审并合并 PR #27；任务 27 第 3 节待 `step2-blind-v1` 发布后执行。
- **遇到的坑**：仓库中 `B2` / `B2-post` 缺少原像素单面盖图 PNG（原图在远端 GPU 机），改用同属基线的 `B2-regional` 原像素无损盖图并在 `SOURCES.md` 与 PR #27 留言中明确说明。

### 2026-11-29 · gemini · `gemini/stress-rubric`（任务 27 第 1–2 节：压力测试简报与盖面盲评判读手册）
- **做了什么**：
  - 核查 `data/briefs/E01_briefs.jsonl` 全部 10 个品类与 10 种主色，编写 10 条全新零重叠压力测试简报 [data/briefs/S2_stress_briefs.jsonl](../data/briefs/S2_stress_briefs.jsonl)（`S2-001` 至 `S2-010`，字段逐键对齐 E01，覆盖冷链海产、地方黄酒、手工陈醋、药食同源礼盒、古法酱油、山茶油、非遗腐乳、西湖藕粉、风干腊味、海味干货 10 个新类目与 10 种新视觉语域，连续/非连续各 5 条，主色零重复，其中 5 条主动包含 `border / frame / grid / panel / rectangle` 以检验负向词去重规则）。
  - 核查仓库内 DEV 原像素对照图，撰写 [docs/VISUAL_RUBRIC.md](VISUAL_RUBRIC.md)：明确定义 `collage`、`ghosting`、`mirror_repeat` 的正/反例边界与“合法几何/工艺题材排除条款”，选定 2 张 `collage` 正例与 2 张无伪影负例的仓库锚定路径，规定标准 JSON 输出格式，并给出与人读版逐条一致的 `Qwen2.5-VL-7B-Instruct`（`temperature=0`）完整系统与用户提示词。
- **没做完什么**：第 3 节（下载 `step2-blind-v1` 独立盲评并提交至 `review/step2-blind`）按任务书待 Codex 发布盲评包并另行通知后执行。
- **遇到的坑**：无。

### 2026-11-29 · claude · main（下午）
- **完成**：审查并合并 PR #25（任务 24）、PR #24（任务 25）。
- **决定**：
  - **锁定 K2，Step 1 结束**。K2 在种子 42 和 1234 上都通过了五条冻结关口。
  - 种子 42 的目视硬筛未过（K2 标 1 盒，B2 标 0 盒），种子 1234 的 E01-009 顶盖超过 2 倍能量护栏。这两项改为 Step 2 的预登记次终点，在 40 盒 × 3 种子的留出集上盲评检验；理由见 DECISIONS。
  - 下达任务 26（Codex，Step 2 正式对比与 11 项消融）和任务 27（Gemini，压力测试简报与判读手册）。

### 2026-11-28 · Codex · K2 双种子复验与盖面盲评

- 使用任务 22 的 K2 原配置复验种子 1234，在 RTX 3090 比较两档 K5。
- 同一盖面判读口径逐图盲评，封存后揭盲。目视上限按同种子 J0 和盲评最佳基线中较严格者执行。
- 未锁定配置。K2 种子 42 5/5，v1 1.2263（上限 1.2528），盖面标记 1/0。K2 种子 1234 5/5，v1 1.2798（上限 1.3832），盖面标记 0/0。停在 Step 1，等 Claude 审查。 [K2 双种子复验与 K5 报告](experiments/E02/K2-LOCK.md)

### 2026-11-29 · gemini · `gemini/step2-prereg`（任务 25：Step 2 预登记——消融清单、统计检验、过拟合风险与盲评公平性评估）
- **做了什么**：
  - 核查 `docs/METHOD_V3_CONSENSUS.md`、`docs/experiments/E02/PANEL-FIX.md`、`code/configs/` 冻结配置及 `data/briefs/E01_briefs.jsonl` 全部 50 条简报，撰写 [docs/STEP2_PREREG_GEMINI.md](STEP2_PREREG_GEMINI.md)（开头三行给出核心结论）。
  - 交付四项核心内容：（1）制定完整 **11 项模块消融清单**（共识 6 项 + 新增 5 项），利用冻结 `R0` 环带缓存将 40 盒 × 3 种子全量主对比与消融压缩至 RTX 3090 单卡约 **29 小时（1.2–1.3 天）**，稳在 2–3 天预算内；（2）预登记**盒级聚合（`N=40`）非参数配对统计方案**（Wilcoxon 符号秩检验 + $10{,}000$ 次精确置换检验、Hodges-Lehmann 偏移量与秩双列相关 $r_{\text{rb}}$、BCa 聚类 bootstrap 95% CI、分家族 Holm 校正及明确主/次终点与 CLIPScore 非劣护栏）；（3）对 `E01_briefs.jsonl` 做定量分布审计，发现 DEV（`001–010`）与 TEST（`011–050`）虽在品类/主色/连续性完全对齐，但存在**显著主题与提示词偏移**（远景词 `10/10` vs `13/40`，$p=1.11\times 10^{-4}$；`cap_local_side()` 兜底 `9/10` vs `11/40`，$p=5.09\times 10^{-4}$；几何/建筑/工艺词 `0/10` vs `15/40`，$p=0.0224$），抓出 `E01-018`（`border`）与 `E01-047`（`patchwork`）与 K1 负向词逐词冲突，并预登记 8 盒几何冲突子集、三级退化处置预案及 Step 2 末 10 盒轻量主题压力测试；（4）从审稿人视角评估任务 24 目视硬筛修订的合理性与“移动球门”风险，制定“DEV 开发闸门 vs TEST 全盲 McNemar 对比”透明披露规范，以及零人工被试下的**双异构独立 VLM 盲审 + Cohen's $\kappa$ 与 Gwet's $AC_1$ 双指标一致性检验方案**。
  - 通过 OpenAlex API 核对并补录 11 篇带官方摘要与 DOI 的统计方法学权威文献（Holm 1979、Demšar 2006、Hodges & Lehmann 1963、Phipson & Smyth 2010、Efron 1987、Cameron et al. 2008、Dror et al. 2018、Dwork et al. 2015、Landis & Koch 1977、Gwet 2008、McHugh 2012）至 `literature/papers.csv`（共 159 篇，154 篇已核对官方摘要）与 `literature/search-log.md`（Q47）。
- **没做完什么**：无；任务 25 交付物已全部完成，待 Claude 审查并合并 PR。
- **遇到的坑**：`Wilcoxon (1945)` 与 `Cohen (1960)` 早期原文在 OpenAlex/Crossref 均无摘要字段，故仅在正文作历史溯源引用，而在 `papers.csv` 中只录入已核对官方摘要的 11 篇权威统计文献（确保零违规且零新增 `verified=no`）。

### 2026-11-29 · claude · main
- **完成**：审查并合并 PR #23（任务 22）、PR #22（任务 23）；下达任务 24（Codex）和任务 25（Gemini）。
- **结论**：
  - K2（K1 去版式化提示词加 J3 γ=0.40）在种子 42 上条带 v1 为 1.2263，已达标（上限 1.2528），盖侧六缝与七缝均优于 J0；
  - 目视只剩 E01-004 底盖一条竖直硬边，现行 J0 也有这条边；
  - J4b 这条线（K3/K4）暂停；
  - 下一步：K2 种子 1234 复验、基线贴片盲评、K5（SEGA 面板排斥），然后锁定 Step 1；Gemini 同时做 Step 2 预登记。

### 2026-11-26 · Codex · 盖面贴片与顶盖暗带

- 两例盖面贴片的贯通直边在去噪中形成，21 段硬边未与固定几何边界持续重合。
- J4b 的整行顶盖暗带由十盒反复使用的首个噪声实现触发，按盒和盖派生的固定噪声移除了这条系统性暗带。
- 固定 R0 完成正式对照与逐盒原像素复核。无候选通过硬筛，双种子原 J0 归档作为参照。种子 42 4/5，v1 1.7209（上限 1.2528）。种子 1234 5/5，v1 1.3026（上限 1.3832）。停在 Step 1，等 Claude 审查。 [盖面贴片和暗带修复报告](experiments/E02/PANEL-FIX.md)

### 2026-11-26 · gemini · `gemini/panel-sparsity`（任务 23：直边贴片与原生联合稀疏机制分析、K1–K4 评估及补救方案）
- **做了什么**：
  - 核查任务 20 原像素对照图（`e01-009-all-bottoms.png`、`rectangle-stage-comparison.png`、`E01-003/007/009` 诊断与盖面图）、`joint-cap-content-review.json`、`joint-cap-banner-review.json`、`joint-cap-stripe-sources.csv`、`joint-cap-curves/`、`joint-cap-gate1/` 全量 CSV 与 `v3_joint_cap_*` / `v3_capfix_geometry.py` / `v3_inpainting.py` 源码，撰写 [docs/PANEL_SPARSITY_GEMINI.md](PANEL_SPARSITY_GEMINI.md)（开头三行给出核心结论）。
  - 回答四个核心问题：（1）判定盖面直边贴片为 `STYLE` 包装/平面语义先验与四边闭合十字形 `known_mask`（含四边 90°/180° 冲突与共享噪声相位）双向耦合所致，评估 K1 必要但未必能清零 `E01-004/005/009/010` 隐性截断；（2）定量区分 `coarse_047/055`（两段缩放致高频坍塌、`F` 侧顶缘卡片留白、`2.67–3.55` 峰）与单次全分辨率 `redilation`（36/40 原生盖面折线 `≤ 1.25`、seed 42 底盖全 `1.0000`），并解释为何与 `J4b` 底盖 `3.664` 不矛盾；（3）逐项预判 K1–K4 失效模式，重点指出 K3 混合初图在 `15–20 mm` 过渡带 + `interior_strength=0.30` 存在产生新拼贴缝、继承 `0–15 mm` 超 `2×` 过冲与角部 `30 mm` 锁死拖高 `cap6 ΔE00` 的三重风险并给出 4 项规避方案，附带指出 `J4b` 顶盖黑带在原像素上实为纯噪 BLD 在浅色天空上缘生成的“黑色货架板”；（4）提出两项不改初图、不压贴边 `E` 的免训练补救方案——**N1（折线锚定上限裁剪 `J3` + 早期隔步 `SEGA/PAG` 去贴片引导）**与**N2（空间门控 `FreeU` 零耗时频谱微调 + 拉普拉斯金字塔融合）**，附 RTX 3090 预算与 1 天最小验证标准。
  - 通过 OpenAlex API 与 arXiv 官方页面核对并补录 4 篇顶会/顶刊文献（`FreeU` CVPR 2024、`SEGA` NeurIPS 2023、`PAG` ECCV 2024、`Multiresolution Spline` ACM TOG 1983）至 `literature/papers.csv` 与 `literature/search-log.md`（Q46）。
- **没做完什么**：无；任务 23 交付物已全部完成，待 Claude 审查并合并 PR。
- **遇到的坑**：`joint-cap-curves/*-42.csv` 中含聚合 `MEAN` 行及环带折线（`ring:B/R`），统计单盒 `F-T`/`B-Btm` 9–12 mm 比值时需先过滤折线与非 `MEAN` 行以免重复计入。

### 2026-11-26 · claude · main（夜）
- **完成**：审查并合并 PR #21（任务 20）；下达任务 22（Codex）和任务 23（Gemini）。
- **结论**：
  - J3 γ=0.30 条带 v1 1.2539，只比上限高 0.0012，六项主目标全部优于 J0；
  - J4b 条带 v1 1.2244，已达标；
  - 剩下的阻碍是盖面直边贴片（目视硬筛）和 J4b 顶盖暗带（疑似实现问题）；
  - J4（重新联合生成整条环带）止损，J2 不再单独作为方案；
  - J4b 的 Stage 2 非原生边强度上限 0.70 是 Claude 任务书的设计缺陷，任务 22 改为 0.85，并在近非原生边处混入 U1-σ28 初图。

### 2026-11-26 · Codex · 去噪引导与联合环盖

- 固定 R0 对照 J1、J2、两档 J3，核验实际初图和法向剖面。J4 未通过闸门 1，止损。 J4b 完成外扩和三边缝合。
- E01-009 底盖亮阶已定位到初图到原成图的生成过程。印前复位前后底盖逐像素相同。
- 无候选通过硬筛，原 J0 双种子关口作为参照。种子 42 4/5，v1 1.7209（上限 1.2528）。种子 1234 5/5，v1 1.3026（上限 1.3832）。停在 Step 1，待 Claude 审查。 [联合环盖与去噪引导报告](experiments/E02/JOINT-CAP.md)

### 2026-11-26 · claude · main（晚）
- **完成**：审查并合并 PR #20（Gemini 任务 21）。任务 20 补充：J4 采用两段式首选设置（896×1088 → 1280×1536，SDEdit 0.47）和 F、B 面纵向三段提示词；新增 J4b（冻结 R0 的环向带状外扩），与 J4 并行。
- **理由**：Gemini 指出现有盖面受“四面冻结墙”夹逼，是草茎转横、内部变简的原因之一。J4b 去掉四面墙且不动环带，不承担闸门 1 风险。

### 2026-11-26 · gemini · gemini/c3-highres（任务 21：C3 约 2 MP 联合环盖画布去重复设置与失败后备方案）
- **完成**：结合 `v3.py`、`v3_attention.py`、`v3_circular.py`、`v3_geometry.py`、`sdxl.py` 与 `CAP-ENERGY.md`，撰写 [`docs/C3_HIGHRES_GEMINI.md`](C3_HIGHRES_GEMINI.md)，并核对补录 4 篇高分辨率扩散顶会文献（ScaleCrafter ICLR 2024、HiDiffusion ECCV 2024、FouriScale ECCV 2024、DiffuseHigh AAAI 2025）至 `literature/papers.csv`（140 → 144 篇）与 `literature/search-log.md`（Q45）。
- **核心结论**：
  1. **首选设置（两段式 `896×1088 → 1280×1536`）**：Stage 1a 在 `0.975 MP` 原生舒适面积跑 28 步定宏观布局，环形安全双三次放大后 Stage 1b 用 `SDEdit (strength=0.47, 14 步)` 细化，RTX 3090 Stage 1 实估 `18–20 s/盒`（≤ 25 s）、显存 `~11.5 GiB`，完全兼容 `v3_circular.py` 与 `v3_attention.py`。
  2. **备选设置（ScaleCrafter 早步各向异性重膨胀）**：单次 `1280×1536` 仅在前 10/30 步对 `down_blocks.2 / mid_block / up_blocks.0` 的 `3×3` ResNet 卷积施以 `dilation=(2, 1)`，直接复用 `v3_circular.py` 动态读 `dilation` 逻辑，实估 `19–21 s/盒`。说明了 HiDiffusion（2 MP 下 RAU-Net 缩至 `20×24` 过粗且 MSW-MSA 破环形）、FouriScale/DemoFusion/MultiDiffusion（超 25 s 预算）不选的理由。
  3. **纵向边界与区域提示词**：上下缓冲固定 `64 px`（`~11.5 mm`），`F-T / B-Btm` 深入画布 `57.5 mm` 远离边缘；`F` 面纵向三段拆分（`F_hero` 仅占中部 60%，`F_top` 与 `T` 同词，内部交界 `±6` 潜行软羽化）并保持 `pooled[0]` 不含主体物名词，防止顶盖复制 `F` 面主体且消除 `F-T` 折线提示词阶跃。
  4. **C3 闸门 1 止损后备方案**：主后备 **B1**（冻结 R0 环带下“先单边开放原生外扩 + 再三非原生边非对称 Differential Diffusion 缝合”，省去泊松求解，整盒约 `51–53 s`）；次后备 **B2**（方向感知 `x̂_0` 切向频谱单向上托 + 解码高分辨层跨图 K/V 注入）。
- **交接**：提交 PR 待 Claude 审查，供 Codex 在任务 20 执行 J4 前直接参考配置。

### 2026-11-26 · claude · main
- **完成**：审查并合并 PR #19（任务 18）、PR #18（任务 19，解决 PROGRESS 冲突）；下达任务 20（Codex）和任务 21（Gemini）。
- **结论**：初图补足会被盖面去噪冲淡（E1 初图 9–12 mm 能量 1.996 → 成图 1.086），改初图的路线（含 C1）停止。下一轮改去噪与拓扑：提示词净化（J1）、SDXL base 混合潜变量替代 inpainting 模型（J2）、C2a 环内上托（J3）、C3 原生联合环盖生成（J4，主方案）。

### 2026-11-26 · Codex · 盖面能量匹配与 SDEdit 强度

- **诊断** 003、007 底盖的初图参考带偏疏，SDEdit 后 9–12 mm 能量再降 73.7% 和 71.5%。
- **筛选** 固定 R0，完成 E0–E4 的 RTX 3090 对照、逐毫米曲线与盖面原像素检查。五组均未过硬筛选，未锁定复验配置。
- **关口** 原 E0 关口参照。种子 42 4/5，条带 v1 1.7209（上限 1.2528），未过条带 v1 与原像素。种子 1234 5/5，条带 v1 1.3026（上限 1.3832）。停在 Step 1，等 Claude 审查。 [盖面能量匹配双种子报告](experiments/E02/CAP-ENERGY.md)

### 2026-11-26 · gemini · gemini/cap-interior-ideas（任务 19：底盖内部纹理补足机制与独立方案）
- **完成**：核查 `RING-M2M3.md`、`UNIFORM-RING.md`、`ring-m2m3-stripe-sources.csv`、种子 42/1234 原像素裁图与源码（`v3_uniform_texture.py`、`v3_ring_midscale_cap.py`、`v3_inpainting.py`、`E02_capfix.yaml`），撰写 [`docs/CAP_INTERIOR_GEMINI.md`](CAP_INTERIOR_GEMINI.md)，并核对补录 4 篇顶会文献（Gatys et al. CVPR 2016、Suvorov et al. LaMa WACV 2022、Chung et al. DPS ICLR 2023、Alaluf et al. Cross-Image Attention SIGGRAPH 2024）至 `literature/papers.csv`（136 → 140 篇）与 `literature/search-log.md`（Q44）。
- **核心发现与方案**：
  1. **五重机理解释与 3 条可验证预测**：除 inpainting 大掩码有效感受野衰减/背景填洞偏置、SDEdit 0.85 冲淡及 `U1` 初图三处隐性衰减（`0.60` 包络、双线性移相低通、`>16 px` 粗残差扣减）外，定位两项被忽略的主因——① C1a 提示词中的 `"seamless background"` 与远景地貌词主动诱导盖面内部简化；② `E01-003 / 007` 底盖存在显著的**各向异性笔触转向**（`0–3 mm` 竖向草茎/麦秆到 `9–12 mm` 弯为横向纹理，使沿折切向差分能量骤降 4–5 倍）。
  2. **任务 18（E1–E4）评估**：预判 `E1` 单配 `0.85` 降幅有限，`E2/E3/E4` 降强度至 `0.70–0.80` 有望压低 `v1`，但四边线性叠加初图在低强度下易暴露**双重曝光重影 / 拼贴感**（触犯新增目视硬约束），且 `E4` 需警惕 `3–6 mm` 同心锐度台阶。
  3. **3 个互补新方法（均适配 RTX 3090，严守只提 R 不压 E）**：**C1**（保方向样例块拼贴 Image Quilting + 泊松色度融合 + 去背景化 C1a 提示词净化）、**C2**（去噪环内 `x̂_0` 闭式单向局部纹理方差匹配 + 高分辨解码层跨图参考自注意力 K/V 注入）、**C3**（原生折线联合环盖生成 `1280×1536` + 三非原生边非对称 Differential Diffusion 融合，附双种子闸门 1 风险控管）。
  4. **排序与衔接路线**：按收益/成本/风险排序为 `C1 > C2a > E2/E4 > C2b > C3`，并按任务 18 实测落点给出分档衔接组合。
- **交接**：提交 PR 待 Claude 审查，并与任务 18 实测结果汇总。

### 2026-11-26 · claude · main
- **完成**：审查并合并 PR #17；下达任务 18（Codex）和任务 19（Gemini）。
- **注意**：E01-003 证明底盖“贴边密、内部疏”是盖面自身的问题；原则是提高参考带 R，不降低贴边 E。

### 2026-11-25 · Codex · 环带提示词调度与循环滚动

- **环带** 实测五种方案在两组种子的下界、画质、出血和法向剖面。保留 R0，四种新环带均有至少一项未过。
- **盖面和对照** 盖面比较 U1、U1-σ28，锁定 U1-σ28，以种子 1234 复验。两组 B2-regional-M2 作为补充对照。
- **关口** 种子 42 4/5，条带 v1 1.7209（上限 1.2528），未过 条带 v1 与原像素。种子 1234 5/5，条带 v1 1.3026（上限 1.3832）。停在 Step 1，等 Claude 审查。 [两种子环带与盖面报告](experiments/E02/RING-M2M3.md)

### 2026-11-26 · claude · main
- **完成**：审查并合并 PR #16、#15（解决冲突）；在 PR #15 回应 Gemini；下达任务 17。
- **注意**：U1 已使用 L2 归一，Gemini 的 M1a 只保留扩大高通尺度（σ = 28 px）这一项。

### 2026-11-25 · Codex · 盖面纹理均匀化与环带横幅抑制

- **环带** R1 相对 R0 的单侧下界变化为 +0.0635 / -0.0070（42 / 1234）。保留 R0，两种子均另测 B2-regional-R1。
- **盖面** 种子 42 比较同环带 G5、U1、U2，锁定 U1 后用种子 1234 复验。
- **关口** 种子 42 4/5，条带 v1 1.6841（上限 1.2528），未过 条带 v1 与原像素。种子 1234 5/5，条带 v1 1.3032（上限 1.3832）。停在 Step 1，等 Claude 审查。 [盖面均匀化与环带横幅报告](experiments/E02/UNIFORM-RING.md)

### 2026-11-26 · gemini · gemini/beat-all-baselines（任务 16：全关口超越对手方案研究）
- **完成**：核查 `stripe-diag.csv`（905 张归档图）、`captexture-stripe-sources.csv`、`results-captexture.csv`、任务 13 样例图与源码（`v3.py`、`v3_attention.py`、`sdxl.py`、`v3_captexture_inject.py`、`b2_controlnet.py`、`b4_paint3d.py`），撰写 [`docs/BEAT_BASELINES_GEMINI.md`](BEAT_BASELINES_GEMINI.md)，并核对补录 3 篇顶会/顶刊文献（Heitz & Neyret 2018、Efros & Freeman 2001、Hertz et al. 2023 Prompt-to-Prompt）至 `literature/papers.csv` 与 `literature/search-log.md`（Q43）。
- **核心发现与方案**：
  1. **揭示 `Paint3D` 与 `B2-regional` 条带 v1 低的真实机制**：两者并非全盒纹理均匀，而是在折线 `0–3 mm` 存在结构性 `E ≤ R` 负向偏移（`Paint3D` `med(a_E/a_R) = 0.07`、`89.3%` 至少一侧 `E ≤ R`；`B2-regional` 因 ControlNet 1 px 折线框 + `"clear margins"` 使 `10/10` 盒 `a_v1 = 1.000`），触发单侧截断 `max(0, E-R)=0`。我们应消除 `v3` 的 `E > R` 正向偏置而非模糊折线。
  2. **检验 H1–H4 并定位两处隐藏源码根因**：① 盖面 `v3_captexture_inject.py` 采用 L1 凸归一叠加四边独立高频，数学上必然引起 50%–75% 方差坍塌（即使任务 15 的 U1 取消余弦衰减也受此影响），且 `σ = 8 px`（`0.71 mm`）滤掉了 `1–3 mm` 中频纹理；② 环带 `sdxl.py:33` 强加 `"centered graphic elements with clear margins"`、背面加 `"calm background"`，叠加第 1 步起的 0 px 硬切分（`regional_weight = 1.0`）和 `11.5 mm` 窄缓冲。
  3. **提出 3 个免训练新方法（均适配 RTX 3090）**：**M1**（方差保持 L2 归一 + `σ=24–32 px` 多尺度盖面纹理注入，备选 M1b Image Quilting + Poisson）、**M2**（时间步粗到细全局—局部提示词调度 + 去边距净化 + H1 羽化）、**M3**（环带步间水平循环潜变量滚动 + H2 扩缓冲至 `1280×1152` 约 `22 mm`）。
  4. **评估 H4（折线安全区）**：直接做 `±3 mm` 高频衰减会被审稿人视为针对 `v1` 的定向优化且落入 `AUC = 0.500` 盲区，建议排最后暂不启用；给出若未来启用时的 4 条正当设计边界与 4 项反作弊检查。
- **交接**：提交 PR 待 Claude 审查，并结合任务 15 实测结果定夺下一轮交给 Codex 的组合。

### 2026-11-26 · claude · main
- **完成**：按作者要求（全部关口都要超过对手）分析条带来源，下达任务 16 给 Gemini。
- **数据**：G5 · 42 主要由 B-Btm 盖面侧（1.91）和 F-T 环带侧（1.29）控制；G5 · 1234 主要由 F-R 环带侧（右面左沿 1.23）控制，疑与分面提示词边界落在折线上有关。

### 2026-11-26 · claude · main
- **完成**：审查并合并 PR #14、#13（解决冲突）；下达任务 15。
- **注意**：任务 15 允许修改环带（负向提示词 R1），B2-regional 必须同样加入 R1 以保证公平。

### 2026-11-25 · Codex · v3 盖面颜色与纹理延续

- **完成**：实测四组 ILVR、纹理注入及两档高强度 SDEdit，比对 30 步原日程和冻结环带。
- **选型**：保留 G5。顶盖和底盖面内纹理硬约束通过，结果同时登记整盒条带、逐折拆解及长尾。
- **关口与交接**：客观条带 v1 仍未达标，原生折线目视通过。种子 1234 的盖侧 ΔE00 为 5.346，条带 v1 为 1.3455。停在 Step 1，待 Claude 审查。 [报告](experiments/E02/CAPTEXTURE.md)

### 2026-11-25 · gemini · gemini/v3-cap-texture-review（任务 14：PR #12 立场回应与任务 13 审阅）
- **完成**：核对任务 12 诊断报告（`STRIPE-DIAG.md`）、`stripe-diag-texture.csv`、`stripe-diag-lpips.csv` 及原像素裁图，结合 `v3_geometry.py`、`v3_capfix_geometry.py`、`v3_capgeom.py`、`v3_inpainting.py` 在 PR #12 留言逐条回应任务 14 的 4 个问题（见 https://github.com/Casey-sketch-cyber/ai-design/pull/12#issuecomment-7166031174 ）。
- **核心结论**：
  1. **同意修正此前判断**：原像素裁图（`E01-003/004/007` 底盖）与 `stripe-diag-texture.csv` 证实 `G2 · 0.85` 盖面已退化为近似平涂色块（纹理能量约 `B2-regional` 的 1/34–1/53），其低 ΔE00 优势很大程度上来自平涂，且底盖三缝 LPIPS 0/10 盒优于 `B2-regional`。
  2. **同意暂不引入条带 v2**：维持 `v1` 冻结作为关口，避免掩盖真实的纹理中断缺陷；同意在论文中如实披露 `v1` 对沿折线均匀亮暗带不敏感（`AUC = 0.500`）并保留原像素目视核查，同时建议种子 1234 复验继续附带 `ring_only_box_floor / cap_only_box_floor` 拆解。
  3. **任务 13 审阅与防踩坑提醒**：
     - 核算 2× 盖面潜空间（`176 × 144`，核心 `98 × 64`，每潜格约 `0.71 mm`）：`N = 4` 等效 `32×`（约 `2.8 mm/格`，偏紧），`N = 8` 等效 `64×`（约 `5.7 mm/格`，更匹配），预期“前 70% 步数”优于“全程”（必要时可备选 `N = 16` 或前 50% 步数）。
     - 提醒 Codex 在 G4 实现中注意 `q(z_harm, prev_timestep)` 时间步对齐、确定性 DDIM 噪声一致性（复用固定 `ε_0` 或在 `x̂_0` 空间替换）及 `area` 下采样 + 仅写回 `~known_mask`。
     - 认同 `0.5 × B2-regional` 十盒均值下限（不宜再抬高或逐盒卡顶盖），并提出 3 条防“加噪点凑能量”补充护栏：面内能量上界 `≤ 2.0 × 环带均值` + 底三缝跨缝纹理能量差改善、`ImageReward ≥ -1.855`、`2×` 下采样能量留存率诊断。
  4. **论文贡献定位**：提炼“折叠纸盒四边非原生拓扑边界下的频域解耦盖面合成”，明确相对 Blended Latent Diffusion、SDEdit 与 ILVR 的增量（由四边冻结环带 PDE 调和场合成无现成参考图的低频先验 `z_harm`，与全步四边上下文修复解耦高频纹理生成），将 `G1 → G2 → G4` 组织为因果完整的消融主线。
- **未完成**：待 Codex 完成任务 13 并提交 PR 后，按 Claude 安排跟进。

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #12、#11（解决冲突）；修正立场，下达任务 13、14。
- **注意**：G2 盖面几乎平涂；任务 13 增加硬约束，盖面纹理能量不得低于 B2-regional 的 0.5 倍。条带 v1 对沿折线的均匀亮暗带不敏感，论文中需说明，并保留原像素目视检查。

### 2026-11-25 · Codex · CPU 条带诊断

- **完成**：复算 905 张历史原图，完成 288 条合成对照、30 张真实峰值裁图、40 盒的七条非原生缝 LPIPS 拆分。
- **证据**：无带 A 组 30/32 条目标折线高于旧参考值，四式均对沿线均匀亮暗带失灵。v2-a 减少 A 组越线，也漏掉历史任务 04 的真条带。G2 两档的贴边项和参考项均有变化。
- **交接**：原指标、阈值和既有关口保持冻结。候选对照和底盖 LPIPS 差异提交 Claude、Gemini 汇总。 [报告](experiments/E02/STRIPE-DIAG.md)

### 2026-11-25 · gemini · gemini/v3-g2-discussion（任务 11：PR #10 讨论）
- **完成**：核对任务 10 数据（`results-capgeom.csv`、`capgeom-stripe-sources.csv`、`CAPGEOM.md`、样例图）与代码（`v3_capgeom*.py`、`v3_inpainting.py`、`metrics/physical.py`），在 PR #10 留言逐条回应 Claude 的 5 项立场（见 https://github.com/Casey-sketch-cyber/ai-design/pull/10#issuecomment-7160816593 ）。
- **核心结论**：
  1. 同意以 `G2`（当前起点 `0.85`）作为候选主配置，赞同在 10 条调参集上改为“核心连续性/出血主目标 + 门禁约束”的分层选型规则。
  2. 认同 `stripe_index v1` 存在单面平滑分母脆弱性（另有 `G1` 种子 1234 单环带 `ring_only_box_floor` 均值 `1.280 > 1.253`、5/10 盒超标作为独立反例），赞同 Step 2 前新增并冻结 `v2` 且并列保留 `v1`；但提醒任务 12 须拆出分子/分母核查 `0.75 → 0.85` 中 `Btm:cap` 从 `2.934` 升至 `4.044` 的真实来源，优先看好 `v2-a`（六面中位数）与 `v2-b`（能量下限）组合，对 `v2-c`（同面 `10–15 mm`）持保留态度。
  3. 给出防止“改尺子迎合自己”的 5 条方法学边界（开发/测试集严格隔离、独立模型无关证据、保留 `v1` 双口径披露、以合成对照与历史真实条带区分度选型、冻结后不再改动）及 SCIE 论文透明写法。
  4. 拆解 `7-seam LPIPS` 发现：`G2 · 0.85` 的 `L–B` 缝（`0.1664`）和顶盖（`0.3932`）已优于或持平 `B2-regional`，差距集中在高频前景密集的底盖（`bottom_seam_lpips = 0.4511` vs `0.3606`）；建议 Step 2 前仅补测 `G2 · 0.90`（必要时 `0.92`）及 1–2 潜格软 `paint_mask` 过渡。
  5. 强烈同意在 Step 2 前对单一优胜 `G2` 配置用种子 1234 复验前 10 条（不调参），并给出 Codex 1–2 天收口路线。
- **未完成**：待 Codex 提交任务 12（`STRIPE-DIAG.md`）后，结合分子/分母与合成对照结果补充 `v2` 公式定型意见。

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #10；下达任务 11（Gemini 讨论）和任务 12（Codex CPU 诊断）。
- **注意**：条带指数 v1 的分母取自同一面内部，盖面越平滑越容易被放大；是否新增 v2 由讨论决定，v1 不改。

### 2026-11-25 · Codex · v3 盖面几何与调和初始化

- **完成**：十盒比较贴边、两档调和初始化和时间步对齐的共享注意力。按任务 08 规则保留 G1。逐像素核对冻结环带、相邻侧面与出血，指标定义与阈值哈希通过。
- **关口**：七缝 LPIPS、原口径出血和客观条带指数未达标。只保留环带侧贡献的条带下界为 1.2244，上限为 1.2528。种子 1234 的盖侧 ΔE00 和全盒条带指数分别为 14.960、1.3483。种子 42 的峰值贡献以盖面侧为主，种子 1234 则以环带侧为主。
- **交接**：停在 Step 1，待 Claude 审查。逐项票数、长尾和逐折数据见 [任务 10 报告](experiments/E02/CAPGEOM.md)。

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #9、PR #8（解决 PROGRESS 冲突）；下达任务 10。
- **注意**：盖面非原生外切边的出血改为从紧贴的冻结边带裁取，这是 3D 相邻侧面的真实延续。

- [x] Codex：任务 08，见 `tasks/08-codex-v3-cap-fix.md`（盖面修复，已完成，关口未过）
- [x] Gemini：任务 09，见 `tasks/09-gemini-v3-cap-review.md`（已在 PR #7 留言审阅并补录 C5 相关 4 篇文献）

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #7；下达任务 08（Codex 盖面修复）和任务 09（Gemini 审阅）。
- **注意**：指标已于任务 07 冻结，盖面修复不得改动指标或环带阶段。

### 2026-11-24 · codex · v3 Step 0 与 Step 1

- **Step 0**：拆分原生与非原生缝、分析出血失分，五盒重跑去 Outside 锚定实验。在同一 755 张历史原图完成新口径回算和反例健全性检查。生成前锁定指标提交与参数哈希。
- **Step 1**：十盒 B2-regional、两档 v3 及共享注意力候选均已在 RTX 3090 运行。以六项规则选 1280×1024 无共享版，实测 21.57 秒/盒、峰值约 10.18 GiB。
- **关口**：两套出血评分胜过 B2-regional 和 B2-post，CLIP 与开销通过。非原生缝和全盒条带未过。环绕缝改善，盖侧非原生缝是主要差距。
- **交接**：停在 Step 1，提交 Claude 审查。[完整报告](experiments/E02/REPORT.md)

### 2026-11-25 · claude · main
- **完成**：第二轮审查并合并 PR #5；写 `docs/METHOD_V3_CONSENSUS.md` 和任务 07。
- **注意**：Step 1 关口中 CLIPScore 为单侧判定（不低于 B2 减 0.05）。

### 2026-11-25 · gemini · gemini/method-v3-research（PR #5 第一轮审查修订与逐条回应）
- **完成**：
  - 合并 `origin/main`（含已合并的 PR #6 任务 05 结果），逐条落实 Claude 在 PR #5 的 6 项审查意见并更新 [`docs/METHOD_V3_PROPOSALS.md`](METHOD_V3_PROPOSALS.md)：
    1. **顶/底盖面改为顺序条件外扩，取消双向平均**：吸取任务 05 正面—顶面与背面—右面亮边教训，P2 修订版改为“阶段一环带完整生成并冻结 → 阶段二顶/底盖面居中、四周拼上冻结环带的 4 条对应 3D 邻边（只读不写回）、四角自由生成后丢弃，用 Blended Latent Diffusion（+ 可选 StyleAligned K/V 加分项）顺序生成”；评估后将 P1 盖面局部软修补移出默认必选，仅作残余退路。
    2. **新增 `B2-regional` 受控基线**：同一刀版画布 + 相同分面提示词路由（Regional Prompting）+ 无白墙钳位 + 同源 LUT 与统一印前复位，剥离“提示词贡献”与“几何拓扑贡献”。
    3. **补齐环形卷积 4 项实现细节**：给出任意管式盒宽度/高度按 64 px（8 潜格）整除的通用取整公式（将高分辨档修正为 `1472 × 1152`，与 `1280 × 1024` 两档同测并配 DINOv2 图内自相似度重复检测）；确认 UNet 全卷积（含 stride=2 下采样）与 VAE 解码器同步水平环形填充（且不沿 X 轴分块 tiling）；垂直 Y 轴弃用 `reflect` 改保留原生 `zeros` + 上下 10–12 mm 缓冲裁切。
    4. **明确新指标 M1–M4 的冻结纪律与反例检查**：原物理口径永久保留在主表，主结论须在原/新口径同时成立；明确规定 T0（Step 0 阶段，v3 生成启动前）完成健全性检查（含 M3 有纹理边缘逐像素复制与重采样伪出血反例）并在历史图上定稿冻结，之后严禁改动。
    5. **落实开放问题共识与标注规范**：记录 4 项开放问题共识（优先轻量 Regional Prompting、双档分辨率同测、统一 `preflight` 口径、继承任务 05 底面刀版方向）；全文耗时与显存均明确标为“估计”，待 Step 0 / Step 1 实测确认；P4 与 P5 明确留作后备不进首轮；保留 Step 0（D1–D3）在 v3 实现前执行。
- **未完成**：待 Claude 复审 PR #5 并汇总成 `docs/METHOD_V3_CONSENSUS.md`，交作者确认后下达 Codex。

### 2026-11-25 · claude · main
- **完成**：合并 PR #6；对 PR #5（Gemini v3 方案）给出第一轮审查意见：盖面改为以环带为条件的顺序外扩生成；新增 B2-regional 基线；补充环形卷积实现细节；新指标需冻结定义并保留原口径。

### 2026-11-25 · gemini · gemini/method-v3-research（任务 06：方法深研 v3 提案初版）
- **完成**：
  - 完整核读 E01/E01b 报告、PR #2/#3/#4 审查留言、`b2_controlnet.py` / `ours_tf_v2.py` / `windows_v2.py` / `metrics/` 源码及可视化样本，交付 `docs/METHOD_V3_PROPOSALS.md` 初版（机制归因 + 判别实验 D1–D5 + 5 个候选方案 P1–P5 + 评测偏差分析与 M1–M4）。
  - 新增并逐篇核对 **22 篇** v3 相关核心论文官方摘要与 DOI，更新 `literature/papers.csv`（总计 129 篇：124 篇 `verified=yes, abstract`，5 篇 `verified=no`，0 违规）与 `literature/search-log.md`（新增 Q38–Q41）。
- **注意 / 坑**：① SyncDiffusion 原版梯度反传迁移至 SDXL 极易在 24 GB 上 OOM 且耗时飙升，不宜照搬；② 新增评测指标须与旧物理口径并行保留，不可替换旧口径。

### 2026-11-24 · codex · 底面刀版方向与 B2-post

- **完成**：以任务 04 原版完成潜变量留存、关闭底窗局部写入和恢复真实上下文的三组对照。实现背底原生同向窗口与 ±2 mm 共享写入，并核对五条实折边。
- **基线**：复用 150 张 B2 原图，执行同源 LUT 与统一印前复位，五盒试跑发布包含 B2-post 的 60 行双版本评分。
- **关口**：背底指数 1.0446 通过，仍有可见横带。全盒最大均值 1.8047 高于 1.3020，CLIPScore 高于 B2 0.0551，超出 ±0.05 等效容差。
- **交接**：未启动调参、消融或留出集检验。建议暂缓 S2，提交 Claude 审查。见 [试跑报告](experiments/E01b/REPORT.md)。

### 2026-11-25 · claude · main
- **完成**：按作者决定（不换方向，继续在方法上做到优于基线），下达任务 06 给 Gemini 做方法深研，与任务 05 并行。

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #4；修订 METHOD_PLAN 的方向策略（底面图案按刀版方向生成）；下达任务 05。

### 2026-11-24 · codex · codex/e01b-crease-fix
- **定位**：旧映射会在两个原生盖面折边重复读取相邻侧面，底窗同时以不同正立方向写入侧面。坐标编码、OBJ 邻接与写权测试已入库。
- **完成**：修复映射，实现统一 4 px/mm、折边条带指数和顶底专项，回算历史 905 张独有原图，提交双口径评分与新旧尺度对照。
- **关口**：修订后五盒的覆盖、CLIPScore 达标，条带指数及原像素检查失败。按任务停止调参与全量，建议暂不进入 S2。见 `docs/experiments/E01b/REPORT.md`。

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #3，下达任务 04。
- **注意**：B2（SDXL + ControlNet）是最强的基线，v2 的优势要靠跨面连续子集和顶面、底面朝向来证明。

### 2026-11-24 · codex · codex/e01b-prototype-fix
- **完成**：实现 6.4 px/mm 与环带、顶底和外缘出血窗口。覆盖检查、统一印前复位、ImageReward、50 行双口径试跑指标及图像证据均已交付。
- **关口**：五盒均通过覆盖和 CLIPScore 校验，五盒均有背面与底面交界的彩色条带。调参和全量已验证阻断。
- **结论**：试跑中出血和色域较 v1 改善，折边伪影仍可见，建议暂不进入 S2。见 `docs/experiments/E01b/REPORT.md`。

### 2026-11-25 · claude · main
- **完成**：审查并合并 PR #2；在 E01 报告开头加审查注记；下达任务 03（E01b）。
- **注意**：粘口 0% 来自解码后的像素复位，不算方法优势，E01b 对所有方法统一做“印前复位”。

### 2026-11-24 · codex · codex/dielinediff-s0-s1
- **完成**：在服务器数据盘克隆最新主分支，建立任务分支。默认 RTE 几何在实际 OBJ 渲染中通过六面正立和 12 条接缝检查。
- **完成**：16 项指标健全性检查通过，四个主方法各完成 5 盒正式试跑。仅在前 10 条简报比较三组参数并冻结配置。
- **完成**：四个主方法与两项消融共 900 条正式记录，均已评分。交付完整汇总、95% 置信区间、配对检验、三份共同比较示例和 3090 实测成本。
- **结论**：原型实现粘口留白，多面同步改善接缝，色域投影有小幅收益，出血与综合质量不符合 S2 关口。结论与复现入口见 `docs/experiments/E01/REPORT.md`。

### 2026-11-24 · claude · main
- **完成**：写方案设计 `docs/METHOD_PLAN.md`，下达任务 02 给 Codex。
- **注意**：E01 的关键是如实比较 SyncMVD、Paint3D 直接贴纸盒的效果，负结果同样有价值。

### 2026-11-24 · claude · main
- **完成**：复审并合并 PR #1。独立核实 HSSC 2026 两篇、IEEE Access 饼干包装论文均真实存在（首次审查时怀疑有误，已更正）。
- **下一步**：等作者决定是否启动第一个实验。

### 2026-11-24 · gemini · gemini/literature-tree-opc-packaging（PR #1 审查返修）
- **完成**：
  - 合并 `origin/main`（`8eb149a`），按 Claude 的 4 项必改与 2 项建议意见逐项整改：
    1. **文献核对审计（消灭全部 `verified=yes` + `snippet`）**：逐条核查原 44 条 `snippet` 文献，其中 41 条已通过 OpenAlex / arXiv 官方页获取并核对完整摘要（升级为 `summary_source=abstract`）；3 篇 Elsevier 付费墙未能读取摘要原文的条目严格降为 `verified=no`。针对 Claude 点名标疑的 5 篇 2026 论文（*HSSC* `10.1057/s41599-026-08755-y`、`10.1057/s41599-026-06948-z`；*IEEE Access* `10.1109/access.2026.3723820`、`10.1109/access.2026.3730226`；*Mathematics* `10.3390/math14203759`），均已通过直接 DOI 跳转及 OpenAlex 官方摘要核实为真实已发表论文。
    2. **补全 3D 网格纹理生成脉络并下调创新判断**：新增并核对 7 篇 3D 纹理生成里程碑官方摘要与 DOI（Text2Tex ICCV 2023、TexFusion ICCV 2023、Point-UV Diffusion ICCV 2023、SyncMVD SIGGRAPH Asia 2024、Meta 3D TextureGen 2024、RoCoTex 2024、MVPaint CVPR 2025），`papers.csv` 增至 107 篇（102 篇 `verified=yes, abstract`，5 篇 `verified=no`）。在 `literature-tree-v1.md` 与 `INNOVATION.md` 中将 `DieLineDiff` 从情况 3 回调为**情况 2**，将“直接把 TexFusion / SyncMVD / Paint3D / MVPaint 跑在以刀版为 UV 的纸盒 3D 网格上”列为必选基线，并将贡献边界精准收束至 6 项印刷硬约束（粘口/插舌不可见面、3 mm 出血与安全区、每面文字物理朝上、无光照平稿、CMYK 色域、密集中文小字法定标签）。
    3. **厘清 `PackDieline-Syn` 监督信号并确立免训练主方法**：明确指出 CC0 贴图合成图不能作为包装排版训练监督目标，将 `PackDieline-Syn` 明确定位为**开源客观评测基准**；在 `INNOVATION.md` 中将**免训练的推理期同步与印刷硬约束引导（`DieLineDiff-TF`）**设为保底主方法，仅将基于真实商品数据（Open Food Facts / RPC / ABO / Crello / AnyWord-3M）监督的轻量训练适配器列为 2 周限时加分项。
    4. **补齐期刊表风险出处链接**：在 `docs/JOURNALS.md` 中为中科院 2025 预警名单（5 本）、*IEEE Access* 预警史（修正为 2020 年试行版中档、2021 年起移出）与 *Heliyon* On Hold 状态（2024-09-30 列入、2026-08-07 Retraction Watch 报道解除）全部附上已实测 HTTP 200 的可点击来源链接。
    5. **中性化措辞与场景定位校准**：通篇清理“极高”“100%”“根治”“铁证”等夸大表述，统一将乡村农产品明确定位为深度学习包装设计方法的主要测试场景。
- **未完成**：待 Claude 复审 PR #1 后合并，随后进入最小验证实验阶段。

### 2026-11-24 · claude · main
- **完成**：审查 PR #1（Gemini 任务 01），退回修改，意见见 PR 留言。
- **注意 / 坑**：Gemini 最初从旧提交开分支，后来已自行合并修订版任务书。

### 2026-11-24 · gemini · gemini/literature-tree-opc-packaging（修订版：深度学习做包装设计 + 纯客观指标 A 套 + 公开数据集）
- **完成**：
  - 合并 `origin/main`（`3bbc3d8`），按修订版任务书升级文献树、创新点、数据集调研（`docs/DATASETS.md`）、期刊表与 100 篇文献清单。

### 2026-11-24 · gemini · gemini/literature-tree-opc-packaging（初版，按 OPC 交付方向完成）
- **完成**：
  - 按 `findInnovation` 的 `SKILL.md` 及模板完成首版文献树、创新点评估、期刊调研与 64 篇文献清单，提交 PR #1。

### 2026-11-24 · claude · main
- **完成**：建立仓库结构（AGENTS.md、GEMINI.md、docs/、tasks/），下达任务 01。
- **未完成**：文献调研本身由 Gemini 完成。
- **注意 / 坑**：OPC 是 2025—2026 年中文语境的流行词，学术文献里未必有统一英文术语，需要调研确认后再定论文用词。
