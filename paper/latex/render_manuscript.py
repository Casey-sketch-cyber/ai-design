"""Fill the PLOS template from the manuscript's Pandoc AST; retain editable tables."""

import argparse
import json
import os
import re
import subprocess
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent

# Percentages of the official body width, including tabular padding.
TABLE_WIDTHS = {
    1: (18, 12, 14, 13, 11, 8, 12, 12),
    2: (9, 17, 13, 9, 11.5, 17.5, 13, 10),
    3: (16, 10, 11, 11, 11, 8, 11, 12, 10),
}

TEX = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "&": r"\&",
    "#": r"\#", "_": r"\_", "$": r"\$", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}", "×": r"\(\times\)", "↑": r"\(\uparrow\)",
    "↓": r"\(\downarrow\)", "³": r"\textsuperscript{3}", "−": r"\(-\)",
    "ΔE00": r"\(\Delta E_{00}\)", "Δ": r"\(\Delta\)",
}
ESCAPES = re.compile("|".join(re.escape(s) for s in TEX))


def escaped(value):
    return ESCAPES.sub(lambda match: TEX[match[0]], value)


def identifier(value):
    # Long model IDs and filenames need legal break points in the narrow cover/body.
    chunks = re.split(r"([/_-])", value) if len(value) > 22 else [value]
    return "".join(escaped(s) + (r"\allowbreak{}" if s in {"/", "_", "-"} else "")
                   for s in chunks)


def inline(nodes):
    parts = []
    for token in nodes:
        kind, val = token["t"], token.get("c")
        if kind == "Str":
            parts.append(escaped(val))
        elif kind in {"Space", "SoftBreak", "LineBreak"}:
            parts.append(" ")
        elif kind in {"Strong", "Emph", "Superscript", "Subscript"}:
            macro = {"Strong": "textbf", "Emph": "emph", "Superscript": "textsuperscript",
                     "Subscript": "textsubscript"}[kind]
            value = inline(val)
            match = re.fullmatch(r"(Fig|Table) ([0-9]+)", value)
            if match:
                label, number = match.groups()
                value = label + r"~\ref{" + label.lower() + number + "}"
            elif re.fullmatch(r"S\d+ (?:Fig|Table|Text|Data)", value):
                value = r"\nameref{" + value.replace(" ", "_") + "}"
            parts.append("\\" + macro + "{" + value + "}")
        elif kind == "Code":
            parts.append(identifier(val[1]))
        elif kind == "Math" and val[0]["t"] == "InlineMath":
            parts.append(r"\(" + val[1] + r"\)")
        elif kind == "Cite":
            if any(x["citationPrefix"] or x["citationSuffix"] or
                   x["citationMode"]["t"] != "NormalCitation" for x in val[0]):
                raise ValueError("Unexpected citation form")
            parts.append(r"\cite{" + ",".join(x["citationId"] for x in val[0]) + "}")
        elif kind == "Link":
            target = val[2][0].replace("%", r"\%").replace("#", r"\#")
            if " " in target:
                raise ValueError(f"Invalid link: {target}")
            parts.append(r"\href{" + target + "}{" + inline(val[1]) + "}")
        elif kind == "Quoted":
            quotes = ("‘", "’") if val[0]["t"] == "SingleQuote" else ("“", "”")
            parts.append(quotes[0] + inline(val[1]) + quotes[1])
        else:
            raise ValueError(f"Unsupported inline element: {kind}")
    return "".join(parts)


