"""Fig 3: seams close, the bleed fills, the cost stays near one minute, and this holds for every carton."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
import evidence as E
from style import BLUE, GRAY, ORANGE, WIDTH, bars, panel, plt, save

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fig3.png")
names = list(E.METHODS.values())
colors = [BLUE] + [GRAY] * 6
fig = plt.figure(figsize=(WIDTH, 1.95))
top, h = 0.21, 0.66
boxes = [(0.232, 0.15), (0.415, 0.15), (0.598, 0.15), (0.812, 0.172)]
axes = [fig.add_axes([x, top, w, h]) for x, w in boxes]
for ax, metric, label, letter, xmax in zip(axes, ("non_native_7_sdr", "bleed_fill_v2_pct", "elapsed_seconds"),
                                           ("Seam break", "Bleed fill (%)", "Time (s)"), "ABC", (20, 60, 120)):
    bars(ax, names, [E.mean(m, metric) for m in E.METHODS], [E.interval(m, metric) for m in E.METHODS], colors,
         label, letter, show=ax is axes[0], xmax=xmax)
axes[0].get_yticklabels()[0].set_fontweight("bold")
axes[0].set_xticks([0, 5, 10, 15, 20]); axes[1].set_xticks([0, 20, 40, 60]); axes[2].set_xticks([0, 40, 80, 120])

ax = axes[3]
flat, ours = E.cartons(E.FLAT, "non_native_7_sdr"), E.cartons("full", "non_native_7_sdr")
order = sorted(flat, key=flat.get)
x = range(1, len(order) + 1)
ax.plot(x, [flat[k] for k in order], color="#6B7377", lw=1.4)
ax.plot(x, [ours[k] for k in order], color=BLUE, lw=1.4)
ax.axhline(1, color="#404040", lw=0.7, ls=(0, (3, 2)))
ax.set_ylim(0, 8); ax.set_xlim(0, 41); ax.set_xticks([1, 20, 40]); ax.set_yticks([0, 2, 4, 6, 8])
ax.tick_params(axis="y", length=2.5)
ax.set_xlabel("Test carton", labelpad=2); ax.set_ylabel("Seam break", labelpad=2)
ax.text(3, 6.0, "Flat, same\nprompts", ha="left", va="bottom", linespacing=1.0)
ax.text(40, 2.3, "DieLineDiff", ha="right", va="bottom", fontweight="bold")
ax.text(40, 0.85, "Inside a panel", ha="right", va="top")
panel(ax, "D", dx=-14)
save(fig, out)
