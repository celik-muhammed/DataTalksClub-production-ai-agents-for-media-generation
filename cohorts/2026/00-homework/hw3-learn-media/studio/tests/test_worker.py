"""Tests of the worker with imitated models."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import wave

import numpy as np
import pytest

from .. import worker
from ..checks import Result


def rows(count, **changes):
    row = {"voice": "af_bella", "speed": 1.0, "listener": "x", "model": "m", "version": "1"}
    return [row | {"key": f"{n:024x}", "text": f"Text {n}"} | changes for n in range(count)]


def hum(row):
    return 0.5 * np.sin(np.arange(worker.RATE) / 20), "hm"


def listen(sound):
    return "something"


def test_it_saves_a_real_wav_and_a_result_that_fits_to_it(tmp_path):
    assert worker.make(rows(2), tmp_path, "run/a", worker.recording(hum, listen)) == {
        "made": 2,
        "skipped": 0,
        "failed": 0,
    }
    folder = tmp_path / rows(1)[0]["key"]
    data = (folder / "voice.wav").read_bytes()
    result = Result.model_validate_json((folder / "result.json").read_text())
    with wave.open(io.BytesIO(data)) as file:
        assert (file.getframerate(), file.getnchannels(), file.getsampwidth()) == (24000, 1, 2)
        assert file.getnframes() / 24000 == result.seconds == 1
    assert result.sha256 == hashlib.sha256(data).hexdigest()
    assert (result.job, result.heard, result.sounds) == ("run/a", "something", "hm")


def test_what_is_complete_is_never_touched_and_what_is_half_done_is_made_again(tmp_path):
    worker.make(rows(3), tmp_path, "run/a", worker.recording(hum, listen))
    (tmp_path / rows(3)[1]["key"] / "result.json").write_text('{"key": "00')  # cut off
    (tmp_path / rows(3)[2]["key"] / "result.json").unlink()  # stopped before the last step
    old = (tmp_path / rows(3)[0]["key"] / "result.json").stat().st_mtime_ns
    assert worker.make(rows(3), tmp_path, "run/b", worker.recording(hum, listen))["made"] == 2
    assert (tmp_path / rows(3)[0]["key"] / "result.json").stat().st_mtime_ns == old


def test_it_pauses_once_and_then_ends(tmp_path):
    waits = []
    count = worker.make(
        rows(5), tmp_path, "a", worker.recording(hum, listen), pause_after=2, wait=waits.append
    )
    assert (count["made"], waits) == (2, [worker.WAIT_S])


def test_one_bad_text_does_not_stop_the_others(tmp_path):
    def speak(row):
        if row["text"] == "Text 1":
            raise ValueError("no sound for this")
        return hum(row)

    assert worker.make(rows(3), tmp_path, "a", worker.recording(speak, listen))["failed"] == 1
    bad = tmp_path / rows(3)[1]["key"]
    assert "no sound for this" in json.loads((bad / "error.json").read_text())["error"]
    assert not worker.done(bad)


def test_three_errors_in_a_row_end_the_job(tmp_path):
    def speak(row):
        raise OSError("the GPU is gone")

    with pytest.raises(RuntimeError, match="3 errors in a row"):
        worker.make(rows(50), tmp_path, "a", worker.recording(speak, listen))


@pytest.mark.parametrize("sound", [np.array([]), np.array([np.nan, 0.1]), np.zeros((2, 2))])
def test_a_broken_sound_is_an_error(sound):
    with pytest.raises(ValueError):
        worker.measure(sound)


def test_measure_knows_silence_and_too_loud():
    assert worker.measure(np.zeros(2400)) == {"seconds": 0.1, "level": 0, "clipped": 0}
    assert worker.measure(np.ones(2400))["clipped"] == 1


@pytest.mark.parametrize(("tone", "stays"), [(440, True), (3000, True), (10_500, False)])
def test_the_new_rate_keeps_low_sounds_and_drops_what_it_cannot_hold(tone, stays):
    steps = np.arange(2 * worker.RATE) / worker.RATE
    new = worker.for_ears(np.sin(2 * np.pi * tone * steps).astype(np.float32))
    assert len(new) == 2 * worker.EARS
    level = np.sqrt(np.mean(new[1000:-1000] ** 2))
    if stays:
        right = np.sin(2 * np.pi * tone * np.arange(len(new)) / worker.EARS)
        assert np.abs(new - right)[1000:-1000].max() < 0.01
    else:
        assert level < 0.01


def _ticket(tmp_path, lines, sha=None):
    data = "".join(json.dumps(line) + "\n" for line in lines).encode()
    (tmp_path / "orders.jsonl").write_bytes(data)
    with (tmp_path / "kids.csv").open("w", newline="") as file:
        out = csv.writer(file)
        out.writerow(["orders", "sha256"])
        out.writerow(["orders.jsonl", sha or hashlib.sha256(data).hexdigest()])
    return tmp_path / "kids.csv"


def test_the_ticket_names_the_order_file(tmp_path):
    assert worker.orders(_ticket(tmp_path, rows(4)), tmp_path) == rows(4)


@pytest.mark.parametrize(
    ("lines", "sha", "words"),
    [
        (rows(2), "0" * 64, "not the one of the ticket"),
        (rows(1) + rows(1, listener="y"), None, "exactly one listener"),
        (rows(1, version="9"), None, "for worker 9"),
    ],
)
def test_a_wrong_order_stops_before_any_model_is_loaded(tmp_path, lines, sha, words):
    with pytest.raises(SystemExit, match=words):
        worker.orders(_ticket(tmp_path, lines, sha), tmp_path)
