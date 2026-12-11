"""Compare the manuscript text, citation keys and table cells across Markdown and TeX."""
import argparse
import difflib
import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent


def parse(text, fmt, pandoc):
    process = subprocess.run(
        [pandoc, "--from", fmt, "--to", "json"],
        input=text.encode(), stdout=subprocess.PIPE, check=True,
    )
    return json.loads(process.stdout)["blocks"]


def normalized(text):
    """Preserve case, signs, numbers and punctuation; equate typographic encodings."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "\u00ad": ""}))
    text = re.sub(r"\\(?:mathrm|operatorname|text|mathit|mathbf)\s*\{([^{}]*)\}", r"\1", text)
    symbols = {"Delta": "Δ", "alpha": "α", "gamma": "γ", "sigma": "σ", "times": "×",
               "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "uparrow": "↑", "downarrow": "↓",
               "in": "∈", "log": "log", "ln": "ln", "max": "max", "lvert": "|", "rvert": "|"}
    text = re.sub(r"\\([A-Za-z]+)", lambda m: symbols.get(m[1], m[0]), text)
    text = re.sub(r"(?<=[_^])\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\([_%#&{}])", r"\1", text)
    text = re.sub(r"Δ\s*E_00", "ΔE00", text)
    text = text.replace("−", "-")
    return re.findall(r"[^\W_]+|[^\w\s]|_", text, re.UNICODE)


def inline(nodes):
    result = []
    for node in nodes:
        kind, val = node["t"], node.get("c")
        if kind == "Str":
            result.append(val)
        elif kind in {"Space", "SoftBreak", "LineBreak"}:
            result.append(" ")
        elif kind in {"Code", "Math"}:
            result.append(val[1] + (" " if kind == "Math" and re.search(r"\\[A-Za-z]+$", val[1]) else ""))
        elif kind == "Cite":
            result.append("[" + ",".join("@" + q["citationId"] for q in val[0]) + "]")
        elif kind in {"Link", "Image", "Span"}:
            result.append(inline(val[1]))
        elif kind in {"Strong", "Emph", "SmallCaps", "Underline", "Superscript", "Subscript"}:
            result.append(inline(val))
        elif kind == "Quoted":
            delimiter = "'" if val[0]["t"] == "SingleQuote" else '"'
            result.append(delimiter + inline(val[1]) + delimiter)
        else:
            raise ValueError(f"Unrecognized inline element {kind}: {val}")
    return "".join(result)


class Extraction:
    def __init__(self, blocks):
        self.passages = []
        self.tables = []
        self.figures = 0
        self.read(blocks)

    def add(self, text):
        tokens = normalized(text)
        if tokens:
            self.passages.append(tokens)

    def read(self, blocks):
        for block in blocks:
            kind, val = block["t"], block.get("c")
            if kind in {"Para", "Plain"}:
                self.add(inline(val))
            elif kind == "Header":
                self.add(inline(val[2]))
            elif kind == "Div":
                self.read(val[1])
            elif kind == "OrderedList":
                for number, item in enumerate(val[1], val[0][0]):
                    self.add(f"{number}.")
                    self.read(item)
            elif kind == "Figure":
                self.figures += 1
                self.add(f"Fig {self.figures}.")
                self.read(val[1][1])
            elif kind == "Table":
                if val[1][1]:
                    self.add(f"Table {len(self.tables) + 1}.")
                    self.read(val[1][1])
                rows = val[3][1].copy()
                for body in val[4]:
                    rows.extend(body[2] + body[3])
                rows.extend(val[5][1])
                table = []
                for _, row in rows:
                    table.append([normalized(" ".join(inline(b["c"]) for b in cell[4])) for cell in row])
                self.tables.append(table)
                self.add(f"GRID {len(self.tables)}")
            else:
                raise ValueError(f"Unrecognized block {kind}: {val}")


def body_for_pandoc(tex):
    body = tex.split(r"\begin{document}", 1)[1].split(r"\end{document}", 1)[0]
    body = re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", r"\\section*{References}", body, flags=re.S)
    refs = {label: str(i) for kind in ("fig", "table")
            for i, label in enumerate(re.findall(r"\\label\{(" + kind + r"\d+)\}", body), 1)}
    body = re.sub(r"\\ref\{([^}]+)\}", lambda m: refs[m[1]], body)
    supporting = {label: title.rstrip(".") for title, label in
                  re.findall(r"\\paragraph\*\{([^{}]+)\}\s*\\label\{([^{}]+)\}", body)}
    body = re.sub(r"\\nameref\{([^}]+)\}", lambda m: supporting[m[1]], body)
    # Pandoc suppresses figure captions without images, table notes, and parts of
    # numeric cells in dimensioned column specifications. Expose their visible
    # text and leave the editable cells to its normal tabular reader.
    for kind, display in (("figure", "Fig"), ("table", "Table")):
        count = 0
        def unwrap(match):
            nonlocal count
            count += 1
            contents = re.sub(r"(?m)^\\centering(?:\\includegraphics.*)?$|^\\label\{.*?\}$|^\\footnotesize$|^\\setlength\{\\tabcolsep\}.*$", "", match[1])
            cap = re.compile(r"(?m)^\\caption\{(.*)\}$")
            if len(cap.findall(contents)) != 1:
                raise ValueError("Expected a caption for every " + kind)
            contents = cap.sub(lambda m: f"{display} {count}. " + m[1] + "\n\n", contents)
            if kind == "table":
                spec = re.compile(r"(?m)^\\begin\{tabular\}\{(.*)\}$")
                def replace_spec(m):
                    columns = m[1].count(r"\arraybackslash")
                    if not columns:
                        raise ValueError("Unexpected table column declaration")
                    return r"\begin{tabular}{" + "l" * columns + "}"
                contents = spec.sub(replace_spec, contents)
                contents = contents.replace(r"\end{tabular}", r"\end{tabular}" + "\n\n")
            return "\n\n" + contents + "\n\n"
        body = re.sub(r"\\begin\{" + kind + r"\}\[H\](.*?)\\end\{" + kind + r"\}", unwrap, body, flags=re.S)
    body = re.sub(r"\\allowbreak\{\}|\\smallskip|\\raggedright", "", body)
    return body

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tex", type=Path, default=HERE / "main.tex")
    cli.add_argument("--markdown", type=Path, default=HERE.parent / "manuscript.md")
    cli.add_argument("--report-dir", type=Path)
    args = cli.parse_args()
    md, tex = args.markdown.read_text(encoding="utf-8-sig"), args.tex.read_text(encoding="utf-8-sig")
    keys = re.findall(r"(?<![\w.])@([\w:-]+)", md)
    bibkeys = re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^{}]+)\}", tex)
    if list(dict.fromkeys(keys)) != bibkeys:
        raise ValueError("Bibliography keys/order differ from Markdown first use")
    md_links = re.findall(r"\]\((https?://[^)\s]+)\)", md)
    tex_body = tex.split(r"\begin{document}", 1)[1].split(r"\begin{thebibliography}", 1)[0]
    tex_si = tex.split(r"\end{thebibliography}", 1)[1]
    tex_links = re.findall(r"\\href\{(https?://[^{}]+)\}", tex_body + tex_si)
    if md_links != tex_links:
        raise ValueError("Visible hyperlink destinations or ordering differ")
    supplement_names = re.findall(r"^## (S\d+ (?:Text|Table|Data|Fig))\.",
                                  (args.markdown.parent / "supporting-information.md").read_text(encoding="utf-8-sig"), re.M)
    tex_names = re.findall(r"\\paragraph\*\{(S\d+ (?:Text|Table|Data|Fig))\.\}", tex_si)
    if supplement_names != tex_names:
        raise ValueError("Supporting attachment names/order differ from supporting-information.md")
    body = body_for_pandoc(tex)
    engine = os.environ.get("PANDOC", "pandoc")
    source = Extraction(parse(md, "markdown", engine))
    target = Extraction(parse(body, "latex", engine))
    if source.tables != target.tables:
        for i, (a, b) in enumerate(zip(source.tables, target.tables), 1):
            if a != b:
                print(f"Table {i}: expected {len(a)} rows; found {len(b)}")
                for j, (x, y) in enumerate(zip(a, b), 1):
                    for k, (v, w) in enumerate(zip(x, y), 1):
                        if v != w:
                            print(f"  Row {j}, cell {k}: {v} != {w}")
        raise ValueError("Table contents differ")
    stream = [token for p in target.passages for token in p]
    diffs, pos = [], 0
    for i, para in enumerate(source.passages, 1):
        rendered = stream[pos:pos + len(para)]
        if rendered != para:
            diffs.append(i)
        pos += len(para)
    if args.report_dir:
        args.report_dir.mkdir(parents=True, exist_ok=True)
        expected = [x for p in source.passages for x in p]
        patch = difflib.unified_diff(expected, stream, "Markdown", "LaTeX", lineterm="")
        (args.report_dir / "content.diff").write_text("\n".join(patch), encoding="utf-8")
    if diffs or pos != len(stream):
        raise ValueError(f"Text differs, first source block {diffs[0] if diffs else 'after end'}")
    print(f"{len(source.passages)} source blocks; {len(stream)} tokens; {len(keys)} citation occurrences; "
          f"{len(bibkeys)} bibliography entries.")
    print(f"{len(tex_links)} external manuscript links; {len(tex_names)} supporting attachment labels in order.")
    print("Table sizes including headers:", [(len(t), len(t[0])) for t in source.tables],
          "cells:", sum(len(row) for table in source.tables for row in table))


if __name__ == "__main__":
    main()
