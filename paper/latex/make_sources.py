"""Write the result tables and the reference list into main.tex.

    python paper/latex/make_sources.py           update main.tex
    python paper/latex/make_sources.py --check   fail if main.tex is out of date

Table values come from docs/experiments/E02 through paper/evidence.py, references from
references.bib. The parts between "%% BEGIN ..." and "%% END ..." in main.tex are generated.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import evidence as ev  # noqa: E402

MAIN = os.path.join(HERE, "main.tex")
CITED = "2026 Dec 30"               # day on which the web pages were opened
COLUMNS = ["non_native_7_sdr", "wrap_lb_delta_e00", "cap_6_delta_e00", "non_native_7_lpips", "bleed_fill_v2_pct", "elapsed_seconds"]


def table_rows(cohort):
    """One row per method; best value of a column in bold, second best underlined."""
    names = [m for m in ev.METHODS if ev.cartons(m, COLUMNS[0], cohort)]
    cells = {m: [] for m in names}
    for column in COLUMNS:
        _, direction, digits = ev.METRICS[column]
        text = {m: f"{ev.mean(m, column, cohort):.{digits}f}" for m in names}
        ranks = sorted({float(t) for t in text.values()}, reverse=direction == "higher")
        for m in names:
            rank = ranks.index(float(text[m]))
            cells[m].append([r"\textbf{%s}", r"\underline{%s}", "%s"][min(rank, 2)] % text[m])
    return "\n".join(f"{ev.METHODS[m]} & " + " & ".join(cells[m]) + r" \\" for m in names)


def entries():
    text = open(os.path.join(HERE, "references.bib"), encoding="utf-8").read()
    out = {}
    for key, body in re.findall(r"^@\w+\{([^,]+),\n(.*?)\n\}", text, re.S | re.M):
        out[key] = {k: v for k, v in re.findall(r"^\s*(\w+) = \{(.*)\},?$", body, re.M)}
    return out


def authors(field):
    if field.startswith("{"):                       # an organisation
        return field.strip("{}")
    names = []
    for person in field.split(" and "):
        family, given = [p.strip() for p in person.split(",")]
        initials = "".join(part[0] for part in re.split(r"[ \-.]+", given) if part)
        names.append(f"{family} {initials[:2]}")
    return ", ".join(names[:6]) + (", et al" if len(names) > 6 else "")


def short_pages(pages):
    """Vancouver style drops the digits that the last page shares with the first one."""
    if "--" not in pages:
        return pages
    first, last = pages.split("--")
    if len(first) == len(last):
        same = len(os.path.commonprefix([first, last]))
        last = last[same:]
    return f"{first}--{last}"


def reference(e):
    title = e["title"].strip("{}")
    title = re.sub(r"(?<=[A-Za-z])_(?=[A-Za-z])", r"\\_", title)
    head = f"{authors(e['author'])}. {title}" + ("" if title.endswith("?") else ".")
    link = f" [\\href{{https://doi.org/{e['doi']}}}{{CrossRef}}]" if "doi" in e else ""
    web = f" [cited {CITED}]. Available from: \\url{{{e['url']}}}." if "url" in e else ""
    if "journal" in e:
        number = f"({e['number']})" if "number" in e else ""
        tail = f"{e['journal']}. {e['year']};{e['volume']}{number}:{short_pages(e['pages'])}"
        return f"{head} {tail}{web or '.' + link}"
    if "booktitle" in e:
        place = f" {e['address']}:" if "address" in e else ""
        printed = f"{place} {e['publisher']}; {e['year']}." if "publisher" in e else ""
        pages = f" p.~{short_pages(e['pages'])}" if "pages" in e else ""
        tail = f"In: {e['booktitle']}; {e['eventdate']}; {e['venue']}.{printed}{pages}"
        return f"{head} {tail.rstrip('.') if web and not pages else tail}{web or '.' + link}"
    if "type" in e:                                 # our own data set
        return f"{head[:-1]} [{e['type']}]. {e['publisher']}; {e['year']}. \\href{{https://doi.org/{e['doi']}}}{{doi:{e['doi']}}}."
    if "eprint" in e:
        return f"{head} \\href{{https://doi.org/10.48550/arXiv.{e['eprint']}}}{{arXiv:{e['eprint']}}}. {e['year']}."
    return f"{head[:-1]} [Internet]. {e['year']}{web}"


def citation_order(text):
    keys = []
    for group in re.findall(r"\\cite\{([^}]*)\}", text):
        keys += [k.strip() for k in group.split(",")]
    return list(dict.fromkeys(keys))


def reference_list(text):
    known = entries()
    items = "\n".join(f"\\bibitem{{{k}}}\n{reference(known[k])}" for k in citation_order(text))
    return "\\begin{thebibliography}{999}\n" + items + "\n\\end{thebibliography}"


def fill(text, name, body):
    pattern = re.compile(rf"(%% BEGIN {name}\n).*?(%% END {name}\n)", re.S)
    if not pattern.search(text):
        raise SystemExit(f"main.tex has no block {name}")
    return pattern.sub(lambda m: m.group(1) + body + "\n" + m.group(2), text)


def build(text):
    text = fill(text, "TABLE1", table_rows("test"))
    text = fill(text, "TABLE2", table_rows("stress"))
    return fill(text, "REFERENCES", reference_list(text))


if __name__ == "__main__":
    old = open(MAIN, encoding="utf-8").read()
    new = build(old)
    if "--check" in sys.argv:
        sys.exit(0 if new == old else "main.tex is out of date: run make_sources.py")
    open(MAIN, "w", encoding="utf-8", newline="\n").write(new)
    print("tables and", len(citation_order(new)), "references written")
