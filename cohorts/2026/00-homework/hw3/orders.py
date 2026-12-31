"""Write the 200 orders of homework 3: 20 machine-learning topics times 10 animals.

Each order asks for the cover of a study card. The picture shows a scene that helps to remember
the topic. It is no diagram, because in homework 1 the same model drew none of ten diagrams
correctly (an AI's opinion).

Notes
-----
For users: ``python orders.py`` writes ``orders.csv`` again. The same input always gives the same
file. The IDs, names and ages come from the course's ``kids.csv``.

For developers: the worker of the course needs exactly the columns in ``COLUMNS``. ``wishlist``
holds what the picture must show, and the judge reads it.

See Also
--------
test_orders.py : The tests.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

__all__ = ["ANIMALS", "COLUMNS", "TOPICS", "brief", "build", "course", "read", "topic_of", "write"]

HERE = Path(__file__).resolve().parent
KIDS = HERE.parents[3] / "examples" / "mediafactory" / "data" / "kids.csv"
ORDERS = HERE / "orders.csv"
# The course's own 200 orders, complete with wish, greeting and prompt (lesson 1.4 and module 3)
COURSE = HERE.parents[3] / "01-consistent-media-generation-on-serverless-gpus/assets/kids.csv"
COLUMNS = ("id", "name", "age", "wishlist", "wish", "greeting", "prompt")

# topic: (scene, what it helps to remember)
TOPICS = {
    "nearest neighbors": (
        "waving at three small houses that stand close together",
        "The closest neighbors decide.",
    ),
    "support vector machines": (
        "walking in the middle of a wide street between two rows of houses",
        "The best border is the middle of the widest street between two groups.",
    ),
    "decision trees": (
        "standing at a fork where a forest path splits in two",
        "Each question sends you down one of two paths.",
    ),
    "random forests": (
        "standing in front of a group of many trees",
        "Many trees vote, and together they decide.",
    ),
    "clustering": (
        "sorting colored balls into three baskets",
        "Things that are alike come into the same group.",
    ),
    "principal component analysis": (
        "holding a flashlight that throws a long shadow on a wall",
        "A good shadow has fewer dimensions and keeps the main shape.",
    ),
    "cross-validation": (
        "standing behind a table with five pies",
        "Each of the five parts is the test once.",
    ),
    "naive Bayes": (
        "looking at footprints through a magnifying glass",
        "Each clue is counted on its own.",
    ),
    "logistic regression": (
        "sliding down a curved playground slide",
        "An S-shaped curve turns a number into a probability.",
    ),
    "linear regression": (
        "holding one end of a long straight rope above a flower meadow",
        "One straight line passes as close as possible to all points.",
    ),
    "lasso": (
        "packing a few things into a small backpack",
        "Few features stay, and the weights of the others become zero.",
    ),
    "ridge regression": (
        "holding three balloons on short strings",
        "All weights are pulled toward zero, but they rarely reach it.",
    ),
    "Bayesian regression": (
        "drawing on a treasure map with a pencil",
        "New data changes what we believed before.",
    ),
    "calibration": (
        "holding an umbrella under a rain cloud",
        "If the forecast says 80 percent, it should rain 8 times out of 10.",
    ),
    "isotonic regression": (
        "climbing up a stone staircase",
        "The line may stay level or go up, but it never goes down.",
    ),
    "Gaussian processes": (
        "holding a glowing lantern in thick fog",
        "Near the known points we are sure, and far away we are not.",
    ),
    "feature selection": (
        "holding up one golden key next to a pile of keys",
        "Only the features that help are kept.",
    ),
    "gradient descent": (
        "walking down a hill into a green valley",
        "Step by step it goes down, toward a low point.",
    ),
    "boosting": (
        "repairing a wooden fence with a hammer",
        "Each new small model repairs mistakes of those before it.",
    ),
    "neural networks": (
        "hanging a string of glowing lights between two trees",
        "Many simple units are connected and pass signals on.",
    ),
}
ANIMALS = (
    "a fox", "an owl", "a rabbit", "a bear", "a cat",
    "a penguin", "a turtle", "an elephant", "a squirrel", "a frog",
)  # fmt: skip
STYLE = (
    "Children's-book illustration, one clear scene, centered, soft warm colors, simple background. "
    "No people, no text, no letters, no numbers, no logos."
)


def build(kids: Sequence[Mapping[str, str]]) -> list[dict[str, str]]:
    """Give each row of the course its own topic and animal.

    Parameters
    ----------
    kids : sequence of mapping
        The rows of ``kids.csv``. ``id``, ``name`` and ``age`` are kept.

    Returns
    -------
    list of dict
        One order per row, in the same order. No scene comes twice.

    Raises
    ------
    ValueError
        If the number of rows is not 20 x 10, or an ID comes twice.
    """
    if len(kids) != len(TOPICS) * len(ANIMALS):
        raise ValueError(f"Need {len(TOPICS) * len(ANIMALS)} rows, got {len(kids)}")
    if len({kid["id"] for kid in kids}) != len(kids):
        raise ValueError("An ID comes twice")
    topics = list(TOPICS)
    orders = []
    for n, kid in enumerate(kids):
        # Any 20 neighbors hold all topics, so each group and each early check sees all kinds.
        topic, animal = topics[n % len(topics)], ANIMALS[n // len(topics)]
        scene, fact = TOPICS[topic]
        must_show = f"{animal} {scene}"
        orders.append(
            {
                "id": kid["id"],
                "name": kid["name"],
                "age": kid["age"],
                "wishlist": must_show,
                "wish": fact,
                "greeting": f"Hello {kid['name']}, this is your card about {topic}. {fact}",
                "prompt": f"{must_show[0].upper()}{must_show[1:]}. {STYLE}",
            }
        )
    return orders


def topic_of(order: Mapping[str, str]) -> str:
    """Return the topic of an order."""
    return next(t for t, (scene, _) in TOPICS.items() if order["wishlist"].endswith(f" {scene}"))


def brief(order: Mapping[str, str]) -> str:
    """Return what the judge compares the picture with. It never sees the topic."""
    return (
        f"Children's-book illustration for a study card. Scene: {order['wishlist']}.\n"
        f"Must show: {order['wishlist']}.\n"
        "Must not show: people, lettering, numbers or logos."
    )


def read(path: Path = ORDERS) -> list[dict[str, str]]:
    """Read a CSV file with orders or with the rows of the course."""
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def course(path: Path = COURSE) -> list[dict[str, str]]:
    """Read the course's own orders and check that each one is complete.

    Raises
    ------
    ValueError
        If there are not 200 different orders, or a field is empty.
    """
    orders = read(path)
    if len(orders) != 200 or len({order["id"] for order in orders}) != 200:
        raise ValueError(f"{path} does not hold 200 different orders")
    empty = [o["id"] for o in orders if not all((o.get(c) or "").strip() for c in COLUMNS)]
    if empty:
        raise ValueError(f"Fields are empty in {empty}")
    return orders


def write(orders: Sequence[Mapping[str, str]], path: Path = ORDERS) -> None:
    """Write the orders with the columns that the worker needs."""
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(orders)


def main(argv: Sequence[str] | None = None) -> int:
    """Write the file and say what is in it."""
    parser = argparse.ArgumentParser(description="Write the 200 orders of homework 3.")
    parser.add_argument("--out", type=Path, default=ORDERS)
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    orders = build(read(KIDS))
    write(orders, args.out)
    result = {"orders": len(orders), "topics": len(TOPICS), "animals": len(ANIMALS)}
    print(json.dumps(result) if args.json else f"{args.out.name}: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
