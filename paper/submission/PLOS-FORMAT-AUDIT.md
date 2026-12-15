# PLOS ONE 投稿格式审计

## LaTeX 主稿复核（2026-12-15）

按任务 65 的 49 项检查重排后的英文稿。[主稿源文件](../latex/main.tex)和[文献库](../latex/references.bib)用于后续编辑。[构建说明](../latex/README.md)列出版本和校验值，[投稿清单](CHECKLIST.md)列出独立图件和补充材料。

**初投使用 16 页无图 PDF**，另交投稿信、5 张主图和 9 份补充材料。19 页阅读版供作者通读。接收后提交同版单文件 TeX。本次修订的三份构建产物见[构建说明](../latex/README.md)。[期刊初投说明](https://journals.plos.org/plosone/s/getting-started)对预接收前的格式要求给予豁免，[LaTeX 指南](https://journals.plos.org/plosone/s/latex)明确了初投与接收后的文件类型。

**投稿前优先核对**第 38、45–46 项，涉及 Zenodo 上传进度和投稿信。此处记录内容差异，未改动研究结论、投稿信和已归档附件。Word 正文专属检查不再适用，以下各行的结论针对当前提交文件。

### 主稿版式、标题页、结构与表格

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 1. [主文件格式与语言](https://journals.plos.org/plosone/s/submission-guidelines#loc-file-format)及 [LaTeX 投稿要求](https://journals.plos.org/plosone/s/latex) | [main.tex](../latex/main.tex) 是英文正文唯一来源，`main.pdf` 含正文、表格、图注和书目，嵌图数为 0。 | 符合 | Word 主稿的 DOCX 格式、保护和文本框检查不再适用。初投按 [LaTeX 指南](https://journals.plos.org/plosone/s/latex) 交无图 PDF。 |
| 2. [字体](https://journals.plos.org/plosone/s/submission-guidelines#loc-font)、[单栏与双倍行距](https://journals.plos.org/plosone/s/submission-guidelines#loc-layout-and-spacing) | US Letter 单栏，Computer Modern 正文 10 pt。模板在引言起改为左右各 1 英寸。双倍行距选项保留模板默认注释。 | 需作者确认 | Word 字体及段落样式不再适用。通用指南要求双倍行距，当前依 [LaTeX 模板](https://journals.plos.org/plosone/s/latex) 保留原版式，预接收后按编辑要求确认。 |
| 3. [页码与连续行号](https://journals.plos.org/plosone/s/submission-guidelines#loc-page-and-line-numbers)、[脚注](https://journals.plos.org/plosone/s/submission-guidelines#loc-footnotes) | 两版页码均连续。引言起行号 1–365，参考文献暂停，补充说明续排。无正文脚注。 | 符合 | Word 的页码域和行号属性不再适用。已核对 PDF 右下页码及右边行号，模板从第 2 页起的左页脚编译日期落在纸面外。 |
| 4. [标题层级](https://journals.plos.org/plosone/s/submission-guidelines#loc-headings)、[公式](https://journals.plos.org/plosone/s/submission-guidelines#loc-equations) | 正文最多三级带星号的章节命令。16 个 `equation` 按 (1)–(16) 自动编号，正文用标签交叉引用。 | 符合 | Word 标题样式和公式对象不再适用。核对投稿 PDF 第 4–8 页、标签及编译日志，未强制编号或压制编号。 |
| 5. [完整标题、短标题与大小写](https://journals.plos.org/plosone/s/submission-guidelines#loc-title)、[标题页](https://journals.plos.org/plosone/s/submission-guidelines#loc-title-page) | 含空格的标题为 92 字符，短标题 60 字符，分别低于 250 和 100 字符。首页依模板排列题名、作者、单位和摘要。 | 符合 | 核对大小写及 PDF 首页。官网要求题名、作者、单位位于首页，模板在作者信息后接摘要。 |
| 6. [作者姓名与单位](https://journals.plos.org/plosone/s/submission-guidelines#loc-author-list)、[通讯作者](https://journals.plos.org/plosone/s/submission-guidelines#loc-corresponding-author) | Tianhua Zhao 上标 1，Zhantu Liang 上标 2、3 和通讯星号。邮箱为 liangzhantu@szpu.edu.cn。三处地址含机构、城市、邮编及国家，未列省名。 | 需作者确认 | 核实三处单位的正式英文名，按适用情况补省名。投稿系统仅录每位作者的首选单位。 |
| 7. [组织顺序](https://journals.plos.org/plosone/s/submission-guidelines#loc-manuscript-organization)、[Results、Discussion 与 Conclusions](https://journals.plos.org/plosone/s/submission-guidelines#loc-results-discussion-conclusions) | 首页后为引言、相关工作、方法、实验和结论。第 4、5 章合并呈现结果、讨论及局限。其后为数据声明、致谢、参考文献、补充说明。 | 符合 | 依指南核对开头和结尾顺序。中间各节可重命名或合写。 |
| 8. [摘要](https://journals.plos.org/plosone/s/submission-guidelines#loc-abstract) | 英文摘要按空白分词为 227 词，无引文，低于 300 词上限。 | 符合 | 已核对目标、方法、主要结果和意义。录入系统时使用同版摘要。 |
| 9. [缩写首现及用量](https://journals.plos.org/plosone/s/submission-guidelines#loc-abbreviations)、[摘要尽量少用缩写](https://journals.plos.org/plosone/s/submission-guidelines#loc-abstract) | 摘要保留 CMYK、GPU。CMYK 在引言展开，LPIPS 和 HPS v2 在第 2.4 节出现，到第 4.1.3 节才给出全称。 | 需作者确认 | 原稿对照通过。后续内容修订可将 LPIPS、HPS v2 的全称移至首次出现处，检查 GPU 和 UNet 是否需展开。 |
| 10. [表的位置与表注](https://journals.plos.org/plosone/s/tables#loc-organization)、[表格格式](https://journals.plos.org/plosone/s/tables#loc-formatting-rules-and-constraints) | 三表均为黑色、可编辑、无嵌套的 `tabular`。表题居上、注释居下。宽表用 `adjustwidth`，未用单元格内换行对齐。 | 符合 | Word 表格对象及续页表头检查不再适用。表 1 与图 3、表 2 与图 5 各共用一个首引段，图注和表均在该段后。三张表在投稿版第 9、10、11 页。期刊允许粗体和下划线。 |

### 引用与参考文献

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 11. [正文按首次出现顺序用方括号数字引用，摘要不引文](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 59 处方括号引文共引用 77 次，涉及 55 条不同文献。已核对原稿、TeX 引文键、`.bbl` 和两版编号。 | 符合 | 55 条书目按首次引用排序。Word 引文域、CSL 样式和段落编号检查不再适用。 |
| 12. [Vancouver 作者列署，超过六人列前六人加 et al.](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 官方 `plos2025.bst` 生成的书目中有 9 条列出前六位作者后加 et al.。 | 符合 | 逐条核对 `.bbl`，作者顺序与源库一致。 |
| 13. [期刊名使用 NCBI 所列缩写，完整 DOI 可替代卷页](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 20 篇期刊论文沿用已核短刊名。DINOv2 的正式出版版本现为第 47 条。 | 符合 | 编译时将 `shortjournal` 映射到 `journal`，不改源库。[NLM 刊名表](https://ftp.ncbi.nlm.nih.gov/pubmed/J_Entrez.txt) 可复查刊名，未收录的刊名沿用任务 65 的出版物缩写。 |
| 14. [完整 DOI 和在线来源链接](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 55 条书目中 45 条含完整 DOI，其余 10 条有来源链接。23 条会议文献的起止页已按所引 DOI 的出版记录补齐。 | 符合 | 沿用官方样式的 `doi:` 标记，去除重复 DOI 网址。[逐条核对记录](../latex/reference-pages.md)列出会议官网和出版方登记页码。BibTeX 的空页码提示已清零。 |
| 15. [预印本列存档标识、来源类型、年份、访问日期和链接](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 第 16、21、23、42 条为预印本。四条均载 arXiv 标识、类型、年份、访问日期及链接。 | 符合 | 核对 `.bbl` 中的实际编号及来源字段。 |
| 16. [资源库和在线来源的引用；可用性及复现用软件版本](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) · [PLOS 代码政策](https://journals.plos.org/plosone/s/materials-and-software-sharing) | 第 45 条为 ICC 配置文件，第 48 条为固定版本的 VAE 模型。配置、校验值和运行命令见 [代码说明](../../code/README.md)。 | 符合 | 核对书目中的资源名称、时间和访问地址。S1 Text 只补充折痕诊断。 |

### 统计报告与复现说明

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 17. [分析软件、版本、复现步骤和代码库标识](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 第 4.1.4 节列出 Python 3.12.3、NumPy 2.1.3、SciPy 1.17.1，并链接到指定版本的统计脚本。 | 符合 | 核对 [统计脚本](https://github.com/Casey-sketch-cyber/ai-design/blob/c90327c98be6a73d16955a8bc23dd82086066288/code/dielinediff/analysis/step2_k3_stats.py) 和数据声明中的归档标识。 |
| 18. [说明研究设计、分析单位、样本量及其确定方式](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 第 4.1.1、4.1.4 节交代固定划分。10 个品类各 4 盒，每盒先对三种子取均值，再按简报配对。另有 10 份开发简报和 10 份域外简报。 | 符合 | 推断样本为 40 盒，每种方法对应 120 次盒与种子组合。域外及事后八盒分析均为描述性结果。 |
| 19. [检验方向、独立性/对称性等适用条件、数据变换和多重比较](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 第 4.1.4 节给出配对 Wilcoxon 检验、方向、α = 0.05、Holm 校正、10,000 次符号翻转和 BCa 区间。折痕探索分析未校正。 | 需作者确认 | [统计记录](../../docs/experiments/E02/step2-stats.json) 的主要、原口径、CLIP 非劣、辅助和消融五族规模依次为 12、9、3、51、56。重排稿精简了假设检查及并列秩处理，作者核实是否需补充适用条件。 |
| 20. [缺失值、排除和异常值处理](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 正文明确没有排除盒或种子。消融家族 56 项中有 3 项缺失，S3A 只列 53 项可评估的比较。 | 需作者确认 | 核对归档的 A9、A11、A12 三项缺失记录。建议说明它们如何计入多重比较，避免误读为所有端点都有观测值。 |
| 21. [效应量、置信区间、检验统计量和比例的分子分母](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 第 4.2 节和表 2 报告配对均值差及 BCa 95% 区间。S1 Text 和 S4C 给出 B–R 折主导的计数 41/120，逐项检验统计量见 S1 Data。 | 需作者确认 | 正文只显示部分比例的百分数。核准逐项计数的出处，特别是先按盒聚合的模糊率和像素占比。 |
| 22. [p≥0.001 报确值；较小 p 的可选表示](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 第 4.2 节给出一个 SDR 校正值，表 2 给出 13 个消融校正值。表 1 用星号标显著性，S1 Data 保存完整精度。 | 需作者确认 | 例如与 B2-regional-M 比较的七缝 LPIPS 校正 p 为 0.0015968。作者核实是否需在正文或表注明列，勿沿用旧稿已逐项列值的结论。 |
| 23. [绘图显示分布，底层个体数据、图与摘要统计可供核验](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 图 3、5 给出 40 盒均值和盒级 BCa 95% 区间。S3 Fig 区分 40 盒诊断与 8 盒事后扫描。逐盒数据、汇总及统计输出在 S1 Data。 | 需作者确认 | 柱形图概括均值与不确定性，不能直接读取个体分布。投稿前确认审稿可访问性，发表时核实底层记录可下载。 |

### 主图

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 24. 正文按首次出现顺序以 Fig 加整数引用，图注紧跟首次引用段落。[图件与图注](https://journals.plos.org/plosone/s/figures) | Fig 1、2 首引均在引言，Fig 3、4 在第 4.2 节，Fig 5 在第 4.3 节。每条图注都紧跟首次引用段。 | 符合 | 按正文首次引用顺序核对 `figure` 图注和标签。Word 段落检查不再适用。 |
| 25. 图注以加粗标签、简短标题开头，标题最多 15 个词，说明紧随标题。[图注](https://journals.plos.org/plosone/s/figures) | 模板将标签排为粗体 Fig 加编号，五处题名均加粗。按空白分词，题名分别为 7、3、14、9、11 词。 | 符合 | 保留新版图 3 的 A–D 与图 5 的 A–C 面板说明。Word 加粗样式检查不再适用。 |
| 26. 各主图独立提交，文件名与正文/图注相符；图内只放图形、必要标签与图例。[Figures](https://journals.plos.org/plosone/s/figures) | Fig1.tif 至 Fig5.tif 分别提交，图片内没有文章标题、作者署名或完整图注。 | 符合 | 以[图件清单](../figures/release-assets.csv)的有效版本为准。图 1、2 取自 Claude v2，图 3、5 取自 v5，图 4 取自 v2。 |
| 27. TIFF/EPS，宽 2.63–7.50 in、高 ≤8.75 in，300–600 dpi，每份不超过 10 MB。[尺寸及文件大小](https://journals.plos.org/plosone/s/figures) | 按图号依次为 4200×1967、4200×1717、4470×3516、3218×4924、4470×4680 像素。均为 600 dpi。印刷宽 5.36–7.45 英寸，最大高度 8.21 英寸。 | 符合 | 逐张解码并核对文件大小和 SHA-256。最大文件为 Fig4.tif，6,553,340 字节。详见[清单](CHECKLIST.md)。 |
| 28. TIFF 采用 RGB（每通道 8 bit）或灰阶，LZW 压缩、单页、扁平，无透明通道；多面板主图合为一页。[TIFF 规范](https://journals.plos.org/plosone/s/figures) | 全部为单帧 RGB TIFF，每个通道 8 bit，压缩标签 259 为 5，未见附加通道或 Photoshop 图层。 | 符合 | 核对五份原图标签和阅读版的视觉边界。 |
| 29. 主图文字用 Arial、Times 或 Symbol，印刷字号为 8–12 pt。[图中文字](https://journals.plos.org/plosone/s/figures) | 图 1、2 为 Arial 8 pt，图 4 为 8.2–8.6 pt。图 3、5 标签为 Arial 8–9 pt。图 5 的 9 pt 公式 ΔE₀₀ 中，两个下标数字自动缩为 6.3 pt。 | 需作者确认 | 图 1、2、4 沿用原件测量，图 3、5 核对 PDF 字体指令。期刊未单列数学下标的字号例外，保留此项供定稿核准。 |
| 30. [图件检查工具及人工检查](https://journals.plos.org/plosone/s/figures) | 官方提供 NAAS 和手工检查方法。任务 65 访问 NAAS 时返回 HTTP 403。本次使用本地图件和文件清单复核。 | 符合 | 未将未发表图件上传到外部检查服务。无 NAAS 报告，补充图另按补充材料要求核对。 |

### 补充材料

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 31. [补充材料命名及分件](https://journals.plos.org/plosone/s/supporting-information) | S1 Text、S1–S4 Table、S1 Data、S1–S3 Fig 的九条说明分别对应九个文件。 | 符合 | 核对[投稿清单](CHECKLIST.md)中的文件名、版本和大小。S2 Fig 的两页作为同一个附件。 |
| 32. [文末说明及文内引用](https://journals.plos.org/plosone/s/supporting-information) | 文献表后列出九项 `\paragraph*` 和相应 `\label`。正文直接引用其中八项，S3 Fig 由 S1 Text 引用。 | 符合 | 正文引用为期刊建议。核对九个编号及顺序，S1 Text 中的分图引用包含所属文件名。 |
| 33. [文件类型、大小和原样发布](https://journals.plos.org/plosone/s/supporting-information) | 当前 [S1 Text](S1_Text.docx) 为 13,222 字节，含三节折痕诊断、总结及 12 个数学对象。 | 符合 | 核对成品及独立补充材料。正文改用 LaTeX 后，S1 Text 仍为单独的 Word 文件。 |
| 34. 支持可编辑电子表格，同一编号下的所有子表须随同提交。[补充表](https://journals.plos.org/plosone/s/supporting-information) | 四份工作簿含标题及分隔行分别为 25×19、57×11、102×18、111×19。S4 含总览和 A–E 五节，S4E 为八盒事后分析。 | 符合 | S1 见 v1，S2–S4 见 v2。[清单](../supplement/release-assets.csv)与文件相符。五条更新表注已核对，三份新版表 2,148 个数值未变。 |
| 35. S1 Data 可用 ZIP，建议 <10 MB；出版后读者应能访问支持材料。[补充数据](https://journals.plos.org/plosone/s/supporting-information) | 重新生成的 S1_Data.zip 共 3,780,552 字节。19 项通过 CRC，内部清单的 18 项哈希吻合。数据字典列出 478 条字段记录。 | 符合 | [本次生成的附件](../supplement/README.md#build-s1-data)的 README 和字段字典与 S1 Text、S4E 一致，八份简报来自留出测试集，用于事后敏感性扫描。16 份数据文件与 v1 逐字节一致。 |
| 36. 补充图按 SI 文件要求提交，不受主图单页 TIFF 限制。[补充图](https://journals.plos.org/plosone/s/supporting-information) | S1_Fig.tif 1,241,416 字节，S2_Fig.pdf 2,593,541 字节，S3_Fig.tif 1,368,376 字节。 | 符合 | 复核两份 TIFF 和 S2 Fig 的测试、压力两页。两页分别含 60 和 32 幅图像。 |
| 37. 向 Editorial Manager 分别上传主图和 Supporting Information 文件，提交时检查系统生成的 PDF。[投稿入口](https://journals.plos.org/plosone/s/submit-now) | 主图五件、补充附件九件，均与清单对应。系统合成的审稿 PDF 尚未生成。 | 需作者确认 | 对应类型逐件上传，检查文件标签、页序和合成结果。 |

### 声明、数据与代码

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 38. 在投稿系统填写能定位最小数据集的声明，发表时数据及复现所需元数据应可访问。[数据可用性](https://journals.plos.org/plosone/s/data-availability) | 正文数据声明、S1 Data 说明和投稿信均含预留 DOI `10.5281/zenodo.25077557`。[已保存的草稿](../../docs/DATA_RELEASE_PLAN.md#任务-68-续传核对2026-12-15)已核对 7/30 件，尚未发布。 | 需作者确认 | 还需完成 23 件的上传和核对。按需私下提供审稿访问方式。正式发布后验证公开下载和 DOI 解析。 |
| 39. 提供支撑结果的可复用自编代码、依赖和访问途径，建议明确开源许可并长期归档。[代码共享](https://journals.plos.org/plosone/s/materials-and-software-sharing) | 数据声明给出[归档代码版本](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff)，[当前代码说明](../../code/README.md)列出运行环境、模型和配置。 | 需作者确认 | 发布前检查实际归档是否含与文中对应的复现说明、许可与第三方归属。留意固定快照和后续整理的文档版本不同。 |
| 40. 如实申报资助，把资助与致谢分列。[资助政策](https://journals.plos.org/plosone/s/disclosure-of-funding-sources) · [致谢](https://journals.plos.org/plosone/s/submission-guidelines#loc-acknowledgments) | 投稿信与清单均记录无专项资助，正文致谢没有资助声明。 | 符合 | 在 Financial Disclosure 栏使用作者确认的原句。 |
| 41. 全体作者披露可能的利益冲突。[利益冲突政策](https://journals.plos.org/plosone/s/competing-interests) | 投稿信和清单均记录两位作者确认无利益冲突。 | 符合 | 在 Competing Interests 栏照录，署名作者核准。 |
| 42. 涉及人、动物或组织样本的研究应给出相应伦理信息。[Editorial Manager 伦理栏](https://journals.plos.org/plosone/s/submit-now) | 本项计算研究不涉及人体、个人资料或动物。正文未设伦理小节，投稿信和清单说明了研究对象。 | 符合 | 在系统中依实际情况填写伦理栏。 |
| 43. 按 CRediT 申报作者贡献，通讯作者关联 ORCID。[作者及贡献](https://journals.plos.org/plosone/s/submission-guidelines#loc-author-contributions) · [作者政策](https://journals.plos.org/plosone/s/authorship) | 清单列出 Zhao 的方法设计、初稿与审改，以及 Liang 的概念设计与方法设计。稿件无法证明账户认证状态。 | 需作者确认 | 逐人填写 CRediT。通讯作者在投稿时提供 ORCID，并在最终接收之前完成本人认证。 |
| 44. 在 Methods、Acknowledgments 或相关图注中披露实质 AI 使用，给出工具名称、使用范围和验证方法。[AI 使用及披露](https://journals.plos.org/plosone/s/ethical-publishing-practice) | 致谢列出 Claude、Codex 和 Gemini 的用途、复核方式和作者责任，含 AI 制图。各图注未注明制图工具。 | 符合 | 期刊允许在 Methods、Acknowledgments 或图注任一处披露。2026-12-15 作者决定图注不再注明，统一在致谢中披露。 |

### 投稿信与 Editorial Manager

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 45. 单独上传一页以内的投稿信，简述贡献、与既有工作的关系和文章类型。[Cover letter](https://journals.plos.org/plosone/s/submission-guidelines#loc-cover-letter) | [投稿信](cover-letter.docx)作为独立的一页文件，列出研究类型、与已有方法的关系、主要贡献、通讯邮箱及署名，保留 2026 年 12 月 10 日日期。 | 需作者确认 | 投稿信仍称 S1 Text 包含 AI 披露，现版只在正文致谢列出。投稿前更正这一指向并核准日期。`paper/submission/build.sh` 仅构建投稿信。 |
| 46. [投稿信要求](https://journals.plos.org/plosone/s/submission-guidelines#loc-cover-letter)及[编辑建议](https://journals.plos.org/plosone/s/submit-now) | 投稿信未提出费用请求，作者决定不列建议或回避的审稿人。尚未列出学术编辑或此前就稿件与期刊的沟通。 | 需作者确认 | 核实既往沟通，并按系统提示推荐 2–5 位合适的学术编辑。学术编辑与审稿人为不同角色。 |
| 47. 论文摘要、投稿信应准确表述对照和统计依据。[结果报告](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 摘要与投稿信概括六种对照。七缝 SDR、LPIPS 和 M3 的 18 项 Wilcoxon 比较经各自检验族 Holm 校正后均显著。 | 符合 | 核对 S1 Data 中主检验族和辅助检验族各九项。第 4.2 节单列三种主要平面对照的九项检验。 |
| 48. 系统录入题名、摘要、作者与声明，选择稿件类型和分类，最后核准转换 PDF。[PLOS 投稿步骤](https://journals.plos.org/plosone/s/submit-now) | 已备无图主稿、投稿信、五张主图及九件补充材料。作者尚未核准系统元数据和合成 PDF。 | 需作者确认 | 选择 Research Article 和学科分类，核对摘要、单位、图件权利、声明及费用。正式提交由通讯作者核准。 |
| 49. [初投 PDF 及接收后源文件](https://journals.plos.org/plosone/s/latex)和[附件提交](https://journals.plos.org/plosone/s/submit-now) | 唯一本地编辑源为 `main.tex` 和配套 `references.bib`。`main-submission.tex` 内联 `.bbl` 的 55 条文献，可独立编译。 | 符合 | Word 正文上传及其重建检查不再适用。初投只用 `main.pdf` 作主稿，接收后按要求提供同版单文件 TeX。`main-reading.pdf` 供作者阅读。 |

### 构建和逐页复核

- 两版 PDF 均已逐页查看。第 4–8 页的 16 个公式与重排稿一致，正文三处公式引用依次指向 (1)、(12)、(8)。两版最终日志均无未解析引用、缺字或越界。
- 117 个文本块和 5 条主图注比对无文字或数字差异。三张表含表头共 277 格，逐格一致。表 1、2、3 的数据行分别有 15、13、8 处粗体和 15、0、11 处下划线，位置均与原稿相同。
- 阅读版第 2、3、10、12、13 页依次嵌入图 1–5。解码后的 RGB 像素与校验过的图源完全一致。两版均在数据声明及 S1 Data 说明中保留指向同一预留 DOI 的链接。

## 历史记录

以下为 [PR #65](https://github.com/Casey-sketch-cyber/ai-design/pull/65) 对重排前正文的复核。行号、字数、图件版本与构建方式仅适用于当时的稿件。

### 任务 66 的 LaTeX 投稿版复核（2026-12-10）

本节适用于 `paper/latex/main.tex` 与 `main.pdf`。模板为 PLOS 官方 3.8（2026 年 4 月），配套 `plos2025.bst`。原包、模板与样式的完整校验值，以及两版 PDF 的校验值见[构建说明](../latex/README.md)。[PLOS ONE LaTeX 指南](https://journals.plos.org/plosone/s/latex) · [官方 ZIP](https://journals.plos.org/plosone/s/file?id=1457/PLOS_latex_template.zip)

| 复核项目 | 实际结果 | 官方依据 |
| --- | --- | --- |
| 初次提交的稿件与附件 | 投稿 PDF 共 16 页，含正文、表格、图注、参考文献与补充说明，嵌图数为 0。五张主图及九件补充文件按清单分别上传。19 页作者阅读 PDF 另存 Release。 | [LaTeX 提交要求](https://journals.plos.org/plosone/s/latex) · [图件](https://journals.plos.org/plosone/s/figures) |
| 源文件、宏包、行号、页码 | 保留模板所有原始宏包和宏定义。单一投稿 TeX 中包含正文和 BibTeX 实际产生的完整书目。沿用模板的首页、正文页边距及页码，PDF 实测两版行号均连续为 1–398。引言换页后，模板的左页脚偏移把编译日期移出纸面，正文与右下页码完整。 | [LaTeX 指南](https://journals.plos.org/plosone/s/latex) · [模板注释](https://journals.plos.org/plosone/s/file?id=1457/PLOS_latex_template.zip) |
| 表、图注与交叉引用 | 三张可编辑、无嵌套的 `tabular` 表含表头共 277 个单元，逐格对照 Markdown 相同。五条图注、三张表紧跟各自首次引用段。逐页检查图注、表头、数值列和表注，定稿日志无溢出或未解析引用。 | [表格指南](https://journals.plos.org/plosone/s/tables) · [图件指南](https://journals.plos.org/plosone/s/figures) |
| 正文、数学和编号书目 | 两版生成源与 Markdown 的 122 块、9,479 个规范化标记逐段相同。74 次引用涉及 55 条书目，排序为首次引用顺序。样式使用原包自带的版本。23 条源文献缺页码，BibTeX 的相应提示已记录。 | [参考文献](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) · [LaTeX 参考文献](https://journals.plos.org/plosone/s/latex) |
| 补充材料与数据声明 | 文末九项文件说明与独立附件顺序一致。正式 Zenodo 草稿已预留 DOI `10.5281/zenodo.25077557`，Data availability 和 S1 Data 说明均有可点击 DOI，正文也链接到固定的代码版本。公开可下载性须在作者公开记录后核验。 | [补充材料](https://journals.plos.org/plosone/s/supporting-information) · [数据政策](https://journals.plos.org/plosone/s/data-availability) |
| 作者阅读版的内容一致性 | 去掉页脚与行号后，两个实际 PDF 的 8,190 个文本项顺序和内容完全相同。阅读版嵌入的图 1–5 全部通过与已核图源的 RGB 像素比对。期刊投稿使用无图版本，编辑系统生成的文件由作者在提交时核准。 | [LaTeX 投稿](https://journals.plos.org/plosone/s/latex) · [投稿步骤](https://journals.plos.org/plosone/s/submit-now) |
