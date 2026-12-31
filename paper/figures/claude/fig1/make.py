"""Fig 1: edges far apart on the flat sheet are one corner on the box, and what three ways of drawing make of it."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import render as R

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = ("E01-012", 42)             # first test design whose artwork runs around the box, first seed
W, H = 468, 208                    # points; 468 pt = 16.51 cm
ACC, SEAM, BLEED, BLEED_D = "#006E9E", "#E07B00", "#BFE3F2", "#2E8FB5"
OK, BAD, INK, MUTED = "#2E7D32", "#C62828", "#000000", "#7F7F7F"
o = []
add = o.append


def text(x, y, t, anchor="middle", bold=False, col=INK, size=8):
    add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" '
        f'font-weight="{"bold" if bold else "normal"}" fill="{col}">{t}</text>')


def line(x1, y1, x2, y2, col, w, extra=""):
    add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{col}" stroke-width="{w}" {extra}/>')


# ---------- A: flat sheet ----------
s, ox, oy = 0.655, 10, 20
X, Y = (lambda x: ox + x * s), (lambda y: oy + y * s)
wd, fr, ht = 45, 70, 160
top, bot = 57, 217
xs = [0, wd, wd + fr, 2 * wd + fr, 2 * (wd + fr)]
panel = {"Left": (xs[0], top, xs[1], bot), "Front": (xs[1], top, xs[2], bot), "Right": (xs[2], top, xs[3], bot),
         "Back": (xs[3], top, xs[4], bot), "Top": (xs[1], 12, xs[2], top), "Bottom": (xs[3], bot, xs[4], bot + wd)}
box = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
tb, db = 4.45, 5.6
flaps = [[(xs[4], top), (xs[4] + 12, top + 6), (xs[4] + 12, bot - 6), (xs[4], bot)],
         [(xs[1], 12), (xs[1] + tb, 0), (xs[2] - tb, 0), (xs[2], 12)],
         [(xs[3], bot + wd), (xs[4], bot + wd), (xs[4] - tb, bot + wd + 12), (xs[3] + tb, bot + wd + 12)]]
for a, b in ((xs[0], xs[1]), (xs[2], xs[3])):
    flaps += [[(a, top), (a + db, top - 20), (b - db, top - 20), (b, top)],
              [(a, bot), (b, bot), (b - db, bot + 20), (a + db, bot + 20)]]
poly = lambda p: " ".join(f"{X(x):.2f},{Y(y):.2f}" for x, y in p)
text(4, 10, "A", "start", True, size=10)
add('<g id="flat-sheet">')
for p in [box(r) for r in panel.values()] + flaps:
    add(f'<polygon points="{poly(p)}" fill="{BLEED}" stroke="{BLEED}" stroke-width="{6 * s:.2f}" stroke-linejoin="round"/>')
for p in flaps:
    add(f'<polygon points="{poly(p)}" fill="#FFFFFF" stroke="#8C8C8C" stroke-width="0.5"/>')
for r in panel.values():
    add(f'<polygon points="{poly(box(r))}" fill="#EFEFEF" stroke="#EFEFEF" stroke-width="0.4"/>')
for a, b in [((xs[1], top), (xs[1], bot)), ((xs[2], top), (xs[2], bot)), ((xs[3], top), (xs[3], bot)),
             ((xs[1], top), (xs[2], top)), ((xs[3], bot), (xs[4], bot))]:
    line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), "#404040", 0.7, 'stroke-dasharray="2.2,1.6"')
caps = [((xs[1], 12), (xs[1], top)), ((0, top), (xs[1], top)), ((xs[2], 12), (xs[2], top)), ((xs[2], top), (xs[3], top)),
        ((xs[1], 12), (xs[2], 12)), ((xs[3], top), (xs[4], top)), ((xs[3], bot), (xs[3], bot + wd)), ((xs[2], bot), (xs[3], bot)),
        ((xs[4], bot), (xs[4], bot + wd)), ((0, bot), (xs[1], bot)), ((xs[3], bot + wd), (xs[4], bot + wd)), ((xs[1], bot), (xs[2], bot))]
for a, b in caps:
    line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), SEAM, 1.0, 'stroke-linecap="round"')
for x in (xs[0], xs[4]):
    line(X(x), Y(top), X(x), Y(bot), SEAM, 2.6, 'stroke-linecap="round"')
add('</g>')
for name, r in panel.items():
    text(X((r[0] + r[2]) / 2), Y((r[1] + r[3]) / 2 if name in ("Top", "Bottom") else top + 34) + 2.8, name)
ay = Y(150)
line(X(118), ay, X(xs[0]) + 3, ay, SEAM, 1.0, 'marker-end="url(#as)"')
line(X(118), ay, X(xs[4]) - 3, ay, SEAM, 1.0, 'marker-end="url(#as)"')
text(X(80), ay - 4, "230 mm")

# ---------- B: folded box, same scale ----------
f2 = R.outline()
bx, by = 192, Y(137) - 177.5 * s / 2
pt = lambda p: f"{bx + p[0] * s:.2f},{by + p[1] * s:.2f}"
text(178, 10, "B", "start", True, size=10)
ay2 = Y(137)
add(f'<g id="fold"><line x1="{X(xs[4] + 16):.1f}" y1="{ay2:.1f}" x2="{bx - 4:.1f}" y2="{ay2:.1f}" stroke="{MUTED}" stroke-width="1.1" marker-end="url(#ah)"/></g>')
add('<g id="folded-box">')
for f, c in (("T", "#F7F7F7"), ("B", "#EFEFEF"), ("L", "#E2E2E2")):
    add(f'<polygon points="{" ".join(pt(p) for p in f2[f])}" fill="{c}" stroke="#8C8C8C" stroke-width="0.5"/>')
P = {k: (bx + v[0] * s, by + v[1] * s) for k, v in dict(c=(55.4, 28.1), l=(0, 12.8), r=(82.9, 15.3), b=(55.4, 177.5)).items()}
line(*P["l"], *P["c"], SEAM, 1.0, 'stroke-linecap="round"')
line(*P["r"], *P["c"], SEAM, 1.0, 'stroke-linecap="round"')
line(*P["c"], *P["b"], SEAM, 2.6, 'stroke-linecap="round"')
add('</g>')
text(bx + 27 * s, by + 88 * s, "Back")
text(bx + 69 * s, by + 88 * s, "Left")
text(bx + 41 * s, by + 14.5 * s + 2.6, "Top")

# ---------- C: the same corner drawn in three ways ----------
text(258, 10, "C", "start", True, size=10)
rows = [("B2-regional-M", "Flat generator", False), ("Paint3D", "3D painting", False), ("DieLineDiff", "DieLineDiff", True)]
cw, gap, x0, y0 = 56.5, 11, 272, 20
ch = cw * 177.5 / 82.9
sw, sh = cw, cw * 12 / 19
ys = y0 + ch + 12
for i, (m, label, good) in enumerate(rows):
    x = x0 + i * (cw + gap)
    R.corner(R.sheet(m, *CASE), px_per_mm=6.4).save(os.path.join(HERE, f"box-{m}.png"))
    b = R.bleed_strip(R.sheet(m, *CASE), height_mm=12.0)
    k = max(1, round(480 / b.width))
    b.resize((b.width * k, b.height * k), 0).save(os.path.join(HERE, f"bleed-{m}.png"))
    text(x + cw / 2, 10, label, bold=good)
    add(f'<g id="box-{m}"><image href="box-{m}.png" x="{x:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" preserveAspectRatio="none"/></g>')
    k = cw / 82.9
    cx, cy = x + 55.4 * k, y0 + 177.5 * k
    add(f'<polygon points="{cx:.1f},{cy + 1.2:.1f} {cx - 2.6:.1f},{cy + 6:.1f} {cx + 2.6:.1f},{cy + 6:.1f}" fill="{SEAM}"/>')
    add(f'<g id="bleed-{m}"><image href="bleed-{m}.png" x="{x:.1f}" y="{ys:.1f}" width="{sw:.1f}" height="{sh:.1f}" preserveAspectRatio="none"/>'
        f'<rect x="{x:.1f}" y="{ys:.1f}" width="{sw:.1f}" height="{sh:.1f}" fill="none" stroke="{ACC if good else "#BFBFBF"}" stroke-width="{1.2 if good else 0.5}"/></g>')
    tx = x + sw * 3 / 19
    add(f'<polygon points="{tx:.1f},{ys + sh + 1.2:.1f} {tx - 2.6:.1f},{ys + sh + 6:.1f} {tx + 2.6:.1f},{ys + sh + 6:.1f}" fill="{BLEED_D}"/>')
    for (mx, my) in ((x + cw - 2, y0 + 3), (x + sw - 6, ys + 6)):
        c = OK if good else BAD
        add(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="4.6" fill="{c}" stroke="#FFFFFF" stroke-width="0.6"/>')
        if good:
            add(f'<polyline points="{mx - 2.2:.1f},{my + .1:.1f} {mx - .6:.1f},{my + 1.8:.1f} {mx + 2.4:.1f},{my - 1.6:.1f}" fill="none" stroke="#FFFFFF" stroke-width="1.1" stroke-linecap="round"/>')
        else:
            for sg in (1, -1):
                line(mx - 1.8, my - 1.8 * sg, mx + 1.8, my + 1.8 * sg, "#FFFFFF", 1.1, 'stroke-linecap="round"')

mk = lambda i, c: (f'<marker id="{i}" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="5" markerHeight="5" orient="auto">'
                   f'<path d="M0,0 L6,3 L0,6 z" fill="{c}"/></marker>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}pt" height="{H}pt" '
       f'font-family="Arial, Helvetica, sans-serif"><defs>{mk("ah", MUTED)}{mk("as", SEAM)}</defs>'
       f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>' + "".join(o) + '</svg>')
open(os.path.join(HERE, "fig1.svg"), "w", encoding="utf8").write(svg)
print("fig1", "right edge", x0 + 3 * cw + 2 * gap, "bottom", ys + sh + 6)
