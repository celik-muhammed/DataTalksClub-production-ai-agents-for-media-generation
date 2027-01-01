"""The mark "made by AI": it is there, other programs find it, and it changes no sound and no picture."""

from __future__ import annotations

import io
import shutil
import struct
import subprocess
import wave

import numpy as np
import pytest

from .. import worker
from ..mark import BOX, FILM, VOICE, mark, mark_file, origin, plain

SOUND = worker.wav(np.sin(np.arange(24_000) / 20).astype("float32"))
MP4 = b"".join(struct.pack(">I4s", 8 + len(x), n) + x for n, x in ((b"ftyp", b"isom"), (b"mdat", b"film")))


@pytest.mark.parametrize(("data", "code"), [(SOUND, VOICE), (MP4, FILM)])
def test_it_can_be_read_taken_off_and_put_on_again(data, code):
    marked = mark(data, code, "The voice is made by AI & nobody speaks.")
    assert (origin(data), origin(marked)) == ("", code)
    assert plain(marked) == data == plain(data)
    assert mark(marked, code, "The voice is made by AI & nobody speaks.") == marked
    assert mark(marked, code, "Other words.") == mark(data, code, "Other words.")
    assert b"AI &amp; nobody" in marked


@pytest.mark.parametrize("length", range(1, 5))
def test_a_wav_stays_a_wav(length):
    with wave.open(io.BytesIO(mark(SOUND, VOICE, "x" * length))) as new, wave.open(io.BytesIO(SOUND)) as old:
        assert new.getparams() == old.getparams()
        assert new.readframes(10**6) == old.readframes(10**6)


def test_a_damaged_or_a_strange_file_is_never_changed(tmp_path):
    for data in (b"", b"text", b"\x89PNG....", SOUND[:-5], SOUND + b"more", MP4[:-1], MP4 + b"\0" * 8):
        with pytest.raises(ValueError):
            mark(data, VOICE, "words")
        assert origin(data) == "" and plain(data) == data
    other = MP4 + struct.pack(">I4s", 27, b"uuid") + BOX + b"xmp"
    path = tmp_path / "film.mp4"
    path.write_bytes(other)
    with pytest.raises(ValueError, match="another program"):
        mark_file(path, FILM, "words")
    assert path.read_bytes() == other and list(tmp_path.iterdir()) == [path]


def test_the_same_letters_in_a_wrong_place_are_no_mark():
    text = b"http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
    assert origin(MP4 + struct.pack(">I4s", 8 + len(text), b"free") + text) == ""


def test_a_marked_file_is_not_written_again(tmp_path):
    path = tmp_path / "voice.wav"
    path.write_bytes(SOUND)
    first = mark_file(path, VOICE, "words")
    when = path.stat().st_mtime_ns
    assert mark_file(path, VOICE, "words") == first == path.read_bytes()
    assert path.stat().st_mtime_ns == when


def test_a_real_film_plays_the_same(tmp_path, ffmpeg):
    path = tmp_path / "film.mp4"
    subprocess.run([ffmpeg, "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:duration=1", "-f", "lavfi", "-i",
                    "sine=duration=1", "-movflags", "+faststart", str(path)], check=True)  # fmt: skip

    def content():
        return subprocess.run([ffmpeg, "-loglevel", "error", "-xerror", "-i", str(path), "-f", "md5", "-"],
                              check=True, capture_output=True).stdout  # fmt: skip

    before = content()
    mark_file(path, FILM, "words")
    assert content() == before


@pytest.mark.skipif(not shutil.which("exiftool"), reason="ExifTool is not installed")
def test_exiftool_finds_it(tmp_path):
    for name, data, code in (("a.wav", SOUND, VOICE), ("b.mp4", MP4, FILM)):
        (tmp_path / name).write_bytes(mark(data, code, "Said by AI."))
        told = subprocess.run(["exiftool", "-DigitalSourceType", "-Description", "-Warning", str(tmp_path / name)],
                              check=True, capture_output=True, text=True).stdout  # fmt: skip
        assert code in told and "Said by AI." in told and "Warning" not in told
