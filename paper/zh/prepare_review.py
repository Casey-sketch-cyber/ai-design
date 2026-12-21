"""Typeset the Chinese review copy alongside the illustrated English manuscript."""
import argparse
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
# Each anchor starts a page at a heading, equation, table or figure.
PAGE = {
    "fig1": (13.2, 21), "fig2": (12, 18), "2.2": (12, 18),
    "before1": (12.5, 20), "3.4": (11.8, 17.5), "before9": (11.5, 16),
    "4.": (12.2, 19), "before14": (11.4, 16.8), "analysis": (11, 15),
    "fig3": (12.5, 20), "fig4": (11.5, 17), "4.3": (12, 18),
    "table2": (11.3, 17), "table3": (11, 15), "作者贡献": (11, 15),
}
FIG_HEIGHT = {1: .43, 2: .39, 3: .70, 4: .645, 5: .66}


def page(key):
    if key not in PAGE:
        return ""
    size, leading = PAGE[key]
    return rf"\reviewpage{{{size}}}{{{leading}}}"


def inlines(fields, keys, english):
    """Convert one batch of Markdown fragments without losing table cell boundaries."""
    result = subprocess.check_output(
        [os.environ.get("PANDOC", "pandoc"), "-f", "markdown", "-t", "latex", "--wrap=none"],
        input="\n\n".join("Z " + s for s in fields).encode(),
    ).decode().replace("\r", "")
    lines = [s.removeprefix("Z ") for s in result.splitlines() if s]
    if len(lines) != len(fields):
        raise ValueError("Pandoc split an inline fragment. Check paragraph and table boundaries.")

    cited = []

    def citation(match):
        group = []
        for part in match[1].split(","):
            endpoints = [int(n) for n in part.split("--")]
            group.extend(keys[endpoints[0]-1:endpoints[-1]])
        cited.append(",".join(group))
        return r"\cite{" + cited[-1] + "}"

    mapping = {r"\ul{": r"\underline{", "ΔE00": r"\(\Delta E_{00}\)",
               "↓": r"\(\downarrow\)", "↑": r"\(\uparrow\)", "→": r"\(\to\)",
               r"\texttt{": r"\textrm{"}
    converted = {}
    for source, tex in zip(fields, lines):
        for old, new in mapping.items():
            tex = tex.replace(old, new)
        tex = re.sub(r"\{\[\}([1-9][\d,\-]*)\{\]\}", citation, tex)
        tex = re.sub(r"\\textbf\{(图|表) (\d+)\}", lambda m:
                     r"\hyperref[" + ("fig" if m[1] == "图" else "table")
                     + m[2] + "]{" + m[0] + "}", tex)
        converted[source] = tex
    if cited != re.findall(r"\\cite\{([^}]+)\}", english):
        raise ValueError("Chinese citation groups differ from the English manuscript.")
    return converted


def check_tables(english, chinese):
    """Compare numerical cells including signs, exponents, stars and emphasis."""
    def values(source):
        for n, block in enumerate(re.findall(r"\\begin{tabular}(.*?)\\end{tabular}", source, re.S), 1):
            rows = [line for line in block.splitlines() if " & " in line]
            for line in rows[1:]:
                row = line.removesuffix(r"\\").strip().split(" & ")
                cells = row[3:7] if n == 2 else row[1:]
                for value in cells:
                    text = re.sub(r"\\boldsymbol\{([^}]+)\}", r"\1", value)
                    text = text.replace(r"\(", "").replace(r"\)", "").replace("−", "-")
                    yield text.replace("{[}", "[").replace("{]}", "]")
    if list(values(english)) != list(values(chinese)):
        raise ValueError("Table values or emphasis differ between manuscripts.")


def table(rows, number, tex):
    cols = "lllrrrcc" if number == 2 else "l" + "r" * (len(rows[0])-1)
    out = [r"\begingroup\setlength{\tabcolsep}{4pt}",
           r"\renewcommand{\arraystretch}{" + ("1.36" if number == 1 else "1.35") + "}",
           r"\resizebox{\linewidth}{!}{\begin{tabular}{@{}" + cols + r"@{}}\toprule"]
    for i, row in enumerate(rows):
        if len(row) != len(cols):
            raise ValueError(f"Inconsistent column count in Table {number}")
        cells = [tex[x] for x in row]
        if not i:
            cells = [r"\textbf{" + cell + "}" for cell in cells]
        out.append(" & ".join(cells) + r" \\")
        if not i:
            out.append(r"\midrule")
    out.append(r"\bottomrule\end{tabular}}\par\endgroup")
    return "\n".join(out)


