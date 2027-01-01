"""Tests of factory.py with an imitated cloud. They need no account, no GPU and no waiting."""

from __future__ import annotations

import asyncio
import io
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3] / "03-batch-media-generation-at-scale" / "code")]

import factory as fa
import orders as od
from botocore.exceptions import ClientError
from PIL import Image
from pydantic_ai.exceptions import ModelHTTPError

import batch_costs
import batch_jobs
import module2
import spot_resume
from module2 import LLMPrice

ORDERS = od.read()
START, DRAW = 390, 2  # seconds


def png(text):
    out = io.BytesIO()
    Image.new("RGB", (512, 512), f"#{abs(hash(text)) % 0xFFFFFF:06x}").save(out, "PNG")
    return out.getvalue()


class Cloud:
    """Jobs, a bucket and a clock. Looking at a Job takes 3 seconds of its time."""

    def __init__(self, folder):
        self.t = datetime(2027, 1, 1, tzinfo=UTC)
        self.jobs, self.files, self.folder = {}, {}, folder
        self.preempt = {}  # label -> pictures before Nebius takes the GPU back
        self.cancelled = []

    # the bucket
    def put_object(self, Key, Body, **_):
        self.files[Key] = (Body, self.t)

    def get_object(self, Key, **_):
        if Key not in self.files:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return {"Body": io.BytesIO(self.files[Key][0]), "LastModified": self.files[Key][1]}

    def get_paginator(self, _):
        return self

    def paginate(self, Prefix, **_):
        self.move(0)
        return [{"Contents": [{"Key": k} for k in sorted(self.files) if k.startswith(Prefix)]}]

    # the Jobs
    def start(self, label, orders, pause=None):
        job = f"job-{label}"
        if job not in self.jobs:
            self.jobs[job] = {"label": label, "orders": orders, "pause": pause, "drawn": 0}
            self.jobs[job] |= {"created": self.t, "state": "RUNNING", "finished": None}
        return job

    def move(self, seconds):
        self.t += timedelta(seconds=seconds)
        for job in self.jobs.values():
            if job["state"] != "RUNNING":
                continue
            stop = self.preempt.get(job["label"])
            last = min(x for x in (len(job["orders"]), job["pause"], stop) if x is not None)
            ready = int(((self.t - job["created"]).total_seconds() - START) // DRAW)
            for order in job["orders"][job["drawn"] : max(0, min(ready, last))]:
                key = f"run/{job['label']}/cards/{order['id']}/illustration.png"
                self.put_object(key, png(order["prompt"]))
                job["drawn"] += 1
            if job["drawn"] == stop:
                job["state"] = "FAILED"  # and no end time, as in the course's recording
            elif job["drawn"] == len(job["orders"]):
                job["state"] = "COMPLETED"
                end = START + DRAW * job["drawn"]
                job["finished"] = job["created"] + timedelta(seconds=end)
                times = {o["id"]: DRAW for o in job["orders"]}
                body = json.dumps({"steps": {"illustration": {"latency_s": times}}}).encode()
                self.put_object(f"run/{job['label']}/metrics_batch.json", body)

    def cli(self, *args):
        if args[:3] == ("ai", "job", "cancel"):
            job = self.jobs[args[3]]
            job["state"], job["finished"] = "CANCELLED", self.t
            self.cancelled.append(job["label"])
            return "{}"
        if args[:3] == ("ai", "job", "operation"):
            return "{}"
        assert args[:3] == ("ai", "job", "get"), args
        self.move(3)
        job = self.jobs[args[3]]
        status = {"state": job["state"]}
        if job["finished"]:
            status["finished_at"] = job["finished"].isoformat()
        meta = {"id": args[3], "created_at": job["created"].isoformat()}
        return json.dumps({"metadata": meta, "status": status})


class Batch:
    bucket, prefix, run_id = "b", "run", "run"

    def __init__(self, cloud):
        self.cloud, self.s3, self.folder = cloud, cloud, cloud.folder

    def submit(self, label, orders, *, worker_command=None, extra_files=()):
        pause = int(worker_command.split()[3]) if worker_command else None
        return self.cloud.start(label, orders, pause)


@pytest.fixture
def cloud(tmp_path, monkeypatch):
    made = Cloud(tmp_path)
    for module in (batch_jobs, spot_resume):
        monkeypatch.setattr(module, "cli", made.cli)
        monkeypatch.setattr(module.time, "sleep", made.move)
    return made


@pytest.fixture
def verdicts(monkeypatch):
    """Imitate the judge. ``wrong`` holds the orders that it refuses."""
    seen = {"wrong": set(), "asked": []}

    async def review(batch, label, job, order, judge, *, brief):
        assert f"run/{label}/cards/{order['id']}/illustration.png" in batch.s3.files
        assert order["wishlist"] in brief
        seen["asked"].append(order["id"])
        verdict = "RETRY" if order["id"] in seen["wrong"] else "PASS"
        return {"id": order["id"], "verdict": verdict, "tokens_in": 1000, "tokens_out": 100}

    monkeypatch.setattr(fa, "review_picture", review)
    return seen


def make(cloud, price=2.07, **limits):
    return fa.Factory(
        Batch(cloud), ORDERS, None, od.brief, price=price, limits=fa.Limits(**limits),
        tokens=LLMPrice(input_per_m=0.1, output_per_m=0.3), now=lambda: cloud.t, sleep=cloud.move,
    )  # fmt: skip


def run(made):
    return asyncio.run(made.run())


def test_the_whole_run(cloud, verdicts):
    summary = run(make(cloud))
    first = [o["id"] for o in ORDERS[:50]]
    before = set(summary["completed_before_interruption"])
    assert summary["outcome"] == "all orders have a picture"
    assert summary["completed_records"] == summary["records"] == 200
    assert before == set(first[:10])
    assert set(summary["generated_on_resume"]) == set(first[10:])
    assert summary["regenerated_count"] == 0
    assert (summary["peak_parallel_jobs"], len(summary["job_ids"])) == (4, 5)
    assert (summary["accepted_illustrations"], summary["reviewed_illustrations"]) == (20, 20)
    assert cloud.cancelled == ["group-1"]
    seconds = sum((j["finished"] - j["created"]).total_seconds() for j in cloud.jobs.values())
    assert summary["total_cost_usd"] == pytest.approx(
        seconds / 3600 * 2.07 + 20 * 0.00013, abs=1e-3
    )
    assert 10 < summary["actual_wall_min"] < 30


def test_the_two_samples_cover_every_topic_and_every_animal(cloud, verdicts):
    run(make(cloud))
    seen = [o for o in ORDERS if o["id"] in verdicts["asked"]]
    assert len({od.topic_of(o) for o in seen}) == 20
    assert {a for a in od.ANIMALS if any(o["wishlist"].startswith(a + " ") for o in seen)} == set(
        od.ANIMALS
    )


def test_a_bad_first_sample_stops_the_run_after_one_job(cloud, verdicts):
    verdicts["wrong"] = {o["id"] for o in ORDERS[:7]}
    summary = run(make(cloud))
    assert summary["outcome"] == "stopped by the quality limit: 3 of 10 passed"
    assert (len(cloud.jobs), summary["completed_records"], summary["reviewed_illustrations"]) == (
        1,
        10,
        10,
    )


def test_four_of_ten_are_enough(cloud, verdicts):
    verdicts["wrong"] = {o["id"] for o in ORDERS[:6]}
    assert run(make(cloud))["completed_records"] == 200


def test_a_real_interruption_is_repaired_once(cloud, verdicts):
    cloud.preempt["group-3"] = 20
    summary = run(make(cloud))
    extra = cloud.jobs["job-extra-1"]["orders"]
    assert [o["id"] for o in extra] == [o["id"] for o in ORDERS[120:150]]
    assert (summary["completed_records"], summary["regenerated_count"]) == (200, 0)


def test_missing_pictures_are_reported_and_not_hidden(cloud, verdicts):
    cloud.preempt |= {"group-3": 20, "extra-1": 5}
    summary = run(make(cloud))
    assert (summary["completed_records"], summary["outcome"]) == (175, "25 orders have no picture")


@pytest.mark.parametrize(
    ("limits", "word"), [({"budget_usd": 0.6}, "budget"), ({"minutes": 12}, "time")]
)
def test_a_limit_cancels_all_open_jobs(cloud, verdicts, limits, word):
    summary = run(make(cloud, **limits))
    assert word in summary["outcome"]
    assert {j["state"] for j in cloud.jobs.values()} <= {"CANCELLED", "COMPLETED"}
    assert summary["completed_records"] < 200


def test_a_high_price_starts_nothing(cloud, verdicts):
    with pytest.raises(RuntimeError, match="Nothing started"):
        run(make(cloud, price=3.5))
    assert not cloud.jobs


def test_an_error_cancels_all_jobs_and_the_next_start_goes_on(cloud, verdicts, monkeypatch):
    broken = make(cloud)
    monkeypatch.setattr(broken, "watch", lambda labels: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        run(broken)
    assert {j["state"] for j in cloud.jobs.values()} == {"CANCELLED"}
    summary = run(make(cloud))
    assert (summary["completed_records"], summary["regenerated_count"]) == (200, 0)


def test_a_finished_run_orders_and_pays_nothing_again(cloud, verdicts):
    first = make(cloud)
    assert not first.over()
    summary = run(first)
    jobs, asked = len(cloud.jobs), len(verdicts["asked"])
    cloud.t += timedelta(days=2)
    later = make(cloud, price=9)
    assert later.over() and run(later) == summary
    assert (len(cloud.jobs), len(verdicts["asked"])) == (jobs, asked)


def test_a_picture_that_changed_after_the_interruption_is_an_error(cloud, verdicts, monkeypatch):
    made = make(cloud)
    watch = made.watch

    def spoil(labels):
        reason = watch(labels)
        cloud.put_object("run/group-1/cards/k01/illustration.png", png("other"))
        return reason

    monkeypatch.setattr(made, "watch", spoil)
    with pytest.raises(RuntimeError, match="have changed.*k01"):
        run(made)


def price(region="eu-north1", platform="gpu-h100-sxm", value="2.07", unit="GPU hour"):
    cost = {"value": value, "currency": "usd", "unitTitle": unit}
    return {"region": region, "computeInstance": {"platform": platform}, "price": cost}


GPU = ("eu-north1", "gpu-h100-sxm")


def test_the_price_is_read_from_all_pages():
    pages = {
        False: {"items": [price(region="eu-north2", value="9")], "nextPageToken": "x"},
        True: {"items": [price(), price(platform="gpu-h200-sxm", value="8")]},
    }
    items = fa.prices_from_page(lambda url: pages["pageToken" in url])
    assert len(items) == 3
    assert fa.spot_price(*GPU, [lambda: items]) == 2.07


@pytest.mark.parametrize("snake", [False, True])
def test_the_cli_helps_when_the_page_refuses(monkeypatch, snake):
    def refuse():
        raise HTTPError("url", 403, "Forbidden", None, None)

    items = [fa._snake(price()) if snake else price()]
    monkeypatch.setattr(batch_jobs, "cli", lambda *args: json.dumps({"items": items}))
    assert fa.spot_price(*GPU, [refuse, fa.prices_from_cli]) == 2.07


@pytest.mark.parametrize(
    "items", [[], [price(), price()], [price(unit="month")], [{"region": GPU[0]}]]
)
def test_an_unclear_price_is_an_error(items):
    with pytest.raises(LookupError, match="HW3_PRICE"):
        fa.spot_price(*GPU, [lambda: items])


L40S = ("eu-north1", "gpu-l40s-a")


def test_the_l40s_has_a_fixed_price_because_no_list_names_it(capsys):
    assert fa.spot_price(*L40S, [lambda: [price()]]) == 0.7492
    assert fa.spot_price(*L40S, [lambda: [price()]], "1gpu-16vcpu-64gb") == 0.8484
    assert "no live price" in capsys.readouterr().out


def test_a_live_price_of_the_l40s_would_win():
    live = price(platform=L40S[1], value="0.91")
    assert fa.spot_price(*L40S, [lambda: [price(), live]]) == 0.91


def unreachable():
    raise HTTPError("url", 403, "Forbidden", None, None)


@pytest.mark.parametrize(
    "source", [unreachable, list, lambda: [price(), price(platform=L40S[1], unit="month")]]
)
def test_the_fixed_price_is_no_guess_when_no_list_was_read(source):
    with pytest.raises(LookupError, match="HW3_PRICE"):
        fa.spot_price(*L40S, [source])


def test_the_fixed_price_needs_a_size_that_it_understands():
    with pytest.raises(LookupError, match="HW3_PRICE"):
        fa.spot_price(*L40S, [lambda: [price()]], "big")


def test_the_page_learns_which_program_asks(monkeypatch):
    asked = []

    def urlopen(request, timeout):
        asked.append(request.get_header("User-agent"))
        return io.BytesIO(b"{}")

    monkeypatch.setattr(fa.urllib.request, "urlopen", urlopen)
    assert fa.prices_from_page() == []
    assert asked == ["hw3-factory/1.0"]


def test_jobs_that_follow_each_other_are_not_parallel():
    at = [datetime(2027, 1, 1, h, tzinfo=UTC) for h in range(4)]
    assert fa.peak([(at[0], at[1]), (at[1], at[2])]) == 1
    assert fa.peak([(at[0], at[2]), (at[1], at[3])]) == 2


class Judge:
    """An imitated judge that gives the verdicts in this order."""

    def __init__(self, *verdicts):
        self.verdicts = list(verdicts)

    async def run(self, content):
        verdict = self.verdicts.pop(0)
        if isinstance(verdict, Exception):
            raise verdict
        return SimpleNamespace(output=SimpleNamespace(verdict=verdict, problems=["x"]))


def busy(status):
    return ModelHTTPError(status_code=status, model_name="judge")


def test_a_judge_that_knows_the_answers_may_work_also_when_it_is_busy():
    waited = []
    asyncio.run(fa.check_judge(Judge(busy(529), "PASS", "RETRY"), od.brief, sleep=waited.append))
    assert waited == [5]


@pytest.mark.parametrize("says", [("PASS", "PASS"), ("RETRY", "RETRY")])
def test_a_judge_that_always_says_the_same_may_not_work(says):
    with pytest.raises(RuntimeError, match="The judge said"):
        asyncio.run(fa.check_judge(Judge(*says), od.brief, sleep=lambda s: None))


def test_saved_pictures_are_judged_with_their_own_job_and_brief(monkeypatch):
    asked = []

    async def review(batch, label, job, order, judge, *, brief):
        asked.append((label, job, order["id"], brief))
        if len(asked) == 1:
            raise busy(529)
        return {"verdict": "PASS"}

    monkeypatch.setattr(fa, "review_picture", review)
    jobs = {"a": ("job-a", ORDERS[:1]), "b": ("job-b", ORDERS[1:3])}
    done = fa.judge_saved(None, jobs, None, lambda o: f"brief {o['id']}", sleep=lambda s: None)
    assert list(asyncio.run(done)) == ["k01", "k02", "k03"]
    assert asked[1:] == [("a", "job-a", "k01", "brief k01")] + [
        ("b", "job-b", i, f"brief {i}") for i in ("k02", "k03")
    ]


def signed(mark="black"):
    """Draw a white picture with a mark in the bottom right corner."""
    picture, out = Image.new("RGB", (512, 512), "white"), io.BytesIO()
    picture.paste(mark, (484, 484, 512, 512))
    picture.save(out, "PNG")
    return out.getvalue()


def white(data):
    with Image.open(io.BytesIO(data)) as picture:
        assert picture.size == (512, 512)
        return picture.convert("RGB").getextrema() == ((255, 255),) * 3


def test_trim_cuts_the_corner_and_keeps_the_size():
    small = fa.trim(signed(), 0.93)
    assert white(small) and not white(signed())
    assert small == fa.trim(signed(), 0.93)  # the same bytes, so a verdict is paid once
    assert fa.trim(signed()[:-12], 0.93) == signed()[:-12]  # not complete
    with pytest.raises(ValueError, match="keep"):
        fa.trim(signed(), 0)


def test_the_judge_sees_the_trimmed_copy_and_the_bucket_stays(cloud, monkeypatch):
    """Use the course's own review, which refuses a picture of another size."""
    seen = []

    async def review_once(judge, brief, data, trace):
        seen.append(white(data))
        return {"verdict": "PASS", "reasons": [], "tokens_in": 1, "tokens_out": 1}

    monkeypatch.setattr(batch_costs, "review_once", review_once)
    monkeypatch.setattr(sys.modules[__name__], "png", lambda text: signed())
    made = fa.Factory(
        Batch(cloud), ORDERS, None, od.brief, price=2, tokens=LLMPrice(input_per_m=1, output_per_m=1),
        keep=0.93, now=lambda: cloud.t, sleep=cloud.move,
    )  # fmt: skip
    summary = run(made)
    assert seen == [True] * 20 and summary["accepted_illustrations"] == 20
    assert summary["completed_records"] == 200 and summary["regenerated_count"] == 0
    stored = [data for key, (data, _) in cloud.files.items() if key.endswith("illustration.png")]
    assert len(stored) >= 200 and set(stored) == {signed()}
    proof = json.loads((cloud.folder / "evidence.json").read_text())
    assert proof["judged_share_of_each_side"] == 0.93


def test_another_error_of_the_judge_is_not_asked_again():
    with pytest.raises(ModelHTTPError):
        asyncio.run(fa.check_judge(Judge(busy(404)), od.brief, sleep=lambda s: 1 / 0))


def test_the_new_judge_reaches_both_files_of_the_course(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "test")
    for module in (module2, batch_costs):
        monkeypatch.setattr(module, "VISION_MODEL", "old")
    judge = fa.make_judge("new/model")
    assert (module2.VISION_MODEL, batch_costs.VISION_MODEL) == ("new/model", "new/model")
    assert judge.model.model_name == "new/model"
