"""The films: the voice and the camera stay together, and no plot is ever changed."""

from __future__ import annotations

import doctest
import shutil
import wave
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from .. import film, speech
from ..draw import RECORDS
from ..pictures.posters import POSTERS
from ..records import load

RATE = 24000
TEXTS = {record.id: record.text for record in load(RECORDS) if record.kind == "poster"}


def voice(seconds: list[float], gap: float = 0.35) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """Return a tone for each sentence, with a short pause between words, and the true times."""
    parts, times, now = [np.zeros(int(0.3 * RATE))], [], 0.3
    for length in seconds:
        tone = 0.3 * np.sin(np.arange(int(length * RATE)) * 0.05)
        if length > 1:
            tone[RATE // 2 : RATE // 2 + RATE // 20] = 0  # 0.05 s, inside of a sentence
        parts += [tone, np.zeros(int(gap * RATE))]
        times.append((now, now + length))
        now += length + gap
    return np.concatenate(parts), times


def lines(text: str) -> list[film.Line]:
    """Return the sentences with times of the same length."""
    return [film.Line(part, n, n + 0.9) for n, part in enumerate(film.sentences(text))]


def test_examples_in_the_docs():
    assert doctest.testmod(film).failed == 0


def test_each_sentence_gets_its_own_time():
    said = ["A short one.", "This one is quite a bit longer than the others.", "And the end."]
    sound, times = voice([0.8, 3.0, 0.7])
    assert np.allclose(film.align(said, sound, RATE), times, atol=0.03)


def test_one_sentence_needs_no_pause():
    sound, times = voice([2.0])
    assert np.allclose(film.align(["Only one."], sound, RATE), times, atol=0.03)


def test_a_wrong_recording_is_refused():
    sound, _ = voice([1.0, 1.0])
    with pytest.raises(ValueError, match="only 1 pauses"):
        film.align(["One.", "Two.", "Three."], sound, RATE)


def test_people_read_as_many_sentences_as_they_hear():
    for record in load(RECORDS):
        read, said = film.sentences(record.text), film.sentences(speech.spoken(record.text))
        assert len(read) == len(said), record.id


@pytest.mark.parametrize("name", TEXTS)
def test_the_camera_finds_its_way_over_every_poster(name):
    shots = film.storyboard(POSTERS[name], lines(TEXTS[name]))
    assert shots[0].start == 0
    assert all(a.start < b.start for a, b in pairwise(shots))
    assert shots[-1].view == (0, 0, 1, 1)
    shown = [view for shot in shots for view in shot.wipe]
    assert len(shown) == len(set(shown)) == len(POSTERS[name].plots)
    for shot in shots:
        a, b, c, d = shot.view
        assert 0 <= a < c <= 1 and 0 <= b < d <= 1
        for x0, y0, x1, y1 in (*shot.wipe, *([shot.mark] if shot.mark else [])):
            assert a <= x0 and b <= y0 and x1 <= c and y1 <= d


def test_the_last_picture_is_the_untouched_poster():
    """The proof that a film shows the same plots as the poster."""
    from PIL import Image

    rng = np.random.default_rng(0)
    poster = Image.fromarray(rng.integers(0, 256, (1350, 1080, 3), "uint8"))
    said = lines(TEXTS["ridge"])
    shots = film.storyboard(POSTERS["ridge"], said)
    *_, last = film.frames(poster, shots, said, said[-1].end + 3, "AI voice")
    last = np.frombuffer(last, "uint8").reshape(film.HIGH, film.WIDE, 3)
    high = film.HIGH - film.STRIP
    wide = round(high * 1080 / 1350)
    left = (film.WIDE - wide) // 2
    wanted = poster.resize((wide, high), Image.Resampling.BICUBIC, reducing_gap=2.0)
    assert np.array_equal(last[:high, left : left + wide], np.asarray(wanted))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_a_film_has_picture_voice_and_subtitles(tmp_path: Path):
    from PIL import Image

    text = TEXTS["ridge"]
    sound, _ = voice([0.1 + len(part) / 60 for part in film.sentences(speech.spoken(text))], 0.2)
    with wave.open(str(tmp_path / "voice.wav"), "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", ""))
        file.writeframes((sound * 32767).astype("<i2").tobytes())
    Image.new("RGB", (1080, 1350), "white").save(tmp_path / "poster.png")
    out = tmp_path / "films" / "ridge.mp4"
    said = film.save(
        POSTERS["ridge"], tmp_path / "poster.png", tmp_path / "voice.wav",
        text, speech.spoken(text), out,
    )  # fmt: skip
    assert out.read_bytes()[4:8] == b"ftyp"
    assert out.with_suffix(".vtt").read_text("utf-8").count("-->") == len(said)
    assert sorted(path.name for path in out.parent.iterdir()) == ["ridge.mp4", "ridge.vtt"]
