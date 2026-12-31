"""Build the submission package for Computers, Materials & Continua and check it.

    python paper/submission/build_package.py --figures <folder with Fig1-5 as .png and .tif> --output <folder>
    python paper/submission/build_package.py --letter-only      write cover-letter.docx in this folder

The package holds the PDF, one ZIP with all LaTeX sources, the figures as TIFF and the cover letter.
The LaTeX ZIP is unpacked into an empty folder and compiled again, and the pages must look the same.
"""
import argparse
import os
import re
import shutil
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

import docx
import numpy as np
import pypdfium2 as pdfium
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
LATEX = os.path.join(HERE, "..", "latex")
sys.path.insert(0, LATEX)
import build_pdf  # noqa: E402

STEM = "DieLineDiff-CMC"
FIGURES = [f"Fig{i}" for i in range(1, 6)]
EXPECTED = ("\\include should only be used", "Column C is already defined", "\\headheight is too small")   # from the template


def letter(target):
    """Turn cover-letter.md into a Word file with the styles of the reference document."""
    doc = docx.Document(os.path.join(HERE, "cover-letter-reference.docx"))
    text = open(os.path.join(HERE, "cover-letter.md"), encoding="utf-8").read().strip()
    for block in re.split(r"\n\s*\n", text):
        par = doc.add_paragraph(style="Body Text")
        for part in re.split(r"(\*\*.+?\*\*|\*.+?\*|\[.+?\]\(.+?\)|\n)", block):
            link = re.fullmatch(r"\[(.+?)\]\((.+?)\)", part)
            if link:
                field = OxmlElement("w:hyperlink")
                field.set(qn("r:id"), doc.part.relate_to(link[2], RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
                run = par.add_run(link[1])
                run.font.color.rgb, run.font.underline = docx.shared.RGBColor(0x05, 0x63, 0xC1), True
                field.append(run._r)
                par._p.append(field)
            elif part == "\n":
                par.add_run().add_break()
            elif part:
                run = par.add_run(part.strip("*"))
                run.bold, run.italic = part.startswith("**") or None, (part[0] == "*" and part[1] != "*") or None
    doc.core_properties.author, doc.core_properties.title = "Zhantu Liang", "Cover letter"
    doc.save(target)


def compile_folder(folder):
    log = build_pdf.compile_tex(folder, "main.tex")
    left = [line for line in build_pdf.problems(log) if not any(known in line for known in EXPECTED)]
    if left:
        raise SystemExit("LaTeX reports:\n" + "\n".join(left))
    return os.path.join(folder, "main.pdf")


def pages(path):
    pdf = pdfium.PdfDocument(path)
    return [(p.get_textpage().get_text_range(), p.render(scale=1).to_numpy().copy()) for p in pdf]


def package(figures, output):
    main = open(os.path.join(LATEX, "main.tex"), encoding="utf-8").read()
    if "PINNEDCOMMIT" in main:
        raise SystemExit("main.tex still lacks the commit of the experiment details")
    os.makedirs(output, exist_ok=True)
    out = {ext: os.path.join(output, STEM + ext) for ext in (".pdf", "-LaTeX.zip", ".zip")}
    cover = os.path.join(output, "Cover-Letter.docx")
    sources = ["main.tex"] + ["Definitions/" + f for f in sorted(os.listdir(os.path.join(LATEX, "Definitions")))]
    with tempfile.TemporaryDirectory() as tmp:
        work, fresh = os.path.join(tmp, "work"), os.path.join(tmp, "fresh")
        shutil.copytree(os.path.join(LATEX, "Definitions"), os.path.join(work, "Definitions"))
        shutil.copy(os.path.join(LATEX, "main.tex"), work)
        for name in FIGURES:
            shutil.copy(os.path.join(figures, name + ".png"), work)
        shutil.copy(compile_folder(work), out[".pdf"])
        with ZipFile(out["-LaTeX.zip"], "w", ZIP_DEFLATED) as z:
            for name in sources + [f + ".png" for f in FIGURES]:
                z.write(os.path.join(work, name), name)
        with ZipFile(out["-LaTeX.zip"]) as z:
            z.extractall(fresh)
        first, second = pages(out[".pdf"]), pages(compile_folder(fresh))
    same = len(first) == len(second) and all(a[0] == b[0] and np.array_equal(a[1], b[1]) for a, b in zip(first, second))
    if not same:
        raise SystemExit("the PDF built from the ZIP differs from the submitted PDF")
    letter(cover)
    content = {STEM + ".pdf": out[".pdf"], STEM + "-LaTeX.zip": out["-LaTeX.zip"], "Cover-Letter.docx": cover}
    content.update({f"Figures/{name}.tif": os.path.join(figures, name + ".tif") for name in FIGURES})
    with ZipFile(out[".zip"], "w", ZIP_DEFLATED) as z:
        for name, path in content.items():
            z.write(path, name)
    with ZipFile(out[".zip"]) as z:
        if z.testzip() or any(z.read(name) != open(path, "rb").read() for name, path in content.items()):
            raise SystemExit("the package is damaged")
    size = os.path.getsize(out[".zip"]) / 1e6
    print(f"{len(first)} pages, {len(content)} files, {size:.0f} MB (the journal accepts up to 200 MB)")
    print("The PDF compiled from the unpacked LaTeX ZIP is identical on every page.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--figures")
    p.add_argument("--output")
    p.add_argument("--letter-only", action="store_true")
    a = p.parse_args()
    if a.letter_only:
        letter(os.path.join(HERE, "cover-letter.docx"))
    else:
        package(a.figures, a.output)
