"""Tests of orders.py and of the saved orders.csv. They need no account and no GPU."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parents[3] / "01-consistent-media-generation-on-serverless-gpus/code"),
]

import orders as od


@pytest.fixture(scope="module")
def kids():
    return od.read(od.KIDS)


@pytest.fixture(scope="module")
def orders(kids):
    return od.build(kids)


def test_the_saved_file_is_what_the_code_writes(orders):
    assert od.read() == orders


def test_ids_names_and_ages_stay(kids, orders):
    for key in ("id", "name", "age"):
        assert [o[key] for o in orders] == [k[key] for k in kids]


def test_no_picture_is_ordered_twice(orders):
    assert len({o["prompt"] for o in orders}) == 200


def test_each_topic_comes_ten_times_and_the_first_twenty_cover_all(orders):
    assert set(Counter(map(od.topic_of, orders)).values()) == {10}
    assert len({od.topic_of(o) for o in orders[:20]}) == 20


def test_the_worker_of_the_course_accepts_every_order():
    from batch_inference import load_kids

    assert len(load_kids(200, od.ORDERS)) == 200


def test_the_judge_reads_the_scene_and_not_the_topic(orders):
    text = od.brief(orders[2])
    assert orders[2]["wishlist"] in text and "decision tree" not in text


def test_wrong_input_is_refused(kids):
    with pytest.raises(ValueError, match="Need 200"):
        od.build(kids[:5])
    with pytest.raises(ValueError, match="twice"):
        od.build([kids[0]] * 200)


def test_the_orders_of_the_course_are_complete():
    orders = od.course()
    assert orders[0]["wishlist"] == "a telescope"
    assert all(o["wishlist"] in o["prompt"] for o in orders)


def test_an_order_without_a_prompt_is_refused(tmp_path):
    orders = od.course()
    orders[7]["prompt"] = " "
    od.write(orders, tmp_path / "bad.csv")
    with pytest.raises(ValueError, match="k08"):
        od.course(tmp_path / "bad.csv")
    od.write(orders[:5], tmp_path / "few.csv")
    with pytest.raises(ValueError, match="200"):
        od.course(tmp_path / "few.csv")
