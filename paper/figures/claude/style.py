"""Matplotlib style shared by the data figures (468 pt = 16.51 cm wide, black Arial labels of at least 8 pt)."""
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, GRAY = "#006E9E", "#E07B00", "#B4BBBF"
WIDTH = 468 / 72
mpl.rcParams.update({
    "font.family": "Arial", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 0, "savefig.facecolor": "white",
    "axes.edgecolor": "#404040"})


def bars(ax, labels, means, spans, colors, xlabel, letter, show=True, xmax=None):
    """Horizontal bars with 95% intervals; the first row is on top."""
    y = range(len(labels))
    err = [[m - lo for m, (lo, hi) in zip(means, spans)], [hi - m for m, (lo, hi) in zip(means, spans)]]
    ax.barh(y, means, height=0.68, color=colors, xerr=err, error_kw=dict(lw=0.8, capsize=1.8, capthick=0.8, ecolor="black"))
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels if show else [])
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.set_xlim(0, xmax)
    ax.set_xlabel(xlabel, labelpad=2)
    panel(ax, letter)


def panel(ax, letter, dx=-3, dy=3):
    ax.annotate(letter, (0, 1), xycoords="axes fraction", xytext=(dx, dy), textcoords="offset points",
                fontsize=10, fontweight="bold", ha="right", va="bottom")


def save(fig, path):
    fig.savefig(path, dpi=600)
    plt.close(fig)
