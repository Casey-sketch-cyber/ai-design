"""Regression checks for the published bars and archived significance marks."""

import pytest

pytest.importorskip("matplotlib")
pytest.importorskip("scipy")

from dielinediff import paper_figures as plots


@pytest.fixture
def render():
    figures = []

    def draw(build):
        fig = build(plots.ARCHIVE)
        figures.append(fig)
        assert fig.get_figwidth() <= 7.5 and fig.get_figheight() <= 8.75
        for ax in fig.axes:
            assert ax.get_ylim()[0] == 0
            intervals = [line for group in ax.collections for line in group.get_segments()]
            assert len(intervals) == len(ax.patches)
            for bar, interval in zip(ax.patches, intervals, strict=True):
                assert interval[0, 0] == pytest.approx(bar.get_x() + bar.get_width() / 2)
                assert interval[0, 1] <= bar.get_height() <= interval[1, 1]
        return fig.axes

    yield draw
    for fig in figures:
        plots.plt.close(fig)


def _heights(ax):
    return [bar.get_height() for bar in ax.patches]


def _stars(ax):
    return [text.xy[0] for text in ax.texts if text.get_text() == "*"]


def test_figure3_table1_order_and_means(render):
    axes = render(plots.figure3)
    expected = [
        (2, [1.84, 4.93, 4.91, 6.78, 6.76, 8.06, 17.19]),
        (3, [0.365, 0.391, 0.395, 0.458, 0.458, 0.430, 0.478]),
        (1, [52.0, 33.1, 32.5, 44.7, 44.6, 33.2, 6.5]),
        (1, [54.7, 43.1, 43.1, 14.2, 14.0, 105.7, 110.2]),
    ]
    for ax, (decimals, means) in zip(axes, expected, strict=True):
        assert [round(v, decimals) for v in _heights(ax)] == means
    assert [_stars(ax) for ax in axes] == [list(range(1, 7))] * 3 + [[]]


def test_figure5_only_registered_significant_endpoints(render):
    axes = render(plots.figure5)
    assert [_stars(ax) for ax in axes] == [[1, 2, 7], [4], [6, 7, 8, 9]]
    for ax, (variant, digits, mean) in zip(axes, [(2, 2, 6.52), (4, 1, 29.4), (7, 2, 11.17)], strict=True):
        assert len(ax.patches) == 14
        assert round(_heights(ax)[variant], digits) == mean
        dashed = [line for line in ax.lines if line.is_dashed()]
        assert len(dashed) == 1
        assert list(dashed[0].get_ydata()) == [_heights(ax)[0]] * 2


def test_s3_box_blur_and_eight_box_sweep(render):
    a, b, c = render(plots.figure6)
    blur = _heights(a)
    combined = [(8 * ring + 2 * cap) / 10 for ring, cap in zip(blur[:7], blur[7:], strict=True)]
    assert combined == pytest.approx([9.25, 15.83333, 18, 43.58333, 43.58333, 67.83333, 56.25])
    v1 = _heights(b)
    assert len(v1) == 10
    assert [round(v, 3) for v in (v1[0], min(v1[1:-1]), max(v1[1:-1]), v1[-1])] == [1.474, 1.121, 1.228, 1.342]
    changes = _heights(c)
    assert len(changes) == 16
    assert [round(v) for v in (min(changes[:8]), max(changes[:8]))] == [13, 24]
    assert [round(v, 1) for v in (min(changes[8:]), max(changes[8:]))] == [4.5, 6.5]
