"""Fig 1 teaser: die-line schematic + folded box + real 1:1 crops (seam, bleed)."""
W, H = 504, 236
FONT = "Helvetica, Arial, sans-serif"
ACC = "#006E9E"      # DieLineDiff accent (matches data figures)
SEAM = "#E07B00"     # non-native seams
BLEED = "#BFE3F2"    # bleed band tint
BLEED_D = "#4BA6C9"  # bleed marker
OK, BAD = "#2E7D32", "#C62828"
INK, MUTED = "#262626", "#7F7F7F"

o = []
def add(s): o.append(s)

# ---------- (a) die-line schematic ----------
s = 0.70                          # pt per mm
ox, oy = 10, 10                   # origin of die-line (mm 0,0)
def P(x, y): return f"{ox + x*s:.2f},{oy + y*s:.2f}"
L_, Wd, Hh = 70, 45, 160
top = 57; bot = top + Hh
xf, xr, xb, xe = Wd, Wd+L_, 2*Wd+L_, 2*(Wd+L_)
faces = {"L": (0, top, xf, bot), "F": (xf, top, xr, bot), "R": (xr, top, xb, bot),
         "B": (xb, top, xe, bot), "T": (xf, top-Wd, xr, top), "Btm": (xb, bot, xe, bot+Wd)}
tb = 12/3+0.45; db = min(20/3, 45/8); gb = 6
flaps = [
    [(xe, top), (xe+12, top+gb), (xe+12, bot-gb), (xe, bot)],
    [(xf, top-Wd), (xf+tb, top-Wd-12), (xr-tb, top-Wd-12), (xr, top-Wd)],
    [(xb, bot+Wd), (xe, bot+Wd), (xe-tb, bot+Wd+12), (xb+tb, bot+Wd+12)],
]
for x0, x1 in ((0, xf), (xr, xb)):
    flaps.append([(x0, top), (x0+db, top-20), (x1-db, top-20), (x1, top)])
    flaps.append([(x0, bot), (x1, bot), (x1-db, bot+20), (x0+db, bot+20)])
def rectpts(r):
    x0, y0, x1, y1 = r; return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
polys = [rectpts(r) for r in faces.values()] + flaps
add('<g id="c:dieline">')
# bleed band = thick round-joined stroke under the fills (equivalent to a 3 mm buffer)
for p in polys:
    add(f'<polygon points="{" ".join(P(*q) for q in p)}" fill="{BLEED}" stroke="{BLEED}" '
        f'stroke-width="{6*s:.2f}" stroke-linejoin="round"/>')
for p in flaps:
    add(f'<polygon points="{" ".join(P(*q) for q in p)}" fill="#FFFFFF" stroke="#8C8C8C" stroke-width="0.5"/>')
for k, r in faces.items():
    add(f'<polygon points="{" ".join(P(*q) for q in rectpts(r))}" fill="#EFEFEF" stroke="#595959" stroke-width="0.6"/>')
# native folds: dashed
nat = [((xf, top), (xf, bot)), ((xr, top), (xr, bot)), ((xb, top), (xb, bot)),
       ((xf, top), (xr, top)), ((xb, bot), (xe, bot))]
for a, b in nat:
    add(f'<line x1="{P(*a).split(",")[0]}" y1="{P(*a).split(",")[1]}" x2="{P(*b).split(",")[0]}" '
        f'y2="{P(*b).split(",")[1]}" stroke="#EFEFEF" stroke-width="1.2"/>')
    add(f'<line x1="{P(*a).split(",")[0]}" y1="{P(*a).split(",")[1]}" x2="{P(*b).split(",")[0]}" '
        f'y2="{P(*b).split(",")[1]}" stroke="#404040" stroke-width="0.7" stroke-dasharray="2.2,1.6"/>')
# non-native seams (14 edge segments forming 7 folded seams)
nn = [((0, top), (0, bot)), ((xe, top), (xe, bot)),                       # L-B wrap
      ((xf, top-Wd), (xf, top)), ((0, top), (xf, top)),                   # T-L
      ((xr, top-Wd), (xr, top)), ((xr, top), (xb, top)),                  # T-R
      ((xf, top-Wd), (xr, top-Wd)), ((xb, top), (xe, top)),               # T-B
      ((xb, bot), (xb, bot+Wd)), ((xr, bot), (xb, bot)),                  # Btm-R
      ((xe, bot), (xe, bot+Wd)), ((0, bot), (xf, bot)),                   # Btm-L
      ((xb, bot+Wd), (xe, bot+Wd)), ((xf, bot), (xr, bot))]               # Btm-F
for a, b in nn:
    (x1, y1), (x2, y2) = [tuple(map(float, P(*q).split(","))) for q in (a, b)]
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{SEAM}" stroke-width="1.6" stroke-linecap="round"/>')
add('</g>')
die_right = ox + (xe+12)*s
die_mid_y = oy + (top+bot)/2*s + 6

# ---------- folded box ----------
iso_w = 64; iso_h = iso_w*806/378
iso_x = die_right + 30; iso_y = die_mid_y - iso_h/2
ax0, ax1 = die_right + 4, iso_x - 3
add(f'<g id="e:fold" data-from="dieline" data-to="box">'
    f'<path d="M{ax0:.1f},{die_mid_y-6:.1f} Q{(ax0+ax1)/2:.1f},{die_mid_y-16:.1f} {ax1:.1f},{die_mid_y-6:.1f}" '
    f'fill="none" stroke="{MUTED}" stroke-width="0.8" marker-end="url(#ah)"/></g>')
