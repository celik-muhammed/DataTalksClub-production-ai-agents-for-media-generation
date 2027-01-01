"""Tests of the labeling page: no account, no real picture, and only this computer."""

from __future__ import annotations

import contextlib
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import label as page

AI = {"a": {"original_brief": "RETRY", "note": "a secret opinion", "where": "1 2 30 40"}, "b": {"original_brief": "PASS", "note": "fine"}}


@pytest.fixture
def sheet(tmp_path):
    """Return a sheet with two pictures and a recording, and remember what was saved."""
    items = []
    for name, ending in (("a", "png"), ("b", "png"), ("c", "wav")):
        (tmp_path / f"{name}.{ending}").write_bytes(name.encode())
        items.append(page.Item(name, tmp_path / f"{name}.{ending}", f"thing {name}"))
    labels = {x.id: {"original_brief": "", "note": "", "input_hash": x.id * 3} for x in items}
    saved = []
    made = page.Sheet(items, labels, lambda x: saved.append(json.loads(json.dumps(x))), "letters", AI)
    made.saved = saved
    return made


@contextlib.contextmanager
def running(sheet):
    server = page.serve(sheet, port=0)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    root, key = server.url.split("/?key=")

    def ask(path, body=None, key=key):
        join = "&" if "?" in path else "?"
        address = root + path + (f"{join}key={key}" if body is None else "")
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(address, data, {"X-Key": key})
        try:
            with urllib.request.urlopen(request, timeout=5) as got:
                return got.status, got.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    try:
        yield ask, thread
    finally:
        server.shutdown()
        thread.join(5)
        server.server_close()


def test_the_opinion_of_the_ai_comes_only_after_the_answer(sheet):
    with running(sheet) as (ask, _):
        _, before = ask("/api")
        assert b"secret" not in before and b'"ai"' not in before
        _, after = ask("/api", {"id": "a", "verdict": "PASS", "note": "I see it"})
        first, second, _ = json.loads(after)["items"]
        assert first["ai"]["note"] == "a secret opinion" and "ai" not in second


def test_every_answer_is_saved_at_once_and_the_rest_stays(sheet):
    sheet.answer("a", "RETRY", "  no \n thing ")
    assert sheet.saved[-1]["a"] == {"original_brief": "RETRY", "note": "no thing", "input_hash": "aaa"}
    assert sheet.saved[-1]["b"]["original_brief"] == ""


def test_an_answer_that_was_changed_after_the_proposal_says_so(sheet):
    sheet.answer("a", "PASS", "there")
    sheet.answer("a", "PASS", "there, really")  # only another reason
    assert sheet.labels["a"]["note"] == "there, really"
    sheet.answer("a", "RETRY", "now I see it")
    assert sheet.labels["a"]["note"] == page.AFTER + "now I see it"
    sheet.answer("a", "PASS", page.AFTER + "no")
    assert sheet.labels["a"]["note"] == page.AFTER + "no"
    sheet.answer("c", "PASS")  # no proposal, so nothing could change the mind
    sheet.answer("c", "RETRY")
    assert sheet.labels["c"]["note"] == ""


def test_who_asks_for_the_proposal_gets_it_and_the_file_remembers(sheet):
    with running(sheet) as (ask, _):
        status, got = ask("/show", {"id": "a"})
        first, second, _ = json.loads(got)["items"]
        assert status == 200 and first["ai"]["note"] == "a secret opinion" and first["verdict"] == ""
        assert first["ai"]["where"] == [1, 2, 30, 40] and first["note"] == ""
        assert second["has_ai"] and "ai" not in second
        assert ask("/show", {"id": "c"})[0] == 400
    again = page.Sheet(sheet.items, sheet.saved[-1], print, proposals=AI)  # a new start
    assert "ai" in again.view()["items"][0] and not again.by_a_person("a")
    again.answer("a", "RETRY", "yes, I see it")
    assert again.labels["a"]["note"] == page.AFTER + "yes, I see it" and again.by_a_person("a")


def test_the_second_question_must_be_answered_too(sheet):
    sheet.second = "Is every word clear?"
    with pytest.raises(ValueError, match="First answer"):
        sheet.answer("a", "PASS")
    assert not sheet.saved
    with running(sheet) as (ask, _):
        assert ask("/api", {"id": "a", "verdict": "PASS", "second": "no"})[0] == 200
    assert sheet.labels["a"]["second"] == "no"


def test_labels_that_measure_the_ai_never_show_it_before_the_answer(sheet):
    sheet.early = sheet.take = False
    with running(sheet) as (ask, _):
        assert ask("/show", {"id": "a"})[0] == 400 and not sheet.saved
        assert not json.loads(ask("/api")[1])["items"][0]["has_ai"]
        assert b"secret" in ask("/api", {"id": "a", "verdict": "PASS"})[1]
    with pytest.raises(SystemExit, match="measure the AI"):
        page.main(["--take-proposal"], sheet)


