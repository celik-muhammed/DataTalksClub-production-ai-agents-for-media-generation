"""Answer the research question: which numbers does an AI voice lose, and do words help?

And a second one that every automatic check needs: how often is the listener itself wrong?

Notes
-----
For users: give it ``metadata.csv`` of a run with the policy ``research``. It compares the same
number in the same text by the same voice, once written as ``91%`` and once as words.

For developers: numbers of one topic are alike, so they are no independent proofs. The interval
draws whole topics again and again (cluster bootstrap), and not single numbers. Only first tries
count, because a repair exists only where something went wrong.

See Also
--------
release.py : Writes ``metadata.csv`` and explains its columns.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import numpy as np

from .speech import kind

__all__ = ["Answer", "agreement", "pairs", "read_rows", "study"]

Answer = dict[str, Any]
MIN_TOPICS = 5  # an interval from fewer topics would look exact and would not be


def read_rows(path: Path) -> list[dict[str, str]]:
    """Read ``metadata.csv``."""
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def pairs(lines: Iterable[Mapping[str, str]]) -> list[dict[str, Any]]:
    """Return each number with both results: written as figures and written as words.

    A number is only used if both recordings exist and somebody listened to both.

    Raises
    ------
    ValueError
        If the two texts of a pair do not hold the same numbers. Then the comparison is not fair.
    """
    both: dict[tuple[str, str], dict[str, Mapping[str, str]]] = defaultdict(dict)
    for line in lines:
        if int(line["attempt"]) == 1 and line["verdict"] in ("PASS", "RETRY"):
            both[line["record"], line["voice"]][line["writing"]] = line
    found = []
    for (record, voice), two in sorted(both.items()):
        if two.keys() != {"figures", "words"}:
            continue
        figures, words = two["figures"], two["words"]
        if figures["numbers"] != words["numbers"]:
            raise ValueError(f"{record}, {voice}: the two texts have different numbers")
        names = figures["numbers"].split("|") if figures["numbers"] else []
        marks = zip(names, figures["numbers_right"], words["numbers_right"], strict=True)
        found += [
            {"record": record, "voice": voice, "topic": figures["topic"], "number": name,
             "kind": kind(name), "figures": a == "0", "words": b == "0"}
            for name, a, b in marks
        ]  # fmt: skip
    return found


def _answer(group: list[dict[str, Any]], draws: int, seed: int) -> Answer:
    """Return the share of lost numbers for both writings, and the interval of the difference."""
    topics = sorted({pair["topic"] for pair in group})
    place = {topic: n for n, topic in enumerate(topics)}
    sums = np.zeros((len(topics), 3))  # numbers, lost as figures, lost as words
    for pair in group:
        sums[place[pair["topic"]]] += (1, pair["figures"], pair["words"])
    total = sums.sum(axis=0)
    answer: Answer = {
        "numbers": int(total[0]),
        "topics": len(topics),
        "lost_as_figures": total[1] / total[0],
        "lost_as_words": total[2] / total[0],
        "words_help_by": (total[1] - total[2]) / total[0],
        "interval_95": None,
        "says": "too few topics for an interval",
    }
    if len(topics) >= MIN_TOPICS:
        # How often each topic is drawn in each of the repeated studies.
        even = np.full(len(topics), 1 / len(topics))
        again = np.random.default_rng(seed).multinomial(len(topics), even, size=draws) @ sums
        low, high = np.percentile((again[:, 1] - again[:, 2]) / again[:, 0], [2.5, 97.5])
        answer["interval_95"] = (float(low), float(high))
        answer["says"] = (
            "words help" if low > 0 else "figures are better" if high < 0 else "no clear difference"
        )
    return answer


def study(
    lines: Iterable[Mapping[str, str]], *, draws: int = 10_000, seed: int = 0
) -> dict[str, Answer]:
    """Compare both writings, for all numbers together, for each kind and for each voice.

    Parameters
    ----------
    lines : iterable of mapping
        The lines of ``metadata.csv``.
    draws : int, optional
        How often the topics are drawn again for the interval.
    seed : int, optional
        The same seed gives the same interval.

    Returns
    -------
    dict
        ``"all"`` is the main answer and was chosen before the run. The others are for a closer look:
        with about ten intervals, one may look clear by chance.

    Raises
    ------
    ValueError
        If no text was spoken in both writings.
    """
    found = pairs(lines)
    if not found:
        raise ValueError("No text was spoken in both writings. Use the policy 'research'.")
    groups: dict[str, list[dict[str, Any]]] = {"all": found}
    for name in ("kind", "voice"):
        for value in sorted({pair[name] for pair in found}):
            groups[f"{name}: {value}"] = [pair for pair in found if pair[name] == value]
    return {name: _answer(group, draws, seed) for name, group in groups.items()}


def agreement(
    lines: Iterable[Mapping[str, str]], labels: Iterable[Mapping[str, str]]
) -> dict[str, Any]:
    """Compare the listener with a person, and correct the share of wrong recordings with it.

    Parameters
    ----------
    lines : iterable of mapping
        The lines of ``metadata.csv``.
    labels : iterable of mapping
        The lines of ``labels.csv``. Only lines with ``yes`` or ``no`` in `every_number_right` count.

    Returns
    -------
    dict
        ``both_right``, ``both_wrong``, ``false_alarm`` (only the listener found a mistake) and
        ``missed`` (only the person found one). ``real_mistakes`` is the share for all recordings.
        It weights the two groups, because failed recordings were drawn more often. It is None while
        one of the groups has no label.

    Raises
    ------
    ValueError
        If no line is filled in, or an answer is not ``yes`` or ``no``.
    """
    by_name = {line["file_name"]: line for line in lines if line["file_name"]}
    refused = {name: line["verdict"] == "RETRY" for name, line in by_name.items()}
    count = dict.fromkeys(("both_right", "both_wrong", "false_alarm", "missed"), 0)
    group: dict[bool, list[bool]] = {True: [], False: []}  # was it refused? -> is it really wrong?
    for label in labels:
        answer = label["every_number_right"].strip().lower()
        if not answer:
            continue
        if answer not in ("yes", "no"):
            raise ValueError(f"{label['file_name']}: write yes or no, not {answer!r}")
        line = by_name[label["file_name"]]
        heard_all = "0" not in line["numbers_right"] and not line["numbers_extra"]
        right = answer == "yes"
        count["both_right" if right and heard_all else "both_wrong" if not (right or heard_all)
              else "false_alarm" if right else "missed"] += 1  # fmt: skip
        group[refused[label["file_name"]]].append(not right)
    total = sum(count.values())
    if not total:
        raise ValueError("labels.csv has no answers yet")
    real = None
    sizes = {value: sum(r is value for r in refused.values()) for value in group}
    if all(group[value] or not sizes[value] for value in group):
        real = sum(size * float(np.mean(group[v])) for v, size in sizes.items() if size) / len(
            refused
        )
    same = (count["both_right"] + count["both_wrong"]) / total
    return {**count, "labels": total, "agreement": same, "real_mistakes": real}
