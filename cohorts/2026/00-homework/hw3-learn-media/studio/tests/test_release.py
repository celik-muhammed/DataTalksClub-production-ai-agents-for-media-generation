"""Tests of the data set and of the answer to the research question."""

from __future__ import annotations

import csv
import hashlib
import subprocess

import pytest

from ..mark import VOICE, origin, plain
from ..policy import read
from ..release import COLUMNS, keep_answers, people, release, rows
from ..run import Studio
from ..study import agreement, pairs, read_rows, study
from .conftest import record


def finished(cloud, records, policy="course", name="hw3-test", **changes):
    rules = read(policy, **changes)
    jobs = rules.jobs.model_copy(update={"repair_from": 1})
    rules = rules.model_copy(update={"jobs": jobs})
    studio = Studio(cloud.batch(name), records, rules, price=2.5,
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
        assert origin(data) == line["ai_mark"] == VOICE
        assert hashlib.sha256(plain(data)).hexdigest() == line["sha256"]  # the Job made this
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


def test_a_person_corrects_the_listener(cloud, records):
    cloud.hears = lambda row: (
        row["text"].replace("eight", "nine") if "Number five" in row["text"] else row["text"]
    )
    studio, _ = finished(cloud, records, repairs=())
    lines = rows(studio)
    wrong = next(line["file_name"] for line in lines if line["verdict"] == "RETRY")
    good = [line["file_name"] for line in lines if line["verdict"] == "PASS"]
    labels = [{"file_name": wrong, "every_number_right": "yes"}]  # the voice was right
    labels += [{"file_name": n, "every_number_right": "yes"} for n in good[:8]]
    labels += [{"file_name": good[8], "every_number_right": "No "}]  # the listener missed this one
    labels += [{"file_name": good[9], "every_number_right": ""}]  # no answer yet
    found = agreement(lines, labels)
    assert (found["false_alarm"], found["missed"], found["both_right"], found["labels"]) == (
        1,
        1,
        8,
        10,
    )
    assert found["agreement"] == 0.8
    assert found["real_mistakes"] == pytest.approx((29 * 1 / 9 + 1 * 0) / 30)
    assert agreement(lines, labels[1:])["real_mistakes"] is None  # the refused group has no label
    with pytest.raises(ValueError, match="no answers"):
        agreement(lines, labels[-1:])
    with pytest.raises(ValueError, match="yes or no"):
        agreement(lines, [{"file_name": wrong, "every_number_right": "maybe"}])


def test_the_card_says_that_earlier_runs_paid(cloud, records, tmp_path):
    first, result = finished(cloud, records)
    card = (release(first, result, tmp_path / "one") / "README.md").read_text("utf-8")
    assert "come from earlier runs" not in card
    again, result = finished(cloud, records, name="hw3-again")
    card = (release(again, result, tmp_path / "two") / "README.md").read_text("utf-8")
    assert f"{result['reused_from_earlier_runs']} recordings come from earlier runs" in card


def test_answers_in_git_are_never_lost(tmp_path):
    head = "file_name,every_number_right,words_clear,note\n"
    saved, new = tmp_path / "saved.csv", tmp_path / "new.csv"
    new.write_text(head + "a,,,\nb,no,no,new\nc,,,\n")
    keep_answers(saved, new)  # the first run: nothing was saved before
    assert new.read_text() == head + "a,,,\nb,no,no,new\nc,,,\n"
    saved.write_text(head + 'a,yes,yes,"old, kept"\nb,yes,yes,old\nc,,,\nd,no,yes,gone\n')
    keep_answers(saved, new)
    lines = new.read_text().splitlines()
    assert lines[1:] == ['a,yes,yes,"old, kept"', "b,no,no,new", "c,,,", "d,no,yes,gone"]
