"""The labeling page for recordings: blind, and the answers go into the right lines."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys

import pytest

from studio import cloud, listen

sys.path.insert(0, str(cloud.HERE.with_name("hw4")))


def rows(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


@pytest.fixture
def places(tmp_path):
    """Return the folder in Git and a data set with imitated sound for the real labels."""
    proof, data = tmp_path / "proof", tmp_path / "data"
    (data / "audio").mkdir(parents=True)
    proof.mkdir()
    lines = rows(listen.PROOF / "metadata.csv")
    names = {row["file_name"] for row in rows(listen.PROOF / "labels.csv")}
    for line in lines:
        if line["file_name"] in names:
            (data / line["file_name"]).write_bytes(line["file_name"].encode())
            line["sha256"] = hashlib.sha256(line["file_name"].encode()).hexdigest()
    listen._write_csv(proof / "metadata.csv", list(lines[0]), lines)
    listen._write_csv(
        proof / "labels.csv", listen._LABELS, [dict.fromkeys(listen._LABELS, "") | {"file_name": n} for n in sorted(names)]
    )
    shutil.copy(listen.PROOF / "proposal.csv", proof)
    return proof, data


def test_nothing_tells_the_model_or_the_repair_before_the_answer(places):
    view = listen.recordings(*places).view()
    assert len(view["items"]) == 20 and {x["kind"] for x in view["items"]} == {"audio"}
    assert not any("ai" in x or "judge" in x for x in view["items"])
    assert all(x["has_ai"] for x in view["items"])
    assert ".wav" not in json.dumps(view)


def test_the_answers_go_into_the_file_and_are_compared(places):
    proof, data = places
    sheet = listen.recordings(proof, data)
    sheet.answer("recording 01", "RETRY", "a number is missing", "yes")
    first, second, *_ = rows(proof / "labels.csv")
    assert list(first.values())[1:] == ["no", "yes", "a number is missing"]
    assert second["every_number_right"] == ""
    assert "19 recordings are still open" in listen.report(proof)
    assert sheet.view()["items"][0]["judge"]["note"]
    again = listen.recordings(proof, data)  # a new start goes on
    assert again.labels["recording 01"] == {"original_brief": "RETRY", "second": "yes", "note": "a number is missing"}
    again.show_proposal("recording 02")
    for item in again.items[1:]:
        again.answer(item.id, again.judge[item.id]["original_brief"], "", "yes")
    told = listen.report(proof)
    assert '"labels": 20' in told and '"labels": 19' in told and "you wrote 19 of 20 labels" in told


def test_another_sound_file_is_refused(places):
    proof, data = places
    next((data / "audio").iterdir()).write_bytes(b"other")
    with pytest.raises(SystemExit, match="1 of 20 recordings"):
        listen.recordings(proof, data)