def test_when_saving_fails_nothing_looks_saved(sheet):
    def broken(_):
        raise OSError("disk is full")

    sheet.save = broken
    with pytest.raises(OSError, match="disk"):
        sheet.answer("a", "PASS")
    assert not sheet.by_a_person("a")


@pytest.mark.parametrize(
    "sent", [{}, {"id": "x", "verdict": "PASS"}, {"id": "a", "verdict": "MAYBE"}, [1],
             {"id": "a", "verdict": "PASS", "note": "n" * 501}, {"id": "a", "verdict": "PASS", "note": "AI proposal: x"}],
)  # fmt: skip
def test_a_wrong_answer_changes_nothing(sheet, sent):
    with running(sheet) as (ask, _):
        status, _ = ask("/api", sent)
        assert status == 400 and not sheet.saved


def test_nobody_gets_in_without_the_key(sheet):
    with running(sheet) as (ask, _):
        assert ask("/", key="wrong")[0] == ask("/api", key="")[0] == ask("/media?id=a", key="x")[0] == 403
        assert ask("/api", {"id": "a", "verdict": "PASS"}, key="wrong")[0] == 403
        assert not sheet.saved


def test_only_the_files_of_the_sheet_are_served(sheet):
    with running(sheet) as (ask, _):
        assert ask("/media?id=a") == (200, b"a")
        assert ask("/media?id=../label.py")[0] == ask("/label.py")[0] == 404
        assert b"Label the media" in ask("/")[1]
        assert [x["kind"] for x in json.loads(ask("/api")[1])["items"]] == ["image", "image", "audio"]


def test_finish_ends_the_server(sheet):
    with running(sheet) as (ask, thread):
        assert ask("/finish", {})[0] == 200
        thread.join(5)
        assert not thread.is_alive()


def test_taken_proposals_are_marked_and_never_count_as_a_person(sheet, capsys):
    sheet.answer("a", "PASS", "mine")
    page.main(["--take-proposal"], sheet)
    assert "1 labels are taken from the AI" in capsys.readouterr().out
    assert sheet.labels["a"]["note"] == "mine"  # the answer of the person stays
    assert sheet.labels["b"]["note"] == "AI proposal: fine" and not sheet.by_a_person("b")
    assert sheet.view()["items"][1]["verdict"] == ""  # the page still asks the person
    sheet.answer("b", "RETRY", "no")
    assert sheet.labels["b"]["note"] == "no"


def test_items_and_labels_belong_together(sheet):
    with pytest.raises(ValueError, match="same names"):
        page.Sheet(sheet.items[:2], sheet.labels, print)


def test_our_proposal_fits_to_our_labels():
    import own_run
    import media_quality  # noqa: F401  (own_run has added its folder)

    for labels in (own_run.LABELS, page.JUDGED):
        found = page.read_proposals(labels.with_name("proposal.csv"))
        names = [line.split(",")[0] for line in labels.read_text("utf-8").splitlines()[1:]]
        assert list(found) == names


def test_the_judged_pictures_are_shown_without_the_judge(monkeypatch, tmp_path):
    import own_run

    evidence, _ = own_run.proof()
    monkeypatch.setattr(own_run, "OUT", tmp_path)
    for name in evidence["reviews"]:
        image = tmp_path / own_run.RUN / own_run._places(evidence)[name][0] / f"cards/{name}/illustration.png"
        image.parent.mkdir(parents=True)
        image.write_bytes(b"x")
    sheet = page.judged_sheet(tmp_path / "labels.csv")
    shown = sheet.view()["items"]
    assert {x["id"] for x in shown} == set(evidence["reviews"]) and len(shown) == 20
    assert not any("ai" in x or "judge" in x for x in shown) and all(x["has_ai"] for x in shown)
    first = sheet.items[0].id
    sheet.show_proposal(first)  # the suggestion may come first, the judge never
    assert "ai" in sheet.view()["items"][0] and "judge" not in sheet.view()["items"][0]
    for item in sheet.items[1:]:
        sheet.answer(item.id, "PASS")
    assert page.compare(sheet).startswith("1 are still open")
    sheet.answer(sheet.items[0].id, "PASS")
    passed = sum(x["verdict"] == "PASS" for x in evidence["reviews"].values())
    assert f"said the same for {passed} of 20" in page.compare(sheet)
    assert "Without any help you wrote 19 labels" in page.compare(sheet)
    assert sheet.view()["items"][0]["judge"]["verdict"] == evidence["reviews"][first]["verdict"]
    again = page.judged_sheet(tmp_path / "labels.csv")
    assert all(again.by_a_person(item.id) for item in again.items)


def test_missing_pictures_name_the_command(monkeypatch, tmp_path):
    import own_run

    monkeypatch.setattr(own_run, "OUT", tmp_path)
    with pytest.raises(SystemExit, match="rerun.sh hw4/01"):
        page.our_sheet()
