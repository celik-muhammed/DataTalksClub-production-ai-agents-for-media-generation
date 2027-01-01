"""An imitated cloud for the tests. Its Jobs run the real worker with imitated models."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import zlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[2]
COURSE = HERE.parents[3] / "03-batch-media-generation-at-scale" / "code"
sys.path[:0] = [str(HERE), str(HERE.with_name("hw3")), str(COURSE)]

import batch_jobs  # noqa: E402
import spot_resume  # noqa: E402
from studio import clip_worker, film, worker  # noqa: E402
from studio.records import Record  # noqa: E402

START_S, TEXT_S = 390, 2


@pytest.fixture
def ffmpeg():
    """Return the same ``ffmpeg`` that the films use: of the system, or of the package imageio-ffmpeg."""
    try:
        return film._program()
    except RuntimeError as error:
        pytest.skip(str(error))


def speak(row):
    """Return a hum that is as long as real speech, and no words."""
    seconds = len(row["text"].split()) / 2.5 / row["speed"]
    steps = np.arange(int(seconds * worker.RATE)) / worker.RATE
    return 0.3 * np.sin(2 * np.pi * (200 + zlib.crc32(row["voice"].encode()) % 90) * steps), "hm"


def camera(row):
    """Return two grey pictures of a tiny film. One scene stands still at its first try."""
    still = "microscope" in row["prompt"] and row["seed"] == 1
    return np.stack([np.full((4, 8, 3), value) for value in (0.4, 0.4 if still else 0.5)])


class Cloud:
    """Jobs, a bucket and a clock. Looking at a Job takes 3 seconds of its time."""

    def __init__(self, folder):
        self.t, self.folder = datetime(2027, 1, 1, tzinfo=UTC), folder
        self.jobs, self.files, self.cancelled = {}, {}, []
        self.lose = {}  # label -> recordings before Nebius takes the GPU back
        self.crash = {}  # label -> the log of a program that fails after the start
        self.reclaim = set()  # labels of Jobs that lose their machine after the start
        self.hears = lambda row: row["text"]  # the answer of the imitated listener
        self.clip = None  # a real film file, if a test needs one

    # the bucket
    def put_object(self, Key, Body, **_):
        self.files[Key] = (bytes(Body), self.t)

    def get_object(self, Key, **_):
        return {"Body": io.BytesIO(self.files[Key][0]), "LastModified": self.files[Key][1]}

    def get_paginator(self, _):
        return self

    def paginate(self, Prefix, **_):
        names = sorted(name for name in self.files if name.startswith(Prefix))
        found = [{"Key": name, "LastModified": self.files[name][1]} for name in names]
        # Real pages hold 1000 names.
        return [{"Contents": found[n : n + 1000]} for n in range(0, len(found), 1000)] or [{}]

    # the Jobs
    def start(self, run, label, command, ticket):
        job = f"job-{run}-{label}"
        if job not in self.jobs:
            words = command.split()
            option = {k: v for k, v in zip(words, words[1:], strict=False) if k.startswith("--")}
            data = self.files[ticket["orders"]][0]
            assert hashlib.sha256(data).hexdigest() == ticket["sha256"]
            rows = [json.loads(line) for line in data.decode().splitlines()]
            self.jobs[job] = {
                "label": label,
                "rows": rows,
                "option": option,
                "made": 0,
                "id": job,
                "done": [],
            }
            self.jobs[job] |= {"created": self.t, "state": "RUNNING", "finished": None}
        return job

    def _work(self, job, until):
        """Run the real worker in a folder that holds what the bucket holds."""
        option, rows = job["option"], job["rows"][job["made"] : until]
        store = option["--store"]
        disk = self.folder / "disk"
        for row in rows:
            for name in ("result.json", "voice.wav", "clip.mp4", "moments.png"):
                if old := self.files.get(f"{store}/{row['key']}/{name}"):
                    path = disk / store / row["key"] / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(old[0])
        for row in rows:
            known = f"{store}/{row['key']}/result.json" in self.files
            ears = (lambda _, row=row: self.hears(row)) if row.get("listener") else None
            work = worker.recording(speak, ears)
            if "prompt" in row:
                work = clip_worker.filming(camera, lambda film, fps: self.clip or b"film")
            worker.make([row], disk / store, option["--job"], work, wait=lambda _: None)
            if not known:
                job["done"].append(row["key"])
                for file in (disk / store / row["key"]).iterdir():
                    data = file.read_bytes()
                    if file.name == "result.json":
                        data = json.dumps(
                            json.loads(data) | {"made_at": self.t.isoformat()}
                        ).encode()
                    self.put_object(f"{store}/{row['key']}/{file.name}", data)
        job["made"] = until

    def move(self, seconds):
        self.t += timedelta(seconds=seconds)
        for job in self.jobs.values():
            if job["state"] != "RUNNING":
                continue
            if job["label"] in self.crash:
                if (self.t - job["created"]).total_seconds() > START_S:
                    job |= {"state": "FAILED", "finished": self.t, "started": self.t}
                    job["reason"] = "ContainerFailed"
                continue
            if job["label"] in self.reclaim:  # as on 1 January 2027: a start, a reason and no end
                if (self.t - job["created"]).total_seconds() > START_S:
                    job |= {"state": "FAILED", "started": self.t, "reason": "Preempted"}
                continue
            pause = int(job["option"]["--pause-after"]) or None
            lost = self.lose.get(job["label"])
            last = min(x for x in (len(job["rows"]), pause, lost) if x is not None)
            ready = int(((self.t - job["created"]).total_seconds() - START_S) // TEXT_S)
            if (until := max(0, min(ready, last))) > job["made"]:
                self._work(job, until)
            if job["made"] == lost:
                job["state"] = "FAILED"  # and no end time, as in the course's recording
            elif job["made"] == len(job["rows"]):
                job["state"], job["finished"] = "COMPLETED", self.t

    def cli(self, *args):
        if args[:3] == ("ai", "job", "cancel"):
            job = self.jobs[args[3]]
            job["state"], job["finished"] = "CANCELLED", self.t
            self.cancelled.append(job["label"])
            return "{}"
        if args[:3] == ("ai", "job", "operation"):
            return "{}"
        if args[:3] == ("ai", "job", "logs"):
            return self.crash[self.jobs[args[3]]["label"]]
        assert args[:3] == ("ai", "job", "get"), args
        self.move(3)
        job = self.jobs[args[3]]
        status = {"state": job["state"]}
        if job["finished"]:
            status["finished_at"] = job["finished"].isoformat()
        if "started" in job:
            status["started_at"] = job["started"].isoformat()
        if "reason" in job:
            status["state_details"] = {"code": job["reason"], "message": "stopped by the platform"}
        meta = {"id": args[3], "created_at": job["created"].isoformat()}
        return json.dumps({"metadata": meta, "status": status})

    def batch(self, run="hw3-test"):
        return Batch(self, run)


class Batch:
    """The part of the course's SpotBatch that the run uses."""

    bucket = "b"

    def __init__(self, cloud, run):
        self.cloud, self.s3, self.run_id, self.prefix = cloud, cloud, run, f"runs/{run}"
        self.folder = cloud.folder / run
        self.folder.mkdir(exist_ok=True)

    def submit(self, label, children, *, worker_command, extra_files):
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=list(children[0]))
        writer.writeheader()
        writer.writerows(children)
        assert len(out.getvalue()) < 65536, "Nebius refuses files above 64 KiB"
        assert all(local.stat().st_size < 65536 for local, _ in extra_files)
        return self.cloud.start(self.run_id, label, worker_command, children[0])


@pytest.fixture
def cloud(tmp_path, monkeypatch):
    made = Cloud(tmp_path)
    for module in (batch_jobs, spot_resume):
        monkeypatch.setattr(module, "cli", made.cli)
        monkeypatch.setattr(module.time, "sleep", made.move)
    return made


def record(n, text=None, field="weather"):
    return Record(
        id=f"topic-{n}", kind="plot", topic=f"Topic {n % 5}", title=f"Plot {n}", question="Why?",
        field=field, data="1461 days of Seattle", page="auto_examples/a/plot_a.html",
        text=text or f"Number {n}: {n + 3}% of 1,461 days were right.",
    )  # fmt: skip


@pytest.fixture
def records():
    return [record(n) for n in range(30)]
