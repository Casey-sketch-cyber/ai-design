# 全开放获取期刊的收稿至录用时间

2026-12-30。补充[原期刊调研](JOURNALS.md)，聚焦非 MDPI 的计算机视觉、生成设计及综合型期刊。这里的顺序用于比较，不代表已选定投稿期刊。

## 六本候选刊的 146 篇样本

以扩散模型、图像生成、纹理和视觉计算为线索，从近期出版或在线发表的论文中选取公开收稿、录用日期的样本。直接相关论文少时扩至图像识别、检测等任务。日期来自论文出版页、论文 PDF、出版商交存的 Crossref 记录或 PubMed 的稿件历史。按 DOI 去重，逐篇用录用日期减去收稿日期，得到自然日数，含作者修回用时。[逐篇日期和 DOI](journal-times-2026-12.csv) 可用于复算。各刊用时单位为天。

| 期刊 | 篇数 | 中位数 | 范围 | 90 天内录用的样本 | 仅 2026 年录用的中位数（篇数） |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Computers, Materials &amp; Continua (CMC)](https://www.techscience.com/cmc/info/journal_overview) | 18 | 73.5 | 44–101 | 17/18 | 73.5（18） |
| [IEEE Access](https://ieeeaccess.ieee.org/about/rapid-peer-review/) | 18 | 28.5 | 6–61 | 18/18 | 28（16） |
| [Journal of King Saud University Computer and Information Sciences (JKSUCIS)](https://link.springer.com/journal/44443) | 39 | 82 | 31–296 | 23/39 | 82（39） |
| [IET Image Processing](https://onlinelibrary.wiley.com/journal/17519667) | 23 | 101 | 40–320 | 8/23 | 102（22） |
| [Scientific Reports](https://www.nature.com/srep/about) | 30 | 107.5 | 38–459 | 8/30 | 107.5（30） |
| [PLOS ONE](https://journals.plos.org/plosone/s/criteria-for-publication) | 18 | 144.5 | 66–669 | 2/18 | 138（15） |

这组样本只涵盖已经录用的论文，选题和时间窗口也不完全相同。90 天内的样本占比无法估计新投稿的录用概率。首轮决定可能包含直接拒稿，外审后决定也可能要求修回。

- [CMC 的 2025 年统计](https://www.techscience.com/cmc/info/journal_overview)给出外审后首次决定平均 25 天、录用平均 71 天、录用率 25%。[文物海报生成](https://www.techscience.com/cmc/v86n1/64411/html)可作为投稿范围的参考，未加入表中样本。
- [IEEE Access 的评审规则](https://ieeeaccess.ieee.org/authors/stages-of-peer-review/)明确收稿日只对应最终获录用的那次投稿，不能据此还原之前的拒稿及修改时间。该刊已发表[饼干包装设计研究](https://ieeexplore.ieee.org/abstract/document/11655655)。
- JKSUCIS 的[黎锦二维纹样到三维结构](https://link.springer.com/article/10.1007/s44443-026-01444-5)历时 109 天。IET Image Processing 的[结构引导图像修复](https://doi.org/10.1049/ipr2.70430)历时 132 天。
- 与本研究密切相关的另一项工作是[商业包装的保版式换色与印刷约束](https://link.springer.com/article/10.1007/s44163-026-02848-y)。该研究发表于 [Discover Artificial Intelligence](https://link.springer.com/journal/44163)，收稿到录用 91 天。其目标是色彩编辑，本研究关注折后相邻边界与平面裁切线外的图像延拓。

索引和收录状态会变动。正式选刊前请按 ISSN 复核 [Master Journal List](https://mjl.clarivate.com/home) 及单位当期要求。
