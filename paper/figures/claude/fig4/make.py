"""Fig 4: three test cartons seen at the corner where the back, the left side and the top meet."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import render as R

HERE = os.path.dirname(os.path.abspath(__file__))
# Runs at the 25th, 50th and 75th percentile of the seam-break gain over the flat generator with the same prompts.
CASES = [("E01-013", 1234, "Rice"), ("E01-015", 42, "Shiitake"), ("E01-041", 1234, "Tea")]
COLUMNS = [("B2-regional-M", "Flat generator"), ("Paint3D", "Paint3D"), ("SyncMVD", "SyncMVD"), ("DieLineDiff", "DieLineDiff")]
KEEP = 62                          # millimetres of the folded view that are shown
W, x0, gap, y0 = 468, 13, 9, 15
w = (W - x0 - 4 - 3 * gap) / 4
h = w * KEEP / 82.94
H = y0 + 3 * h + 2 * 10 + 8
ACC, SEAM = "#006E9E", "#E07B00"
o = []
for j, (folder, name) in enumerate(COLUMNS):
    x, ours = x0 + j * (w + gap), folder == "DieLineDiff"
    o.append(f'<text x="{x + w / 2:.1f}" y="10" text-anchor="middle" font-size="8" font-weight="{"bold" if ours else "normal"}" '
             f'fill="#000000">{name}</text>')
    for i, (brief, seed, product) in enumerate(CASES):
        y = y0 + i * (h + 10)
        if j == 0:
            o.append(f'<text x="1" y="{y + 9:.1f}" text-anchor="start" font-size="10" font-weight="bold" fill="#000000">{"ABC"[i]}</text>')
        f = f"{product}-{folder}.png"
        R.corner(R.sheet(folder, brief, seed), px_per_mm=11.0, keep_mm=KEEP).save(os.path.join(HERE, f))
        o.append(f'<g id="{product}-{folder}"><image href="{f}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" preserveAspectRatio="none"/></g>')
        cx = x + w * 55.4 / 82.94
        o.append(f'<polygon points="{cx:.1f},{y + h + 1:.1f} {cx - 2.4:.1f},{y + h + 5.4:.1f} {cx + 2.4:.1f},{y + h + 5.4:.1f}" fill="{SEAM}"/>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.1f}" width="{W}pt" height="{H:.1f}pt" '
       f'font-family="Arial, Helvetica, sans-serif"><rect width="{W}" height="{H:.1f}" fill="#FFFFFF"/>' + "".join(o) + '</svg>')
open(os.path.join(HERE, "fig4.svg"), "w", encoding="utf8").write(svg)
print("fig4", W, round(H, 1), "px per view", round(82.94 * 11), "dpi", round(82.94 * 11 / w * 72))
