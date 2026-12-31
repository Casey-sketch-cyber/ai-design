"""Compile main.tex with pdfLaTeX and report every problem in the log.

    python paper/latex/build_pdf.py <out.pdf> [--engine xelatex] [--source main.tex]

LaTeX runs in a temporary copy, so the repository stays free of auxiliary files.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def compile_tex(folder, source, engine="pdflatex", runs=3):
    """Run LaTeX until the references settle; return the log."""
    job = os.path.splitext(source)[0]
    log = os.path.join(folder, job + ".log")
    for i in range(runs):
        done = subprocess.run([engine, "-interaction=nonstopmode", "-halt-on-error", source], cwd=folder, capture_output=True)
        text = open(log, encoding="utf-8", errors="replace").read()
        if done.returncode:
            raise SystemExit(text[-3000:])
        if i and "Rerun to get" not in text:
            break
    return text


def problems(log):
    log = re.sub(r"(?<=[^\n]{79})\n", "", log)          # LaTeX breaks log lines after 79 characters
    found = re.findall(r"^(?:LaTeX Warning: (?!Marginpar|Float).*|Package \w+ Warning: .*|Overfull .*|Missing character.*|! .*)$", log, re.M)
    return sorted(set(found))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--engine", default="pdflatex")
    p.add_argument("--source", default=os.path.join(HERE, "main.tex"))
    a = p.parse_args()
    folder = os.path.dirname(os.path.abspath(a.source))
    with tempfile.TemporaryDirectory() as tmp:
        work = os.path.join(tmp, "work")
        shutil.copytree(folder, work, ignore=shutil.ignore_patterns("*.pdf.tmp", "__pycache__"))
        log = compile_tex(work, os.path.basename(a.source), a.engine)
        shutil.copy(os.path.join(work, os.path.splitext(os.path.basename(a.source))[0] + ".pdf"), a.out)
    print(re.search(r"Output written on .*", log).group(0))
    for line in problems(log):
        print(line)
