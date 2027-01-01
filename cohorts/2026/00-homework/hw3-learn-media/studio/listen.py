"""Let a person check the recordings of ``labels.csv`` on the labeling page of homework 4, free.

The big picture::

    labels.csv + the sound files -> the page (number right? words clear?) -> labels.csv
                                                                          -> how often is the listener wrong?

Notes
-----
For users: ``bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media`` starts it. You see the text
and hear the voice. A button shows the suggestion of another AI, and then the note says so. What the
listening model heard comes after your answer.

For developers: the labels test the listening model. The suggestions in ``proposal.csv`` come from an AI
that compared two texts and heard nothing. So `report` counts the labels without help separately. The page shows numbers and no file names,
because a name tells whether a recording is a repair.

See Also
--------
study.py : ``agreement`` compares the labels with the listening model.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING

from . import cloud
from .mark import plain
from .release import _LABELS, _write_csv
from .study import agreement, read_rows

if TYPE_CHECKING:
    from label import Label, Sheet

__all__ = ["recordings", "report"]

RUN = "hw3-voice-course-2-079365462d17"
PROOF = cloud.HERE / "runs" / RUN  # in Git
DATA = cloud.ROOT / "out" / "studio" / RUN  # the sound files, not in Git
REASONS = ("a number is wrong", "a number is missing", "a word is not clear", "strange noise")
WORDS = {"yes": "PASS", "no": "RETRY", "": ""}


def recordings(proof: Path = PROOF, data: Path = DATA) -> Sheet:
    """Return the sheet with the recordings that were drawn by chance for a person.

    Parameters
    ----------
    proof : Path, optional
        The folder in Git with ``labels.csv`` and ``metadata.csv``.
    data : Path, optional
        The data set with the sound files.

    Raises
    ------
    SystemExit
        If a sound file is missing or is not the one of this run.
    """
    from label import Item, Sheet, read_proposals  # hw4/label.py starts this, so its folder is on the path

    rows = read_rows(proof / "labels.csv")
    lines = {line["file_name"]: line for line in read_rows(proof / "metadata.csv")}
    wrong = [
        row["file_name"]
        for row in rows
        if not (sound := data / row["file_name"]).is_file()
        or hashlib.sha256(plain(sound.read_bytes())).hexdigest() != lines[row["file_name"]]["sha256"]
    ]
    if wrong:
        raise SystemExit(
            f"{len(wrong)} of {len(rows)} recordings are missing in {data} or are not the ones of this run.\n"
            "Get them from your bucket, free: bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1"
        )
    names = {f"recording {n:02d}": row["file_name"] for n, row in enumerate(rows, 1)}
    labels, heard = {}, {}
    other = read_proposals(proof / "proposal.csv")
    for name, row in zip(names, rows, strict=True):
        line = lines[row["file_name"]]
        labels[name] = {
            "original_brief": WORDS[row["every_number_right"].strip().lower()],
            "second": row["words_clear"].strip().lower(),
            "note": row["note"],
        }
        right = "0" not in line["numbers_right"] and not line["numbers_extra"]  # as in `agreement`
        heard[name] = {"original_brief": "PASS" if right else "RETRY", "note": line["heard"]}

    def save(new: dict[str, Label]) -> None:
        back = {verdict: word for word, verdict in WORDS.items()}
        half = proof / "labels.csv.tmp"
        _write_csv(half, _LABELS, [
            {"file_name": names[name], "every_number_right": back[x["original_brief"]],
             "words_clear": x["second"], "note": x["note"]}
            for name, x in new.items()
        ])  # fmt: skip
        half.replace(proof / "labels.csv")

    return Sheet(
        [Item(name, data / file, lines[file]["text"]) for name, file in names.items()],
        labels,
        save,
        proposals={name: other[file] for name, file in names.items() if file in other},
        judge=heard,
        judge_name="the listening model",
        judge_says="It heard",
        rule="you hear every number exactly as in this text:",
        second="Is every word clear?",
        reasons=REASONS,
    )


def report(proof: Path = PROOF) -> str:
    """Return how often the listening model and the person agree, or what is still open."""
    rows = read_rows(proof / "labels.csv")
    done = [row for row in rows if row["every_number_right"]]
    if len(done) < len(rows):
        return f"{len(rows) - len(done)} recordings are still open. The comparison comes when all are labeled."
    from label import AFTER

    lines = read_rows(proof / "metadata.csv")
    text = "The listening model against you: " + json.dumps(agreement(lines, rows), indent=2)
    alone = [row for row in rows if not row["note"].startswith(AFTER)]
    text += f"\nWithout any help you wrote {len(alone)} of {len(rows)} labels."
    if 0 < len(alone) < len(rows):
        text += " Only these: " + json.dumps(agreement(lines, alone), indent=2)
    return text