def bibliography(bbl):
    chunks = bbl.split(r"\bibitem")
    out = [r"\pdfbookmark[0]{参考文献}{refs}\begingroup\reviewsize{8.8}{10.4}\raggedright",
           chunks[0], r"\setlength{\itemsep}{2pt}\setlength{\parsep}{0pt}"]
    for n, item in enumerate(chunks[1:], 1):
        if n in (13, 38):
            out.append(r"\clearpage")
        out.append(r"\bibitem" + item)
    out.append(r"\endgroup\bigskip\reviewsize{12}{19}")
    return "\n".join(out)


def format_review(md):
    """Apply the journal headings to the existing private review translation at build time."""
    md = re.sub(r"短题名：.*?\n\n", "", md)
    keywords = "**关键词**　折叠包装、扩散模型、刀版、接缝连续性、印刷出血、循环填充、图像外扩"
    md = md.replace("## 1. 引言", keywords + "\n\n## 1. 引言")
    main, tail = md.split("## 数据可用性")
    statements, si = tail.split("## 补充信息")
    statements = statements.split("## 参考文献")[0]
    md = main + "## 补充材料" + si + """
## 作者贡献

研究构思由 Z.L. 负责，方法设计由 T.Z. 和 Z.L. 共同完成，初稿撰写、审阅与修订由 T.Z. 负责。全体作者均已阅读并同意论文的发表版本。

## 经费来源

本研究获深圳职业技术大学博士后科研启动基金资助（项目编号 6026331014K）。论文版面费（APC）由同一项目资助。

## 伦理审查声明

不适用。

## 知情同意声明

不适用。

## 数据可用性""" + statements + """## 利益冲突

作者声明不存在利益冲突。

## 参考文献
"""
    return re.sub(r"\b(S[1-4]) (Text|Fig|Table|Data)\b",
                  lambda m: ("Figure" if m[2] == "Fig" else m[2]) + " " + m[1], md)


