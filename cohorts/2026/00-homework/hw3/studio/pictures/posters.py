"""Draw tall posters for LinkedIn from true scikit-learn plots. No GPU, no download, no cost.

Notes
-----
For users: ``python -m studio draw --out runs/posters`` draws every poster, and each plot as a file of
its own. ``--only lasso`` draws one. The same version of the libraries gives the same picture, so you
can run it again at any time.

For developers: this file knows only the layout. `topics.py` has the words and the plots. A text that
does not fit raises an error, so a poster with a cut text is never saved.

See Also
--------
topics*.py : The words.
topic_plots.py, true_plots.py : The plots.
test_posters.py : The tests.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

from .poster_types import Comparison, Topic
from .topics import COMPARISONS, TOPICS
from .topics_groups import GROUPS
from .topics_lines import LINES
from .topics_models import MODELS
from .topics_nine import NINE
from .true_plots import BLUE, GREEN, ORANGE, Facts

__all__ = ["POSTERS", "draw", "plot_file", "save_all"]

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[5] / "01-consistent-media-generation-on-serverless-gpus/assets/fonts"
POSTERS: dict[str, Topic | Comparison] = TOPICS | LINES | GROUPS | MODELS | COMPARISONS | NINE

WIDE, HIGH, DPI = 10.8, 13.5, 200  # 2160 x 2700 pixels, the tall format 4:5
INK, SOFT, EDGE, PAPER, TINT = "#14213d", "#5b6475", "#dfe3ea", "#fbfaf7", "#eaf3fb"
LEFT, FULL, GAP = 0.05, 0.90, 0.021
THIRD = (FULL - 2 * GAP) / 3

type View = tuple[float, float, float, float]  # left, bottom, right, top as shares of the page


def _row(count: int, y: float, high: float) -> list[View]:
    """Return boxes side by side."""
    width = (FULL - GAP * (count - 1)) / count
    left = [LEFT + n * (width + GAP) for n in range(count)]
    return [(x, y, x + width, y + high) for x in left]


# The place of every box. The films read it too, so the camera always finds the right part.
HEAD: View = (LEFT, 0.842, LEFT + FULL, 0.995)
BOXES: dict[str, dict[str, Any]] = {
    "topic": {
        "head": HEAD,
        "main": (LEFT, 0.518, LEFT + FULL, 0.828),
        "cards": _row(3, 0.444, 0.060),
        "small": lambda count: _row(count, 0.224, 0.206),
        "advice": _row(3, 0.055, 0.155),
        "title": 0.030,  # the height of the title of a plot
    },
    "comparison": {
        "head": (LEFT, 0.900, LEFT + FULL, 0.995),
        "cells": [box for n in range(3) for box in _row(3, 0.652 - n * 0.254, 0.240)],
        "lesson": (LEFT, 0.055, LEFT + FULL, 0.103),
        "title": 0.056,
    },
}


def _style() -> dict[str, Any]:
    """Return the Matplotlib settings. The font of the course is used if it is there."""
    from matplotlib import font_manager

    known = {font.fname for font in font_manager.fontManager.ttflist}
    for file in sorted(FONTS.glob("*.ttf")):
        if str(file) not in known:
            font_manager.fontManager.addfont(str(file))
    return {
        "font.family": ["Inter", "DejaVu Sans"] if FONTS.is_dir() else ["DejaVu Sans"],
        "mathtext.fontset": "stix",
        "axes.linewidth": 0.8,
        "axes.edgecolor": SOFT,
        "text.color": INK,
        "axes.labelcolor": INK,
    }


class Canvas:
    """A page that measures every text. All places are shares of the page, from the lower left."""

    def __init__(self, wide: float = WIDE, high: float = HIGH) -> None:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        self.wide, self.high = wide, high  # inches
        self.figure = Figure((wide, high), dpi=100, facecolor=PAPER)
        self._renderer = FigureCanvasAgg(self.figure).get_renderer()
        self._texts: list[tuple[Any, tuple[float, float, float, float]]] = []

    def box(self, x: float, y: float, w: float, h: float, *, tint: bool = False) -> None:
        """Draw a box with round corners."""
        from matplotlib.patches import FancyBboxPatch

        self.figure.add_artist(
            FancyBboxPatch(
                (x * self.wide, y * self.high), w * self.wide, h * self.high,
                boxstyle="round,pad=0,rounding_size=.12", fc=TINT if tint else "white",
                ec="#c5dff2" if tint else EDGE, lw=1.2, zorder=-5,
                transform=self.figure.dpi_scale_trans,
            )
        )  # fmt: skip

    def size(self, text: Any) -> tuple[float, float, float, float]:
        """Return left, bottom, right and top of a text."""
        b = text.get_window_extent(self._renderer)
        return (
            b.x0 / 100 / self.wide,
            b.y0 / 100 / self.high,
            b.x1 / 100 / self.wide,
            b.y1 / 100 / self.high,
        )

    def text(
        self, x: float, y: float, words: str, size: float, room: tuple[float, float, float, float],
        *, wrap: bool = False, color: str = INK, bold: bool = False, ha: str = "left",
        va: str = "baseline",
    ) -> Any:  # fmt: skip
        """Write a text that has to stay inside `room` (left, bottom, right, top)."""
        look = {"fontsize": size, "weight": "bold" if bold else "normal"}
        if wrap:
            words = self._wrap(words, room[2] - x, look)
        text = self.figure.text(x, y, words, color=color, ha=ha, va=va, linespacing=1.4, **look)
        self._texts.append((text, room))
        return text

    def _wrap(self, words: str, width: float, look: dict[str, Any]) -> str:
        lines: list[str] = [""]
        for word in words.split():
            longer = f"{lines[-1]} {word}".strip()
            probe = self.figure.text(0, 0, longer, **look)
            left, _, right, _ = self.size(probe)
            probe.remove()
            if right - left > width and lines[-1]:
                lines.append(word)
            else:
                lines[-1] = longer
        return "\n".join(lines)

    def faults(self) -> list[str]:
        """Return each text that leaves its room or touches another text."""
        sizes = []
        for text, room in self._texts:
            x0, y0, x1, y1 = self.size(text)
            air = 0.25 * text.get_fontsize() / 72 / self.high  # the line spacing adds empty space
            sizes.append((text.get_text(), (x0, y0 + air, x1, y1 - air), room))
        out = [
            f"does not fit: {words!r}"
            for words, (x0, y0, x1, y1), (a, b, c, d) in sizes
            if x0 < a - 1e-3 or y0 < b - 1e-3 or x1 > c + 1e-3 or y1 > d + 1e-3
        ]
        for (one, p, _), (two, q, _) in combinations(sizes, 2):
            if p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]:
                out.append(f"{one!r} touches {two!r}")
        return out


def _finish(ax: Any, size: float) -> None:
    """Give the axes of every plot the same look."""
    if ax.axison and len(ax.get_xticks()):
        ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=size - 1, color=SOFT, labelcolor=SOFT)
    ax.xaxis.label.set_size(size)
    ax.yaxis.label.set_size(size)
    legend = ax.get_legend()
    if legend:
        legend.get_frame().set(facecolor="white", edgecolor="none", alpha=0.85)
        legend.get_title().set_fontsize(size - 1)
        for text in legend.get_texts():
            text.set_fontsize(size)


def _head_and_foot(page: Canvas, poster: Topic | Comparison) -> None:
    top = (LEFT, 0.90, 0.95, 1.0)
    page.text(LEFT, 0.957, poster.title, 34, top, bold=True)
    page.text(LEFT, 0.932, poster.tagline, 14, top, color=SOFT)
    page.text(LEFT, 0.9085, poster.case, 14, top, color=BLUE, bold=True)
    foot = (LEFT, 0.01, 0.95, 0.045)
    example = poster.page.rsplit("/", 1)[1].removesuffix(".html")
    source = f"Real data: {poster.data} · see {example} on scikit-learn.org"
    page.text(LEFT, 0.022, source, 10, foot, color=SOFT)
    page.text(0.95, 0.022, "scikit-learn + Matplotlib", 10, foot, color=SOFT, ha="right")


def _topic(page: Canvas, topic: Topic) -> list[Facts]:
    """Lay out one topic."""
    figure = page.figure
    page.box(LEFT, 0.842, FULL, 0.056, tint=True)
    room = (LEFT + 0.01, 0.842, 0.94, 0.898)
    page.text(0.07, 0.870, topic.formula[0], 13, room, color=BLUE, bold=True, va="center")
    page.text(0.55, 0.870, topic.formula[1], 19, room, ha="center", va="center")

    main, *small = topic.plots
    page.box(LEFT, 0.518, FULL, 0.310)
    page.text(0.07, 0.803, main.title, 13.5, (LEFT, 0.518, 0.94, 0.828), bold=True)
    ax = figure.add_axes((0.115, 0.567, 0.80, 0.222))
    facts = [main.draw(ax)]
    _finish(ax, 11.5)
    _shrink(page, ax, (LEFT + 0.012, 0.524, 0.94, 0.795))

    width = (FULL - GAP * (len(small) - 1)) / len(small)
    for n, plot in enumerate(small):
        x = LEFT + n * (width + GAP)
        page.box(x, 0.224, width, 0.206)
        room = (x + 0.008, 0.224, x + width - 0.005, 0.430)
        page.text(x + 0.018, 0.408, plot.title, 12.5, room, bold=True)
        ax = figure.add_axes((x + 0.022, 0.256, width - 0.044, 0.142))
        facts.append(plot.draw(ax))
        _finish(ax, 9.5)
        _shrink(page, ax, (x + 0.012, 0.254, x + width - 0.012, 0.399))
        words = plot.caption(facts[-1])
        page.text(x + width / 2, 0.234, words, 10.5, room, color=SOFT, ha="center")

    for n, ((value, words), color) in enumerate(
        zip(topic.numbers(facts), (BLUE, ORANGE, GREEN), strict=True)
    ):
        x = LEFT + n * (THIRD + GAP)
        page.box(x, 0.444, THIRD, 0.060)
        room = (x + 0.004, 0.444, x + THIRD - 0.004, 0.504)
        page.text(x + THIRD / 2, 0.479, value, 19, room, color=color, bold=True, ha="center")
        page.text(x + THIRD / 2, 0.453, words, 10.5, room, color=SOFT, ha="center")

    advice = (
        ("It assumes", topic.assumes),
        ("Practical tips", topic.tips),
        ("Be careful", topic.careful),
    )
    for n, ((title, lines), color) in enumerate(zip(advice, (BLUE, GREEN, ORANGE), strict=True)):
        x = LEFT + n * (THIRD + GAP)
        page.box(x, 0.055, THIRD, 0.155)
        room = (x + 0.01, 0.060, x + THIRD - 0.012, 0.210)
        page.text(x + 0.018, 0.186, title, 13, room, color=color, bold=True)
        y = 0.174
        for line in lines:
            page.text(x + 0.018, y, "•", 11, room, color=color, va="top")
            text = page.text(x + 0.033, y, line, 11, room, wrap=True, va="top")
            y = page.size(text)[1] - 0.006
    return facts


def _shrink(page: Canvas, ax: Any, room: tuple[float, float, float, float]) -> None:
    """Make the axes smaller until their labels fit into the room."""
    x0, y0, x1, y1 = ax.get_position().extents
    b = ax.get_tightbbox(page._renderer)
    left, low = b.x0 / 100 / page.wide, b.y0 / 100 / page.high
    right, high = b.x1 / 100 / page.wide, b.y1 / 100 / page.high
    x0, y0 = x0 + max(0, room[0] - left), y0 + max(0, room[1] - low)
    x1, y1 = x1 - max(0, right - room[2]), y1 - max(0, high - room[3])
    ax.set_position((x0, y0, x1 - x0, y1 - y0))


def _comparison(page: Canvas, poster: Comparison) -> list[Facts]:
    """Lay out nine models in three rows."""
    facts = []
    for n, plot in enumerate(poster.plots):
        x, y = LEFT + n % 3 * (THIRD + GAP), 0.652 - n // 3 * 0.254
        page.box(x, y, THIRD, 0.240)
        room = (x + 0.01, y, x + THIRD - 0.01, y + 0.240)
        ax = page.figure.add_axes((x + 0.02, y + 0.016, THIRD - 0.04, 0.164))
        facts.append(plot.draw(ax))
        _finish(ax, 10)
        page.text(x + 0.02, y + 0.212, plot.title, 13.5, room, bold=True)
        page.text(x + 0.02, y + 0.190, plot.caption(facts[-1]), 11, room, color=SOFT)
        score = poster.number(facts[-1])
        page.text(
            x + THIRD - 0.02, y + 0.212, score, 13.5, room, color=GREEN, bold=True, ha="right"
        )
    line = (LEFT, 0.105, 0.95, 0.140)
    for n, (name, mark, color) in enumerate(
        zip(poster.groups, "●■▲", (BLUE, ORANGE, GREEN), strict=False)
    ):
        dot = page.text(LEFT + n * 0.125, 0.119, mark, 12, line, color=color)
        dot.set_family("DejaVu Sans")
        page.text(LEFT + 0.022 + n * 0.125, 0.119, name, 11.5, line)
    page.text(0.95, 0.119, poster.score, 11, line, color=SOFT, ha="right")
    page.box(LEFT, 0.055, FULL, 0.048, tint=True)
    room = (LEFT + 0.01, 0.055, 0.94, 0.103)
    page.text(
        0.5, 0.079, poster.lesson(facts), 13, room, color=BLUE, bold=True, ha="center", va="center"
    )
    return facts


def draw(name: str, path: Path) -> list[Facts]:
    """Draw one poster.

    Parameters
    ----------
    name : str
        A key of `POSTERS`.
    path : Path
        The PNG file to write.

    Returns
    -------
    list of dict
        The numbers of each plot, in the order of the plots.

    Raises
    ------
    KeyError
        If there is no poster with this name.
    ValueError
        If a text does not fit or touches another text. Then no file is written.
    """
    import matplotlib

    if name not in POSTERS:
        raise KeyError(f"no poster {name!r}; there are {', '.join(POSTERS)}")
    poster = POSTERS[name]
    with matplotlib.rc_context(_style()):
        page = Canvas()
        _head_and_foot(page, poster)
        layout = _topic if isinstance(poster, Topic) else _comparison
        facts = layout(page, poster)  # type: ignore[operator]
        if faults := page.faults():
            raise ValueError(f"{name}: " + "; ".join(faults))
        path.parent.mkdir(parents=True, exist_ok=True)
        page.figure.savefig(path, dpi=DPI, metadata={"Software": None})
    return facts


def plot_file(topic: Topic, place: int, path: Path) -> Facts:
    """Draw one plot of a topic as a picture of its own, 1600 x 1200 pixels.

    It says its topic, its question and its data, because it is often seen without the poster.

    Raises
    ------
    ValueError
        If a text does not fit. Then no file is written.
    """
    import matplotlib

    plot = topic.plots[place]
    with matplotlib.rc_context(_style()):
        page = Canvas(8, 6)
        figure = page.figure
        top = (0.04, 0.80, 0.96, 1.0)
        page.text(0.04, 0.925, plot.title, 17, top, bold=True)
        page.text(0.04, 0.872, f"{topic.title}. {topic.case}", 11, top, color=BLUE)
        figure.set_layout_engine("constrained", rect=(0.03, 0.11, 0.94, 0.735))
        ax = figure.subplots()
        facts = plot.draw(ax)
        _finish(ax, 12)
        foot = (0.04, 0.01, 0.96, 0.11)
        page.text(0.5, 0.071, plot.caption(facts), 11.5, foot, ha="center")
        page.text(0.04, 0.022, f"Real data: {topic.data}", 9, foot, color=SOFT)
        page.text(0.96, 0.022, "scikit-learn + Matplotlib", 9, foot, color=SOFT, ha="right")
        if faults := page.faults():
            raise ValueError(f"{topic.title}, plot {place + 1}: " + "; ".join(faults))
        path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(path, dpi=DPI, metadata={"Software": None})
    return facts


def save_all(out: Path, names: Sequence[str] = ()) -> dict[str, list[Facts]]:
    """Draw posters, and the plots of each topic as files. Return the numbers of every plot."""
    facts = {}
    for name in names or POSTERS:
        facts[name] = draw(name, out / "posters" / f"{name}.png")
        poster = POSTERS[name]
        if isinstance(poster, Topic):
            for n in range(len(poster.plots)):
                plot_file(poster, n, out / "plots" / f"{name}-{n + 1}.png")
    return facts
