"""Prepare only temporary build inputs. Run from the isolated build directory."""

import re
import sys
from datetime import date
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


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
            fields["lastchecked"] = f"{day.year} {MONTHS[day.month - 1]} {day.day}"
        if kind == "unpublished":
            fields["note"] = fields["howpublished"] + " [" + fields["type"] + "]"
        if kind == "misc" and "url" in fields and "howpublished" in fields:
            kind = "webpage"
            fields["type"] = fields.pop("howpublished")
        records.append("@" + kind + "{" + key + ",\n" +
                       ",\n".join("  " + k + " = {" + v + "}" for k, v in fields.items()) + "\n}")
    return "% Derived from the verified bibliography for the official PLOS bibliography style.\n\n" + "\n\n".join(records) + "\n"


def reading_copy(tex):
    """Insert each verified figure in the caption block with the matching label."""
    pattern = r"\\begin\{figure\}\[H\](.*?)\\end\{figure\}"
    labels = []

    def illustrate(match):
        label, = re.findall(r"\\label\{fig(\d+)\}", match[1])
        labels.append(int(label))
        return (
            r"\begin{figure}[H]" + "\n"
            r"\centering" + "\n"
            r"\includegraphics[width=\linewidth,height=0.66\textheight,keepaspectratio]"
            + "{Fig" + label + r".png}\par" + match[1] + r"\end{figure}"
        )

    result = re.sub(pattern, illustrate, tex, flags=re.S)
    if labels != list(range(1, 6)):
        raise ValueError(f"Expected five ordered caption blocks, found {labels}")
    return result


def main():
    if Path.cwd().resolve() == SOURCE:
        raise ValueError("Run via build.sh in a temporary directory")
    if sys.argv[1:] == ["bib"]:
        text = (SOURCE / "references.bib").read_text(encoding="utf-8-sig")
        Path("references.bib").write_text(publication_bib(text), encoding="utf-8")
    elif sys.argv[1:] == ["tex"]:
        source = (SOURCE / "main.tex").read_text(encoding="utf-8")
        marker = r"\bibliography{references}"
        if source.count(marker) != 1 or r"\includegraphics" in source:
            raise ValueError("Expected one bibliography and no embedded graphics in main.tex")
        bbl = Path("main.bbl").read_text(encoding="utf-8").strip()
        if r"\bibitem" not in bbl:
            raise ValueError("BibTeX produced an empty bibliography")
        standalone = source.replace(marker, bbl)
        Path("main-submission.tex").write_text(standalone, encoding="utf-8")
        Path("main-reading.tex").write_text(reading_copy(standalone), encoding="utf-8")
    else:
        raise SystemExit("Expected bib or tex")


if __name__ == "__main__":
    main()