def prepare(work):
    md = (HERE / "manuscript-zh.md").read_text(encoding="utf-8")
    md = format_review(md)
    english = (HERE.parent / "latex/main.tex").read_text(encoding="utf-8")
    bbl = (work / "references.tex").read_text(encoding="utf-8")
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bbl)
    equations = re.findall(r"\\begin\{equation\}.*?\\end\{equation\}", english, re.S)
    # The English BibTeX run and figure files are shared by both PDFs.
    md = re.sub(r"^> 图件链接：.*$", "", md, flags=re.M)
    figures = {int(n): cap for n, cap in re.findall(r"^【图 (\d+)：(.*)】$", md, re.M)}
    md = re.sub(r"^【图 \d+：.*】$", "", md, flags=re.M)
    md = re.sub(r"^【(Figure S\d+)：(.*)】$", r"**\1.** \2", md, flags=re.M)
    blocks = re.split(r"\n\s*\n", md.strip())
    fields, tables = [], {}
    for block in blocks:
        if block.startswith("|"):
            rows = [[s.strip() for s in line.strip("|").split("|")]
                    for i, line in enumerate(block.splitlines()) if i != 1]
            tables[block] = rows
            fields.extend(cell for row in rows for cell in row)
        elif block.startswith("1. "):
            fields.extend(line.split(". ", 1)[1] for line in block.splitlines())
        elif block.startswith("**表 "):
            fields.append(block.split(". ", 1)[1][:-2])
        elif not block.startswith(("#", "$$")):
            fields.append(block)
    tex = inlines(fields + list(figures.values()), keys, english)
    title, name, *affiliations = blocks[:6]
    out = [r"\vspace*{12pt}{\sffamily\bfseries\reviewsize{20}{29}" +
           title.removeprefix("# ").replace("：", r"\\", 1) + r"\par}",
           r"{\reviewsize{14}{19}" + tex[name] + r"\par}\smallskip",
           r"{\reviewsize{11.5}{17}" + r"\\{}".join(tex[a] for a in affiliations) + r"\par}",
           r"\bigskip\reviewsize{11.5}{17}"]
    eq = num = 0
    for i, block in enumerate(blocks[6:]):
        if block == "## 参考文献":
            out.append(bibliography(bbl))
        elif block in ("## 作者贡献", "## 经费来源", "## 伦理审查声明", "## 知情同意声明", "## 数据可用性", "## 致谢", "## 利益冲突"):
            text = block.removeprefix("## ")
            out.extend([page(text), rf"\pdfbookmark[0]{{{text}}}{{section.{i}}}\textbf{{{text}}}\quad%"])
        elif block.startswith("#"):
            prefix, text = block.split(" ", 1)
            depth = len(prefix)-2
            out.extend([page(text.split()[0]),
                        rf"\heading{{{depth}}}{{{i}}}{{{(16, 13, 12)[depth]}}}{{{text}}}"])
        elif block.startswith("$$"):
            eq += 1
            formula = equations[eq-1]
            body = formula.split(r"\begin{equation}")[1].split(r"\label")[0]
            if "".join(block[2:-2].split()) != "".join(body.split()) + rf"\qquad({eq})":
                raise ValueError(f"Equation {eq} differs from main.tex")
            out.extend([page(f"before{eq}"), formula])
        elif block.startswith("1. "):
            out.append(r"\begin{enumerate}\setlength{\itemsep}{3pt}\setlength{\parsep}{0pt}")
            out.extend(r"\item " + tex[s.split(". ", 1)[1]] for s in block.splitlines())
            out.append(r"\end{enumerate}")
        elif block.startswith("**表 "):
            num += 1
            if not block.startswith(f"**表 {num}. "):
                raise ValueError(f"Expected Table {num} in the translation.")
            heading = block.split(". ", 1)[1][:-2]
            out.extend([page(f"table{num}"), rf"\tabletitle{{{num}}}{{{tex[heading]}}}"])
        elif block in tables:
            out.append(table(tables[block], num, tex))
        elif block.startswith("*注*"):
            out.append(r"{\reviewsize{9.5}{12.5}" + tex[block] + r"\par}\medskip")
            if num == 1:
                out.extend([page("fig3"), rf"\illustration{{3}}{{{FIG_HEIGHT[3]}}}{{{tex[figures.pop(3)]}}}"])
        else:
            if block.startswith("分析单位是简报"):
                out.append(page("analysis"))
            out.append(tex[block] + r"\par")
            for n in list(figures):
                if n != 3 and f"**图 {n}**" in block:
                    out.extend([page(f"fig{n}"), rf"\illustration{{{n}}}{{{FIG_HEIGHT[n]}}}{{{tex[figures.pop(n)]}}}"])
    if figures or eq != len(equations) or num != len(tables):
        raise ValueError("Unplaced figure, equation or table in the Chinese manuscript.")
    template = (HERE / "review-template.tex").read_text(encoding="utf-8")
    document = template.replace("% CONTENT", "\n".join(out))
    check_tables(english, document)
    (work / "main-reading-zh.tex").write_text(document, encoding="utf-8")


def check(work):
    def locations(stem):
        aux = (work / (stem + ".aux")).read_text(encoding="utf-8")
        return dict(re.findall(r"\\newlabel\{(eq:[^}]+|fig\d+|table\d+|LastPage|endpage)\}"
                               r"\{\{[^{}]*\}\{(\d+)\}", aux))
    en, zh = locations("main"), locations("main-reading-zh")
    zh["LastPage"] = zh.pop("endpage")
    if en != zh:
        diff = [(k, en.get(k), zh.get(k)) for k in sorted(en.keys() | zh.keys()) if en.get(k) != zh.get(k)]
        raise ValueError(f"Review page mismatch (label, English, Chinese): {diff}")
    print(f"Matched {len(en)-1} figure, table and equation locations across {en['LastPage']} pages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    (check if args.check else prepare)(args.work)
