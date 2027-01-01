"""Tests of own_run.py and of the three notebooks with an imitated bucket and judge: no account, no cost."""

from __future__ import annotations

import asyncio
import contextlib
import copy
import hashlib
import io
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import own_run as own  # noqa: I001  (it adds the folders of the course)
import batch_costs
import factory
import media_quality as quality
import module2
import orders as od
import runfolder
import slo
from batch_costs import picture_brief
from botocore.exceptions import ClientError
from PIL import Image

ORDERS = od.course()
EVIDENCE, SUMMARY = own.proof()
GIFTS = sorted({order["wishlist"] for order in ORDERS})


def png(gift):
    """Return one picture for each gift, as Sana does: the same words give the same file."""
    out = io.BytesIO()
    number = GIFTS.index(gift)
    Image.new("RGB", (512, 512), (number, 255 - number, 90)).save(out, "PNG")
    return out.getvalue()


class Bucket:
    """The files of a finished run."""

    bucket, prefix = "b", "runs/x"

    def __init__(self, folder, evidence):
        self.folder, self.s3, self.loaded = folder, self, []
        self.files = {}
        by_id = {order["id"]: order for order in ORDERS}
        for label, pictures in evidence["pictures"].items():
            for order in pictures:
                data = png(by_id[order]["wishlist"])
                pictures[order] = hashlib.sha256(data).hexdigest()
                self.files[f"{self.prefix}/{label}/cards/{order}/illustration.png"] = data
            if label != "group-1":  # the interrupted Job wrote no times
                times = {order: 0.8 for order in pictures}
                steps = {"text": {"load_s": None, "latency_s": dict.fromkeys(pictures, 0.03)}}
                steps["illustration"] = {"load_s": 170.0, "latency_s": times}
                metrics = {"started_at": "2027-01-01T00:54:00+00:00", "steps": steps}
                self.files[f"{self.prefix}/{label}/metrics_batch.json"] = json.dumps(metrics).encode()

    def get_object(self, Key, **_):
        if Key not in self.files:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        self.loaded.append(Key)
        return {"Body": io.BytesIO(self.files[Key]), "LastModified": datetime(2027, 1, 1, tzinfo=UTC)}


class Judge:
    """Refuses every gift with an ``e`` at the end, and counts how often it was asked."""

    def __init__(self):
        self.asked = []

    async def run(self, parts, usage):
        gift = parts[0].split("Must show: ")[1].split("\n")[0]
        self.asked.append(gift)
        usage.input_tokens, usage.output_tokens = 740, 1200
        bad = gift.endswith("e")
        answer = {"verdict": "RETRY" if bad else "PASS", "problems": ["not there"] * bad, "fix": "x"}
        return SimpleNamespace(output=SimpleNamespace(**answer))


@pytest.fixture
def place(tmp_path, monkeypatch):
    """Return a run with its bucket, its judge and its folders."""
    evidence = copy.deepcopy(EVIDENCE)
    bucket = Bucket(tmp_path / "course", evidence)
    monkeypatch.setattr(batch_costs, "TRACES", tmp_path / "judge")
    monkeypatch.setattr(module2, "VISION_MODEL", "imitated")
    return SimpleNamespace(
        evidence=evidence, bucket=bucket, judge=Judge(), folder=tmp_path / "run", memory=tmp_path / "reviews.json"
    )


def few(place, count=12):
    """Keep only the first orders, so that a test is fast."""
    orders = ORDERS[:count]
    ids = {order["id"] for order in orders}
    place.evidence["pictures"] = {
        label: kept
        for label, some in place.evidence["pictures"].items()
        if (kept := {i: sha for i, sha in some.items() if i in ids})
    }
    place.evidence["reviews"] = {i: r for i, r in EVIDENCE["reviews"].items() if i in ids}
    return orders


