"""Tests of the run with an imitated cloud. They need no account, no GPU and no waiting."""

from __future__ import annotations

import csv
import json

import pytest

import batch_jobs
import spot_resume

from ..draw import RECORDS
from ..plan import plan
from ..policy import read
from ..records import load
from ..run import Studio, estimate
from ..speech import spoken
from .conftest import record

REAL = RECORDS.parents[1] / "runs/hw3-voice-course-b7f38ec2977e/metadata.csv"


def make(cloud, records, name="hw3-test", price=2.5, **rules):
    policy = read("course", **{"jobs": jobs()} | rules)
    clock = {"now": lambda: cloud.t, "sleep": cloud.move}
    return Studio(cloud.batch(name), records, policy, price=price, **clock)


def jobs(**changes):
    return read("course").jobs.model_dump() | {"repair_from": 1} | changes


def test_a_stopped_run_goes_on_and_makes_nothing_twice(cloud, records):
    made = make(cloud, records)
    result = made.run()
    assert result["outcome"] == "every text has a recording"
    assert len(result["completed_before_interruption"]) == 20
    assert (result["generated_on_resume"], result["regenerated_count"]) == (10, 0)
    assert result["verdicts"] == {"PASS": 30}
    assert cloud.cancelled == ["first-1"]
    assert [len(j["rows"]) for j in cloud.jobs.values()] == [30, 10]
    hours = sum((b - a).total_seconds() for a, b in made.windows()) / 3600
    assert result["total_cost_usd"] == pytest.approx(hours * 2.5, abs=1e-3)


def test_a_finished_run_only_reads(cloud, records):
    first = make(cloud, records).run()
    count = len(cloud.jobs)
    again = make(cloud, records)
    assert again.run() == first
    assert len(cloud.jobs) == count
    assert len(again.final()) == 30


def test_another_run_pays_only_for_new_texts(cloud, records):
    make(cloud, records).run()
    result = make(cloud, [*records, record(99)], name="hw3-more").run()
    assert result["reused_from_earlier_runs"] == 30
    assert len(list(cloud.jobs.values())[-1]["rows"]) == 1
    assert result["completed_before_interruption"] == []  # one text is too few to interrupt


def test_nothing_to_do_costs_nothing(cloud, records):
    make(cloud, records).run()
    count = len(cloud.jobs)
    result = make(cloud, records, name="hw3-same").run()
    assert (len(cloud.jobs), result["total_cost_usd"], result["job_ids"]) == (count, 0, [])
    assert result["verdicts"] == {"PASS": 30}


@pytest.mark.parametrize("share", [n / 10 for n in range(10)])
def test_a_crash_at_any_moment_goes_on_and_makes_nothing_twice(cloud, records, share, monkeypatch):
    real, looks = cloud.cli, []

    def count(*args):
        looks.append(args)
        if len(looks) == stop:
            raise KeyboardInterrupt
        return real(*args)

    for module in (batch_jobs, spot_resume):
        monkeypatch.setattr(module, "cli", count)
    stop = None
    make(cloud, [record(n, f"Text {n}.") for n in range(30)], name="hw3-count").run()
    stop = 1 + int(share * len(looks))
    looks.clear()
    with pytest.raises(KeyboardInterrupt):
        make(cloud, records).run()
    assert all(j["state"] != "RUNNING" for j in cloud.jobs.values())  # nothing goes on paying
    result = make(cloud, records).run()
    assert (result["completed_recordings"], result["regenerated_count"]) == (30, 0)
    made = [key for job in cloud.jobs.values() for key in job["done"] if "-test-" in job["id"]]
    assert len(made) == len(set(made)) == 30


def test_a_lost_gpu_costs_only_the_missing_texts(cloud, records):
    cloud.lose["speak-1"] = 4
    result = make(cloud, records).run()
    assert result["completed_recordings"] == 30
    assert [len(j["rows"]) for j in cloud.jobs.values()] == [30, 10, 6]


def test_gpus_that_are_always_lost_end_the_run_with_the_truth(cloud, records):
    cloud.lose |= {"speak-1": 4, "speak-1-1": 0, "repair-1": 0, "repair-1-1": 0}  # fmt: skip
    result = make(cloud, records).run()
    assert result["outcome"] == "6 recordings are missing"
    assert result["verdicts"] == {"PASS": 24, "MISSING": 6}
    assert len(result["needs_a_person"]) == 6


