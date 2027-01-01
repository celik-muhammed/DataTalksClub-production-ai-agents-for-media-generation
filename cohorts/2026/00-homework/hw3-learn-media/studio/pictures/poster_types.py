"""The building blocks of a poster. They hold words and plots, and know nothing about the layout.

Notes
-----
For developers: a number in a text always comes from the facts of a plot, never from the keyboard.
Facts arrive in the order of the plots: the main plot first, then the small ones.

See Also
--------
topics.py, topics_lines.py, topics_groups.py, topics_models.py, topics_nine.py : The words.
posters.py : Turns them into pictures.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from .true_plots import Facts

type Number = tuple[str, str]
CV = "right in cross-validation"


@dataclass(frozen=True)
class Plot:
    """One true plot, its title, and one line that may use its numbers."""

    title: str
    draw: Callable[[Any], Facts]
    says: str | Callable[[Facts], str] = ""

    def caption(self, facts: Facts) -> str:
        """Return the line below the plot."""
        return self.says if isinstance(self.says, str) else self.says(facts)


@dataclass(frozen=True)
class Topic:
    """One idea and one real case: a formula, a main plot, three numbers, small plots and three boxes of advice."""

    title: str
    tagline: str
    case: str
    formula: tuple[str, str]
    plots: tuple[Plot, ...]
    numbers: Callable[[Sequence[Facts]], Sequence[Number]]
    assumes: tuple[str, ...]
    tips: tuple[str, ...]
    careful: tuple[str, ...]
    data: str
    page: str


@dataclass(frozen=True)
class Comparison:
    """Nine models on the same data."""

    title: str
    tagline: str
    case: str
    plots: tuple[Plot, ...]
    score: str
    lesson: Callable[[Sequence[Facts]], str]
    data: str
    page: str
    groups: tuple[str, ...] = ()
    number: Callable[[Facts], str] = lambda facts: f"{facts['score']:.1%}"


def percent(key: str = "score", words: str = CV) -> Callable[[Facts], str]:
    return lambda facts: f"{facts[key]:.0%} {words}"