def test_the_sentence_about_trust_says_who_wrote_the_labels():
    same = {"matched": 9, "paired": 10, "agreement": 0.9, "human_pass_judge_retry": 0, "human_retry_judge_pass": 1}
    by = {"person": 0, "person_after_the_ai": 10, "ai": 0}
    text = own.trust({"original_brief_agreement": same, "labels_by": by})
    assert "9 of 10" in text and "only 0 of these labels" in text and "two AIs" in text
    text = own.trust({"original_brief_agreement": same, "labels_by": {**by, "person": 10}})
    assert "AI" not in text


def test_the_folder_has_the_pictures_that_the_judge_saw(place):
    orders = few(place)
    assert own.collect(lambda: place.bucket, place.evidence, orders, place.folder) == 12
    seen = place.folder / "group-1/cards/k01/illustration.png"
    assert seen.read_bytes() == factory.trim(png("a telescope"), 0.93)
    assert set(json.loads((place.folder / "before-resume.json").read_text())) == {
        f"k{n:02d}" for n in range(1, 11)
    }


def test_nothing_is_loaded_twice_and_no_login_is_needed_then(place):
    orders = few(place)
    own.collect(lambda: place.bucket, place.evidence, orders, place.folder)

    def no_login():
        raise AssertionError("asked for the bucket")

    assert own.collect(no_login, place.evidence, orders, place.folder) == 0
    (place.folder / "group-1/cards/k02/card.json").unlink()  # stopped in the middle
    assert own.collect(lambda: place.bucket, place.evidence, orders, place.folder) == 1


@pytest.mark.parametrize("change", ["gone", "other"])
def test_another_picture_is_refused(place, change):
    orders = few(place)
    key = "runs/x/group-1/cards/k03/illustration.png"
    if change == "gone":
        del place.bucket.files[key]
    else:
        place.bucket.files[key] = png("a sled")
    with pytest.raises(RuntimeError, match="k03"):
        own.collect(lambda: place.bucket, place.evidence, orders, place.folder)


def test_the_person_gets_pictures_that_the_judge_has_not_seen():
    chosen = own.choose(ORDERS, EVIDENCE)
    shas = {i: sha for some in EVIDENCE["pictures"].values() for i, sha in some.items()}
    assert chosen == own.choose(ORDERS, EVIDENCE) and len(chosen) == 10
    assert len({shas[i] for i in chosen}) == 10
    assert not {shas[i] for i in chosen} & {shas[i] for i in EVIDENCE["reviews"]}


def test_the_two_groups_have_no_picture_in_common():
    golden = own.choose(ORDERS, EVIDENCE)
    lines = own.rows(ORDERS, EVIDENCE, golden, picture_brief, Path("x"))
    shas = {s: {x["image_sha256"] for x in lines if x["split"] == s} for s in ("golden", "sample", "twin")}
    assert not shas["golden"] & shas["sample"] and shas["twin"] <= shas["golden"]
    assert len(lines) == 200 and sum(x["split"] == "golden" for x in lines) == 10


def review_all(place, orders, **more):
    return asyncio.run(
        own.judge_rest(
            place.bucket, place.evidence, orders, place.judge, picture_brief, place.memory,
            say=lambda _: None, sleep=lambda _: None, **more,
        )
    )  # fmt: skip


def test_old_verdicts_stay_and_new_ones_are_paid_once(place):
    orders = few(place, 14)
    reviews = review_all(place, orders)
    assert len(reviews) == 14 and len(place.judge.asked) == 3  # k01 to k11 are from homework 3
    assert reviews["k01"] == EVIDENCE["reviews"]["k01"]
    assert review_all(place, orders) == reviews and len(place.judge.asked) == 3


def test_the_limit_stops_it_and_keeps_what_was_paid(place):
    orders = few(place, 20)
    one = (740 * 0.15 + 1200 * 0.5) / 1e6
    with pytest.raises(RuntimeError, match="limit"):
        review_all(place, orders, limit_usd=2 * one, at_once=1)
    assert len(json.loads(place.memory.read_text())) == 2
    assert len(review_all(place, orders)) == 20 and len(place.judge.asked) == 9


