"""Tests of the parts that only calculate: speech, records, policy, plan and checks."""

from __future__ import annotations

import doctest
import re

import pytest
from pydantic import ValidationError

from .. import records as records_module
from .. import speech
from ..checks import Result, by_sound, check
from ..draw import RECORDS
from ..plan import missing, parts, plan, repair
from ..policy import POLICIES, Checks, Jobs, read
from ..records import Record, choose, diversity, load, save
from .conftest import record


def test_the_examples_in_the_texts_are_true():
    assert doctest.testmod(speech).failed == 0
    assert doctest.testmod(records_module).failed == 0


@pytest.mark.parametrize(
    ("figures", "said"),
    [
        ("1,461 days", "One thousand four hundred sixty-one days"),
        ("2012-07-04", "July fourth, twenty twelve"),
        ("in 2005", "In two thousand five"),
        ("-3.5°C", "Minus three point five degrees Celsius"),
        ("the 18th", "The eighteenth"),
        ("R² = 0.07", "R squared is zero point zero seven"),
        ("0%", "Zero percent"),
    ],
)
def test_numbers_become_words(figures, said):
    assert speech.spoken(figures) == said


@pytest.mark.parametrize(
    ("ordered", "heard"),
    [
        ("January eighteenth, twenty twelve", "January 18, 2012"),
        ("eighteenth January twenty twelve", "18 January 2012"),
        ("twenty twelve to twenty fifteen", "2012-2015"),
        ("thirteen to two values", "13–2 values"),
        ("zero point five", ".5"),
        ("a chance of one half", "a chance of 1/2"),
        ("minus eighteen percent", "-18%"),
        ("plus or minus seven", "±7"),
        ("two thousand four hundred ten numbers", "2,410 numbers"),
        ("twenty millimeters", "20 mm"),
    ],
)
def test_what_a_listener_writes_is_the_same_number(ordered, heard):
    found = speech.compare(ordered, heard)
    assert found.word_errors == 0 and all(found.right) and not found.extra


def test_all_200_texts_survive_the_way_a_listener_writes():
    """Whisper writes figures, commas and names of months. That must never look like a mistake."""
    months = "January February March April May June July August September October November December"

    def date(found):
        return f"{months.split()[int(found[2]) - 1]} {int(found[3])}, {found[1]}"

    for one in load(RECORDS):
        heard = re.sub(r"(\d{4})-(\d\d)-(\d\d)", date, one.text)
        heard = re.sub(r"(?<![\d.,])(?!19|20)(\d)(\d{3})(?![\d.,%])", r"\1,\2", heard)
        heard = (
            heard.replace("−", "minus ").replace("± ", "plus or minus ").replace("R²", "R-squared")
        )
        heard = re.sub(r"(\d) to (\d)", r"\1-\2", heard)
        heard = re.sub(r" 0\.(?=\d)", " .", heard)
        found = speech.compare(speech.spoken(one.text), heard)
        assert not found.missing and not found.extra, one.id
        assert found.word_errors < 0.02, one.id


@pytest.mark.parametrize(
    "heard", ["91%", "91 percent", "ninety one per cent", "Ninety-one percent."]
)
def test_all_ways_to_write_a_number_are_equal(heard):
    assert speech.numbers(heard) == ["ninety one percent"]


def test_words_of_every_size_come_back_as_one_number():
    for n in [*range(0, 2000, 7), 10**4, 99_999, 10**6, 123_456_789, 10**12 - 1]:
        assert len(speech.numbers(f"x {speech.words(n)} y")) == 1
    with pytest.raises(ValueError):
        speech.words(-1)


def test_compare_names_each_wrong_number():
    found = speech.compare("3 of 20 cars, 91%", "3 of 12 cars, 91%")
    assert found.right == (True, False, True)
    assert (found.missing, found.extra) == (("twenty",), ("twelve",))
    assert speech.compare("3 cars", "").word_errors == 1
    with pytest.raises(ValueError):
        speech.compare("...", "3")


def test_records_are_saved_and_checked(tmp_path, records):
    path = tmp_path / "a" / "records.jsonl"
    save(records, path)
    assert load(path) == records
    save([records[0], records[0]], path)
    with pytest.raises(ValueError, match="twice"):
        load(path)
    with pytest.raises(FileNotFoundError, match="studio draw"):
        load(tmp_path / "none.jsonl")
    with pytest.raises(ValidationError):
        Record.model_validate(records[0].model_dump() | {"id": "../etc"})


def test_choose_takes_different_ones_and_always_the_same():
    many = [record(n, field="weather" if n < 28 else "cars") for n in range(30)]
    few = choose(many, 4)
    assert diversity(few)["fields"]["cars"] >= 1
    assert few == choose(many, 4)
    for wrong in (0, 31):
        with pytest.raises(ValueError):
            choose(many, wrong)


def test_the_ready_policies_are_valid_and_different():
    ready = {
        path.stem: read(path.stem)
        for path in POLICIES.glob("*.toml")
        if not path.stem.startswith("film")
    }
    assert set(ready) == {"small", "course", "research"}
    assert len({p.fingerprint() for p in ready.values()}) == 3
    with pytest.raises(
        FileNotFoundError, match="Ready ones: course, film, films, films-small, research, small"
    ):
        read("big")


