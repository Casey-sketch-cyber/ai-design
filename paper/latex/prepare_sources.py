"""Render the verified DieLineDiff bibliography using the official MDPI ACS style.

Usage: python prepare_sources.py references.bib main.tex references.tex
The source uses one braced field per line. Only the temporary BibTeX input is
normalized; the original references.bib retains the verification notes.
"""

from datetime import date
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def entries(text):
    for entry in re.split(r"(?m)(?=^@)", text)[1:]:
        m = re.fullmatch(r"@(\w+)\{([^,]+),\s*\n(.*?)\n\}\s*", entry, re.S)
        if not m:
            raise ValueError(f"Unexpected BibTeX entry: {entry[:50]}")
        kind, key, body = m.groups()
        fields = {}
        for line in body.splitlines():
            match = re.fullmatch(r"\s*(\w+)\s*=\s*\{(.*)\},?\s*", line)
            if not match or match[1] in fields:
                raise ValueError(f"Unexpected field in {key}: {line}")
            fields[match[1]] = match[2]
        yield kind, key, fields


def for_mdpi(kind, key, fields):
    f = fields.copy()
    note = f.pop("note", "")
    if note and not (note.startswith(("Verified in ", "Verified via ")) or
                     (note.startswith("Official ") and "verified HTTP" in note)):
        raise ValueError(f"Check unrecognized publication note in {key}")
    # The ACS template accepts full journal names. Remove legacy abbreviations.
    f.pop("shortjournal", None)
    if "booktitle" in f:
        f["booktitle"] = f["booktitle"].replace("{Proceedings of the ", "{", 1)
    if kind == "unpublished":
        f["note"] = rf"\emph{{arXiv}} \textbf{{{f['year']}}}, {f['howpublished']}"
    # mdpi.bst suppresses URL fields in articles, proceedings and misc.
    url = f.pop("url", "")
    if url and url.lower() != ("https://doi.org/" + f.get("doi", "")).lower():
        link = r"Available online: \url{" + url + "}"
        if "urldate" in f:
            dt = date.fromisoformat(f.pop("urldate"))
            link += f" (accessed on {dt.day} {dt:%B %Y})"
        f["note"] = (f["note"] + ". " if f.get("note") else "") + link
    # BibTeX abbreviates first names byte by byte, so protect accented initials.
    f["author"] = f["author"].replace("Álvaro", r"{\'A}lvaro")
    return f"@{kind}{{{key},\n" + ",\n".join(f"  {k} = {{{v}}}" for k, v in f.items()) + "\n}"


def main(bib, manuscript, target):
    body = re.sub(r"(?<!\\)%.*", "", manuscript.read_text(encoding="utf-8"))
    groups = re.findall(r"\\cite\w*\*?(?:\[[^]]*\])*\{([^}]+)\}", body)
    keys = list(dict.fromkeys(k.strip() for g in groups for k in g.split(",")))
    refs = list(entries(bib.read_text(encoding="utf-8-sig")))
    if not keys or len(refs) != len(keys) or set(keys) != {k for _, k, _ in refs}:
        raise ValueError("Check missing, unused or duplicate references")
    paths = [d / "Definitions/mdpi.bst" for d in (target.parent, manuscript.parent, bib.parent)]
    bst = os.environ.get("MDPI_BST") or next((p for p in paths if p.is_file()), None)
    if not bst:
        raise FileNotFoundError("Missing Definitions/mdpi.bst; set MDPI_BST to its path.")
    with TemporaryDirectory(dir=target.parent) as dirname:
        tmp = Path(dirname)
        shutil.copyfile(bst, tmp / "mdpi.bst")
        aux = "\n".join(r"\citation{" + k + "}" for k in keys)
        (tmp / "refs.aux").write_text(aux + "\n\\bibstyle{mdpi}\n\\bibdata{refs}\n", encoding="utf-8")
        (tmp / "refs.bib").write_text("\n\n".join(for_mdpi(*entry) for entry in refs), encoding="utf-8")
        subprocess.run([os.environ.get("BIBTEX", "bibtex"), "refs"], cwd=tmp, check=True)
        bbl = (tmp / "refs.bbl").read_text(encoding="utf-8")
    # Keep the same numeric-only \bibitem syntax as the inline ACS template.
    bbl = re.sub(r"(?m)^\\bibitem\[[^\]]*\](?=\{)", r"\\bibitem", bbl)
    parts = re.split(r"\\bibitem\{([^}]+)\}", bbl)
    if parts[1::2] != keys:
        raise ValueError("Bibliography does not follow first citation order")
    by_key = dict(zip(parts[1::2], parts[2::2]))
    for _, key, f in refs:
        for field in ("title", "pages", "year", "doi", "url"):
            if field in f and f[field] not in by_key[key]:
                raise ValueError(f"Lost {field} in {key}")
    target.write_text(bbl, encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
