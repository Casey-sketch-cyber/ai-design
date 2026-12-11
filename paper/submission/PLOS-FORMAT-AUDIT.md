# PLOS ONE 投稿格式审计

本次核对以 2026-12-10 同步的 `main`（`d0808a0`）为底稿。Word 主稿重建后逐页核查，共 33 页。投稿信 1 页，5 张主图和 9 个补充文件逐项核对。PLOS ONE 对初投稿实行格式豁免，直至编辑作出预接收决定；下表按完整投稿规范检查，便于作者在审稿前交付可复核的稿件。[PLOS 初投说明](https://journals.plos.org/plosone/s/getting-started) · [本仓库投稿附件清单](README.md)

任务 63 与本次审计并行。本版未包含预留 DOI。数据可用性声明、稿件中归档的时态和链接，需要在任务 63 取得实际结果后复核。

### 主稿版式、标题页、结构与表格

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| [主文件格式与语言](https://journals.plos.org/plosone/s/submission-guidelines#loc-file-format) | 英文主稿为可编辑 DOCX。Word 直接打开，OOXML 无文档保护、图片或文本框。 | 符合 | 通过 `bash paper/submission/build.sh` 重建后核对。 |
| [字体](https://journals.plos.org/plosone/s/submission-guidelines#loc-font)、[单栏与双倍行距](https://journals.plos.org/plosone/s/submission-guidelines#loc-layout-and-spacing) | US Letter 单栏，四边 1 英寸，黑色 Times New Roman 正文 12 pt；正文、参考文献、标题样式均为双倍行距，表内为 9.5 pt 紧凑样式。官网要求标准字体、字号，未规定唯一字体或页边距数值。 | 符合 | 核对模板、成稿样式及页面渲染，统一标题行距。 |
| [页码与连续行号](https://journals.plos.org/plosone/s/submission-guidelines#loc-page-and-line-numbers)、[脚注](https://journals.plos.org/plosone/s/submission-guidelines#loc-footnotes) | 页脚居中的 PAGE 域；`lnNumType` 每行编号且跨页连续；无正文脚注引用。 | 符合 | 核对成稿 XML 和 Word 导出的页面。 |
| [标题层级](https://journals.plos.org/plosone/s/submission-guidelines#loc-headings)、[公式](https://journals.plos.org/plosone/s/submission-guidelines#loc-equations) | 论文标题使用 Title，章节仅 Heading 1–3。数学表达式是 Word 可编辑公式，单独的字母变量改用正文斜体。 | 符合 | 检查 Word 段落样式及公式对象。 |
| [完整标题、短标题与大小写](https://journals.plos.org/plosone/s/submission-guidelines#loc-title)、[独立标题页](https://journals.plos.org/plosone/s/submission-guidelines#loc-title-page) | 完整标题 92 字符，短标题 60 字符（含空格），同列于独立首页，摘要从第 2 页开始。官方上限分别为 250、100 字符。 | 符合 | 将原题和既有清单里的短题调整为 sentence case，保留模型名称 DieLineDiff。 |
| [作者姓名与单位](https://journals.plos.org/plosone/s/submission-guidelines#loc-author-list)、[通讯作者](https://journals.plos.org/plosone/s/submission-guidelines#loc-corresponding-author) | Tianhua Zhao 对应单位 1，Zhantu Liang 对应单位 2、3，上标星号指向通讯作者与邮箱 liangzhantu@szpu.edu.cn。三处单位含机构、城市、邮编和国家，当前未列省名；官网要求适用时列州/省。 | 需作者确认 | 通讯作者标记已统一为上标。请两位作者确认各单位标准英文地址和省名、在线系统首选单位，并由通讯作者在个人资料录入 ORCID。 |
| [组织顺序](https://journals.plos.org/plosone/s/submission-guidelines#loc-manuscript-organization)、[Results、Discussion 与 Conclusions](https://journals.plos.org/plosone/s/submission-guidelines#loc-results-discussion-conclusions) | 标题页→Abstract→Introduction→Materials and methods→Results→Discussion→Acknowledgments→References→Supporting information。Discussion 含结论和局限，可合写，未要求另设 Conclusions。 | 符合 | 核对重建 DOCX，文献表在所有补充图表说明之前。 |
| [摘要](https://journals.plos.org/plosone/s/submission-guidelines#loc-abstract) | 摘要 220 词（按空白分词），Word 将连接号等按自身规则计为 221 词；均低于 300 词，引用数为 0。 | 符合 | 检查源段落、成稿和首次引用位置。 |
| [缩写首现及用量](https://journals.plos.org/plosone/s/submission-guidelines#loc-abbreviations)、[摘要尽量少用缩写](https://journals.plos.org/plosone/s/submission-guidelines#loc-abstract) | 首现已解释 RTE、SDXL、SDR、LUT；摘要的 UNet、CMYK、GPU 以及正文的 LPIPS、ICC、HPS v2、BCa、VRAM 等首现缺全称或定义，摘要还含较细的技术实现。 | 不符合 | 交 Claude 和作者决定必要术语，精简摘要的技术细节，为保留的非标准缩写补全首次定义并核查是否在正文至少使用三次。 |
| [表的位置与表注](https://journals.plos.org/plosone/s/tables#loc-organization)、[表格格式](https://journals.plos.org/plosone/s/tables#loc-formatting-rules-and-constraints) | Table 1–3 按序首引；每表紧跟首引段，表号和标题在表上、注释在表下。三个原生单元格表格均为黑字、无底纹和竖线，未嵌套，无文本框。官网允许实色底纹和格线，并非一概禁止。 | 符合 | 移除 Methods 中过早的 Table 2 交叉引用。Table 1 转置为七个方法列，逐格对比原表的 98 个结果及标记。调整列宽，核对跨页重复表头和数值可读性。 |

### 引用与参考文献

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| [正文按首次出现顺序用方括号数字引用，摘要不引文](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 按 citeproc 解析的引文键逐次比较，74 次引用涉及 55 个不同来源；首次出现顺序与文末 1–55 完全一致。DOCX 的 55 个文献段落连续编号，摘要无引文，文中无残留引用键。 | 符合 | 已把投稿清单原记载的 56 条更正为 55 条。 |
| [Vancouver 作者列署，超过六人列前六人加 et al.](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 比对注册元数据后补足饼干包装论文、PosterMaker、Paint3D、MVPaint、ImageReward 和 HPS v2 原有不足的作者列表。Word 中 9 条七人以上文献均显示六位作者及 et al.。 | 符合 | 已修复 BibTeX，以原论文署名为准，保留同一批引用文献。 |
| [期刊名使用 NCBI 所列缩写，完整 DOI 可替代卷页](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 19 篇期刊论文按 NLM 刊名表或目录记录核对，包括 Appl Sci (Basel)、ACM Trans Graph、Scand Stat Theory Appl。未找到对应 NLM 缩写的 J Eng Des 使用 ISO 4 形式，Ann Math Statist 用出版者登记的缩写，1945 年 Biometr Bull 用 NLM 记录的旧刊名形式。[NLM 刊名表](https://ftp.ncbi.nlm.nih.gov/pubmed/J_Entrez.txt) · [ACM 刊名](https://www.ncbi.nlm.nih.gov/nlmcatalog/101152234) · [Biometrics 刊名沿革](https://www.ncbi.nlm.nih.gov/nlmcatalog?term=%22Biometrics%22%5BTitle+Abbreviation%5D) | 符合 | 在文献数据中补短刊名；保留会议正式名称的大小写。 |
| [DOI 写作完整的 doi: 10.…；在线来源给可用链接](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 重建的 55 条中 52 条有完整 DOI，另 3 条提供定位到来源的 URL。原 Holm 条目的 DOI 服务返回 404，JSTOR 可核实相同作者、标题、1979 年第 6 卷及 65–70 页。[原论文卷期](https://www.jstor.org/stable/i412579) | 符合 | 修正 DOI 标签空格，Holm 条目改用原论文的 JSTOR 永久链接和卷页。 |
| [预印本列存档标识、来源类型、年份、访问日期和链接](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) | 5 条明确以预印本引用的文献均已核对 arXiv 摘要页，Word 显示 arXiv 标识、[Preprint]、年份、访问日期、链接和 DOI。另有 6 条以会议形式列出的条目（10、13、17、25、41、44）指向 arXiv DOI；第 49 条 DINOv2 引用预印本，仓库原记录另注明其正式期刊版。 | 需作者确认 | 预印本格式已修。请 Claude 与作者确认讨论所依据的版本，使会议条目的出版出处与永久标识一致，并决定 DINOv2 是否改引发表版。 |
| [资源库和在线来源的引用；可用性及复现用软件版本](https://journals.plos.org/plosone/s/submission-guidelines#loc-references) · [PLOS 代码政策](https://journals.plos.org/plosone/s/materials-and-software-sharing) | 模型第 40 条有作者、名称、年份、存放平台、访问日期及确切版本链接，S1 Text 另给相应模型固定标识。第 45 条 ICC 配置文件给机构、文件名、年份和官网，S1 Text 给校验值。 | 符合 | 补访问日期，模型链接固定到仓库实际使用的提交。统计软件版本另见下项。 |

### 统计报告与复现说明

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| [统计方法写明软件和版本、可复现步骤、分析代码库标识](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | Methods §2.5 给出检验方法、配对置换次数和区间类型。统计代码使用 NumPy 和 SciPy，但该节未给实际执行的 Python/NumPy/SciPy 版本或对应源码的永久标识。模型校验值无法标识统计软件环境。 | 不符合 | Claude 据实际运行环境补统计软件版本、所用脚本固定提交和代码存档定位；与任务 63 的归档状态对齐。 |
| [说明研究设计、分析单位、样本量及其确定方式](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | §2.3、§2.5 陈述每个方法使用相同的 40 盒，三种子先按盒平均，再以 40 对结果检验；40 盒覆盖 10 个品类，每品类 4 盒。文中称各盒独立，未给选择 40 的依据或说明箱间独立的理由。 | 需作者确认 | Claude 对照实际 K3 登记（docs/STEP2_K3_STATS_PREREG.md）解释样本量由来、品类内设计和推断范围；若未作功效计算，可照实说明。 |
| [检验方向、独立性/对称性等适用条件、数据变换和多重比较](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | §2.5 给出 Wilcoxon、符号翻转、Holm 和探索性双侧比较；指标部分定义对数能量比。正文未完整写出主终点中接缝/出血的单侧、v1 配对差与消融的双侧，以及主要、辅助、原窗口等校正家族；0.05 出现在表图注。 | 不符合 | Claude 按已执行的 K3 统计文件明列 α、方向及理由、校正家族范围、零差/并列秩和检验假设；区分排序分数、非劣门槛与优效检验，不增设其他路线的分析。 |
| [缺失值、排除和异常值处理](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 脚本保留缺失及不可评估状态，登记规定样本齐备才判主要终点；§2.5 未说明主分析是否有异常值剔除、缺测或排除。 | 需作者确认 | Claude 对照运行记录填明样本实际流向和异常值处理；无删值时明示。仅在确有排除时给出其原因及相应敏感性信息。 |
| [效应量、置信区间、检验统计量和比例的分子分母](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 主表、Fig 5、S3/S4 有盒级配对效应、95% BCa 区间和部分胜/平/负计数。34.2% 折主导等百分比在正文未就地给计数（S4C 有每折分子、120 盒种子分母）；对 Wilcoxon 的秩和统计量，脚本有 w_plus/w_minus，正文未说明查阅位置。 | 需作者确认 | Claude 给关键频数型比例的分子/分母，注明检验统计量对应归档字段。面积覆盖率、归一化连续指标与频数型百分比分开说明。 |
| [p≥0.001 报确值；较小 p 的可选表示](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | §3.1 合并比较的上界为 Holm p ≤ 0.0016，未逐一给出相关比较的确值。其他结果有确值及多个小于 0.001 的精确科学记数值。官方允许小 p 报 p < 0.001，也提及遗传关联研究可用指数形式。图例 0.05 仅释义标记。 | 需作者确认 | Claude 指明各比较确值所在表或数据行，尤其是 ≥0.001 的项。此审计保留已算出的原值，与期刊举例一致的非遗传学显示方式可在投稿时统一。 |
| [绘图显示分布，底层个体数据、图与摘要统计可供核验](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 数据图展示盒级结果或配对效应与区间，补表及 S1 Data 汇集相应记录。作者所述 GitHub 源码及 Zenodo 档案最终对外可访问性须与投稿时点一致。 | 需作者确认 | 作者在投稿前核对数据声明、评审可访问性和下游数据链接；不要把草稿状态描述为已公开。 |

### 主图

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 正文按首次出现顺序以 Fig 加整数引用，图注紧跟首次引用段落。[图件与图注](https://journals.plos.org/plosone/s/figures) | 检查重建 DOCX 段落，Fig 1–5 依次在引言、2.2、3.1、3.1、3.2 节首次出现；五处下一段都是本图图注。 | 符合 | 已在 Markdown 与 Word 对齐 Fig 写法。 |
| 图注以加粗标签、简短标题开头，标题最多 15 个词，说明紧随标题。[图注](https://journals.plos.org/plosone/s/figures) | 五处均为加粗的 “Fig N.” 和加粗题名。以连字符复合词计一词，各标题为 7、4、11、8、12 词。图 3 图注以 A–D 解释四个面板。 | 符合 | 核对 Word 文本和加粗样式。 |
| 各主图独立提交，文件名与正文/图注相符；图内只放图形、必要标签与图例。[Figures](https://journals.plos.org/plosone/s/figures) | 五份分别命名为 Fig1.tif 至 Fig5.tif。逐张预览均无完整图注、文章标题或作者署名。 | 符合 | 投稿清单已指向实际 Release；改正 Fig 1–2 的过期 v1 链接及校验值。 |
| TIFF/EPS，宽 2.63–7.50 in、高 ≤8.75 in，300–600 dpi，每份不超过 10 MB。[尺寸及文件大小](https://journals.plos.org/plosone/s/figures) | 逐张读取尺寸并完整解码。以下依次为像素、印刷宽×高（in）、字节：Fig 1，4200×1967，7.000×3.278，5,856,728；Fig 2，4200×1717，7.000×2.862，6,408,188；Fig 3，4452×3396，7.420×5.660，813,072；Fig 4，3218×4924，5.363×8.207，6,553,340；Fig 5，4452×5130，7.420×8.550，1,429,554。横纵均为 600 dpi。 | 符合 | 五份 SHA-256 与图件 Release 清单逐一相同。 |
| TIFF 采用 RGB（每通道 8 bit）或灰阶，LZW 压缩、单页、扁平，无透明通道；多面板主图合为一页。[TIFF 规范](https://journals.plos.org/plosone/s/figures) | 五份图都是 RGB、每通道 8 bit、LZW（标签 259=5）、单帧，均无额外通道或 Photoshop 图层数据。可见内容未超出画布。 | 符合 | 核验 TIFF 标签、帧数和渲染结果。 |
| 主图文字用 Arial、Times 或 Symbol，印刷字号为 8–12 pt。[图中文字](https://journals.plos.org/plosone/s/figures) | Fig 1、2 的两份 PPTX 各有三个文字标签，均为 Arial 8 pt，与同尺寸 SVG 母版一致；Fig 3、4、5 同次导出的 PDF 文本分别为 Arial 8.5–10.5、8.2–8.6、8–10.5 pt。 | 符合 | 先匹配源文件与归档 SHA，再读取 PPTX 字号与 PDF 字体指令；TIFF 已栅格化。 |
| 期刊当前推荐 NAAS 供作者检查主图，亦提供手工检查方法；初投至编辑预接收前暂免主图格式要求。[PLOS 主图检查工具](https://journals.plos.org/plosone/s/figures) | 官方入口当前指向 NAAS，访问服务返回 HTTP 403。五张主图均已逐项手工核验。 | 符合 | 已替换旧 PACE 链接。本次没有 NAAS 自动报告；补充图适用独立的 SI 指南。 |

### 补充材料

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 每份补充材料按 S 加整数和类型命名；同一编号的组成部分合为一份，文件名应对应图注。[命名与分件](https://journals.plos.org/plosone/s/supporting-information) | 9 份分别为 S1 Text、S1–S4 Table、S1 Data、S1–S3 Fig，9 个不同文件对应 9 个末尾标题。 | 符合 | 新建独立 S1 Text、双页 S2 Fig，并把 Overview 纳入 S4 Table。投稿清单分别给出文件名、来源、字节数与 SHA-256。 |
| 文章末尾列出每项名称和编号，建议附一行标题；正文建议引用，首次顺序不限。内部项目应连同所属补充文件引用。[图注与内文](https://journals.plos.org/plosone/s/supporting-information) | 主稿 References 之后的 Supporting information 有全部 9 条加粗标题，正文对九项均有引用。S1 Text 内对 S4 的分节及 S3 Fig 分图已补明所属文件。 | 符合 | 核对主稿正文与末尾说明；S1 Text 从补充稿导出。 |
| 补充文件可用任意格式，建议每份小于 10 MB；这些文件按提交版本原样发布。[文件类型与大小](https://journals.plos.org/plosone/s/supporting-information) | S1_Text.docx 为 19,291 B。Word 渲染 5 页，包含 5 个分节与 52 个原生公式对象；文字、列表和公式均可读。 | 符合 | 从补充稿的 S1 Text 段落单独编译，排除其他条目的内容。 |
| 支持可编辑电子表格，同一编号下的所有子表须随同提交。[补充表](https://journals.plos.org/plosone/s/supporting-information) | 打开 4 份 XLSX，分别为 25×19、57×11、101×18 和 111×19 行列（含标题及分隔行），分别为 11,578、11,106、17,994、19,338 B。归档 S4 v1 仅有 A–E，新投稿件含已写入补充稿的 Overview（7 种比较方法、3 种消融）和 A–E；A–E 的 93 行单元格值与 v1 逐项一致。 | 符合 | S1–S3 用已核 SHA 的 Release 工作簿；S4 使用投稿目录内可复建的 XLSX。 |
| S1 Data 可用 ZIP，建议 <10 MB；出版后读者应能访问支持材料。[补充数据](https://journals.plos.org/plosone/s/supporting-information) | S1_Data.zip 为 3,780,412 B，含 19 项。归档通过 CRC 校验，内含清单列出的 18 个文件 SHA 全部吻合；数据字典有 478 条字段记录。 | 符合 | 核对 Release SHA、内部清单及数据字典。此检查覆盖 S1 Data 附件；Zenodo 公开状态另见数据可用性项。 |
| 补充图按 SI 文件要求提交，不受主图单页 TIFF 限制。[补充图](https://journals.plos.org/plosone/s/supporting-information) | S1_Fig.tif 为 1,241,416 B；S2_Fig.pdf 为 2,593,541 B、两页（TEST、Stress），逐页页面尺寸、PDF 内容流以及 60、32 个嵌入图像与已核 SHA 的原件相同；S3_Fig.tif 为 1,024,572 B，来自 paper-figures-v4。 | 符合 | 两页无重采样，顺序与图注一致，均已渲染检查。已移除上传两份 S2 文件和等待 S3 更名的旧说明。 |
| 向 Editorial Manager 分别上传主图和 Supporting Information 文件，提交时检查系统生成的 PDF。[投稿入口](https://journals.plos.org/plosone/s/submit-now) | 5 张主图和 9 个补充附件均已备齐；合并提交的期刊系统 PDF 只能由作者在正式投稿过程中核准。 | 需作者确认 | 按清单上传 14 个附件，在 Editorial Manager 核准系统生成的稿件与附件顺序。 |

### 声明、数据与代码

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 在投稿系统填写能定位最小数据集的声明，发表时数据及复现所需元数据应可访问。[数据可用性](https://journals.plos.org/plosone/s/data-availability) | S1 Data 含指标、设计简报及字典。完整的 5,100 张图像分卷已暂存，当前稿件缺少版本 DOI 和与归档一致的代码链接。清单模板用了已经公开的时态。 | 需作者确认 | 任务 63 取得预留 DOI 后联动正文、S1 Data 说明、信与清单。草稿阶段可说明预计公开日期或条件，并向编辑私下提供审稿访问途径；发表前匿名验证公开下载。 |
| 提供支撑结果的可复用自编代码、依赖和访问途径，建议明确开源许可并长期归档。[代码共享](https://journals.plos.org/plosone/s/materials-and-software-sharing) | 归档卷固定代码提交 `a62274c45e1225a3b532b4e77222d70b0aafb9ff`，另有复算步骤、模型校验和。任务 63 指定自有代码 MIT、自有数据和图像 CC BY 4.0。 | 需作者确认 | 公开时核对实际代码卷的许可文本、第三方归属及可下载版本，将固定链接填入声明。 |
| 如实申报资助，把资助与致谢分列。[资助政策](https://journals.plos.org/plosone/s/disclosure-of-funding-sources) · [致谢](https://journals.plos.org/plosone/s/submission-guidelines#loc-acknowledgments) | 已确认无专项资助，投稿清单和信中均有指定英文句子，主稿致谢中没有资助内容。 | 符合 | 通讯作者在 Financial Disclosure 栏照录作者已确认的原句。 |
| 全体作者披露可能的利益冲突。[利益冲突政策](https://journals.plos.org/plosone/s/competing-interests) | 清单和信均记录作者确认无利益冲突。 | 符合 | 在投稿系统 Competing Interests 栏照录。 |
| 涉及人、动物或组织样本的研究应给出相应伦理信息。[Editorial Manager 伦理栏](https://journals.plos.org/plosone/s/submit-now) | §2.4 说明这项计算研究没有人类受试者、个人数据或动物；投稿信与清单一致。临床试验注册及动物研究清单均不适用。 | 符合 | 依实际研究对象填报伦理栏。 |
| 用 CRediT 申报每位作者至少一项贡献，由作者商定；通讯作者在系统账户关联 ORCID。[作者及贡献](https://journals.plos.org/plosone/s/submission-guidelines#loc-author-contributions) · [作者政策](https://journals.plos.org/plosone/s/authorship) | 清单已列 Zhao 的 Methodology、Writing – original draft、Writing – review & editing，Liang 的 Conceptualization、Methodology。通讯作者 ORCID 无法从稿件核实。 | 需作者确认 | 两位作者核对贡献；通讯作者关联本人账户中的 ORCID 并录入每人角色。 |
| 在 Methods、Acknowledgments 或相关图注中披露实质 AI 使用，给出工具名称、使用范围和验证方法。[AI 使用及披露](https://journals.plos.org/plosone/s/ethical-publishing-practice) | 致谢位置符合要求。正文与 S1 Text 写了编码、统计核验、起草及作者核验，但只称“coding and writing assistants”，缺具体工具名。 | 不符合 | Claude 汇总实际工具与所影响的代码、文字或图件，作者核实如何验证输出；如 AI 用于制作图件，在相应图注说明。 |

### 投稿信与 Editorial Manager

| 要求（附官方链接） | 现状 | 结论 | 处理方式 |
| --- | --- | --- | --- |
| 单独上传一页以内的投稿信，简述贡献、与既有工作的关系和文章类型。[Cover letter](https://journals.plos.org/plosone/s/submission-guidelines#loc-cover-letter) | 独立 `cover-letter.docx` 在 Word 中实测一页，含完整签名、邮箱、投稿期刊和 Research Article 类型。信中比较了平面生成与多视图方法。 | 符合 | 已统一论文标题大小写，`build.sh` 同时重建两份 Word 文件。 |
| 陈述既往与 PLOS 有关本稿的沟通、建议学术编辑，列出有异议的审稿人（若有）；版面费申请另填。[投稿信要求](https://journals.plos.org/plosone/s/submission-guidelines#loc-cover-letter) · [投稿系统](https://journals.plos.org/plosone/s/submit-now) | 信中没有版面费请求。作者已决定不提供建议或回避的审稿人；尚未列出 Academic Editors，也未记录此前是否就本稿与 PLOS 有过沟通。 | 需作者确认 | 通讯作者确认沟通史，按官方编委名单选择 2–5 位合适的 Academic Editors，完成投稿信和系统字段。 |
| 论文摘要、投稿信应准确表述对照和统计依据。[结果报告](https://journals.plos.org/plosone/s/submission-guidelines#loc-statistical-reporting) | 摘要及信以一句话并称六种基线；§3.1 分别报告三种主要基线和三种辅助基线，使用不同的比较家族。 | 需作者确认 | Claude 对照 K3 登记及归档表，确认两组结论的措辞是否应分别限定；保持原统计量。 |
| 系统录入题名、摘要、作者与声明，选择稿件类型和分类，最后核准转换 PDF。[PLOS 投稿步骤](https://journals.plos.org/plosone/s/submit-now) | 本地已备主稿、投稿信、5 张主图及 9 个补充附件。投稿信含 DOI 和代码地址占位符。系统分类、最终日期、利益关系、版权来源、费用及编译 PDF 尚须本人确认。 | 需作者确认 | 通讯作者选择 Research Article 和学科分类，逐项填报，复核图片署名/许可、附件顺序及编译后稿件，再决定提交。 |
| 根据稿件类型选择上传格式；LaTeX 源件规则适用于 LaTeX 投稿。[LaTeX 指南](https://journals.plos.org/plosone/s/latex) · [附件提交](https://journals.plos.org/plosone/s/submit-now) | 本稿交付可编辑 DOCX，公式也在 Word 中可编辑。 | 符合 | 投稿文件类型选 Manuscript；无需额外生成 TeX 稿。 |

### 交 Claude 与作者处理

1. **摘要、方法、致谢与图注。** 展开首现缩写并简化摘要中的方法细节。按实际记录补全 AI 工具名、用途、影响及作者的核验方式。涉及用 AI 制图的图注由作者确认并补充。
2. **§2.3、§2.5、§3.1 与补表。** 核对 40 盒样本量依据、检验方向及 Holm 家族、缺测与异常处理、统计软件版本、确切统计量和主要结论的适用范围。证据以 K3 登记和归档结果为准。
3. **参考文献。** 核实六条会议条目对应的正式版本以及 DINOv2 的实际引用版本。正文引文与文后列表已逐条对应。
4. **投稿人与归档。** 作者确认单位标准地址、通讯作者 ORCID、与 PLOS 的沟通史及 2–5 位候选 Academic Editors。取得 DOI 后联动稿件、补充材料、投稿信与系统声明，分别核验审稿期间的访问方式和发表时的公开下载。
