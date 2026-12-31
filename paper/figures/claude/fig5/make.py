"""Fig 5: take one neighbour away and only the seam that needs it breaks."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
import evidence as E
import render as R
from style import BLUE, GRAY, ORANGE, WIDTH, bars, plt, save

CASE = ("E01-040", 1234)            # the run closest to the median of the three changes shown in E-G
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fig5.png")
KEEP = 66                            # millimetres of the folded view that are shown
fig = plt.figure(figsize=(WIDTH, 3.24))
views = [("DieLineDiff", "DieLineDiff", ()), ("A1", "Ring left open", ("wrap",)),
         ("A7", "3 mm gap around the caps", ("cap",)), ("B2-regional-M", "Flat generator", ("wrap", "cap"))]
H = 3.24
w = 0.2235
h = w * WIDTH * KEEP / 82.94 / H
for i, (folder, name, broken) in enumerate(views):
    ax = fig.add_axes([0.009 + i * (w + 0.0265), 1 - h - 0.061, w, h])
    im = R.corner(R.sheet(folder, *CASE), px_per_mm=11.5, keep_mm=KEEP)
    ax.imshow(im, extent=(0, 82.94, KEEP, 0), interpolation="none")
    ax.axis("off")
    ax.text(0, -2.2, "ABCD"[i], fontsize=10, fontweight="bold", ha="left", va="bottom")
    ax.text(7.5, -2.2, name, ha="left", va="bottom", fontweight="bold" if i == 0 else "normal")
    tri = dict(clip_on=False, lw=0)
    if "wrap" in broken:
        ax.fill([55.4, 53.4, 57.4], [KEEP + .7, KEEP + 4.2, KEEP + 4.2], color=ORANGE, **tri)
    if "cap" in broken:
        for x, y, s in ((0, 12.8, -1), (82.94, 15.3, 1)):
            ax.fill([x + s * .4, x + s * 3.6, x + s * 3.6], [y, y - 2, y + 2], color=ORANGE, **tri)
    ax.set_xlim(0, 82.94)
    ax.set_ylim(KEEP, 0)

keys = ["full", "a1", "a7", "a4", E.FLAT]
names = ["DieLineDiff", "Ring left open", "3 mm gap around the caps", "Bleed closed", "Flat generator"]
worse = lambda k, metric: E.better_on("full", k, metric) >= 36      # on at least 36 of the 40 cartons
for j, (metric, label, xmax) in enumerate((("wrap_lb_delta_e00", "Wraparound step (ΔE$_{00}$)", 18),
                                           ("cap_6_delta_e00", "Cap step (ΔE$_{00}$)", 18), ("bleed_fill_v2_pct", "Bleed fill (%)", 60))):
    ax = fig.add_axes([0.235 + j * 0.262, 0.121, 0.218, 0.317])
    bars(ax, names, [E.mean(k, metric) for k in keys], [E.interval(k, metric) for k in keys],
         [BLUE if k == "full" else ORANGE if worse(k, metric) else GRAY for k in keys], label, "EFG"[j], show=j == 0, xmax=xmax)
    if j == 0:
        ax.get_yticklabels()[0].set_fontweight("bold")
save(fig, out)
