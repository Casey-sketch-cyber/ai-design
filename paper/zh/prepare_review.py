"""Typeset the Chinese review copy alongside the illustrated English manuscript."""
import argparse
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
# Anchors are headings, floats or the last equation on the preceding English page.
# The Chinese copy can use different line spacing while preserving the same page turns.
PAGE = {
    "1.": (11.5, 18), "fig2": (11.5, 17), "2.2": (11.5, 17),
    "after1": (11.5, 16), "3.4.2": (11, 14.2), "after10": (11.5, 17),
    "4.1.2": (11, 15.5), "after16": (12.5, 20), "fig3": (11.5, 17),
    "table1": (12, 19), "fig4": (12, 19), "4.3": (12, 18),
    "table2": (10.5, 14), "5.": (11.5, 17),
}
FIG_HEIGHT = {1: .35, 2: .39, 3: .8, 4: .59, 5: .68}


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
           r"\renewcommand{\arraystretch}{" + ("1.65" if number == 1 else "1.35") + "}",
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
    out = [r"\pdfbookmark[0]{参考文献}{refs}\begingroup\reviewsize{10.5}{13}\raggedright",
           chunks[0], r"\setlength{\itemsep}{5pt}"]
    for n, item in enumerate(chunks[1:], 1):
        if n in (7, 21, 37, 52):
            out.append(r"\clearpage")
        out.append(r"\bibitem" + item)
    out.append(r"\endgroup\bigskip\reviewsize{12}{19}")
    return "\n".join(out)


def prepare(work):
    md = (HERE / "manuscript-zh.md").read_text(encoding="utf-8")
    english = (HERE.parent / "latex/main.tex").read_text(encoding="utf-8")
    bbl = (work / "main.bbl").read_text(encoding="utf-8")
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bbl)
    equations = re.findall(r"\\begin\{equation\}.*?\\end\{equation\}", english, re.S)
    # The English BibTeX run and figure files are shared by both PDFs.
    md = re.sub(r"## 参考文献.*?## 补充信息", "## 参考文献\n\n## 补充信息", md, flags=re.S)
    md = re.sub(r"^> 图件链接：.*$", "", md, flags=re.M)
    figures = {int(n): cap for n, cap in re.findall(r"^【图 (\d+)：(.*)】$", md, re.M)}
    md = re.sub(r"^【图 \d+：.*】$", "", md, flags=re.M)
    md = re.sub(r"^【(S\d+ Fig)：(.*)】$", r"**\1.** \2", md, flags=re.M)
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
    title, short, name, *affiliations = blocks[:7]
    out = [r"\vspace*{12pt}{\sffamily\bfseries\reviewsize{20}{29}" +
           title.removeprefix("# ").replace("：", r"\\", 1) + r"\par}",
           r"{\color{muted}\reviewsize{11}{16}" + tex[short] + r"\par}\bigskip",
           r"{\reviewsize{14}{19}" + tex[name] + r"\par}\smallskip",
           r"{\reviewsize{11.5}{17}" + r"\\{}".join(tex[a] for a in affiliations) + r"\par}",
           r"\bigskip\reviewsize{13.5}{22}"]
    eq = num = 0
    for i, block in enumerate(blocks[7:]):
        if block == "## 参考文献":
            out.append(bibliography(bbl))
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
            out.extend([formula, page(f"after{eq}")])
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
        else:
            out.append(tex[block] + r"\par")
            for n in list(figures):
                if f"**图 {n}**" in block:
                    out.append(page(f"fig{n}"))
                    if n == 3:
                        out.append(r"\vspace*{\fill}")
                    out.append(rf"\illustration{{{n}}}{{{FIG_HEIGHT[n]}}}{{{tex[figures.pop(n)]}}}")
                    if n == 3:
                        out.append(r"\vfill")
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
    en, zh = locations("main-reading"), locations("main-reading-zh")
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
