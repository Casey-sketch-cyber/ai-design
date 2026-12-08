"""Minimal converter for the hand-written figure SVGs (our own subset) -> editable PPTX with native shapes.
Supports: rect (rx), line, polygon, polyline, circle, path (M L H V C Q T Z, relative q/t/l/h/v/a approx),
image (href, preserveAspectRatio none/meet), text, marker-end (arrowhead), stroke-dasharray, fill-opacity."""
import re, sys, math
import xml.etree.ElementTree as ET
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

SVGNS = "{http://www.w3.org/2000/svg}"
PT = 12700  # EMU per pt


def col(c):
    if not c or c == "none":
        return None
    c = c.lstrip("#")
    return RGBColor.from_string(c.upper())


def set_line(shape_line, stroke, width, dash=None, arrow=False, cap=None):
    if stroke is None:
        shape_line.fill.background()
        return
    shape_line.color.rgb = stroke
    shape_line.width = Pt(width)
    ln = shape_line._get_or_add_ln()
    if dash:
        d = [float(v) for v in re.split(r"[ ,]+", dash.strip()) if v]
        cd = etree.SubElement(ln, qn("a:custDash"))
        for i in range(0, len(d) - 1, 2):
            ds = etree.SubElement(cd, qn("a:ds"))
            ds.set("d", str(int(d[i] / width * 100000)))
            ds.set("sp", str(int(d[i + 1] / width * 100000)))
    if cap == "round":
        ln.set("cap", "rnd")
    if arrow:
        te = etree.SubElement(ln, qn("a:tailEnd"))
        te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")


def fill(shape, f, opacity=None):
    if f is None:
        shape.fill.background(); return
    shape.fill.solid(); shape.fill.fore_color.rgb = f
    if opacity is not None and float(opacity) < 1:
        sf = shape.fill._xPr.find(qn("a:solidFill"))
        clr = sf[0]
        a = etree.SubElement(clr, qn("a:alpha")); a.set("val", str(int(float(opacity) * 100000)))


def path_points(d):
    """Flatten an SVG path (our subset) into a list of subpaths of points."""
    toks = re.findall(r"[MmLlHhVvCcQqTtZzAa]|-?\d*\.?\d+(?:e-?\d+)?", d)
    i = 0; cur = (0, 0); start = (0, 0); subs = []; pts = []; cmd = None; lastq = None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]; i += 1
            if cmd in "Zz":
                if pts: pts.append(start); subs.append(pts); pts = []
                cur = start; continue
        rel = cmd.islower(); C = cmd.upper()
        ox, oy = (cur if rel else (0, 0))
        if C == "M":
            if pts: subs.append(pts)
            cur = (ox + num(), oy + num()); start = cur; pts = [cur]; cmd = "l" if rel else "L"
        elif C == "L":
            cur = (ox + num(), oy + num()); pts.append(cur)
        elif C == "H":
            cur = ((cur[0] if rel else 0) + num(), cur[1]); pts.append(cur)
        elif C == "V":
            cur = (cur[0], (cur[1] if rel else 0) + num()); pts.append(cur)
        elif C == "C":
            p1 = (ox + num(), oy + num()); p2 = (ox + num(), oy + num()); p3 = (ox + num(), oy + num())
            p0 = cur
            for k in range(1, 25):
                t = k / 24
                x = (1-t)**3*p0[0] + 3*(1-t)**2*t*p1[0] + 3*(1-t)*t*t*p2[0] + t**3*p3[0]
                y = (1-t)**3*p0[1] + 3*(1-t)**2*t*p1[1] + 3*(1-t)*t*t*p2[1] + t**3*p3[1]
                pts.append((x, y))
            cur = p3
        elif C in "QT":
            if C == "Q":
                q = (ox + num(), oy + num())
            else:
                q = (2*cur[0] - lastq[0], 2*cur[1] - lastq[1]) if lastq else cur
            p3 = (ox + num(), oy + num()); p0 = cur
            for k in range(1, 13):
                t = k / 12
                pts.append(((1-t)**2*p0[0] + 2*(1-t)*t*q[0] + t*t*p3[0], (1-t)**2*p0[1] + 2*(1-t)*t*q[1] + t*t*p3[1]))
            cur = p3; lastq = q; continue
        elif C == "A":
            rx_, ry_, _, laf, sw = num(), num(), num(), num(), num(); end = (ox + num(), oy + num())
            # approximate small arcs as a semicircle bulge
            mx, my = (cur[0]+end[0])/2, (cur[1]+end[1])/2
            r = math.hypot(end[0]-cur[0], end[1]-cur[1]) / 2
            a0 = math.atan2(cur[1]-my, cur[0]-mx)
            for k in range(1, 13):
                a = a0 + (math.pi * k / 12) * (1 if sw else -1)
                pts.append((mx + r*math.cos(a), my + r*math.sin(a)))
            cur = end
        lastq = None
    if pts: subs.append(pts)
    return subs


def add_freeform(slide, pts, closed):
    fb = slide.shapes.build_freeform(Emu(int(pts[0][0]*PT)), Emu(int(pts[0][1]*PT)), scale=1.0)
    fb.add_line_segments([(Emu(int(x*PT)), Emu(int(y*PT))) for x, y in pts[1:]], close=closed)
    return fb.convert_to_shape()