def test_the_summary_has_our_prices_and_the_new_cost(place):
    orders = few(place, 14)
    own.collect(lambda: place.bucket, place.evidence, orders, place.folder)
    reviews = review_all(place, orders)
    own.write_folder(place.folder, place.evidence, SUMMARY, reviews)
    run = runfolder.load(place.folder)
    assert run.summary["prices"]["from"] == "summary.json"
    assert run.summary["prices"]["spot_usd_per_hour"] == 2.5
    assert run.summary["cost"]["total_run_usd"] == round(1.5512 + 3 * (740 * 0.15 + 1200 * 0.5) / 1e6, 4)
    assert run.summary["records"]["reviewed"] == 14
    assert sum(not item["timed"] for item in run.items.values()) == 10


def test_the_later_notebooks_wait_for_all_verdicts(tmp_path):
    with pytest.raises(RuntimeError, match="hw4/01 real"):
        own.ready(out=tmp_path)
    own.save(tmp_path / own.RUN / "summary.json", {**SUMMARY, "reviewed_illustrations": 20})
    with pytest.raises(RuntimeError, match="20 of 200"):
        own.ready(out=tmp_path)


def test_gifts_and_consistency():
    lines = [{"id": str(n), "gift": g, "image_sha256": g} for n, g in enumerate("aabbc")]
    words = ["PASS", "RETRY", "RETRY", "RETRY", "PASS"]
    reviews = {str(n): {"verdict": v, "reasons": [v] * (v != "PASS")} for n, v in enumerate(words)}
    table = own.by_gift(lines, reviews)
    assert [(x["gift"], x["passed"], x["judged"]) for x in table] == [("b", 0, 2), ("a", 1, 2), ("c", 1, 1)]
    assert own.consistency(lines, reviews) == {
        "different_pictures": 3, "judged_more_than_once": 2, "with_different_verdicts": 1,
    }  # fmt: skip


def test_the_decision_is_the_rule_of_the_course():
    course = json.loads((own.MODULE4 / "nb-production-readiness.ipynb").read_text("utf-8"))
    cell = next("".join(c["source"]) for c in course["cells"] if "def decide" in "".join(c["source"]))
    space = {"slo_passed": True}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(cell, space)
    green, red = {"status": "green"}, {"status": "red"}
    owned = {**red, "owner": "me", "date": "2027-01-18"}
    for passed in (True, False):
        for rows in ({"a": green}, {"a": green, "b": red}, {"a": owned}, {"a": owned, "b": red}):
            assert own.decide(passed, rows) == space["decide"](passed, rows)


def test_a_row_without_a_proof_is_refused():
    row = {"question": "?", "status": "green", "evidence": ""}
    rest = ([], "", ("go", "x"), [], "", "")
    with pytest.raises(ValueError, match="evidence"):
        own.readiness("r", {"a": row}, *rest)
    with pytest.raises(ValueError, match="owner"):
        own.readiness("r", {"a": {**row, "status": "red", "evidence": "x"}}, *rest)


def cells(name, space):
    """Run the code of a notebook, and return what it printed."""
    import ast

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        for cell in json.loads((HERE / name).read_text("utf-8"))["cells"]:
            if cell["cell_type"] == "code":
                flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
                code = compile("".join(cell["source"]), name, "exec", flags)
                waiting = eval(code, space)
                if waiting is not None:
                    asyncio.run(waiting)
    return out.getvalue()


