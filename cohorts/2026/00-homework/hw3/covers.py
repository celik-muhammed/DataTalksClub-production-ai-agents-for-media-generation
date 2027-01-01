"""Make a card for each topic of the learn site: a drawn cover next to a true plot.

The big picture::

    16 topics x 3 styles = 48 orders -> one Spot Job -> missing pictures? one more Job
    judge: up to 3 looks at a picture, the first style that passes is the cover
    cover + plot from true_plots.py -> one card for each topic

Notes
-----
For users: the picture only helps to remember the topic. The plot explains it, and it is computed.
A topic without a good picture gets a card with the plot alone.

For developers: `Covers` is the `Factory` of homework 3 with other steps. There is no planned
interruption, because that was only the homework's task. Equal prompts give equal files, so the
three orders of a topic differ in their style.

See Also
--------
factory.py : The Jobs, the limits, the judge and the proof.
true_plots.py : The plots.
test_covers.py : The tests, with an imitated cloud.
"""

from __future__ import annotations

import copy
import textwrap
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

from factory import FIRST, Factory, Order, _patiently, review_picture
from true_plots import PLOTS, SITE, SOURCES

__all__ = [
    "LOOKS",
    "STYLES",
    "TOPICS",
    "Covers",
    "Topic",
    "brief",
    "card",
    "orders",
    "post",
    "topic_of",
]


class Topic(NamedTuple):
    """What a card says and shows."""

    title: str
    scene: str  # one thing, nothing to count: this model cannot count
    says: str  # why this scene fits
    shows: str  # what the plot shows


# The 16 topics of https://github.com/scikit-plots/learn (docs/source/learn-ai/topics, 1 January 2027)
TOPICS = {
    "support-vector-machines": Topic(
        "Support vector machines",
        "a wide empty road between two forests",
        "The border is the middle of the widest road between two groups.",
        "Solid line: the border. Dashed lines: the sides of the road. Only the circled flowers hold it.",
    ),
    "lda-qda": Topic(
        "LDA and QDA",
        "a garden path between red flowers and yellow flowers",
        "A path separates two groups. It can be straight or curved.",
        "LDA gives both species the same shape, so its border is straight. QDA does not, so its border bends.",
    ),
    "nearest-neighbors": Topic(
        "Nearest neighbors",
        "a small village with houses close together",
        "The closest neighbors decide.",
        "The star is a new flower. Its five closest neighbors vote, and the majority wins.",
    ),
    "decision-trees": Topic(
        "Decision trees",
        "a forest path that splits into two paths",
        "Each question sends you down one of two paths.",
        "Two questions about the petal sort three species into three boxes.",
    ),
    "naive-bayes": Topic(
        "Naive Bayes",
        "a magnifying glass on a wooden table",
        "Each clue is looked at on its own.",
        "The flowers lie along a tilted line. The model treats length and width as independent, so its ellipses are not tilted.",
    ),
    "logistic-regression": Topic(
        "Logistic regression",
        "a curved playground slide",
        "An S-shaped curve turns a number into a probability.",
        "Larger cell nuclei, higher chance of a malignant tumor. At the dashed line the chance is one half.",
    ),
    "lasso": Topic(
        "Lasso",
        "a small backpack on a mountain trail",
        "Pack light: keep few features.",
        "To the right the penalty gets stronger. One weight after the other becomes exactly zero.",
    ),
    "elastic-net": Topic(
        "Elastic-Net",
        "a fishing net on a small boat",
        "A net that stretches keeps related features together.",
        "Two blood values say nearly the same. Lasso drops one of them, Elastic-Net uses both.",
    ),
    "bayesian-regression": Topic(
        "Bayesian regression",
        "an open sketchbook with a pencil",
        "New data redraws what we believed before.",
        "The band shows the doubt about the slope. It gets wider away from the patients that the model knows.",
    ),
    "gaussian-processes": Topic(
        "Gaussian processes",
        "a glowing lantern in thick fog",
        "Near the light we are sure, far away we are not.",
        "Light: the model is sure. Dark: it does not know. Far away from the flowers it is dark.",
    ),
    "isotonic-regression": Topic(
        "Isotonic regression",
        "a stone staircase on a green hill",
        "It may stay level or go up, but it never goes down.",
        "The patients scatter widely. The fitted line only stays level or rises.",
    ),
    "probability-calibration": Topic(
        "Probability calibration",
        "an open umbrella in the rain",
        "If the forecast says 80 percent, it should rain 8 times out of 10.",
        "On the dashed line the model says what really happens. Calibration moves it close to that line.",
    ),
    "feature-selection": Topic(
        "Feature selection",
        "a golden key on a velvet cushion",
        "Only the features that help are kept.",
        "Four real measurements and four columns of pure chance. Only the real ones are kept.",
    ),
    "stochastic-gradient-descent": Topic(
        "Stochastic gradient descent",
        "a red ball on the slope of a green hill",
        "Step by step it goes down.",
        "Each step uses one patient. The steps are noisy, but they end near the best place.",
    ),
    "generalized-linear-models": Topic(
        "Generalized linear models",
        "a glass jar full of marbles",
        "Some targets are counts, and a count is never below zero.",
        "For a large waist the straight line goes below zero chin-ups. The Poisson model never does.",
    ),
    "cross-decomposition": Topic(
        "Cross decomposition",
        "a bridge between two islands",
        "It finds what connects two tables.",
        "One number for the body and one for the sport results, chosen so that both fit together best.",
    ),
}
STYLES = ("watercolor", "paper cut-out", "colored pencil")
LOOKS = 3


