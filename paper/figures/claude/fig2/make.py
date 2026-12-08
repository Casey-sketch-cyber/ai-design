"""Fig 2 framework: brief -> (1) circular ring pass -> (2) frozen-ring cap outpainting -> flat atlas."""
import math
W, H = 504, 206
FONT = "Helvetica, Arial, sans-serif"
ACC = "#006E9E"; ACC_T = "#E3F1F8"
SEAM = "#E07B00"; BLEED = "#BFE3F2"
INK, MUTED, LINE = "#262626", "#7F7F7F", "#595959"
FACE = {"F": "#8FB8DE", "LR": "#9CCB9A", "B": "#C3A6D8"}   # per-face prompt colours (pale)
FROZEN = "#9E9E9E"
o = []
add = o.append

def arrow(x1, y1, x2, y2, col=MUTED, w=0.9, eid="e"):
    add(f'<g id="{eid}"><line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" '
        f'stroke-width="{w}" marker-end="url(#ah)"/></g>')

def snowflake(cx, cy, r=4.2, col=ACC, eid="frozen"):
    s = [f'<g id="{eid}">']
    for k in range(3):
        a = math.pi/3*k
        dx, dy = r*math.cos(a), r*math.sin(a)
        s.append(f'<line x1="{cx-dx:.2f}" y1="{cy-dy:.2f}" x2="{cx+dx:.2f}" y2="{cy+dy:.2f}" stroke="{col}" stroke-width="0.8" stroke-linecap="round"/>')
        for sg in (1, -1):
            ex, ey = cx+sg*dx*0.62, cy+sg*dy*0.62
            for t in (0.5, -0.5):
                b = a + t*1.1 + (0 if sg > 0 else math.pi)
                s.append(f'<line x1="{ex:.2f}" y1="{ey:.2f}" x2="{ex+1.5*math.cos(b):.2f}" y2="{ey+1.5*math.sin(b):.2f}" stroke="{col}" stroke-width="0.6" stroke-linecap="round"/>')
    s.append('</g>'); add("".join(s))

def lock(cx, cy, col="#FFFFFF", eid="lock"):
    add(f'<g id="{eid}"><path d="M{cx-1.6:.1f},{cy-0.6:.1f} v-1.4 a1.6,1.6 0 0 1 3.2,0 v1.4" fill="none" stroke="{col}" stroke-width="0.7"/>'
        f'<rect x="{cx-2.4:.1f}" y="{cy-0.6:.1f}" width="4.8" height="3.6" rx="0.5" fill="{col}"/></g>')

def badge(cx, cy, n, eid):
    add(f'<g id="{eid}"><circle cx="{cx}" cy="{cy}" r="5.2" fill="{ACC}"/>'
        f'<text x="{cx}" y="{cy+2.4}" text-anchor="middle" font-size="7" font-weight="bold" fill="#FFFFFF">{n}</text></g>')

# ---------------- brief (input) ----------------
bx, by, bw, bh = 8, 70, 46, 58
add(f'<g id="n:brief" data-kind="node"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="3" fill="#FFFFFF" stroke="{LINE}" stroke-width="0.6"/>'
    f'<path d="M{bx+bw-10},{by} l10,10 h-10 z" fill="#E6E6E6" stroke="{LINE}" stroke-width="0.5"/>')
for i, (k, ln) in enumerate([("F", 30), ("LR", 24), ("B", 28), (None, 20), (None, 26)]):
    y = by + 16 + i*8
    col = FACE[k] if k else "#D9D9D9"
    add(f'<rect x="{bx+6}" y="{y}" width="{ln}" height="3.6" rx="1.8" fill="{col}"/>')
add('</g>')

# ---------------- stage 1 container ----------------
s1x, s1y, s1w, s1h = 66, 10, 196, 186
add(f'<g id="c:stage1"><rect x="{s1x}" y="{s1y}" width="{s1w}" height="{s1h}" rx="5" fill="#F7F7F7" stroke="#D0D0D0" stroke-width="0.6"/></g>')
badge(s1x+10, s1y+10, 1, "s:1")
snowflake(s1x+s1w-11, s1y+10, eid="n:frozen1")
# ring strip
rw = 160; rh = rw*1024/1472
rx = s1x + (s1w-rw)/2; ry = s1y + 46
buf = 10
add(f'<g id="n:buffers" data-kind="node"><rect x="{rx}" y="{ry-buf}" width="{rw}" height="{buf}" fill="{BLEED}"/>'
    f'<rect x="{rx}" y="{ry+rh:.1f}" width="{rw}" height="{buf}" fill="{BLEED}"/></g>')
