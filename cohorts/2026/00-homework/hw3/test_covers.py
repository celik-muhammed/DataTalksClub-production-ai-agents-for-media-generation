"""Tests of covers.py with the imitated cloud of test_factory.py. No account and no GPU."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("sklearn")
HERE = Path(__file__).resolve().parent
LESSON_1 = HERE.parents[3] / "01-consistent-media-generation-on-serverless-gpus" / "code"
sys.path[:0] = [str(HERE), str(LESSON_1)]

import test_factory as tf  # first: it adds the folder of the course

import covers as co
import true_plots
from PIL import Image
from test_factory import cloud  # noqa: F401 - a fixture

import factory as fa
from batch_inference import KidProfile
from module2 import LLMPrice


@pytest.fixture
def judge(monkeypatch):
    """Imitate the judge. ``says`` holds its answers look by look, ``PASS`` if nothing is set."""
    seen = {"says": {}, "asked": []}

    async def review(batch, label, job, order, judge, *, brief):
        assert f"run/{label}/cards/{order['id']}/illustration.png" in batch.s3.files
        assert order["wishlist"] in brief
        look = int(batch.folder.name.removeprefix("look-"))
        seen["asked"].append((order["id"], look))
        answers = seen["says"].get(order["id"], ("PASS",) * 3)
        return {"verdict": answers[look - 1], "reasons": [], "tokens_in": 10, "tokens_out": 1}

    monkeypatch.setattr(co, "review_picture", review)
    return seen


def make(cloud, **limits):  # noqa: F811
    return co.Covers(
        tf.Batch(cloud), co.orders(), None, co.brief, price=2.5, limits=fa.Limits(**limits),
        tokens=LLMPrice(input_per_m=0.15, output_per_m=0.5), now=lambda: cloud.t, sleep=cloud.move,
    )  # fmt: skip


def test_the_worker_accepts_the_orders_and_none_is_a_double():
    orders = co.orders()
    assert len(orders) == 48 == len({o["id"] for o in orders}) == len({o["prompt"] for o in orders})
    for order in orders:
        KidProfile.model_validate(order)
        assert co.topic_of(order) in co.TOPICS


def test_every_topic_has_a_plot():
    assert set(co.TOPICS) == set(true_plots.PLOTS)


def test_one_job_draws_all_and_the_first_good_picture_is_the_cover(cloud, judge):  # noqa: F811
    made = make(cloud)
    summary = asyncio.run(made.run())
    assert summary["completed_records"] == 48 and list(made.jobs) == ["group-1"]
    assert summary["outcome"] == "16 of 16 topics have a cover"
    assert set(made.chosen().values()) == {f"{name}-1" for name in co.TOPICS}
    assert len(judge["asked"]) == 2 * 16  # two equal looks are enough, and no other style is asked


def test_two_looks_decide_when_the_judge_changes_its_mind(cloud, judge):  # noqa: F811
    judge["says"] = {
        "lasso-1": ("PASS", "RETRY", "RETRY"),
        "lasso-2": ("RETRY", "PASS", "PASS"),
    } | {f"lda-qda-{n}": ("RETRY",) * 3 for n in (1, 2, 3)}
    made = make(cloud)
    assert asyncio.run(made.run())["outcome"] == "15 of 16 topics have a cover"
    assert made.chosen()["lasso"] == "lasso-2" and made.chosen()["lda-qda"] is None
    assert made.reviews["lasso-1"]["looks"] == ["PASS", "RETRY", "RETRY"]


def test_a_real_interruption_is_repaired_once(cloud, judge):  # noqa: F811
    cloud.preempt = {"group-1": 20}
    summary = asyncio.run(make(cloud).run())
    assert summary["completed_records"] == 48 and len(summary["job_ids"]) == 2
    assert len(cloud.jobs["job-extra-1"]["orders"]) == 28


def test_a_limit_cancels_the_job(cloud, judge):  # noqa: F811
    summary = asyncio.run(make(cloud, minutes=1).run())
    assert summary["outcome"].startswith("stopped by the limit of time")
    assert cloud.cancelled == ["group-1"] and not judge["asked"]


def test_a_finished_run_orders_nothing_and_keeps_its_covers(cloud, judge):  # noqa: F811
    first = make(cloud)
    asyncio.run(first.run())
    asked = len(judge["asked"])
    again = make(cloud)
    asyncio.run(again.run())
    assert again.chosen() == first.chosen() and len(judge["asked"]) == asked
    assert len(cloud.jobs) == 1
    proof = json.loads((cloud.folder / "evidence.json").read_text())
    assert proof["reviews"]["lasso-1"]["looks"] == ["PASS", "PASS"]


@pytest.mark.parametrize("cover", [None, Image.new("RGB", (512, 512), "navy")])
def test_a_card_has_the_size_for_linkedin(tmp_path, cover):
    co.card("lasso", cover, tmp_path / "card.png")
    with Image.open(tmp_path / "card.png") as made:
        assert made.size == (1200, 627)


def test_the_post_names_the_data_and_only_a_cover_that_exists():
    for name in co.TOPICS:
        assert true_plots.SOURCES[name][1] in co.post(name, True)
    assert "Sana" in co.post("lasso", True) and "Sana" not in co.post("lasso", False)