def convert(svg_path, out):
    root = ET.parse(svg_path).getroot()
    _, _, W, H = map(float, root.get("viewBox").split())
    base = svg_path.rsplit("/", 1)[0] if "/" in svg_path else "."
    prs = Presentation(); prs.slide_width = Emu(int(W*PT)); prs.slide_height = Emu(int(H*PT))
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    def walk(el, group_id=None):
        tag = el.tag.replace(SVGNS, "")
        a = el.attrib
        gid = a.get("id", group_id)
        if tag in ("defs", "marker"):
            return
        if tag in ("svg", "g"):
            for ch in el: walk(ch, gid)
            return
        stroke = col(a.get("stroke")); sw = float(a.get("stroke-width", 1))
        fcol = col(a.get("fill", "#000000")); dash = a.get("stroke-dasharray"); arrow = "marker-end" in a
        cap = a.get("stroke-linecap")
        shp = None
        if tag == "rect":
            x, y, w, h = (float(a.get(k, 0)) for k in ("x", "y", "width", "height"))
            kind = MSO_SHAPE.ROUNDED_RECTANGLE if float(a.get("rx", 0)) > 0 else MSO_SHAPE.RECTANGLE
            shp = slide.shapes.add_shape(kind, Emu(int(x*PT)), Emu(int(y*PT)), Emu(int(w*PT)), Emu(int(h*PT)))
            if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
                shp.adjustments[0] = min(0.5, float(a["rx"]) / min(w, h))
            fill(shp, fcol, a.get("fill-opacity")); set_line(shp.line, stroke, sw, dash)
        elif tag == "circle":
            cx, cy, r = float(a["cx"]), float(a["cy"]), float(a["r"])
            shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Emu(int((cx-r)*PT)), Emu(int((cy-r)*PT)), Emu(int(2*r*PT)), Emu(int(2*r*PT)))
            fill(shp, fcol); set_line(shp.line, stroke, sw)
        elif tag == "line":
            x1, y1, x2, y2 = (float(a[k]) for k in ("x1", "y1", "x2", "y2"))
            shp = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Emu(int(x1*PT)), Emu(int(y1*PT)), Emu(int(x2*PT)), Emu(int(y2*PT)))
            set_line(shp.line, stroke, sw, dash, arrow, cap)
        elif tag in ("polygon", "polyline"):
            nums = [float(v) for v in re.split(r"[ ,]+", a["points"].strip())]
            pts = list(zip(nums[0::2], nums[1::2]))
            shp = add_freeform(slide, pts, tag == "polygon")
            fill(shp, fcol if tag == "polygon" else None); set_line(shp.line, stroke, sw, dash, cap=cap)
            if a.get("stroke-linejoin") == "round" and stroke is not None:
                etree.SubElement(shp.line._get_or_add_ln(), qn("a:round"))
        elif tag == "path":
            for sub in path_points(a["d"]):
                closed = sub[0] == sub[-1] and len(sub) > 2
                shp = add_freeform(slide, sub, closed)
                fill(shp, fcol if a.get("fill", "#000") != "none" else None)
                set_line(shp.line, stroke, sw, dash, arrow, cap)
        elif tag == "image":
            href = a.get("href") or a.get("{http://www.w3.org/1999/xlink}href")
            x, y, w, h = (float(a[k]) for k in ("x", "y", "width", "height"))
            p = f"{base}/{href}"
            if a.get("preserveAspectRatio", "") != "none":
                iw, ih = Image.open(p).size
                s = min(w/iw, h/ih); nw, nh = iw*s, ih*s; x += (w-nw)/2; y += (h-nh)/2; w, h = nw, nh
            shp = slide.shapes.add_picture(p, Emu(int(x*PT)), Emu(int(y*PT)), Emu(int(w*PT)), Emu(int(h*PT)))
        elif tag == "text":
            x, y = float(a["x"]), float(a["y"]); fs = float(a.get("font-size", 7))
            anchor = a.get("text-anchor", "start"); txt = el.text or ""
            wbox = max(10, len(txt) * fs * 0.62); hbox = fs * 1.4
            left = x - wbox if anchor == "end" else (x - wbox/2 if anchor == "middle" else x)
            shp = slide.shapes.add_textbox(Emu(int(left*PT)), Emu(int((y - fs*1.05)*PT)), Emu(int(wbox*PT)), Emu(int(hbox*PT)))
            tf = shp.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.word_wrap = False; tf.vertical_anchor = MSO_ANCHOR.TOP
            pgh = tf.paragraphs[0]
            pgh.alignment = {"end": PP_ALIGN.RIGHT, "middle": PP_ALIGN.CENTER}.get(anchor, PP_ALIGN.LEFT)
            r = pgh.add_run(); r.text = txt; r.font.size = Pt(fs); r.font.name = "Arial"
            r.font.bold = a.get("font-weight") == "bold"
            if fcol is not None: r.font.color.rgb = fcol
        if shp is not None:
            spPr = shp._element.find(qn("p:spPr"))
            if spPr is not None and spPr.find(qn("a:effectLst")) is None:
                eff = etree.SubElement(spPr, qn("a:effectLst"))
                # keep schema order: effectLst must come after ln
                ln = spPr.find(qn("a:ln"))
                if ln is not None: ln.addnext(eff)
            st = shp._element.find(qn("p:style"))
            if st is not None: shp._element.remove(st)
            if gid: shp.name = gid
    walk(root)
    prs.save(out)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
