"""Shared drawing helpers for the paper figures.

`corner` shows the folded carton from the back-left, where the left, back and top panels meet.
All three visible edges are joined only by folding, so a break in the artwork shows up there.
Pixels come unchanged from the archived print sheets; only the viewing angle is applied.
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "code"))
from dielinediff.dieline.geometry import build_geometry  # noqa: E402

# Folder with <method>/preflight/<brief>-<seed>.png taken from https://zenodo.org/records/25077557
IMAGES = os.environ.get("DIELINEDIFF_IMAGES", os.path.join(REPO, "..", "cache", "images", "test"))
VIEW = (-1.35, 0.85, -1.75)
_GEOMETRY = {}


def sheet(method, brief, seed):
    return os.path.join(IMAGES, method, "preflight", f"{brief}-{seed}.png")


def geometry(size):
    """Carton geometry on the pixel grid of an archived sheet."""
    if size not in _GEOMETRY:
        for ppm in (6.4, 128 / 31, 4.0):
            g = build_geometry(pixels_per_mm=ppm)
            i = g.topology["image"]
            if (i["width"], i["height"]) == tuple(size):
                _GEOMETRY[size] = g
                break
    return _GEOMETRY[size]


def projection(direction=VIEW):
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    r = np.cross((0, 1.0, 0), d)
    r /= np.linalg.norm(r)
    return np.stack([r, -np.cross(d, r)])  # 3D millimetres -> 2D millimetres, y pointing down


def outline(faces=("L", "B", "T"), direction=VIEW):
    """2D corner points (mm) of the visible faces, shifted so that the drawing starts at 0, 0."""
    topo = geometry((1592, 1792)).topology if (1592, 1792) in _GEOMETRY else build_geometry(pixels_per_mm=6.4).topology
    P = projection(direction)
    pts = {f: np.array(topo["faces"][f]["corners_mm"]) @ P.T for f in faces}
    lo = np.min([v.min(0) for v in pts.values()], axis=0)
    return {f: v - lo for f, v in pts.items()}


def _bilinear(img, x, y):
    h, w = img.shape[:2]
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def corner(path, px_per_mm=10.0, keep_mm=None, faces=("L", "B", "T"), direction=VIEW, oversample=2):
    """Orthographic view of the folded carton; `keep_mm` keeps the upper part of the view."""
    img = np.asarray(Image.open(path).convert("RGB")).astype(np.float64)
    topo = geometry((img.shape[1], img.shape[0])).topology
    P = projection(direction)
    pts = np.concatenate([np.array(topo["faces"][f]["corners_mm"]) @ P.T for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    if keep_mm:
        hi = np.array([hi[0], lo[1] + keep_mm])
    s = px_per_mm * oversample
    w, h = np.ceil((hi - lo) * px_per_mm).astype(int) * oversample
    out = np.full((h, w, 3), 255.0)
    yy, xx = np.mgrid[0:h, 0:w]
    q = np.stack([(xx + .5) / s + lo[0], (yy + .5) / s + lo[1]], -1)
    for f in faces:
        c = np.array(topo["faces"][f]["corners_mm"]) @ P.T  # top-left, top-right, bottom-right, bottom-left
        ab = (q - c[0]) @ np.linalg.inv(np.stack([c[1] - c[0], c[3] - c[0]], 1)).T
        m = ((ab >= 0) & (ab <= 1)).all(-1)
        x0, y0, x1, y1 = topo["faces"][f]["rect"]
        out[m] = _bilinear(img[y0:y1, x0:x1], ab[m][:, 0] * (x1 - x0) - .5, ab[m][:, 1] * (y1 - y0) - .5)
    im = Image.fromarray(out.clip(0, 255).astype(np.uint8))
    return im.resize((w // oversample, h // oversample), Image.Resampling.BOX)


def bleed_strip(path, height_mm=14.0, inside_mm=16.0, centre=0.5):
    """Left cut edge of the left panel: 3 mm of bleed and the artwork inside it, original pixels."""
    im = Image.open(path).convert("RGB")
    topo = geometry(im.size).topology
    ppm = topo["image"]["pixels_per_mm"]
    x0, y0, x1, y1 = topo["faces"]["L"]["rect"]
    cy = y0 + (y1 - y0) * centre
    return im.crop((round(x0 - 3 * ppm), round(cy - height_mm / 2 * ppm),
                    round(x0 + inside_mm * ppm), round(cy + height_mm / 2 * ppm)))
