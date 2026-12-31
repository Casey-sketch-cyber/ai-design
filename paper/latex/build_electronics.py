"""Build the Electronics manuscript, a standalone source ZIP and optional Chinese proof."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from zipfile import ZipFile, ZIP_DEFLATED

import prepare_figures
import prepare_sources

HERE = Path(__file__).resolve().parent
URL = "https://res.mdpi.com/data/MDPI_template_ACS.zip?v=20261215"
SHA256 = "de5e6c4b0f9c815c873912566f05a1177ad3333f3ae652bdf5a82ada7871133b"
DEFS = ["Definitions/" + f for f in (
    "mdpi.cls", "mdpi.bst", "journalnames.tex", "unicode.tex", "logo-mdpi.eps"
)]
LOGO = "Definitions/logo-mdpi-eps-converted-to.pdf"
SOURCE = ["main.tex", "references.tex"] + [f"Fig{i}.png" for i in range(1, 6)] + DEFS + [LOGO]


def template(work):
    local = os.getenv("MDPI_TEMPLATE_ZIP")
    if local:
        archive = Path(local).resolve()
    else:
        archive = work / "template.zip"
        with urllib.request.urlopen(URL, timeout=90) as response:
            archive.write_bytes(response.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected MDPI archive. Verify the official release before updating the pin.")
    with ZipFile(archive) as z:
        for name in DEFS:
            z.extract(name, work)
    # Include the converted logo so the editorial build needs no external commands.
    subprocess.run([os.getenv("EPSTOPDF", "epstopdf"), "--outfile=" + LOGO,
                    "Definitions/logo-mdpi.eps"], cwd=work, check=True)


def compile_tex(work, stem, engine, passes=3):
    cmd = [os.environ.get(engine.upper(), engine), "-no-shell-escape", "-interaction=nonstopmode",
           "-file-line-error", "-halt-on-error", stem + ".tex"]
    for _ in range(passes):
        with (work / (stem + ".stdout")).open("wb") as out:
            result = subprocess.run(cmd, cwd=work, stdout=out, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError((work / (stem + ".stdout")).read_text(errors="replace")[-1800:])
    log = (work / (stem + ".log")).read_text(encoding="utf-8", errors="replace")
    bad = re.findall(r"(?im)^.*(?:undefined|multiply defined|Rerun to get|Missing character:|Overfull \\[hv]box).*$", log)
    if bad:
        raise ValueError("\n".join(bad[:12]))
    print(next(s for s in log.splitlines() if "Output written on" in s))


def build(work, out, bilingual):
    template(work)
    shutil.copyfile(HERE / "main.tex", work / "main.tex")
    prepare_sources.main(HERE / "references.bib", work / "main.tex", work / "references.tex")
    source = os.getenv("FIGURE_SOURCE_DIR")
    prepare_figures.prepare(work, Path(source) if source else None)
    compile_tex(work, "main", "pdflatex")
    if bilingual:
        proof = [sys.executable, str(HERE.parent / "zh/prepare_review.py"), str(work)]
        subprocess.run(proof, check=True)
        compile_tex(work, "main-reading-zh", "xelatex")
        subprocess.run(proof + ["--check"], check=True)
        shutil.copyfile(work / "main-reading-zh.pdf", out / "DieLineDiff-Electronics-ZH.pdf")
    shutil.copyfile(work / "main.pdf", out / "DieLineDiff-Electronics.pdf")
    with ZipFile(out / "DieLineDiff-Electronics-LaTeX.zip", "w", compression=ZIP_DEFLATED) as z:
        for name in SOURCE:
            z.write(work / name, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bilingual", action="store_true")
    parser.add_argument("--output", type=Path, default=HERE / "output")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out, prefix=".electronics-") as work:
        build(Path(work), out, args.bilingual)