@pytest.mark.parametrize(
    "wrong",
    [
        {"voices": 3},
        {"voice": {"names": ["bella"]}},
        {"voice": {"names": []}},
        {"voice": {"names": ["af_bella", "af_bella"]}},
        {"repairs": [{}]},
        {"checks": {"listen": False}, "repairs": [{"speed": 0.9}]},
        {"checks": {"words_per_second": [6, 1]}},
        {"limits": {"budget_usd": 0}},
    ],
)
def test_a_wrong_rule_stops_before_any_cost(wrong):
    with pytest.raises(ValidationError):
        read("course", **wrong)


def test_the_same_work_has_the_same_name_and_every_change_a_new_one(records):
    rules = read("course")
    one = plan(records, rules)[0].piece
    assert one.key == plan(records, rules)[0].piece.key
    for change in ({"text": "x"}, {"voice": "af_heart"}, {"speed": 1.1}, {"listener": ""},
                   {"model": "m"}, {"version": "2"}):  # fmt: skip
        assert one.model_copy(update=change).key != one.key


def test_research_orders_each_text_in_two_writings_and_four_voices(records):
    takes = plan(records, read("research"))
    assert len(takes) == len({t.slot for t in takes}) == 30 * 8
    assert {t.writing for t in takes[:8]} == {"figures", "words"}


def test_a_repair_that_changes_nothing_is_left_out(records):
    rules = read("course", repairs=[{"voice": "af_bella"}, {"writing": "figures"}])
    takes = plan(records[:2], rules)
    again = repair(takes, records, rules)
    assert [(t.attempt, t.piece.text) for t in again] == [(3, r.text) for r in records[:2]]


@pytest.mark.parametrize(("count", "sizes"), [(0, []), (1, [1]), (200, [200]), (401, [201, 200]),
                                               (9999, [2500, 2500, 2500, 2499])])  # fmt: skip
def test_the_number_of_jobs_follows_the_work(count, sizes):
    pieces = [plan([record(1)], read("course"))[0].piece] * count
    assert [len(p) for p in parts(pieces, Jobs())] == sizes


def test_missing_names_each_piece_once(records):
    takes = plan(records, read("course"))
    done = {takes[0].piece.key}
    assert len(missing(takes + takes, done)) == 29


def result(**changes):
    good = {"key": "k", "job": "a/b", "made_at": "2027-01-01T00:00:00+00:00", "seconds": 4.0,
            "level": 0.1, "clipped": 0.0, "sha256": "0" * 64, "bytes": 9, "sounds": "", "heard": TEXT,
            "speak_s": 0.1, "listen_s": 0.1, "voice_revision": "", "ears_revision": ""}  # fmt: skip
    return Result.model_validate(good | changes)


TEXT = "It rained on 3 of 20 days, that is 15% of them."


@pytest.mark.parametrize(
    ("changes", "verdict", "words"),
    [
        ({}, "PASS", ""),
        ({"heard": None}, "UNCHECKED", ""),
        ({"heard": None, "level": 0.0}, "RETRY", "nearly silent"),
        ({"level": 0.0}, "RETRY", "nearly silent"),
        ({"clipped": 0.2}, "RETRY", "too loud"),
        ({"seconds": 60}, "RETRY", "words per second"),
        ({"seconds": 0}, "RETRY", "words per second"),
        ({"heard": TEXT.replace("20", "12")}, "RETRY", "number not heard: twenty"),
        ({"heard": TEXT + " And 7."}, "RETRY", "number not ordered: seven"),
        ({"heard": "On 3 of 20, and 15%."}, "RETRY", "of the words are wrong"),
        ({"heard": ""}, "RETRY", "number not heard"),
    ],
)
def test_each_fault_is_found_and_named(changes, verdict, words):
    found = check(TEXT, result(**changes), Checks())
    assert found.verdict == verdict
    assert words in "; ".join(found.problems)


def test_pictures_are_drawn_only_if_they_are_missing_or_old(tmp_path, monkeypatch):
    from .. import draw

    drawn = []
    target = tmp_path / "records.jsonl"
    some = [r for r in load(draw.RECORDS) if r.id in ("ridge", "ridge-2")]

    def fake(out, workers, target):
        drawn.append(workers)
        for one in some:
            path = out / f"{one.kind}s" / f"{one.id}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"picture")
        save(some, target)
        return some

    monkeypatch.setattr(draw, "draw", fake)
    for _ in range(2):
        assert draw.ready(tmp_path, 1, target) == some
    assert len(drawn) == 1
    (tmp_path / "posters" / "ridge.png").unlink()
    draw.ready(tmp_path, 1, target)
    assert len(drawn) == 2
    monkeypatch.setattr(draw, "version", lambda _: "another library")
    draw.ready(tmp_path, 1, target)
    assert len(drawn) == 3


@pytest.mark.parametrize(
    ("ordered", "heard", "numbers_left"),
    [
        ("Too simple. Two cars.", "Two simple. To cars.", 0),
        ("One is perfect.", "Won is perfect.", 0),
        ("A chance of one half: fourteen.", "A chance of ½, 14.", 0),
        ("Two cars.", "Three cars.", 2),  # lost, and another one added
        ("One is perfect.", "When is perfect.", 1),
        ("Three cars.", "Three cars, two.", 1),
    ],
)
def test_words_that_sound_the_same_are_no_mistake(ordered, heard, numbers_left):
    words = speech.compare(ordered, by_sound(ordered, heard))
    assert len(words.missing) + len(words.extra) == numbers_left
