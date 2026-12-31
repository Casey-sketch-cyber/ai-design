"""Fig 2: DieLineDiff draws the four sides as one closed ring, then each cap against the finished ring."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import render as R
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = ("E01-012", 42)             # same design as Fig 1
W, H = 468, 212
ACC, SEAM, BLEED, INK, MUTED = "#006E9E", "#E07B00", "#BFE3F2", "#000000", "#7F7F7F"
FRONT, SIDE, BACK = "#A9C9E8", "#B5DAB3", "#D3BEE3"
o = []
add = o.append


def text(x, y, t, anchor="middle", bold=False, col=INK, size=8):
    add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" '
        f'font-weight="{"bold" if bold else "normal"}" fill="{col}">{t}</text>')


def rect(x, y, w, h, fill="none", stroke="none", sw=0.6, rx=0, extra=""):
    add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')


def image(name, x, y, w, h):
    add(f'<g id="{name}"><image href="{name}.png" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" preserveAspectRatio="none"/></g>')


def arrow(x1, y1, x2, y2):
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{MUTED}" stroke-width="1.1" marker-end="url(#ah)"/>')


# ---------- pixels, all from one archived sheet ----------
path = R.sheet("DieLineDiff", *CASE)
sheet = Image.open(path).convert("RGB")
a = np.asarray(sheet)
topo = R.geometry(sheet.size).topology
ppm = topo["image"]["pixels_per_mm"]
f = {k: a[v["rect"][1]:v["rect"][3], v["rect"][0]:v["rect"][2]] for k, v in topo["faces"].items()}
STRIP = 16 * 8 / 5.6               # mm: 16 latent cells of the ring canvas (5.6 px/mm) on every side of a cap
n = round(STRIP * ppm)
turn = lambda s: s.transpose(1, 0, 2)
strips = {"Top": (f["T"], f["B"][:n][::-1, ::-1], f["F"][:n], turn(f["L"][:n])[:, ::-1], turn(f["R"][:n])[::-1]),
          "Bottom": (f["Btm"], f["B"][-n:], f["F"][-n:][::-1, ::-1], turn(f["R"][-n:])[::-1], turn(f["L"][-n:])[:, ::-1])}
names = {"Top": ("Back", "Front", "Left", "Right"), "Bottom": ("Back", "Front", "Right", "Left")}


def save(arr, name, width=None):
    im = Image.fromarray(np.ascontiguousarray(arr))
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS)
    im.save(os.path.join(HERE, name + ".png"))


save(np.concatenate([f["L"], f["F"], f["R"], f["B"]], 1), "ring", 1250)
for cap, parts in strips.items():
    for part, arr in zip(("cap", "above", "below", "left", "right"), parts):
        save(arr, f"{cap}-{part}")
save(a, "sheet", 520)
R.corner(path, px_per_mm=4.6).save(os.path.join(HERE, "box.png"))

# ---------- brief ----------
bx, by, bw, bh = 4, 80, 42, 62
text(bx + bw / 2, by - 6, "Brief")
rect(bx, by, bw, bh, "#FFFFFF", "#595959", 0.6, 3)
for i, (c, ln) in enumerate([(FRONT, 30), (SIDE, 26), (BACK, 28), ("#D9D9D9", 20), ("#D9D9D9", 25)]):
    rect(bx + 6, by + 9 + i * 10, ln, 4.4, c, rx=2.2)

# ---------- A: closed ring ----------
ax, aw = 57, 188
rect(ax, 2, aw, H - 4, "#FFFFFF", "#BFBFBF", 0.6, 5)
text(ax + 6, 14, "A", "start", True, size=10)
text(ax + 19, 14, "Sides as one closed ring", "start")
rw = 164
rh = rw * 160 / 230
rx, ry, buf = ax + (aw - rw) / 2, 50, 11
edges = [0, 45, 115, 160, 230]
for i, (nm, c) in enumerate((("Left", SIDE), ("Front", FRONT), ("Right", SIDE), ("Back", BACK))):
    x0, x1 = rx + rw * edges[i] / 230, rx + rw * edges[i + 1] / 230
    rect((x0 + x1) / 2 - 13, ry - buf - 14, 26, 11, c, rx=5)
    text((x0 + x1) / 2, ry - buf - 5.7, nm)
rect(rx, ry - buf, rw, buf, BLEED)
rect(rx, ry + rh, rw, buf, BLEED)
text(rx + rw / 2, ry - 2.7, "Bleed")
text(rx + rw / 2, ry + rh + buf - 2.7, "Bleed")
image("ring", rx, ry, rw, rh)
for e in edges[1:-1]:
    x = rx + rw * e / 230
    add(f'<line x1="{x:.1f}" y1="{ry}" x2="{x:.1f}" y2="{ry + rh:.1f}" stroke="#FFFFFF" stroke-width="0.7" stroke-dasharray="2.2,1.6"/>')
for x in (rx, rx + rw):
    add(f'<line x1="{x:.1f}" y1="{ry}" x2="{x:.1f}" y2="{ry + rh:.1f}" stroke="{SEAM}" stroke-width="2.6"/>')
yb = ry + rh + 3
add(f'<g id="closed-ring"><path d="M{rx + rw:.1f},{yb:.1f} C{rx + rw + 4:.1f},{yb + 36:.1f} {rx - 4:.1f},{yb + 36:.1f} {rx:.1f},{yb + 1:.1f}" '
    f'fill="none" stroke="{SEAM}" stroke-width="1.6" marker-end="url(#as)"/></g>')
text(rx + rw / 2, yb + 38, "The two ends are joined")
arrow(bx + bw + 2, by + bh / 2, ax - 1, by + bh / 2)

# ---------- B: caps against the ring ----------
cx0, cw = 256, 130
rect(cx0, 2, cw, H - 4, "#FFFFFF", "#BFBFBF", 0.6, 5)
text(cx0 + 6, 14, "B", "start", True, size=10)
text(cx0 + 19, 14, "Caps against the ring", "start")
k = 0.93                           # pt per mm
w, h, st = 70 * k, 45 * k, STRIP * k
for j, cap in enumerate(("Top", "Bottom")):
    x = cx0 + (cw - w) / 2
    y = 21 + st + j * (h + 2 * st + 8)
    parts = {"above": (x, y - st, w, st), "below": (x, y + h, w, st), "left": (x - st, y, st, h), "right": (x + w, y, st, h)}
    for (part, r), side in zip(parts.items(), names[cap]):
        image(f"{cap}-{part}", *r)
        rect(*r, "#FFFFFF", extra='fill-opacity="0.5"')
        text(r[0] + r[2] / 2, r[1] + r[3] / 2 + 2.8, side)
    image(f"{cap}-cap", x, y, w, h)
    rect(x, y, w, h, "none", SEAM, 1.4)
    rect(x + w / 2 - 15, y + h / 2 - 5.5, 30, 11, "#FFFFFF", rx=2, extra='fill-opacity="0.8"')
    text(x + w / 2, y + h / 2 + 2.8, cap)
arrow(ax + aw + 1, by + bh / 2, cx0 - 1, by + bh / 2)

# ---------- C: sheet and box ----------
ox = 397
rect(ox, 2, W - ox - 2, H - 4, "#FFFFFF", "#BFBFBF", 0.6, 5)
text(ox + 6, 14, "C", "start", True, size=10)
text(ox + 19, 14, "Print sheet", "start")
sw = 58
image("sheet", ox + (W - ox - 2 - sw) / 2, 22, sw, sw * 1792 / 1592)
bw2 = 41
image("box", ox + (W - ox - 2 - bw2) / 2, H - 8 - bw2 * 177.5 / 82.9, bw2, bw2 * 177.5 / 82.9)
xm = ox + (W - ox - 2) / 2
arrow(xm, 92, xm, 108)
text(xm + 5, 102.5, "Fold", "start")
arrow(cx0 + cw + 1, by + bh / 2, ox - 1, by + bh / 2)

mk = lambda i, c: (f'<marker id="{i}" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="5" markerHeight="5" orient="auto">'
                   f'<path d="M0,0 L6,3 L0,6 z" fill="{c}"/></marker>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}pt" height="{H}pt" '
       f'font-family="Arial, Helvetica, sans-serif"><defs>{mk("ah", MUTED)}{mk("as", SEAM)}</defs>'
       f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>' + "".join(o) + '</svg>')
open(os.path.join(HERE, "fig2.svg"), "w", encoding="utf8").write(svg)
print("fig2 ok")