add(f'<g id="n:ring" data-kind="node"><image href="ring.png" x="{rx:.1f}" y="{ry:.1f}" width="{rw}" height="{rh:.1f}" preserveAspectRatio="none"/>'
    f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw}" height="{rh:.1f}" fill="none" stroke="{LINE}" stroke-width="0.6"/></g>')
# panel boundaries (native folds) and per-face prompt tags
bounds = [0, 45, 115, 160, 230]
for xb_ in bounds[1:-1]:
    x = rx + rw*xb_/230
    add(f'<line x1="{x:.1f}" y1="{ry:.1f}" x2="{x:.1f}" y2="{ry+rh:.1f}" stroke="#FFFFFF" stroke-width="0.6" stroke-dasharray="2,1.5"/>')
tags = ["LR", "F", "LR", "B"]
for i in range(4):
    x0 = rx + rw*bounds[i]/230; x1 = rx + rw*bounds[i+1]/230
    add(f'<rect x="{(x0+x1)/2-8:.1f}" y="{ry-buf-8:.1f}" width="16" height="4.4" rx="2.2" fill="{FACE[tags[i]]}"/>')
# wraparound: circular padding arc under the strip (right edge -> left edge)
ay = ry + rh + buf
add(f'<g id="e:wrap" data-from="ring" data-to="ring"><path d="M{rx+rw-2:.1f},{ay+2:.1f} C{rx+rw-2:.1f},{ay+22:.1f} {rx+2:.1f},{ay+22:.1f} {rx+2:.1f},{ay+3:.1f}" '
    f'fill="none" stroke="{ACC}" stroke-width="1.6" marker-end="url(#aha)"/></g>')
# seam markers at the two ring ends (the L-B wraparound seam)
for x in (rx, rx+rw):
    add(f'<line x1="{x:.1f}" y1="{ry:.1f}" x2="{x:.1f}" y2="{ry+rh:.1f}" stroke="{SEAM}" stroke-width="1.6"/>')
arrow(bx+bw+2, by+bh/2, s1x-2, by+bh/2, eid="e:brief-ring")

# ---------------- stage 2 container ----------------
s2x, s2y, s2w, s2h = 274, 10, 150, 186
add(f'<g id="c:stage2"><rect x="{s2x}" y="{s2y}" width="{s2w}" height="{s2h}" rx="5" fill="#F7F7F7" stroke="#D0D0D0" stroke-width="0.6"/></g>')
badge(s2x+10, s2y+10, 2, "s:2")
snowflake(s2x+s2w-11, s2y+10, eid="n:frozen2")
# cap canvas: core + four frozen ring strips (zero halo)
cw_, chh = 84, 84*288/448; st = 12
cx0 = s2x + (s2w-cw_)/2; cy0 = s2y + 40
add(f'<g id="n:capcanvas" data-kind="node">')
add(f'<image href="sB.png" x="{cx0:.1f}" y="{cy0-st:.1f}" width="{cw_}" height="{st}" preserveAspectRatio="none"/>')
add(f'<image href="sF.png" x="{cx0:.1f}" y="{cy0+chh:.1f}" width="{cw_}" height="{st}" preserveAspectRatio="none"/>')
add(f'<image href="sL.png" x="{cx0-st:.1f}" y="{cy0:.1f}" width="{st}" height="{chh:.1f}" preserveAspectRatio="none"/>')
add(f'<image href="sR.png" x="{cx0+cw_:.1f}" y="{cy0:.1f}" width="{st}" height="{chh:.1f}" preserveAspectRatio="none"/>')
# grey veil on the frozen strips
for (x, y, w, h) in [(cx0, cy0-st, cw_, st), (cx0, cy0+chh, cw_, st), (cx0-st, cy0, st, chh), (cx0+cw_, cy0, st, chh)]:
    add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{FROZEN}" fill-opacity="0.45"/>')
