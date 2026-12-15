"""Prepare submission copies of S1 Text, S4 Table and the two-page S2 Fig."""

import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter


PAPER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PAPER.parent / "code"))
from dielinediff import paper_supplement


def write_text(source, destination, pandoc):
    section = paper_supplement.markdown_section(source, "## S1 Text", "## S1 Table")
    subprocess.run(
        [pandoc, "--from=markdown", "--to=docx", "--shift-heading-level-by=-1",
         "--output", str(destination)],
        input=section.encode("utf-8"), check=True,
        env={**os.environ, "SOURCE_DATE_EPOCH": "0"},
    )


def write_table(source, destination):
    sections = paper_supplement._s4(PAPER.parent / paper_supplement.ARCHIVE, source)
    paper_supplement._write_workbook(
        destination, paper_supplement.S4_TITLE, sections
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