add(f'<g id="n:box" data-kind="node"><image href="iso.png" x="{iso_x:.1f}" y="{iso_y:.1f}" '
    f'width="{iso_w}" height="{iso_h:.1f}" preserveAspectRatio="xMidYMid meet"/></g>')

# ---------- crops grid ----------
rows = [("B2-regional-M", "Planar", ["bad", "bad"]),
        ("Paint3D", "Multi-view 3D", ["bad", "bad"]),
        ("DieLineDiff", "DieLineDiff", ["ok", "ok"])]
cw = {"wrap-seam": 84, "outer-bleed": 84*121/154}
ch = 84*115/154
gx, gy, gap = W - 8 - (cw["wrap-seam"] + cw["outer-bleed"] + 8), 24, 7
col_x = {"wrap-seam": gx, "outer-bleed": gx + cw["wrap-seam"] + 8}
tick = {"wrap-seam": (0.5, SEAM), "outer-bleed": (16.2/121, BLEED_D)}
# column header icons (no text): seam icon and bleed icon
hx = col_x["wrap-seam"] + cw["wrap-seam"]/2
add(f'<g id="n:icon-seam"><rect x="{hx-11}" y="8" width="10" height="9" fill="#EFEFEF" stroke="#595959" stroke-width="0.5"/>'
    f'<rect x="{hx+1}" y="8" width="10" height="9" fill="#EFEFEF" stroke="#595959" stroke-width="0.5"/>'
    f'<line x1="{hx-1}" y1="8" x2="{hx-1}" y2="17" stroke="{SEAM}" stroke-width="1.6"/>'
    f'<line x1="{hx+1}" y1="8" x2="{hx+1}" y2="17" stroke="{SEAM}" stroke-width="1.6"/></g>')
bx = col_x["outer-bleed"] + cw["outer-bleed"]/2
add(f'<g id="n:icon-bleed"><rect x="{bx-10}" y="7" width="20" height="11" fill="{BLEED}"/>'
    f'<rect x="{bx-7}" y="9.5" width="14" height="6" fill="#EFEFEF" stroke="#595959" stroke-width="0.5"/></g>')
for i, (m, label, marks) in enumerate(rows):
    y = gy + i*(ch + gap)
    ours = m == "DieLineDiff"
    add(f'<text x="{gx-6:.1f}" y="{y+ch/2+2.8:.1f}" text-anchor="end" font-size="8" '
        f'font-weight="{"bold" if ours else "normal"}" fill="{ACC if ours else INK}">{label}</text>')
    for j, w in enumerate(["wrap-seam", "outer-bleed"]):
        x = col_x[w]
        add(f'<g id="n:{m}-{w}" data-kind="node"><image href="x-{m}-{w}.png" x="{x:.1f}" y="{y:.1f}" '
            f'width="{cw[w]:.1f}" height="{ch:.1f}" preserveAspectRatio="none"/>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw[w]:.1f}" height="{ch:.1f}" fill="none" '
            f'stroke="{ACC if ours else "#BFBFBF"}" stroke-width="{1.2 if ours else 0.5}"/></g>')
        f, c = tick[w]
        tx = x + f*cw[w]
        add(f'<line x1="{tx:.1f}" y1="{y-3.2:.1f}" x2="{tx:.1f}" y2="{y-0.6:.1f}" stroke="{c}" stroke-width="1.1"/>')
        # verdict badge
        cx, cy, r = x + cw[w] - 6, y + 6, 4.6
        if marks[j] == "ok":
            add(f'<g id="s:{m}-{w}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{OK}" stroke="#FFFFFF" stroke-width="0.6"/>'
                f'<polyline points="{cx-2.2:.1f},{cy+0.1:.1f} {cx-0.6:.1f},{cy+1.8:.1f} {cx+2.4:.1f},{cy-1.6:.1f}" '
                f'fill="none" stroke="#FFFFFF" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/></g>')
        else:
            add(f'<g id="s:{m}-{w}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{BAD}" stroke="#FFFFFF" stroke-width="0.6"/>'
                f'<line x1="{cx-1.8:.1f}" y1="{cy-1.8:.1f}" x2="{cx+1.8:.1f}" y2="{cy+1.8:.1f}" stroke="#FFFFFF" stroke-width="1.1" stroke-linecap="round"/>'
                f'<line x1="{cx-1.8:.1f}" y1="{cy+1.8:.1f}" x2="{cx+1.8:.1f}" y2="{cy-1.8:.1f}" stroke="#FFFFFF" stroke-width="1.1" stroke-linecap="round"/></g>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
       f'viewBox="0 0 {W} {H}" width="{W}pt" height="{H}pt" font-family="{FONT}">'
       f'<defs><marker id="ah" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="5" markerHeight="5" orient="auto">'
       f'<path d="M0,0 L6,3 L0,6 z" fill="{MUTED}"/></marker></defs>'
       f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>' + "".join(o) + '</svg>')
open("fig1.svg", "w").write(svg)
print("die right", die_right, "iso", iso_x, iso_x+iso_w, "grid x", gx)
