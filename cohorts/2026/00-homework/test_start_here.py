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
    (HERE / "../../../.devcontainer/README.md").resolve(),
    HERE / "START-HERE.md",
    HERE / "README.md",
    HERE / "CHECKLIST.md",
    *HERE.glob("hw*/README.md"),
    *HERE.glob("hw*/CHECKLIST.md"),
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
    answers = saved("hw1/runs/20270101T000815Z/answers.json")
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
        ("200 Sana pictures", "hw3/runs/hw3-course-2-7469c71d0c3a"),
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


@pytest.mark.parametrize("path", NOTES, ids=lambda path: "/".join(path.parts[-2:]))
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


@pytest.mark.parametrize("path", NOTES, ids=lambda path: "/".join(path.parts[-2:]))
def test_the_contents_name_every_section(path):
    """The list of contents forgets no section. Only the TL;DR may stand before it without a link."""
    text = re.sub(r"```.*?```", "", path.read_text("utf-8"), flags=re.S)
    linked = set(re.findall(r"\]\(#([^)\s]+)\)", text))
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    for part, before in zip(parts, re.split(r"^## .+$", text, flags=re.M), strict=False):
        head = part.splitlines()[0]
        name = re.sub(r"[^\w\- ]", "", re.sub(r"[`*]", "", head).lower()).replace(" ", "-")
        names = {name, *re.findall(r'<a id="([^"]+)"></a>\s*$', before)}
        assert names & linked or "ontents" in head or head == "TL;DR", head


def test_the_page_about_images_audio_and_video():
    """The table of the TL;DR and the measured values come from the saved files."""
    page = (HERE / "hw3-learn-media/README.md").read_text("utf-8")
    first, last = saved(f"{FIRST}/summary.json"), saved(f"{VOICES}/summary.json")
    assert f"{last['completed_recordings']} recordings, {last['verdicts']['PASS']} good" in page
    for result in (first, last):
        assert f"{result['actual_wall_min']} min" in page
    look = 0.1841  # the first run with 5 recordings, now only in the history of Git
    assert f"${look + first['total_cost_usd'] + last['total_cost_usd']:.2f} for three runs" in page
    good = [r for r in table(f"{VOICES}/metadata.csv") if (r["counts"], r["verdict"]) == ("yes", "PASS")]
    level, errors = ([float(r[name]) for r in good] for name in ("level", "word_errors"))
    assert f"{min(level):.3f} to {max(level):.3f}" in page
    assert f"{statistics.mean(errors):.1%} on average, {max(errors):.1%} at most" in page
    films = table("hw3-learn-media/runs/hw3-videos-tall/films.csv")
    seconds = [float(r["seconds"]) for r in films]
    assert f"{min(seconds)} to {max(seconds)} seconds" in page
    for name in ("short", "medium"):
        assert f"{sum(r['length'] == name for r in films)} are `{name}`" in page


def test_module_4():
    run = "hw4/runs/hw3-course-2-7469c71d0c3a"
    numbers, evals, gifts = saved(f"{run}/trace_metrics.json"), saved(f"{run}/evals.json"), saved(f"{run}/gifts.json")
    notes = (HERE / "hw4/README.md").read_text("utf-8")
    accepted, cost = numbers["records"]["accepted"], numbers["totals"]["total_cost_usd"]
    same = evals["consistency"]
    always = sum(x["passed"] == x["judged"] for x in gifts)
    never = sum(not x["passed"] for x in gifts)
    for text in (
        f"{numbers['success_rate']}, {accepted} of 200",
        f"{numbers['p95_time_per_asset_s']} s",
        f"${numbers['cost_per_accepted_asset_usd']}",
        f"${cost}",
        f"{same['judged_more_than_once']} pictures more than once, and {same['with_different_verdicts']} of them",
        f"{len(gifts)} gifts. {always} gifts always passed, {never} never passed, and {len(gifts) - always - never} passed",
        f"{numbers['fixed_cost_share']:.1%} of the cost",
        f"cost ${cost / 180:.4f} each".replace("cost $", "$"),
    ):
        assert text in " ".join(notes.split()), text
    assert cost / 140 <= 0.012 < cost / 139


def test_the_labels_of_homework_3():
    judge = saved("hw3/runs/hw3-course-2-7469c71d0c3a/evidence.json")["reviews"]
    labels = table("hw3/labels.csv")
    other = {x["id"] for x in labels if x["original_brief"] != judge[x["id"]]["verdict"]}
    notes = (HERE / "hw3/README.md").read_text("utf-8")
    assert f"agree on {len(labels) - len(other)} of {len(labels)} pictures" in notes
    assert all(f"| `{name}`, " in notes for name in other)


def test_the_labels_of_the_recordings():
    lines = {x["file_name"]: x for x in table(f"{VOICES}/metadata.csv")}
    labels = table(f"{VOICES}/labels.csv")
    alarms = [x for x in labels if "0" in lines[x["file_name"]]["numbers_right"] or lines[x["file_name"]]["numbers_extra"]]
    good = len(labels) - len(alarms)
    assert all(x["every_number_right"] == "yes" for x in labels)
    helped = sum(x["note"].startswith("After the AI's proposal: ") for x in labels)
    notes = " ".join((HERE / "hw3-learn-media/README.md").read_text("utf-8").split())
    assert f"agree {good} of {good} times" in notes and f"{len(alarms)} of {len(alarms)} times" in notes
    assert f"{helped} of the {len(labels)} labels are the suggestions" in notes