def test_a_program_that_fails_is_not_ordered_again_and_shows_its_log(cloud, records, capsys):
    bar = "Loading:  50%|#####     | 1/2\rLoading: 100%|##########| 2/2"
    cloud.crash["first-1"] = f"start\n{bar}\ntorch.OutOfMemoryError: no memory"
    result = make(cloud, records).run()
    assert result["outcome"].startswith("stopped, because a program failed: first-1")
    assert [job["label"] for job in cloud.jobs.values()] == ["first-1"]
    shown = capsys.readouterr().out
    assert "torch.OutOfMemoryError" in shown and "%|" not in shown
    proof = json.loads((cloud.folder / "hw3-test" / "evidence.json").read_text())
    assert proof["logs"] == {"first-1": ["start", "torch.OutOfMemoryError: no memory"]}


def test_a_machine_that_was_taken_away_is_ordered_again(cloud, records, capsys):
    """It looks like a failed program: it ran, it is FAILED, and it saved nothing. Only the reason differs."""
    cloud.reclaim = {"speak-1"}
    result = make(cloud, records).run()
    assert result["outcome"] == "every text has a recording"
    assert [job["label"] for job in cloud.jobs.values()] == ["first-1", "speak-1", "speak-1-1"]
    assert "speak-1: Nebius took the machine away" in capsys.readouterr().out
    proof = json.loads((cloud.folder / "hw3-test" / "evidence.json").read_text())
    assert proof["jobs"]["speak-1"]["reason"] == "Preempted" and proof["logs"] == {}


def test_a_wrong_number_is_repaired_in_another_way(cloud, records):
    def hears(row):
        wrong = "Number five" in row["text"] and row["speed"] == 1.0
        return row["text"].replace("eight percent", "eighteen percent") if wrong else row["text"]

    cloud.hears = hears
    made = make(cloud, records)
    result = made.run()
    assert (result["good_at_once"], result["good_after_a_repair"]) == (29, 1)
    final = made.final()["topic-5.af_bella.words"]
    assert (final.attempt, final.piece.speed) == (2, 0.85)
    assert made.verdict(made.takes[5]).problems == (
        "number not heard: eight percent", "number not ordered: eighteen percent",
    )  # fmt: skip


def test_what_no_repair_can_help_stays_visible(cloud, records):
    cloud.hears = lambda row: "Nothing" if "Number five" in row["text"] else row["text"]
    made = make(cloud, records)
    result = made.run()
    assert result["needs_a_person"] == ["topic-5.af_bella.words"]
    assert [t.attempt for t in made.takes if t.record == "topic-5"] == [1, 2, 3]
    assert len(cloud.jobs) == 3  # both repairs are in one Job
    lines = [
        json.loads(x) for x in (cloud.folder / "hw3-test/events.jsonl").read_text().splitlines()
    ]
    mine = [x for x in lines if x["record_id"] == "topic-5.af_bella.words"]
    assert [x.get("verdict") for x in mine if x["kind"] == "judge"] == ["RETRY"] * 3


def test_a_few_failures_are_not_worth_a_job(cloud, records):
    cloud.hears = lambda row: "Nothing" if "Number five" in row["text"] else row["text"]
    result = make(cloud, records, jobs=jobs(repair_from=2)).run()
    assert result["needs_a_person"] == ["topic-5.af_bella.words"]
    assert len(cloud.jobs) == 2


def test_a_bad_start_stops_the_run_early(cloud, records):
    cloud.hears = lambda row: "Nothing"
    result = make(cloud, records).run()
    assert (
        result["outcome"]
        == "stopped by the limit of quality: 0 of the first 10 recordings are good"
    )
    assert result["completed_recordings"] <= 20
    assert len(cloud.jobs) == 1


@pytest.mark.parametrize(
    ("limit", "word"), [({"budget_usd": 0.1}, "budget"), ({"minutes": 3}, "time")]
)
def test_a_limit_cancels_the_jobs(cloud, records, limit, word):
    result = make(cloud, records, limits=limit).run()
    assert word in result["outcome"]
    assert all(j["state"] != "RUNNING" for j in cloud.jobs.values())


