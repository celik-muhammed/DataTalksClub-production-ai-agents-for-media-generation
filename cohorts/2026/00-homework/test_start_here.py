"""The numbers and links of ``START-HERE.md`` and the READMEs are compared with the saved results."""

from __future__ import annotations

import csv
import json
import re
import statistics
from pathlib import Path

import pytest

HERE = Path(__file__).parent
PAGE = (HERE / "START-HERE.md").read_text("utf-8")
FIRST = "hw3-learn-media/runs/hw3-voice-course-b7f38ec2977e"
VOICES = "hw3-learn-media/runs/hw3-voice-course-2-079365462d17"
NOTES = [
    HERE / "START-HERE.md",
    HERE / "README.md",
    *HERE.glob("hw*/README.md"),
    HERE / "hw3-learn-media/studio/PROJECT.md",
]


def saved(name: str) -> dict:
    """Return a saved JSON file."""
    return json.loads((HERE / name).read_text("utf-8"))


def table(name: str) -> list[dict[str, str]]:
    """Return the lines of a saved CSV file."""
    with (HERE / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def line(start: str) -> str:
    """Return the line of section 3 that starts with these words."""
    found = [part for part in PAGE.splitlines() if part.startswith(f"| {start}")]
    assert len(found) == 1, start
    return found[0]


def test_homework_1():
    answers = saved("hw1/runs/20261231T211131Z/answers.json")
    run = answers["run"]
    assert f"{run['startup_s']} s + {run['ready_wait_s']} s" in line("New Endpoint")
    assert f"{answers['Q6 median generation time (s)']} s" in line("One Sana picture")
    assert f"${answers['Q7 projected cost per asset at N=1000 (USD)']:.6f}" in line(
        "One picture, if"
    )


def test_homework_2():
    test = saved("hw2-learn-media/result-svm.json")["test_of_the_judges"]["zai-org/GLM-5.3-Flash"]
    assert f"{test['right_answers']} of {test['all_answers']}" in line("Judge on 9 pictures")


@pytest.mark.parametrize(
    ("start", "run"),
    [
        ("200 Sana pictures", "hw3/runs/hw3-course-1-f491fec28dde"),
        ("200 recordings with Kokoro", FIRST),
        ("4 new recordings", VOICES),
        ("3 clips of 5 s", "hw3-learn-media/runs/hw3-films-small-2-aba2bd904b05"),
    ],
)
def test_time_and_cost_of_the_runs(start, run):
    result = saved(f"{run}/summary.json")
    assert f"{result['actual_wall_min']} min" in line(start)
    assert f"${result['total_cost_usd']}" in line(start)
    assert result["regenerated_count"] == 0


def test_the_recordings():
    result = saved(f"{VOICES}/summary.json")
    still_open = len(result["needs_a_person"])
    words = f"{result['good_at_once']} at once, {result['good_after_a_repair']} after a repair"
    assert f"{words}, {still_open} open" in line("Good recordings")
    for name in result["needs_a_person"]:
        assert f"`{name.split('.')[0]}`" in PAGE
    rows = table(f"{VOICES}/metadata.csv")
    speak, listen = (
        statistics.median(float(row[name]) for row in rows if row[name])
        for name in ("speak_s", "listen_s")
    )
    assert f"{speak:.2f} s to speak, {listen:.2f} s to listen" in line("One text, after")


def test_the_videos():
    rows = table("hw3-learn-media/runs/hw3-videos-tall/films.csv")
    seconds = [float(row["seconds"]) for row in rows]
    assert f"{len(rows)} videos by code" in PAGE
    assert f"{min(seconds)} to {max(seconds)} s" in line("Length of a video")


def anchors(path: Path) -> set[str]:
    """Return the names that a link can jump to, made in the way of GitHub."""
    text = re.sub(r"```.*?```", "", path.read_text("utf-8"), flags=re.S)
    heads = [re.sub(r"[`*]|\]\([^)]*\)|\[", "", h) for h in re.findall(r"^#+ (.+)$", text, re.M)]
    made = {re.sub(r"[^\w\- ]", "", head.strip().lower()).replace(" ", "-") for head in heads}
    return made | set(re.findall(r'<a id="([^"]+)"', text))


@pytest.mark.parametrize("path", NOTES, ids=lambda path: str(path.relative_to(HERE)))
def test_every_link_to_a_file_works(path):
    text = re.sub(r"```.*?```", "", path.read_text("utf-8"), flags=re.S)
    for link in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"[a-z]+:", link):
            continue
        name, _, jump = link.partition("#")
        target = (path.parent / name).resolve() if name else path
        assert target.exists(), link
        if jump and target.suffix == ".md":
            assert jump in anchors(target), link
