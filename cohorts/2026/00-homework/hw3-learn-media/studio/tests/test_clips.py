"""The openings: the same steps as the recordings, with a judge that looks."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import time
from itertools import pairwise
from types import SimpleNamespace

import numpy as np
import pytest

from .. import clip_worker, film, films, mark, worker
from ..clips import SCENES, Clips, brief
from ..draw import RECORDS
from ..pictures.posters import POSTERS
from ..policy import LENGTHS, POLICIES, FilmPolicy, length_of, read
from ..records import load
from .conftest import camera

ALL = load(RECORDS)


class Judge:
    """Say PASS, or RETRY for the words in `bad`. It counts how often it was asked."""

    def __init__(self, *bad):
        self.bad, self.asked = bad, 0

    async def run(self, parts, usage):
        self.asked += 1
        usage.input_tokens, usage.output_tokens = 1000, 100
        wrong = any(word in parts[0] for word in self.bad)
        answer = {"verdict": "RETRY", "problems": ["a broken wing"], "fix": "again"}
        good = {"verdict": "PASS", "problems": [], "fix": ""}
        return SimpleNamespace(output=SimpleNamespace(**(answer if wrong else good)))


def studio(cloud, judge, run="films", chosen_by_person=None, **changes):
    policy = read("films", FilmPolicy, **changes)
    chosen = films.pick(ALL, policy.films)
    return Clips(
        cloud.batch(run), chosen, policy, judge, chosen_by_person,
        price=0.8, now=lambda: cloud.t, sleep=cloud.move,
    )  # fmt: skip


def test_every_policy_for_films_is_valid():
    for path in POLICIES.glob("film*.toml"):
        policy = read(path, FilmPolicy)
        assert policy.name == path.stem
        fields = [record.field for record in films.pick(ALL, policy.films)]
        assert len(set(fields)) == len(fields), "each film comes from another field of life"


def test_each_field_of_life_has_a_scene():
    assert set(SCENES) == {record.field for record in ALL}


def test_a_typing_error_in_a_name_is_named():
    with pytest.raises(KeyError, match="explain-a-modell"):
        films.pick(ALL, ["explain-a-modell"])


def test_ten_films_get_their_openings_in_one_job_and_one_for_repairs(cloud):
    judge = Judge("propeller")  # this scene is never good
    made = studio(cloud, judge)
    result = made.run()
    assert result["outcome"] == "1 of 10 films have no good opening: dbscan"
    assert result["completed_clips"] == 10 and result["good_at_once"] == 8
    assert result["good_after_a_repair"] == 1  # it stood still, and the judge never saw it
    assert result["needs_a_person"] == ["dbscan"]
    assert len(result["job_ids"]) == 2
    assert judge.asked == 3 * (9 + 1 + 1 + 2), "three looks for each clip that moves"
    assert made.opening("dbscan") is None and made.opening("k-means") == b"film"
    assert made.other_costs() == pytest.approx(judge.asked * (1000 * 0.15 + 100 * 0.50) / 1e6)


def test_a_person_can_take_a_scene_that_the_judge_refused(cloud):
    studio(cloud, Judge("propeller")).run()
    jobs, judge = len(cloud.jobs), Judge("propeller")
    made = studio(cloud, judge, chosen_by_person={"dbscan": 2})
    made.run()
    assert len(cloud.jobs) == jobs, "no new Job"
    assert made.opening("dbscan") == b"film" and made.final()["dbscan"].attempt == 2
    assert not made.good(made.final()["dbscan"]), "the verdict of the judge stays"
    assert judge.asked == 0, "its old answers are used again"


def test_a_person_cannot_take_what_is_not_there(cloud):
    with pytest.raises(KeyError, match="no film of this run: cars"):
        studio(cloud, Judge(), chosen_by_person={"cars": 1})
    studio(cloud, Judge()).run()
    made = studio(cloud, Judge(), chosen_by_person={"dbscan": 2})
    made.run()
    with pytest.raises(KeyError, match="never made: dbscan=2"):
        made.opening("dbscan")


@pytest.mark.parametrize("text", ["dbscan", "dbscan=", "=2", "dbscan=two"])
def test_an_unclear_choice_is_refused(text):
    assert films.choice("dbscan=2, k-means=1") == {"dbscan": 2, "k-means": 1}
    with pytest.raises(ValueError, match="write it like"):
        films.choice(text)


def test_a_slow_step_tells_how_much_memory_is_free(tmp_path, capsys):
    memory = tmp_path / "meminfo"
    memory.write_text("MemTotal: 33554432 kB\nMemAvailable: 1048576 kB\n")
    assert clip_worker.free_memory(memory) == "1.0 GiB of memory free"
    assert clip_worker.free_memory(tmp_path / "no") == "free memory unknown"
    with pytest.raises(ValueError), clip_worker.told("load", every=0.01):
        time.sleep(0.05)
        raise ValueError
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("load: start") and lines[-1].startswith("load: end after")
    assert any(line.startswith("load: since") for line in lines)


def test_a_second_run_orders_and_asks_nothing(cloud):
    studio(cloud, Judge()).run()
    jobs, judge = len(cloud.jobs), Judge()
    assert studio(cloud, judge).run()["outcome"] == "every film has an opening"
    again = studio(cloud, judge, run="another").run()
    assert len(cloud.jobs) == jobs and again["reused_from_earlier_runs"] == 10


def test_bad_scenes_stop_the_run_before_the_repairs(cloud):
    result = studio(cloud, Judge("Must show")).run()
    assert result["outcome"].startswith("stopped by the limit of quality")
    assert len(result["job_ids"]) == 1


def test_the_judge_gets_the_form_of_the_course():
    text = brief("a red car")
    assert "Must show: a red car." in text and "Must not show:" in text


def test_the_worker_measures_light_and_movement(tmp_path):
    row = {"prompt": "a car", "seed": 1, "fps": 24}
    files, known = clip_worker.filming(camera, lambda *_: b"film")(row)
    assert set(files) == {"clip.mp4", "moments.png"}
    assert known["light"] == 0.45 and known["movement"] == pytest.approx(0.1)
    with pytest.raises(ValueError, match="no numbers"):
        clip_worker.measure(np.full((3, 4, 4, 3), np.nan), 24)


def test_the_worker_runs_without_the_package(tmp_path):
    """In a Job the two files lie alone in one folder."""
    for file in ("worker.py", "clip_worker.py"):
        shutil.copyfile(worker.__file__.replace("worker.py", file), tmp_path / file)
    import sys

    done = subprocess.run(
        [sys.executable, "-c", "import clip_worker; print(clip_worker.worker.VERSION)"],
        cwd=tmp_path, capture_output=True, text=True, check=True,
    )  # fmt: skip
    assert done.stdout.strip() == worker.VERSION


@pytest.mark.parametrize("frames", [120, 4])
def test_a_wrong_number_of_pictures_is_refused(frames):
    with pytest.raises(ValueError, match=r"frames"):
        read("films", FilmPolicy, video={"frames": frames})


def test_an_upright_film_needs_an_upright_scene():
    wide = {"width": 832, "height": 480}
    with pytest.raises(ValueError, match="tall film needs a tall scene, not 832 x 480"):
        read("films", FilmPolicy, video=wide)
    assert read("films", FilmPolicy, video=wide, shape="wide").video.width == 832


def silence(seconds: float) -> dict[str, bytes]:
    """Return a recording for a film of this length. The film is one second longer."""
    return {"ridge": worker.wav(np.zeros(round(worker.RATE * (seconds - 1)), dtype="float32"))}


@pytest.mark.parametrize(("seconds", "length"), [(16, "medium"), (34, "medium"), (5.6, "bumper")])
def test_a_film_fits_to_its_length(seconds, length):
    policy = read("films", FilmPolicy, length=length)
    assert films.fits(silence(seconds), policy) == {"ridge": seconds}


@pytest.mark.parametrize("seconds", [15, 35])
def test_a_wrong_length_is_refused_before_a_gpu_is_ordered(seconds):
    with pytest.raises(ValueError, match=rf"not medium \(16 to 34 s\): ridge \({seconds}.0 s\)"):
        films.fits(silence(seconds), read("films", FilmPolicy))


def test_the_recommended_film_orders_nothing():
    policy = read("film", FilmPolicy)
    assert (policy.seeds, policy.shape, policy.length) == ((), "tall", "medium")


def test_the_five_lengths_leave_no_gap():
    ends = list(LENGTHS.values())
    assert all(a[1] + 1 == b[0] for a, b in pairwise(ends))
    assert [length_of(s) for s in (5, 6.4, 6.6, 34.4, 180)] == [
        "bumper", "bumper", "short", "medium", "extended",
    ]  # fmt: skip
    with pytest.raises(ValueError, match="between 5 and 180"):
        length_of(4)


def test_no_film_without_a_recording(cloud):
    chosen = films.pick(ALL, ["ridge"])
    with pytest.raises(LookupError, match="notebook 07.1"):
        films.voices(cloud.batch(), chosen, read("course"))
    with pytest.raises(LookupError, match="notebook 07.1"):
        films.voices(cloud.batch(), chosen, read("course"), every=False)
    assert not cloud.jobs


def test_the_whole_way_gives_films_with_an_opening(cloud, tmp_path, monkeypatch, ffmpeg):
    from PIL import Image

    clip = tmp_path / "clip.mp4"
    subprocess.run(
        [ffmpeg, "-loglevel", "error", "-f", "lavfi", "-i", "color=red:size=832x480:rate=24:duration=1",
         "-pix_fmt", "yuv420p", str(clip)], check=True,
    )  # fmt: skip
    cloud.clip = clip.read_bytes()
    names = ("dbscan", "ridge")
    made = studio(cloud, Judge("propeller"), films=names)
    result = made.run()
    (tmp_path / "posters").mkdir()
    for name in names:
        Image.new("RGB", (1080, 1350), "white").save(tmp_path / "posters" / f"{name}.png")
    sound = worker.wav(np.zeros(worker.RATE, dtype="float32"))
    monkeypatch.setattr(
        film, "align", lambda said, *_: [(n / 10, n / 10 + 0.1) for n in range(len(said))]
    )
    records = films.pick(ALL, names)
    sounds = dict.fromkeys(names, sound)
    monkeypatch.setattr(films, "length_of", lambda _: "bumper")  # 1 s is too short for a name
    lines = films.build(records, sounds, tmp_path, tmp_path / "out", clips=made)
    assert [line["opening"] for line in lines] == ["no", "yes"]
    assert [line["chosen_by"] for line in lines] == ["", "judge"]
    with (tmp_path / "out" / "films.csv").open() as file:
        assert [row["tries"] for row in csv.DictReader(file)] == ["3", "2"]
    folder = films.keep(tmp_path / "out", tmp_path / "proof", made)
    assert json.loads((folder / "summary.json").read_text()) == result
    assert {"scenes.jpg", "films.csv", "policy.json"} <= {path.name for path in folder.iterdir()}
    for path, sound in (
        (tmp_path / "out" / "films" / "ridge.mp4", b"aac"),
        (folder / "example.mp4", b"mp3"),
    ):
        told = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True
        ).stderr
        assert b"Audio: " + sound in told  # VS Code plays no AAC
        assert mark.origin(path.read_bytes()) == mark.FILM
    assert b"first scene are made by AI" in (tmp_path / "out" / "films" / "ridge.mp4").read_bytes()
    assert b"first scene" not in (tmp_path / "out" / "films" / "dbscan.mp4").read_bytes()
    first = next(film.scene(tmp_path / "out" / "films" / "ridge.mp4", film.SHAPES["tall"]))
    red, green, _ = np.frombuffer(first, "uint8").reshape(-1, 1080, 3)[400, 30]
    assert red > 200 and green < 60


FILM_FILE = b"\0\0\0\x0cftypisom" + b"\0\0\0\x0cmdatfilm"


def test_a_video_is_made_only_once(tmp_path, monkeypatch):
    made, bad = [], set()

    def save(record, picture, voice, spoken, out, *_):
        if record.id in bad:
            raise ValueError("2 sentences, but only 0 pauses")
        made.append(record.id)
        out.write_bytes(FILM_FILE)
        out.with_suffix(".vtt").write_text("WEBVTT")

    monkeypatch.setattr(film, "save", save)
    records = films.select(ALL, "ridge, ridge-2")
    for record in records:
        path = tmp_path / f"{record.kind}s" / f"{record.id}.png"
        path.parent.mkdir()
        path.write_bytes(b"picture")
    sounds = {record.id: silence(20)["ridge"] for record in records}

    def build(shape="tall"):
        made.clear()
        films.build(records, sounds, tmp_path, tmp_path / "out", shape)
        return sorted(made)

    assert build() == ["ridge", "ridge-2"]
    assert build() == []
    film_file = tmp_path / "out" / "films" / "ridge.mp4"
    assert mark.plain(film_file.read_bytes()) == FILM_FILE
    film_file.write_bytes(FILM_FILE)  # a film from before the mark gets it, and is not made again
    assert build() == [] and mark.origin(film_file.read_bytes()) == mark.FILM
    with (tmp_path / "out" / "films.csv").open() as file:
        line = next(csv.DictReader(file))
    assert line["ai_mark"] == mark.FILM
    assert line["sha256"] == hashlib.sha256(film_file.read_bytes()).hexdigest()
    (tmp_path / "plots" / "ridge-2.png").write_bytes(b"another picture")
    assert build() == ["ridge-2"]
    (tmp_path / "out" / "films" / "ridge.mp4").unlink()
    assert build() == ["ridge"]
    assert build("wide") == ["ridge", "ridge-2"]
    bad.add("ridge")
    assert build() == ["ridge-2"]  # one bad recording does not stop the others
    assert "ridge-2" in (tmp_path / "out" / "films.csv").read_text()
    assert "ridge.mp4" not in (tmp_path / "out" / "films.csv").read_text()
    bad.add("ridge-2")
    with pytest.raises(ValueError, match="no film could be made"):
        build("wide")


def test_which_videos_are_wanted():
    assert [record.id for record in films.select(ALL)] == [films.FIRST]
    assert [record.id for record in films.select(ALL, "ridge-2, ridge,ridge")] == [
        "ridge-2",
        "ridge",
    ]
    assert len(films.select(ALL, "all")) == 200
    with pytest.raises(KeyError, match="no pictures with these names: car"):
        films.select(ALL, "car")


def test_all_films_are_posters():
    assert set(read("films", FilmPolicy).films) <= set(POSTERS)
