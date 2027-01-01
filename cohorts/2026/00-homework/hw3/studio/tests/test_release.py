"""Tests of the data set and of the answer to the research question."""

from __future__ import annotations

import csv
import hashlib
import subprocess

import pytest

from ..policy import read
from ..release import COLUMNS, people, release, rows
from ..run import Studio
from ..study import pairs, read_rows, study
from .conftest import record


def finished(cloud, records, policy="course", name="hw3-test", **rules):
    studio = Studio(cloud.batch(name), records, read(policy, **rules), price=2.5,
                    now=lambda: cloud.t, sleep=cloud.move)  # fmt: skip
    return studio, studio.run()


def test_the_data_set_is_complete_and_keeps_the_failures(cloud, records, tmp_path):
    cloud.hears = lambda row: "Nothing" if "Number five" in row["text"] else row["text"]
    studio, result = finished(cloud, records)
    folder = release(studio, result, tmp_path / "set")
    lines = read_rows(folder / "metadata.csv")
    assert list(lines[0]) == list(COLUMNS)
    assert len(lines) == 30 + 2  # two repairs of the same text, both failed
    assert sum(line["counts"] == "yes" for line in lines) == 30
    assert sum(line["verdict"] == "RETRY" for line in lines) == 3
    for line in lines:
        data = (folder / line["file_name"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == line["sha256"]
    subprocess.run(["sha256sum", "-c", "--quiet", "checksums.txt"], cwd=folder, check=True)
    card = (folder / "README.md").read_text()
    assert "32 recordings" in card and "| RETRY | 3 |" in card and "No person speaks here" in card
    assert all(f"| {name} |" in card for name in COLUMNS)


def test_it_replaces_only_its_own_folder_and_keeps_the_work_of_a_person(cloud, records, tmp_path):
    studio, result = finished(cloud, records)
    folder = release(studio, result, tmp_path / "set")
    text = (folder / "labels.csv").read_text().replace(".wav,,", ".wav,yes,", 1)
    (folder / "labels.csv").write_text(text)
    release(studio, result, folder)
    assert (folder / "labels.csv").read_text() == text
    other = tmp_path / "thesis"
    other.mkdir()
    (other / "chapter-1.txt").write_text("my work")
    with pytest.raises(FileExistsError):
        release(studio, result, other)
    assert (other / "chapter-1.txt").exists()


def test_without_sound_it_is_small(cloud, records, tmp_path):
    studio, result = finished(cloud, records)
    folder = release(studio, result, tmp_path / "set", sound=False)
    assert sorted(p.name for p in folder.iterdir()) == [
        "README.md", "checksums.txt", "labels.csv", "metadata.csv",
    ]  # fmt: skip


def test_a_changed_sound_file_is_found(cloud, records, tmp_path):
    studio, result = finished(cloud, records)
    name = next(n for n in cloud.files if n.endswith("voice.wav"))
    cloud.files[name] = (b"something else", cloud.t)
    with pytest.raises(ValueError, match="has changed"):
        release(studio, result, tmp_path / "set")
    assert not (tmp_path / "set").exists()


def test_the_list_for_a_person_is_by_chance_and_tells_nothing(cloud, records):
    cloud.hears = lambda row: "Nothing" if "Number five" in row["text"] else row["text"]
    studio, _ = finished(cloud, records)
    lines = rows(studio)
    chosen = people(lines, 10, seed=1)
    assert len(chosen) == len({c["file_name"] for c in chosen}) == 10
    assert chosen == people(lines, 10, seed=1) != people(lines, 10, seed=2)
    assert all(not v for c in chosen for k, v in c.items() if k != "file_name")
    assert sum("topic-5." in c["file_name"] for c in chosen) == 3
    assert len(people(lines, 999, seed=0)) == len(lines)


def test_the_study_finds_an_effect_that_is_there(cloud):
    texts = [record(n, f"We saw {n + 11} of 1,461 days.") for n in range(40)]

    def hears(row):  # large numbers get lost if they are figures
        return row["text"].replace("1,461", "1,400")

    cloud.hears = hears
    studio, _ = finished(cloud, texts, "research")
    answer = study(rows(studio))
    assert answer["all"]["numbers"] == 40 * 2 * 4
    assert answer["kind: large"]["words_help_by"] == 1
    assert answer["kind: whole"]["words_help_by"] == 0
    assert answer["all"]["says"] == "words help"
    assert answer == study(rows(studio))


def test_the_study_finds_nothing_where_nothing_is(cloud, records):
    studio, _ = finished(cloud, records, "research")
    answer = study(rows(studio))
    assert answer["all"]["interval_95"] == (0, 0)
    assert {a["says"] for a in answer.values()} == {"no clear difference"}


def test_few_topics_give_no_interval(cloud, records):
    studio, _ = finished(cloud, records[:3], "research")
    assert study(rows(studio))["all"]["interval_95"] is None


def test_an_unfair_or_empty_comparison_is_an_error(cloud, records):
    studio, _ = finished(cloud, records[:5], "research")
    lines = rows(studio)
    lines[0]["numbers"] = "one"
    with pytest.raises(ValueError, match="different numbers"):
        pairs(lines)
    with pytest.raises(ValueError, match="both writings"):
        study([line for line in lines if line["writing"] == "words"])


def test_the_file_and_the_memory_give_the_same_answer(cloud, records, tmp_path):
    studio, result = finished(cloud, records, "research")
    folder = release(studio, result, tmp_path / "set", sound=False)
    assert study(read_rows(folder / "metadata.csv")) == study(rows(studio))
    with (folder / "labels.csv").open() as file:
        assert len(list(csv.DictReader(file))) == 60
