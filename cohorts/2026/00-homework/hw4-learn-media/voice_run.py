"""Look at all our voice runs as one product, and say whether it is ready for real people.

The big picture::

    saved files of hw3-learn-media -> whole() -> goals of studio/observe.py --\\
    labels.csv ---------------------> compared() -> who agrees with whom? -----> own_run.readiness()
    saved files, what they say -----> marked() -> is there an AI mark? --------/

Notes
-----
For users: open the notebook `01-go-or-no-go.ipynb`. Nothing here orders a GPU or needs a login.

For developers: the newest run used 196 recordings again, so its own cost says nothing about the price
of 200 recordings. `whole` adds the cost of all runs and counts each piece of work once. Deciding and
writing the page is the code of homework 4 (`own_run.py`), measuring is the code of the studio.

See Also
--------
../hw4/own_run.py : ``decide``, ``trust`` and ``readiness``.
../hw3-learn-media/studio/observe.py : The goals, written before the first real run.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
VOICES = HERE.with_name("hw3-learn-media")
for _place in (VOICES, HERE.with_name("hw4")):
    if str(_place) not in sys.path:
        sys.path.insert(0, str(_place))

import own_run
from studio.mark import origin
from studio.observe import TARGETS
from studio.study import agreement, read_rows

RUNS = (
    VOICES / "runs" / "hw3-voice-course-b7f38ec2977e",  # all 200
    VOICES / "runs" / "hw3-voice-course-2-079365462d17",  # four better texts, 196 used again
)
FIRST_LOOK_USD = 0.1841  # five recordings. Its files are in the history of Git, at aa4a4d3
VIDEOS = VOICES / "runs" / "hw3-videos-tall"
OUT = own_run.ROOT / "out" / "hw4-learn-media"  # not in Git

__all__ = ["TARGETS", "compared", "load_traces", "marked", "money", "trust", "whole"]


def _events(folder: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in (folder / "events.jsonl").read_text("utf-8").splitlines()]


def _summary(folder: Path) -> dict[str, Any]:
    return json.loads((folder / "summary.json").read_text("utf-8"))


def whole(folders: Sequence[Path] = RUNS, before_usd: float = FIRST_LOOK_USD) -> dict[str, Any]:
    """Return the three numbers of lesson 4.4 for several runs that made one product.

    Parameters
    ----------
    folders : sequence of Path
        The saved runs, the newest one last. It says which recordings are accepted.
    before_usd : float, optional
        What was paid before these runs.

    Returns
    -------
    dict
        ``success_rate``, ``p95_time_per_asset_s`` (speaking and listening for all tries of a text,
        without the start of a Job) and ``cost_per_accepted_asset_usd`` (everything that was paid).
        Also ``accepted``, ``recordings`` and ``total_cost_usd``.

    Raises
    ------
    ValueError
        If no recording was accepted, because then there is no cost for an accepted one.
    """
    from runfolder import percentile

    newest = _summary(folders[-1])
    accepted = newest["verdicts"].get("PASS", 0)
    if not accepted:
        raise ValueError("No recording was accepted, so there is nothing to decide")
    work = {e["event_id"]: e for folder in folders for e in _events(folder)}  # used again: one time
    seconds: dict[str, float] = defaultdict(float)
    for event in work.values():
        seconds[event["record_id"]] += event.get("t_gen_s") or 0.0
    cost = before_usd + sum(_summary(folder)["total_cost_usd"] for folder in folders)
    return {
        "success_rate": round(accepted / newest["recordings"], 4),
        "p95_time_per_asset_s": round(percentile([*seconds.values()], 95), 3),
        "cost_per_accepted_asset_usd": round(cost / accepted, 6),
        "accepted": accepted,
        "recordings": newest["recordings"],
        "total_cost_usd": round(cost, 4),
    }


def money(
    folders: Sequence[Path] = RUNS, before_usd: float = FIRST_LOOK_USD
) -> dict[str, tuple[float, float]]:
    """Return for each part its cost in US dollars and its share, the most expensive part first."""
    parts: dict[str, float] = defaultdict(float)
    for folder in folders:
        for event in _events(folder):
            parts[event["name"]] += event.get("cost_usd") or 0.0
    total = sum(_summary(folder)["total_cost_usd"] for folder in folders)
    parts["start, models, waiting, interrupted Job"] = total - sum(parts.values())
    parts["first look with 5 recordings"] = before_usd
    return {
        name: (round(usd, 4), usd / (total + before_usd))
        for name, usd in sorted(parts.items(), key=lambda part: -part[1])
    }


def compared(folder: Path = RUNS[-1]) -> dict[str, Any]:
    """Return how often labels and listening model agree, in the form of ``evals.json`` of homework 4."""
    rows = read_rows(folder / "labels.csv")
    same = agreement(read_rows(folder / "metadata.csv"), rows)
    labels = {
        row["file_name"]: {"original_brief": row["every_number_right"], "note": row["note"]}
        for row in rows
    }
    return {
        "original_brief_agreement": {
            "paired": same["labels"],
            "matched": same["both_right"] + same["both_wrong"],
            "agreement": same["agreement"],
            "human_pass_judge_retry": same["false_alarm"],
            "human_retry_judge_pass": same["missed"],
        },
        "labels_by": own_run.labels_by(labels),
    }


def trust(evals: Mapping[str, Any]) -> str:
    """Return the sentence about the listening model, see ``own_run.trust``."""
    return own_run.trust(evals, judge="listening model", things="recordings")


def marked(recordings: Path = RUNS[-1], videos: Path = VIDEOS, runs: Path = VOICES / "runs") -> dict[str, tuple[int, int]]:
    """Count the files in which a program can read that an AI made them.

    The runs wrote down what they read in each finished file, because most files are not in Git. The
    example files are in Git, so they are read here again. See `studio.mark` for the form of the mark.

    Returns
    -------
    dict
        For ``recordings``, ``videos`` and ``example files``: how many have the mark, and how many there are.
    """
    says = {
        "recordings": [x.get("ai_mark") for x in read_rows(recordings / "metadata.csv") if x["file_name"]],
        "videos": [x.get("ai_mark") for x in read_rows(videos / "films.csv")],
        "example files": [
            origin(path.read_bytes())
            for path in sorted([*recordings.glob("samples/*.wav"), *runs.glob("*/example.mp4")])
        ],
    }
    return {name: (sum(map(bool, found)), len(found)) for name, found in says.items()}


def load_traces(folders: Sequence[Path] = RUNS, out: Path = OUT) -> str:
    """Write one trace for each text of each run into MLflow, and return the address.

    Running it twice adds nothing. Without ``MLFLOW_TRACKING_URI`` it is a file on this computer.
    """
    import mlflow
    from studio.observe import traces

    address = own_run.use_mlflow(out, folders[0].name)
    for folder in folders:
        if mlflow.get_experiment_by_name(folder.name) is None:
            mlflow.create_experiment(folder.name, artifact_location=(out / "files").as_uri())
        traces(folder)
    return address