add(f'<image href="capT.png" x="{cx0:.1f}" y="{cy0:.1f}" width="{cw_}" height="{chh:.1f}" preserveAspectRatio="none"/>')
add(f'<rect x="{cx0:.1f}" y="{cy0:.1f}" width="{cw_}" height="{chh:.1f}" fill="none" stroke="{ACC}" stroke-width="1.2"/>')
# 3 mm protection band inside the core (dashed)
pb = 4
add(f'<rect x="{cx0+pb:.1f}" y="{cy0+pb:.1f}" width="{cw_-2*pb}" height="{chh-2*pb:.1f}" fill="none" stroke="#FFFFFF" stroke-width="0.7" stroke-dasharray="2,1.5"/>')
add('</g>')
for (x, y) in [(cx0+cw_/2, cy0-st/2-1), (cx0-st/2, cy0+chh/2-1), (cx0+cw_+st/2, cy0+chh/2-1), (cx0+cw_/2, cy0+chh+st/2-1)]:
    lock(x, y)
# frozen ring -> strips arrow
arrow(s1x+s1w+1, ry+rh/2, s2x-1, ry+rh/2, col=FROZEN, w=1.2, eid="e:ring-caps")

# cap sub-steps as icons (no text): init, gate, uplift
iy = cy0 + chh + st + 34
xs = [s2x+30, s2x+s2w/2, s2x+s2w-30]
# init: smooth square + high-pass squiggle
x = xs[0]
add(f'<g id="n:init" data-kind="node"><rect x="{x-14}" y="{iy-7}" width="10" height="14" rx="1" fill="#E9DCC6" stroke="{LINE}" stroke-width="0.5"/>'
    f'<text x="{x-1.2}" y="{iy+2.4}" text-anchor="middle" font-size="7" fill="{INK}">+</text>'
    f'<rect x="{x+1.5}" y="{iy-7}" width="10" height="14" rx="1" fill="#FFFFFF" stroke="{LINE}" stroke-width="0.5"/>'
    f'<path d="M{x+2.5},{iy} q1.1,-4 2.2,0 t2.2,0 t2.2,0 t1.6,0" fill="none" stroke="{INK}" stroke-width="0.6"/></g>')
# gate: diamond with two branches
x = xs[1]
add(f'<g id="n:gate" data-kind="node"><path d="M{x},{iy-7} l7,7 l-7,7 l-7,-7 z" fill="#FFFFFF" stroke="{LINE}" stroke-width="0.6"/>'
    f'<line x1="{x+7}" y1="{iy}" x2="{x+12}" y2="{iy-5}" stroke="{LINE}" stroke-width="0.6"/>'
    f'<line x1="{x+7}" y1="{iy}" x2="{x+12}" y2="{iy+5}" stroke="{LINE}" stroke-width="0.6"/></g>')
# uplift: square with dashed protection band and up arrow
x = xs[2]
add(f'<g id="n:uplift" data-kind="node"><rect x="{x-8}" y="{iy-8}" width="16" height="16" rx="1" fill="{ACC_T}" stroke="{ACC}" stroke-width="0.7"/>'
    f'<rect x="{x-5.5}" y="{iy-5.5}" width="11" height="11" fill="none" stroke="{ACC}" stroke-width="0.5" stroke-dasharray="1.5,1"/>'
    f'<line x1="{x}" y1="{iy+4}" x2="{x}" y2="{iy-2.5}" stroke="{ACC}" stroke-width="1.1" marker-end="url(#aha)"/></g>')
for a, b in ((xs[0]+15, xs[1]-9), (xs[1]+14, xs[2]-11)):
    arrow(a, iy, b, iy, eid="e:substep")

# ---------------- output ----------------
ox_ = s2x + s2w + 12
aw = W - 8 - ox_; ah_ = aw*1792/1592
oy_ = 10 + (186-ah_)/2
arrow(s2x+s2w+1, oy_+ah_/2, ox_-2, oy_+ah_/2, eid="e:caps-atlas")
add(f'<g id="n:atlas" data-kind="node"><image href="atlas.png" x="{ox_:.1f}" y="{oy_:.1f}" width="{aw:.1f}" height="{ah_:.1f}" preserveAspectRatio="xMidYMid meet"/></g>')
# CMYK dots
for i, c in enumerate(["#00A0E0", "#E4007F", "#FFE600", "#1A1A1A"]):
    add(f'<circle cx="{ox_+aw/2-9+i*6:.1f}" cy="{oy_+ah_+8:.1f}" r="2.2" fill="{c}"/>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" '
       f'width="{W}pt" height="{H}pt" font-family="{FONT}"><defs>'
       f'<marker id="ah" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="{MUTED}"/></marker>'
       f'<marker id="aha" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="{ACC}"/></marker>'
       f'</defs><rect width="{W}" height="{H}" fill="#FFFFFF"/>' + "".join(o) + '</svg>')
open("fig2.svg", "w").write(svg)
