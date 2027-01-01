"""Speak each text, listen to it, and save both. This file runs inside the image of the course.

For each line of the order file::

    Kokoro speaks -> measure the sound -> Whisper writes down what it hears -> save

Notes
-----
For users: nobody starts this by hand. `run.py` sends it with each Job. It also runs on a computer
without a GPU, only slower.

For developers: the file ``result.json`` is written last. So a folder that has one is complete, and
a Job that was stopped at any moment can go on. A folder that is complete is never touched again.
It must stay one single file without imports from the package, because a Job gets only this file.
Nebius sends at most 64 KiB in one file, and 200 texts are more. So the Job gets a small ticket, and
the ticket names the order file in the bucket together with its fingerprint.

Listening happens in the same Job, because the start of a GPU costs more than the work itself.

See Also
--------
plan.py : Plans the recordings. `VERSION` is a part of each name there.
run.py : Writes the order file and the ticket.
checks.py : Reads ``result.json``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import time
import wave
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

VERSION = "1"  # a new way of making the sound needs a new number, then nothing old is reused
RATE = 24_000  # Kokoro speaks with this rate
EARS = 16_000  # Whisper listens with this one
WAIT_S = 600  # a paused Job ends by itself after this time
ERRORS_IN_A_ROW = 3

Row = Mapping[str, Any]
Work = Callable[[Row], "tuple[dict[str, bytes], dict[str, Any]]"]  # its files, and what is known


def measure(sound: np.ndarray) -> dict[str, float]:
    """Return length, loudness (root mean square) and the share of samples at the limit."""
    if sound.ndim != 1 or not len(sound):
        raise ValueError("the sound has to be one channel with at least one sample")
    if not np.isfinite(sound).all():
        raise ValueError("the sound has values that are no numbers")
    return {
        "seconds": round(len(sound) / RATE, 3),
        "level": round(float(np.sqrt(np.mean(np.square(sound, dtype=np.float64)))), 5),
        "clipped": round(float(np.mean(np.abs(sound) >= 0.999)), 6),
    }


def wav(sound: np.ndarray) -> bytes:
    """Return the sound as a WAV file with one channel and 16 bits."""
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    return out.getvalue()


def for_ears(sound: np.ndarray) -> np.ndarray:
    """Change the rate from 24,000 to 16,000 samples per second.

    Two new samples for each old one, then a low-pass filter, then every third sample. Without the
    filter, sounds above 8,000 Hz would come back as wrong low ones.
    """
    half = 60
    steps = np.arange(-half, half + 1)
    low_pass = np.sinc(steps / 3) * np.hamming(2 * half + 1)
    low_pass *= 2 / low_pass.sum()  # every second sample is zero, so the filter has to double
    double = np.zeros(2 * len(sound), dtype=np.float32)
    double[::2] = sound
    return np.convolve(double, low_pass, mode="same")[::3].astype(np.float32)


def revision(model: str, file: str = "config.json") -> str:
    """Return the exact version of a downloaded model, so that others can repeat this."""
    from huggingface_hub import try_to_load_from_cache

    path = try_to_load_from_cache(model, file)
    return Path(path).parent.name if isinstance(path, str) else "unknown"


class Voice:
    """Kokoro, loaded once. British voices need British sounds, so each accent has its own reader."""

    def __init__(self, model: str) -> None:
        from kokoro import KPipeline

        self._make, self.model = KPipeline, model
        self._accents = {"a": KPipeline(lang_code="a", repo_id=model)}
        self.revision = revision(model)

    def __call__(self, row: Row) -> tuple[np.ndarray, str]:
        """Return the sound, and the signs for the sounds that the model was asked to say."""
        accent = row["voice"][0]
        if accent not in self._accents:
            shared = self._accents["a"].model
            self._accents[accent] = self._make(accent, repo_id=self.model, model=shared)
        speak = self._accents[accent]
        parts = list(speak(row["text"], voice=row["voice"], speed=row["speed"]))
        if not parts or any(part.audio is None for part in parts):
            raise RuntimeError("the voice returned no sound")
        sound = np.concatenate([np.asarray(part.audio, dtype=np.float32) for part in parts])
        return sound, " ".join(part.phonemes for part in parts)


class Ears:
    """Whisper, loaded once. It never sees the text that was ordered."""

    def __init__(self, model: str) -> None:
        import torch
        from transformers import pipeline

        gpu = torch.cuda.is_available()
        self._listen = pipeline(
            "automatic-speech-recognition",
            model=model,
            device="cuda" if gpu else "cpu",
            dtype=torch.float16 if gpu else torch.float32,
        )
        # The models for English only refuse to be told the language.
        self._how = {} if model.endswith(".en") else {"language": "en", "task": "transcribe"}
        self.revision = revision(model)

    def __call__(self, sound: np.ndarray) -> str:
        """Return what was heard. Time stamps are needed for more than 30 seconds of sound."""
        heard = self._listen(
            {"raw": for_ears(sound), "sampling_rate": EARS},
            return_timestamps=True,
            generate_kwargs=self._how,
        )
        return " ".join(heard["text"].split())


def done(folder: Path) -> bool:
    """Say whether this recording is complete."""
    try:
        return json.loads((folder / "result.json").read_text("utf-8"))["key"] == folder.name
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()  # noqa: UP017 - also for an older Python


def recording(
    speak: Callable[[Row], tuple[np.ndarray, str]], listen: Callable[[np.ndarray], str] | None
) -> Work:
    """Return the work of this file: speak one text, listen to it, and measure.

    Parameters
    ----------
    speak, listen : callable
        The two models. `listen` may be None.
    """

    def work(row: Row) -> tuple[dict[str, bytes], dict[str, Any]]:
        start = time.perf_counter()
        sound, sounds = speak(row)
        middle = time.perf_counter()
        heard = listen(sound) if listen else None
        end = time.perf_counter()
        data = wav(sound)
        return {"voice.wav": data}, {
            **measure(sound),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "sounds": sounds,
            "heard": heard,
            "speak_s": round(middle - start, 3),
            "listen_s": round(end - middle, 3),
            "voice_revision": getattr(speak, "revision", "unknown"),
            "ears_revision": getattr(listen, "revision", "unknown") if listen else "",
        }

    return work


def make(
    rows: Iterable[Row],
    store: Path,
    job: str,
    work: Work,
    *,
    pause_after: int = 0,
    wait: Callable[[float], None] = time.sleep,
) -> dict[str, int]:
    """Make every piece that is not complete yet. Also `clip_worker.py` uses this loop.

    Parameters
    ----------
    rows : iterable of mapping
        The order file.
    store : Path
        One folder for each piece, with its key as the name.
    job : str
        Saved in each result. It proves who made it.
    work : callable
        Gets one row, and returns the files and what is known about them.
    pause_after : int, optional
        Wait after so many new pieces, for the planned interruption. 0: never.
    wait : callable, optional
        Replaced in the tests.

    Returns
    -------
    dict
        How many were made, skipped and failed.

    Raises
    ------
    RuntimeError
        After three errors in a row. Then something is wrong with the Job and not with a text.
    """
    count, in_a_row = {"made": 0, "skipped": 0, "failed": 0}, 0
    for row in rows:
        folder = store / row["key"]
        if done(folder):
            count["skipped"] += 1
            continue
        folder.mkdir(parents=True, exist_ok=True)
        try:
            files, known = work(row)
            result = {"key": row["key"], "job": job, "made_at": _now(), **known}
        except Exception as error:  # noqa: BLE001 - one bad text must not stop the others
            count["failed"] += 1
            in_a_row += 1
            problem = {"key": row["key"], "job": job, "at": _now(), "error": repr(error)[:500]}
            (folder / "error.json").write_text(json.dumps(problem), "utf-8")
            print(f"FAILED {row['key']}: {error!r}", flush=True)
            if in_a_row == ERRORS_IN_A_ROW:
                raise RuntimeError(
                    f"{in_a_row} errors in a row, the last one: {error!r}"
                ) from error
            continue
        in_a_row = 0
        for name, data in files.items():
            (folder / name).write_bytes(data)
        (folder / "result.json").write_text(json.dumps(result, ensure_ascii=False), "utf-8")  # last
        count["made"] += 1
        print(f"Saved {count['made']}: {row['key']}  {result['seconds']} s", flush=True)
        if count["made"] == pause_after:
            print("Paused. The plan is that this Job is cancelled now.", flush=True)
            wait(WAIT_S)
            return count
    return count


def orders(
    ticket: Path,
    bucket: Path,
    same: Iterable[str] = ("model", "listener", "version"),
    version: str = VERSION,
) -> list[Row]:
    """Read the order file that the ticket names, and check that it is the right one.

    All rows need the same value in the columns `same`, because the models are loaded only once.
    """
    with ticket.open(newline="", encoding="utf-8") as file:
        (named,) = csv.DictReader(file)
    data = (bucket / named["orders"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != named["sha256"]:
        raise SystemExit("The order file is not the one of the ticket")
    rows = [json.loads(line) for line in data.decode("utf-8").splitlines()]
    for column in same:
        if len({row[column] for row in rows}) != 1:
            raise SystemExit(f"One Job needs exactly one {column}")
    if rows[0]["version"] != version:
        raise SystemExit(f"The order is for worker {rows[0]['version']}, this is {version}")
    return rows


def arguments() -> argparse.Namespace:
    """Read the command of a Job."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ticket", type=Path, help="a CSV file with the path of the order file")
    parser.add_argument("--bucket", type=Path, default=Path("/data"))
    parser.add_argument("--store", required=True, help="the folder of all recordings")
    parser.add_argument("--out", required=True, help="the folder of this Job")
    parser.add_argument("--job", required=True)
    parser.add_argument("--pause-after", type=int, default=0)
    return parser.parse_args()


def serve(args: argparse.Namespace, rows: list[Row], load: Callable[[], Work]) -> None:
    """Load the models once, make everything, and say when it started and ended."""
    store, out = args.bucket / args.store, args.bucket / args.out
    started, clock = _now(), time.perf_counter()
    work = load()
    job = {"job": args.job, "started_at": started, "load_s": round(time.perf_counter() - clock, 2)}
    out.mkdir(parents=True, exist_ok=True)
    (out / "job.json").write_text(json.dumps(job), "utf-8")  # also if the Job is stopped
    count = make(rows, store, args.job, work, pause_after=args.pause_after)
    job |= {"finished_at": _now(), **count}
    (out / "job.json").write_text(json.dumps(job), "utf-8")
    print(job, flush=True)


def main() -> None:
    """Speak every text of the order file."""
    args = arguments()
    rows = orders(args.ticket, args.bucket)
    listener = rows[0]["listener"]
    serve(
        args, rows, lambda: recording(Voice(rows[0]["model"]), Ears(listener) if listener else None)
    )


if __name__ == "__main__":
    main()
