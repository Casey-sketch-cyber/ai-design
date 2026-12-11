"""Prepare submission copies of S1 Text, S4 Table and the two-page S2 Fig."""

import argparse
import csv
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter


PAPER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PAPER.parent / "code"))
from dielinediff import paper_supplement


def markdown_section(source, heading, next_heading):
    start = re.search(rf"^{re.escape(heading)}\b", source, re.MULTILINE)
    if not start:
        raise ValueError(f"Missing section: {heading}")
    content = source[start.start():]
    end = re.search(rf"^{re.escape(next_heading)}\b", content, re.MULTILINE)
    if not end:
        raise ValueError(f"Missing section after {heading}: {next_heading}")
    return content[:end.start()].strip().removesuffix("---").rstrip()


def write_text(source, destination, pandoc):
    section = markdown_section(source, "## S1 Text", "## S1 Table")
    subprocess.run(
        [pandoc, "--from=markdown", "--to=docx", "--shift-heading-level-by=-1",
         "--output", str(destination)],
        input=section.encode("utf-8"), check=True,
        env={**os.environ, "SOURCE_DATE_EPOCH": "0"},
    )


def spreadsheet_text(value):
    # The overview uses only inline code, emphasis, math variables and powers of ten.
    value = re.sub(r"10\^\{(-?\d+)\}", r"10^\1", value)
    return value.replace(r"\times", "×").translate(str.maketrans("", "", "$*`"))


def write_table(source, destination):
    overview = markdown_section(source, "### S4 Overview", "### S4A")
    title, *lines = overview.splitlines()
    header, divider, *rows = [
        [spreadsheet_text(cell.strip()) for cell in line.strip("|").split("|")]
        for line in lines if line.startswith("|")
    ]
    if not all(re.fullmatch(r":?-+:?", cell) for cell in divider):
        raise ValueError("Missing S4 Overview table header")
    for row in rows:
        # These three printed estimates are scalar numbers. The other cells carry
        # paired medians or intervals and retain their printed precision.
        for column in (1, 2, 3):
            if row[column]:
                row[column] = float(row[column])
    note, = [spreadsheet_text(line) for line in lines if line.startswith("*Notes:*")]
    sections = [paper_supplement.Section(spreadsheet_text(title[4:]), header, rows, note)]
    sections.extend(paper_supplement._s4(PAPER.parent / paper_supplement.ARCHIVE))
    paper_supplement._write_workbook(
        destination, "S4 Table. One-sided and two-sided crease measures and band-energy decomposition", sections
    )


def write_boards(directory, destination):
    manifest = PAPER / "figures" / "release-assets.csv"
    with manifest.open(encoding="utf-8") as stream:
        digests = {row["asset"]: row["sha256"] for row in csv.DictReader(stream) if row["status"] == "current"}
    writer = PdfWriter()
    for name in ("S2_Fig_TEST.pdf", "S2_Fig_Stress.pdf"):
        path = directory / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digests[name]:
            raise ValueError(f"Release SHA-256 mismatch: {name}")
        board = PdfReader(path)
        if len(board.pages) != 1:
            raise ValueError(f"Expected a one-page board: {name}")
        writer.add_page(board.pages[0])
    writer.write(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boards", type=Path, required=True, help="Verified paper-figures-v2 board PDFs")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pandoc", default=os.environ.get("PANDOC", "pandoc"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = (PAPER / "supporting-information.md").read_text(encoding="utf-8")
    with TemporaryDirectory(dir=args.output) as temp:
        stage = Path(temp)
        write_boards(args.boards, stage / "S2_Fig.pdf")
        write_text(source, stage / "S1_Text.docx", args.pandoc)
        write_table(source, stage / "S4_Table.xlsx")
        for path in sorted(stage.iterdir()):
            data = path.read_bytes()
            path.replace(args.output / path.name)
            print(f"{path.name}  {len(data):,} B  {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