def test_a_high_price_starts_nothing(cloud, records):
    with pytest.raises(RuntimeError, match="Nothing started"):
        make(cloud, records, price=3.5).run()
    assert not cloud.jobs


def test_a_run_name_keeps_its_rules_and_texts(cloud, records):
    make(cloud, records).run()
    with pytest.raises(ValueError, match="new run name"):
        make(cloud, records, people=3)
    with pytest.raises(ValueError, match="new run name"):
        make(cloud, records[:-1])


def test_without_a_listener_nothing_passes(cloud, records):
    result = make(cloud, records, checks={"listen": False}, repairs=()).run()
    assert result["verdicts"] == {"UNCHECKED": 30}


def test_one_single_text(cloud):
    result = make(cloud, [record(1)], limits={"sample": 1}).run()
    assert result["verdicts"] == {"PASS": 1}
    assert len(cloud.jobs) == 1


def test_two_equal_texts_are_spoken_once(cloud):
    same = [record(n, "It rains on 3 days.") for n in range(4)]
    result = make(cloud, same).run()
    assert (result["recordings"], result["pieces"]) == (4, 1)
    assert result["verdicts"] == {"PASS": 4}


def test_a_large_run_shares_the_work(cloud):
    many = [record(n) for n in range(600)]
    made = make(cloud, many, jobs=jobs(interrupt_after=0, seconds_per_text=2.0))
    result = made.run()
    assert result["verdicts"] == {"PASS": 600}
    assert [len(j["rows"]) for j in cloud.jobs.values()] == [300, 300]
    assert result["peak_parallel_jobs"] == 2


def test_the_estimate_is_near_the_imitated_run(cloud, records):
    policy = read("course")
    guess = estimate(plan(records, policy), policy, 2.5)
    result = make(cloud, records).run()
    assert guess["jobs"] == len(result["job_ids"])
    assert guess["usd"] == pytest.approx(result["total_cost_usd"], rel=0.25)


def test_an_earlier_repair_counts_and_is_not_ordered_again(cloud, records):
    cloud.hears = lambda row: (
        "Nothing" if "Number five" in row["text"] and row["speed"] == 1 else row["text"]
    )
    make(cloud, records).run()
    count = len(cloud.jobs)
    made = make(cloud, records, name="hw3-later", jobs=jobs(repair_from=5))
    result = made.run()
    assert (result["good_after_a_repair"], result["needs_a_person"]) == (1, [])
    assert len(cloud.jobs) == count


def test_a_finished_run_keeps_its_decisions_if_the_check_changes(cloud, records, monkeypatch):
    cloud.hears = lambda row: row["text"].replace("Number five", "Number six")
    old = make(cloud, records)
    first = old.run()
    assert first["needs_a_person"] == ["topic-5.af_bella.words"]
    monkeypatch.setattr(Studio, "_check", lambda *_: pytest.fail("it decided again"))
    again = make(cloud, records)
    assert again.run() == first
    assert [again.verdict(t) for t in again.takes] == [old.verdict(t) for t in old.takes]


def test_the_real_run_again_orders_only_the_four_new_texts(cloud):
    """The saved run with all 200 is the store. The listener notes what it really noted then."""
    with REAL.open(encoding="utf-8", newline="") as file:
        lines = list(csv.DictReader(file))
    noted = {(x["text"], x["voice"], float(x["speed"])): x["heard"] for x in lines}
    cloud.hears = lambda row: noted.get((row["text"], row["voice"], row["speed"]), row["text"])
    texts = {x["record"]: x["text"] for x in lines}
    now = load(RECORDS)
    before = [r.model_copy(update={"text": texts[r.id]}) for r in now]
    make(cloud, before, jobs=jobs(repair_from=1)).run()  # all repairs of the real run
    count = len(cloud.jobs)

    result = make(cloud, now, name="hw3-again", jobs=read("course").jobs).run()
    (job,) = list(cloud.jobs.values())[count:]
    new = {r.id for r in now if spoken(r.text) != texts[r.id]}
    assert new == {"k-means", "naive-bayes-2", "naive-bayes-3", "time-series"}
    assert len(job["rows"]) == 4
    assert result["verdicts"] == {"PASS": 200}
    assert result["reused_from_earlier_runs"] >= 196
