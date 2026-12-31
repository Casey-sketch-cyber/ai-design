"""Rebuild the figures as 600 dpi RGB TIFF and PNG files, with a small preview (Windows with PowerPoint).

    python build_figures.py <output folder> [figure numbers, default all five]
"""
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1])
WANTED = [int(n) for n in sys.argv[2:]] or [1, 2, 3, 4, 5]
SLIDES = [n for n in WANTED if n in (1, 2, 4)]        # drawn in PowerPoint, the others with matplotlib
PX = 3900                                             # 6.5 in at 600 dpi
os.makedirs(OUT, exist_ok=True)


def draw(n):
    if n in SLIDES:
        steps = [[f"fig{n}/make.py"], ["svg_to_pptx.py", f"fig{n}/fig{n}.svg", f"fig{n}/fig{n}.pptx"]]
    else:
        steps = [[f"fig{n}/make.py", os.path.join(OUT, f"Fig{n}.png")]]
    code = f"import subprocess, sys\nfor a in {steps!r}: subprocess.check_call([sys.executable, *a])"
    return subprocess.Popen([sys.executable, "-c", code], cwd=HERE)


if any([p.wait() for p in [draw(n) for n in WANTED]]):
    sys.exit("a figure script failed")
if SLIDES:
    jobs = ";".join(f"{HERE}\\fig{n}\\fig{n}.pptx|{OUT}\\Fig{n}.png" for n in SLIDES)
    subprocess.check_call(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                           os.path.join(HERE, "export_pptx.ps1"), jobs, str(PX)])
for n in WANTED:
    path = os.path.join(OUT, f"Fig{n}.png")
    im = Image.open(path).convert("RGB")
    im.save(path, dpi=(600, 600))
    im.save(path[:-3] + "tif", dpi=(600, 600), compression="tiff_lzw")
    small = im.resize((1000, round(1000 * im.height / im.width)), Image.LANCZOS)
    small.save(os.path.join(HERE, f"fig{n}", f"fig{n}-preview.png"), optimize=True)
    print(f"Fig{n}", im.size, f"{im.width / 600 * 2.54:.2f} x {im.height / 600 * 2.54:.2f} cm",
          f"png {os.path.getsize(path) / 1e6:.1f} MB")