def table_tex(number, title, grid, note):
    widths = TABLE_WIDTHS[number]
    _, caption, cols, head, bodies, foot = grid
    if caption != [None, []] or len(cols) != len(widths) or foot[1]:
        raise ValueError(f"Unexpected structure in Table {number}")
    rows = list(head[1])
    for _, _, intermediate, body in bodies:
        rows.extend(intermediate + body)
    spec = "".join(r">{\raggedright\arraybackslash}p{\dimexpr"
                   + f"{width / 100:.3f}" + r"\linewidth-2\tabcolsep\relax}" for width in widths)
    lines = [r"\begin{table}[H]", r"\centering", r"\caption{" + title + "}",
             rf"\label{{table{number}}}", r"\footnotesize", r"\setlength{\tabcolsep}{2pt}",
             r"\begin{tabular}{" + spec + "}", r"\hline"]
    for i, (_, cells) in enumerate(rows):
        if len(cells) != len(cols) or any(cell[2:4] != [1, 1] for cell in cells):
            raise ValueError(f"Unexpected merged/empty cell in Table {number}")
        values = []
        for cell in cells:
            blocks = cell[4]
            if len(blocks) != 1 or blocks[0]["t"] not in {"Plain", "Para"}:
                raise ValueError("Unsupported table cell")
            text = inline(blocks[0]["c"])
            values.append(r"\textbf{" + text + "}" if i < len(head[1]) else text)
        lines.append(" & ".join(values) + r" \\")
        if i + 1 == len(head[1]):
            lines.append(r"\hline")
    lines.extend([r"\hline", r"\end{tabular}", r"\par\smallskip", r"\raggedright " + note,
                  r"\end{table}"])
    return "\n".join(lines)


def manuscript(blocks, bbl, reading):
    if blocks[0]["t"] != "Header" or blocks[0]["c"][0] != 1:
        raise ValueError("Missing title")
    result = [r"\begin{document}", r"\vspace*{0.2in}", r"\begin{flushleft}",
              r"{\Large\textbf{" + inline(blocks[0]["c"][2]) + "}}", ""]
    pos = 1
    while blocks[pos]["t"] == "Para":
        result.extend([inline(blocks[pos]["c"]), ""])
        pos += 1
    if inline(blocks[pos]["c"][2]) != "Abstract":
        raise ValueError("Missing abstract after title page")
    result.append(r"\end{flushleft}")
    found_figs, found_tables = [], []
    supporting = False
    for index in range(pos, len(blocks)):
        node = blocks[index]
        kind, val = node["t"], node["c"]
        if kind == "Header":
            depth, _, contents = val
            title = inline(contents)
            if title == "1. Introduction":
                result.extend([r"\clearpage", r"\newgeometry{top=0.85in,left=1in,right=1in,footskip=0.75in}",
                               r"\linenumbers"])
            if title == "References":
                result.extend([r"\nolinenumbers", bbl if bbl else r"\bibliography{references}"])
                continue
            if title == "Supporting information":
                supporting = True
                result.append(r"\linenumbers")
            command = {2: "section", 3: "subsection", 4: "subsubsection"}[depth]
            result.append("\\" + command + "*{" + title + "}")
        elif kind == "Para":
            text = inline(val)
            if supporting:
                label = re.match(r"^\\textbf\{(S\d+ (?:Text|Table|Data|Fig))\. ", text)
                if not label:
                    raise ValueError("Supplementary caption missing its label")
                name = label[1]
                result.extend([r"\paragraph*{" + name + ".}", r"\label{" + name.replace(" ", "_") + "}",
                               r"\textbf{" + text[label.end():], ""])
                continue
            figure = re.match(r"^\\textbf\{Fig (\d+)\.\} ", text)
            table = re.match(r"^\\textbf\{Table (\d+)\. ", text)
            if figure:
                number = int(figure[1])
                found_figs.append(number)
                result.append(r"\begin{figure}[H]")
                if reading:
                    result.append(r"\centering\includegraphics[width=\linewidth,height=0.60\textheight,keepaspectratio]"
                                  + "{Fig" + str(number) + r".png}\par")
                result.extend([r"\caption{" + text[figure.end():] + "}",
                               rf"\label{{fig{number}}}", r"\end{figure}"])
            elif table:
                number = int(table[1])
                found_tables.append(number)
                grid, note = blocks[index + 1:index + 3]
                if grid["t"] != "Table" or note["t"] != "Para":
                    raise ValueError("Expected table and table note after caption")
                note_text = inline(note["c"])
                if not note_text.startswith(r"\emph{Notes:}"):
                    raise ValueError(f"Missing Table {number} note")
                result.append(table_tex(number, r"\textbf{" + text[table.end():], grid["c"], note_text))
            elif blocks[index - 1]["t"] != "Table":
                result.append(text)
        elif kind == "OrderedList":
            if val[0][0] != 1:
                raise ValueError("Unexpected list numbering")
            result.append(r"\begin{enumerate}")
            for item in val[1]:
                if any(block["t"] not in {"Plain", "Para"} for block in item):
                    raise ValueError("Unsupported list content")
                result.append(r"\item " + "\n\n".join(inline(b["c"]) for b in item))
            result.append(r"\end{enumerate}")
        elif kind == "Table":
            pass  # Emitted with its caption and note.
        elif kind == "Div" and val[0][0] == "refs" and not val[1]:
            pass  # BibTeX filled the source's bibliography marker.
        else:
            raise ValueError(f"Unsupported block: {kind}")
        result.append("")
    if found_figs != list(range(1, 6)) or found_tables != [1, 2, 3]:
        raise ValueError(f"Unexpected main figure/table sequence: {found_figs}, {found_tables}")
    result.append(r"\end{document}")
    return "\n".join(result) + "\n"