def orders(topics: Mapping[str, Topic] = TOPICS) -> list[Order]:
    """Write one order for each topic and style, with the columns that the worker needs."""
    made = []
    for name, topic in topics.items():
        for n, style in enumerate(STYLES, start=1):
            made.append(
                {
                    "id": f"{name}-{n}",
                    "name": topic.title,
                    "age": "18",  # the worker of the course wants an age from 1 to 18
                    "wishlist": topic.scene,
                    "wish": topic.says,
                    "greeting": f"{topic.title}. {topic.says}",
                    "prompt": (
                        f"{style.capitalize()} illustration of {topic.scene}. One clear subject, "
                        "centered, soft warm colors, simple background. "
                        "No people, no text, no letters, no signatures, no logos."
                    ),
                }
            )
    return made


def topic_of(order: Mapping[str, str]) -> str:
    """Return the topic of an order."""
    return order["id"].rpartition("-")[0]


def brief(order: Mapping[str, str]) -> str:
    """Return what the judge compares the picture with."""
    return (
        f"Cover illustration for a study card. Scene: {order['wishlist']}.\n"
        f"Must show: {order['wishlist']}.\n"
        "Must not show: people, faces, lettering, signatures, numbers or logos."
    )


class Covers(Factory):
    """Draw all orders in one Job, then choose one cover for each topic.

    It takes the same arguments as `Factory`. The limit ``min_pass`` is not used: one Job draws
    everything, so after a bad sample there is nothing left to save.
    """

    def __init__(self, *args: Any, **settings: Any) -> None:
        super().__init__(*args, groups=1, **settings)

    async def _review(self, order: Order) -> None:
        """Look until two looks agree. One look is not enough: the judge changes its mind."""
        label = next(x for x, ids in self.saved().items() if order["id"] in ids)
        looks: list[dict[str, Any]] = []
        for n in range(1, LOOKS + 1):
            view = copy.copy(self.seen)
            view.folder = self.batch.folder / f"look-{n}"  # a saved verdict belongs to one look
            looks.append(
                await _patiently(
                    lambda view=view: review_picture(
                        view, label, self.jobs[label], order, self.judge, brief=self.brief(order)
                    ),
                    self.sleep,
                )
            )
            said = [look["verdict"] for look in looks]
            if max(map(said.count, said)) > LOOKS // 2:
                break
        verdict = "PASS" if said.count("PASS") > LOOKS // 2 else "RETRY"
        self.reviews[order["id"]] = looks[-1] | {
            "verdict": verdict,
            "looks": said,
            "reasons": [r for look in looks for r in look.get("reasons") or []],
            "tokens_in": sum(look["tokens_in"] for look in looks),
            "tokens_out": sum(look["tokens_out"] for look in looks),
        }

    def chosen(self) -> dict[str, str | None]:
        """Return the first order of each topic that passed, or None."""
        found: dict[str, str | None] = {topic_of(order): None for order in self.orders}
        for order in self.orders:
            review = self.reviews.get(order["id"])
            if found[topic_of(order)] is None and review and review["verdict"] == "PASS":
                found[topic_of(order)] = order["id"]
        return found

    async def _steps(self) -> str:
        print(f"1. One Job draws {len(self.orders)} pictures")
        self._order(FIRST, self.orders)
        reason = self._watch([FIRST])
        for n in range(1, self.limits.extra_rounds + 1):
            if reason or not (gap := self.missing()):
                break
            print(f"   {len(gap)} pictures are missing, one more Job for them")
            self._order(f"extra-{n}", gap)
            reason = self._watch([f"extra-{n}"])
        if reason:
            return f"stopped by the limit of {reason}"

        print("2. The judge looks for the first good picture of each topic")
        gap = {order["id"] for order in self.missing()}
        for order in self.orders:
            if order["id"] in gap or self.chosen()[topic_of(order)]:
                continue  # a topic that has its cover needs no other look
            if reason := self.broken_limit():
                return f"stopped by the limit of {reason}"
            await self._review(order)
            review = self.reviews[order["id"]]
            print(f"   {review['verdict']:<6}{order['id']:<32}{', '.join(review['looks'])}")
        good = sum(order is not None for order in self.chosen().values())
        return f"{good} of {len(self.chosen())} topics have a cover"


