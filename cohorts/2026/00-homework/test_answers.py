"""Calculate the answers of ``ANSWERS.md`` again from the raw data of the runs. No GPU and no account."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from statistics import median

import pytest

HERE = Path(__file__).parent
PAGE = (HERE / "ANSWERS.md").read_text("utf-8")
PARTS = PAGE.split("\n## ")
RUNS = ("hw3-course-1-f491fec28dde", "hw3-course-2-7469c71d0c3a")


def saved(name: str) -> dict:
    return json.loads((HERE / name).read_text("utf-8"))


def row(homework: int, question: int) -> str:
    """Return the line of a question."""
    part = next(p for p in PARTS if p.startswith(f"Homework {homework}:"))
    return next(line for line in part.splitlines() if line.startswith(f"| {question} |"))


def seconds(start: str, end: str) -> float:
    """Return the time between two stamps. Some have nine digits after the point."""
    a, b = (
        datetime.fromisoformat(re.sub(r"(\.\d{6})\d*", r"\1", s).replace("Z", "+00:00"))
        for s in (start, end)
    )
    return (b - a).total_seconds()


def test_homework_1():
    answers = saved("hw1/runs/20261231T211131Z/answers.json")
    run = answers["run"]
    middle, start = median(run["latency_s"]), run["startup_s"] + run["ready_wait_s"]
    assert len(run["latency_s"]) == 10 and f"**{middle:.2f}**" in row(1, 6)
    assert f"**{(start / 1000 + middle) * run['price_per_hour'] / 3600:.6f}**" in row(1, 7)
    assert f"{start:.2f} s" in row(1, 7)
    assert answers["Q1 idea"] in PAGE
    for question, key in {3: "Q3 modality", 4: "Q4 how run", 5: "Q5 GPU"}.items():
        assert f"**{answers[key]}**" in row(1, question)


def test_homework_2():
    a = saved("hw2/answers.json")
    assert f"**{len(a['Q1 calls'])}**" in row(2, 1)
    assert f"**{a['Q2 images']}**" in row(2, 2)
    price = a["Q3 seconds"] / 3600 * 2.07 / a["Q2 images"]
    assert f"**${price:.2f}**" in row(2, 3) and f"${price:.4f}" in row(2, 3)
    assert f"**{[*a['Q4 verdicts'].values()].count('PASS')}**" in row(2, 4)
    # The full brief refuses two pictures, and only Emma's telescope is right.
    right = {"02-first-image.png": "PASS"}
    looks = [(name, v) for name, found in a["Q5 verdicts"].items() for v in found]
    matches = sum(v == right.get(name, "RETRY") for name, v in looks)
    assert len(looks) == 15 and f"**{matches}**" in row(2, 5)
    assert f"**{len(a['Q6 verdicts'])}**" in row(2, 6)
    assert set(a["Q6 verdicts"].values()) == {"RETRY"}


@pytest.mark.parametrize("name", RUNS)
def test_homework_3(name):
    told, proof = (saved(f"hw3/runs/{name}/{file}.json") for file in ("summary", "evidence"))
    jobs, tokens = proof["jobs"], proof["usd_per_million_judge_tokens"]

    gpu = sum(seconds(j["created"], j["finished"]) for j in jobs.values())
    judge = sum(
        r["tokens_in"] * tokens["input_per_m"] + r["tokens_out"] * tokens["output_per_m"]
        for r in proof["reviews"].values()
    )
    cost = gpu / 3600 * proof["usd_per_gpu_hour"] + judge / 1e6
    assert told["total_cost_usd"] == pytest.approx(cost, abs=0.0002)

    first = min(j["created"] for j in jobs.values())
    last = max(seconds(first, j["finished"]) for j in jobs.values()) / 60
    assert last < told["actual_wall_min"] < last + 5  # then only the judge works

    def open_at(moment: str) -> int:
        return sum(
            seconds(j["started"], moment) >= 0 < seconds(moment, j["finished"])
            for j in jobs.values()
        )

    assert told["peak_parallel_jobs"] == max(open_at(j["started"]) for j in jobs.values())

    before, after = told["completed_before_interruption"], told["generated_on_resume"]
    orders = proof["orders_of_each_job"]
    assert not set(before) & set(after) and told["regenerated_count"] == 0
    assert set(orders["group-1-rest"]) == set(orders["group-1"]) - set(before) == set(after)
    assert set(before) == set(proof["pictures"]["group-1"])

    files = [i for found in proof["pictures"].values() for i in found]
    assert len(files) == len(set(files)) == told["completed_records"] == 200
    passed = [r["verdict"] for r in proof["reviews"].values()].count("PASS")
    assert (passed, len(proof["reviews"])) == (
        told["accepted_illustrations"],
        told["reviewed_illustrations"],
    )
    if name == RUNS[0]:
        assert f"**{told['actual_wall_min']}**" in row(3, 1) and f"{last:.2f} minutes" in row(3, 1)
        assert f"**{told['peak_parallel_jobs']}**" in row(3, 2)
        assert f"**{told['total_cost_usd']}**" in row(3, 3) and f"{gpu:,.0f} s" in row(3, 3)
        assert f"${judge / 1e6:.4f}" in row(3, 3)
        assert f"**{told['regenerated_count']}**" in row(3, 4)


def test_both_runs_drew_the_same_files():
    one, two = (
        {i: h for found in saved(f"hw3/runs/{n}/evidence.json")["pictures"].values() for i, h in found.items()}
        for n in RUNS
    )  # fmt: skip
    assert one == two and len(one) == 200