def test_the_notebooks_from_the_labels_to_the_decision(place, tmp_path, monkeypatch):
    """The whole lesson with 200 imitated pictures. The saved results of the real run stay untouched."""
    pytest.importorskip("mlflow", reason="MLflow is not installed: add --with 'mlflow>=3.18,<3.19'")
    home = tmp_path / "hw4"
    home.mkdir()
    (home / "own_run.py").write_text("")
    monkeypatch.chdir(home)
    for name, value in {"OUT": tmp_path / "out", "LABELS": home / "labels.csv"}.items():
        monkeypatch.setattr(own, name, value)
    monkeypatch.setattr(own.ready, "__defaults__", (own.RUN, own.OUT))
    monkeypatch.setattr(own.use_mlflow, "__defaults__", (own.OUT, own.RUN))
    monkeypatch.setattr(own, "proof", lambda: (place.evidence, SUMMARY))
    monkeypatch.setattr(own, "connect", lambda: place.bucket)
    monkeypatch.setattr(runfolder, "REPO", tmp_path)
    monkeypatch.setattr(factory, "make_judge", lambda _: place.judge)
    monkeypatch.setattr(factory, "check_judge", lambda *_: asyncio.sleep(0))
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    monkeypatch.delenv("HW4_REAL", raising=False)

    free = cells("01-media-quality.ipynb", {})
    assert "0 of 10 labels are written" in free and "180 are missing" in free
    monkeypatch.setenv("HW4_REAL", "yes")
    with pytest.raises(RuntimeError, match="First write your labels"):
        cells("01-media-quality.ipynb", {})
    assert not place.judge.asked  # the judge saw nothing before the labels

    lines = own.rows(ORDERS, place.evidence, own.choose(ORDERS, place.evidence), picture_brief, own.OUT / own.RUN)
    golden = [x for x in lines if x["split"] == "golden"]
    labels = quality.read_labels(own.LABELS, golden, own.REFERENCE)
    for n, line in enumerate(golden):
        labels[line["id"]]["original_brief"] = "RETRY" if line["gift"].endswith("e") or n == 0 else "PASS"
    quality.write_labels(own.LABELS, labels)
    real = cells("01-media-quality.ipynb", {})
    assert len(place.judge.asked) == 180 and "Saved: evals.json, gifts.json, reviews.json" in real
    assert cells("01-media-quality.ipynb", {}) and len(place.judge.asked) == 180

    assert "Traces: 201 loaded" in cells("02-tracing-mlflow.ipynb", {})
    assert "Decision: NO-GO" in cells("03-production-readiness.ipynb", {})
    saved = home / "runs" / own.RUN
    metrics = json.loads((saved / "trace_metrics.json").read_text())
    reviews = own.load_reviews(place.evidence, saved / "reviews.json")
    passed = sum(r["verdict"] == "PASS" for r in reviews.values())
    assert metrics["success_rate"] == round(passed / 200, 4)
    assert metrics["p95_time_per_asset_s"] == 0.83 and metrics["records"]["untimed"] == 10
    for name in ("slo.md", "readiness.md", "capstone_brief.md"):
        assert "no-go" in (saved / name).read_text("utf-8"), name
    if show := os.environ.get("HW4_SHOW"):  # for a person who wants to read the pages
        Path(show).write_text("\n\n".join(p.read_text("utf-8") for p in sorted(saved.glob("*.md"))))


def test_the_saved_results_fit_together():
    """The results of the real run: the pages are made from the numbers beside them."""
    saved = HERE / "runs" / own.RUN
    if not (saved / "capstone_brief.md").exists():
        pytest.skip("notebook 03 has not run yet")
    metrics, evals = (json.loads((saved / f"{n}.json").read_text()) for n in ("trace_metrics", "evals"))
    reviews = own.load_reviews(EVIDENCE, saved / "reviews.json")
    assert len(reviews) == 200 == metrics["records"]["reviewed"]
    assert metrics["records"]["accepted"] == sum(r["verdict"] == "PASS" for r in reviews.values())
    assert evals["golden_ids"] == own.choose(ORDERS, EVIDENCE)
    brief = (saved / "capstone_brief.md").read_text("utf-8")
    for key in slo.LABELS:
        assert f"| {metrics[key]} |" in brief


def test_it_is_known_who_wrote_the_labels():
    def label(verdict, note=""):
        return {"original_brief": verdict, "note": note}

    labels = {
        "a": label("PASS", "the gift is there"),
        "b": label("RETRY"),
        "c": label("RETRY", "AI proposal: no gift"),
        "d": label("PASS", "After the AI's proposal: fine"),
        "e": label(""),
    }
    found = own.labels_by(labels)
    assert found == {"person": 2, "person_after_the_ai": 1, "ai": 1}