def card(name: str, cover: Any | None, path: Path) -> dict[str, Any]:
    """Draw the card of one topic and return the numbers of its plot.

    It has 1200 x 627 pixels, the wide format of a picture in a LinkedIn post.

    Parameters
    ----------
    name : str
        A key of `TOPICS`.
    cover : PIL.Image.Image or None
        The chosen picture. Without one the plot takes the whole width.
    path : Path
        Where to save it. The ending chooses the format.
    """
    from matplotlib.figure import Figure

    topic = TOPICS[name]
    figure = Figure(figsize=(12, 6.27), facecolor="white")
    left = 0.0
    if cover is not None:
        left = 6.27 / 12  # the picture is a square with the height of the card
        ax = figure.add_axes((0, 0, left, 1))
        ax.imshow(cover, interpolation="lanczos")
        ax.set_axis_off()
    start, width = left + 0.035, 1 - left - 0.06
    wide = round(width * 118)
    figure.text(start, 0.93, topic.title, size=21, weight="bold", va="center")
    figure.text(start, 0.875, textwrap.fill(topic.says, wide), size=11.5, color="#444444", va="top")
    plot = figure.add_axes((start + 0.05, 0.3, width - 0.06, 0.48))
    facts = PLOTS[name](plot)
    figure.text(start, 0.19, textwrap.fill(topic.shows, wide), size=11.5, va="top", linespacing=1.4)
    data = f"Real data: {SOURCES[name][0]}, from scikit-learn"
    figure.text(start, 0.03, data, size=8.5, color="#666666")
    figure.savefig(path, dpi=100)
    return facts


def post(name: str, drawn: bool) -> str:
    """Write a short LinkedIn text for the card of one topic.

    ``drawn`` says if the card has a cover. The text must not name a picture that is not there.
    """
    topic, (data, example) = TOPICS[name], SOURCES[name]
    made = "Plot: scikit-learn and Matplotlib."
    if drawn:
        made = "Cover: Sana 1.6B on Nebius, chosen by an AI judge. " + made
    return (
        f"{topic.title} in one picture.\n\n{topic.says}\n{topic.shows}\n\n"
        f"Real data: {data}.\n{made}\nOfficial page: {SITE}{example}\n\n"
        "Made with an AI assistant in Production AI Agents for Generative Media.\n"
        "@DataTalksClub @Nebius\n"
    )
