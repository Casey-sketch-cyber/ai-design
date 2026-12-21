# Electronics 投稿包

解压交付用的外层 ZIP，从中取出投稿文件。按 [Electronics 作者指南](https://www.mdpi.com/journal/electronics/instructions)保留内层 LaTeX ZIP，按系统字段分别上传主稿、投稿信和补充材料。

| 文件 | 用途 |
| --- | --- |
| `DieLineDiff-Electronics.pdf` | 18 页英文稿，已嵌入五张图和三张表 |
| `DieLineDiff-Electronics-LaTeX.zip` | 编辑部可直接编译的完整源码 |
| `Cover-Letter.docx` | 一页英文[投稿信](cover-letter.md) |
| `Supplementary-Materials/Text_S1.docx` | 折痕诊断 |
| `Supplementary-Materials/Table_S1.xlsx` 至 `Table_S4.xlsx` | 四份结果工作簿 |
| `Supplementary-Materials/Figure_S1.tif`、`Figure_S2.pdf`、`Figure_S3.tif` | 三张补充图，第二张包含两页 |
| `Supplementary-Materials/Data_S1.zip` | 最小底层数据及清单 |

## 构建

1. 按[编译说明](../latex/README.md)构建，运行 `bash paper/submission/build.sh` 可从 Markdown 重建投稿信。
2. 使用已核对的九件 MDPI 附件作为输入目录。上传版文档和工作簿采用 Text S1、Table S1 等编号。数据包仅同步 README 标题及其摘要值。三份图件沿用[原文件](https://github.com/Casey-sketch-cyber/ai-design/blob/c36403350840c540c36ed64c35b46c4add190d94/paper/submission/README.md#file-manifest)，只改文件名。源数据和旧版本的生成脚本沿用原始命名。
3. 运行下列命令，`SI_DIR` 指向上一步的附件目录，`OUT_DIR` 指向交付目录。脚本只打包上表的 12 个文件，另行复制本地中文核对稿。

```sh
python paper/submission/package_electronics.py --supplements "$SI_DIR" --output "$OUT_DIR"
```

本次交付共 12 件英文投稿文件，九件附件与 12 月 17 日版本逐字节一致。正文与投稿信均保留[公开数据集](https://zenodo.org/records/25077557)的直达链接和 DOI。投稿前请核对[作者确认项](CHECKLIST.md)。[原期刊格式审计](PLOS-FORMAT-AUDIT.md)仅留作历史记录。