def publication_bib(text):
    """Project the canonical, verified fields into the 2025 PLOS BibTeX schema."""
    records = []
    for entry in re.split(r"(?m)(?=^@)", text)[1:]:
        match = re.fullmatch(r"@(\w+)\{([^,]+),\s*\n(.*?)\n\}\s*", entry, re.S)
        if not match:
            raise ValueError("Unexpected BibTeX entry syntax")
        kind, key, field_text = match.groups()
        fields = {}
        for line in field_text.splitlines():
            match = re.fullmatch(r"\s*(\w+)\s*=\s*\{(.*)\},?\s*", line)
            if not match:
                raise ValueError(f"Unexpected field in {key}: {line}")
            fields[match[1]] = match[2]
        note = fields.get("note", "")
        if note.startswith(("Verified in ", "Verified via ")) or (
            note.startswith("Official ") and "verified HTTP" in note
        ):
            del fields["note"]
        resolver = re.fullmatch(r"https?://(?:dx\.)?doi\.org/(.+)", fields.get("url", ""), re.I)
        if resolver and resolver[1].casefold() == fields.get("doi", "").casefold():
            del fields["url"]
        if "shortjournal" in fields:
            fields["journal"] = fields.pop("shortjournal")
        if "urldate" in fields:
            day = date.fromisoformat(fields.pop("urldate"))
            fields["lastchecked"] = f"{day.year} {day.strftime('%b')} {day.day}"
        if kind == "unpublished":
            fields["note"] = fields["howpublished"] + " [" + fields["type"] + "]"
        if kind == "misc" and "url" in fields and "howpublished" in fields:
            kind = "webpage"
            fields["type"] = fields.pop("howpublished")
        records.append("@" + kind + "{" + key + ",\n" +
                       ",\n".join("  " + k + " = {" + v + "}" for k, v in fields.items()) + "\n}")
    return "% Derived from paper/references.bib for the official PLOS bibliography style.\n\n" + "\n\n".join(records) + "\n"


def write(path, data):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(data)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--template", type=Path, default=HERE / "plos_latex_template.tex")
    cli.add_argument("--markdown", type=Path, default=PAPER / "manuscript.md")
    cli.add_argument("--bbl", type=Path)
    cli.add_argument("--bib-output", type=Path)
    cli.add_argument("--reading", action="store_true")
    args = cli.parse_args()
    cmd = [os.environ.get("PANDOC", "pandoc"), "--from=markdown", "--to=json", str(args.markdown)]
    blocks = json.loads(subprocess.check_output(cmd))["blocks"]
    preamble = args.template.read_text(encoding="utf-8-sig").split(r"\begin{document}", 1)[0]
    preamble += "\\usepackage{float}\n\\hypersetup{hidelinks}\n"
    bbl = args.bbl.read_text(encoding="utf-8").strip() if args.bbl else None
    write(args.output, preamble + "\n" + manuscript(blocks, bbl, args.reading))
    if args.bib_output:
        write(args.bib_output, publication_bib((PAPER / "references.bib").read_text(encoding="utf-8-sig")))


if __name__ == "__main__":
    main()
