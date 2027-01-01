"""Hand a finished run over as a data set that others can load, check and cite.

::

    data-set/
      README.md        what it is, where it comes from, what it cannot show
      metadata.csv     one line for each recording, also for the ones that failed
      audio/*.wav      the sound, if it was asked for
      labels.csv       a few recordings, drawn by chance, for a person who listens
      checksums.txt    sha256 of every file: ``sha256sum -c checksums.txt``

Notes
-----
For users: the folder has the form "AudioFolder" of Hugging Face, so
``datasets.load_dataset("audiofolder", data_dir="data-set")`` reads it. Keep the failures in it: a
data set that shows only good recordings cannot answer how often a voice is wrong.

For developers: the files are written into a new folder, and this folder gets its name last. So a
folder with this name is complete. Nothing here decides about a recording again.

See Also
--------
run.py : Makes the recordings and the verdicts.
study.py : Answers the research question from ``metadata.csv``.
"""

from __future__ import annotations

import csv
import hashlib
import random
import shutil
from collections import Counter
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .mark import VOICE, mark, origin
from .plan import VOICE_MODEL

if TYPE_CHECKING:
    from .run import Studio

__all__ = ["COLUMNS", "people", "release", "rows"]

COLUMNS = {
    "file_name": "the sound file, empty if there is none",
    "slot": "the name of the order: record, voice and way of writing",
    "attempt": "1 is the first try, more are repairs",
    "counts": "yes: this try is the result of its slot",
    "record": "the picture that the text explains",
    "topic": "the method of scikit-learn",
    "field": "the field of life of the data",
    "question": "the question that the picture answers",
    "voice": "the voice of Kokoro; a is American, b is British, f is female, m is male",
    "writing": "figures: the voice got 91%; words: it got ninety-one percent",
    "speed": "1 is normal",
    "text": "exactly what the voice got",
    "sounds": "the signs for the sounds that the voice was asked to say",
    "heard": "what the listener wrote down, it never saw the text",
    "numbers": "the numbers of the text, each one in words",
    "numbers_right": "for each number: 1 was heard, 0 was not",
    "numbers_extra": "numbers that were heard but are not in the text",
    "word_errors": "wrong, lost and added words for each word of the text",
    "verdict": "PASS, RETRY, UNCHECKED (nobody listened) or MISSING (no recording)",
    "problems": "why it is not good",
    "seconds": "length of the sound",
    "level": "loudness, root mean square",
    "speak_s": "seconds that the GPU needed to speak",
    "listen_s": "seconds that the GPU needed to listen",
    "voice_model": "the speech model and its exact version",
    "listener": "the listening model and its exact version",
    "data": "the real data behind the picture",
    "page": "the official example of scikit-learn for this method",
    "sha256": "fingerprint of the sound as the Job made it, without the mark (`studio.mark.plain`)",
    "ai_mark": "what the finished file says about its origin, in the words of the IPTC",
}
SAYS = f"This voice is made by AI ({VOICE_MODEL}). No person speaks here."
_LABELS = ("file_name", "every_number_right", "words_clear", "note")


def rows(studio: Studio) -> list[dict[str, Any]]:
    """Return one line for each try of a finished run, in the order of the plan."""
    records = {record.id: record for record in studio.records}
    final = {id(take) for take in studio.final().values()}
    lines = []
    for take in studio.takes:
        record, piece = records[take.record], take.piece
        found, result = studio.verdict(take), studio.results.get(piece.key)
        words = found.words if found else None
        line: dict[str, Any] = dict.fromkeys(COLUMNS, "")
        line |= {name: getattr(record, name) for name in ("topic", "field", "question", "data")}
        line |= {
            "slot": take.slot,
            "attempt": take.attempt,
            "counts": "yes" if id(take) in final else "no",
            "record": record.id,
            "page": record.page,
            "voice": piece.voice,
            "writing": take.writing,
            "speed": piece.speed,
            "text": piece.text,
            "verdict": found.verdict if found else "MISSING",
            "problems": "; ".join(found.problems) if found else "no recording",
        }
        if result:
            line |= {name: getattr(result, name) for name in
                     ("sounds", "heard", "seconds", "level", "speak_s", "listen_s", "sha256")}  # fmt: skip
            line["file_name"] = f"audio/{take.slot}.{take.attempt}.wav"
            line["voice_model"] = f"{piece.model}@{result.voice_revision}"
            line["listener"] = f"{piece.listener}@{result.ears_revision}" if piece.listener else ""
        if words:
            line |= {
                "numbers": "|".join(words.expected),
                "numbers_right": "".join(str(int(ok)) for ok in words.right),
                "numbers_extra": "|".join(words.extra),
                "word_errors": round(words.word_errors, 4),
            }
        lines.append(line)
    return lines


def people(lines: Sequence[Mapping[str, Any]], count: int, seed: int) -> list[dict[str, str]]:
    """Draw recordings by chance for a person, half of them from the ones that failed.

    The list says nothing about the verdict, so it cannot lead the person. Failed recordings are
    rare, and without the second half the person would hear nearly only good ones.
    """
    chance = random.Random(seed)
    with_sound = [line for line in lines if line["file_name"]]
    bad = [line for line in with_sound if line["verdict"] == "RETRY"]
    good = [line for line in with_sound if line["verdict"] != "RETRY"]
    some_bad = chance.sample(bad, min(len(bad), count // 2))
    some_good = chance.sample(good, min(len(good), count - len(some_bad)))
    drawn = some_bad + some_good
    chance.shuffle(drawn)
    return [dict.fromkeys(_LABELS, "") | {"file_name": line["file_name"]} for line in drawn]


def _write_csv(path: Path, columns: Sequence[str], lines: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        out = csv.DictWriter(file, fieldnames=columns)
        out.writeheader()
        out.writerows(lines)


def _card(studio: Studio, lines: Sequence[Mapping[str, Any]], result: Mapping[str, Any]) -> str:
    """Write the README. Every number in it comes from the lines or from the summary."""
    policy = studio.policy
    verdicts = Counter(line["verdict"] for line in lines)
    fields = Counter({r.id: r.field for r in studio.records if r.id in
                      {line["record"] for line in lines}}.values())  # fmt: skip
    data = sorted({line["data"] for line in lines})
    models = sorted({line[c] for line in lines for c in ("voice_model", "listener") if line[c]})

    earlier = result.get("reused_from_earlier_runs", 0)
    reused = (
        f" {earlier} recordings come from earlier runs, which paid for them." if earlier else ""
    )

    def table(head: tuple[str, str], body: Mapping[str, Any]) -> str:
        return "\n".join([f"| {head[0]} | {head[1]} |", "|---|---|"]
                         + [f"| {k} | {v} |" for k, v in body.items()])  # fmt: skip

    return f"""---
license: mit
language: en
task_categories: [text-to-speech, automatic-speech-recognition]
size_categories: [{"n<1K" if len(lines) < 1000 else "1K<n<10K"}]
tags: [numbers, synthetic-speech, scikit-learn]
---
# Spoken numbers from real data plots

{len(lines)} recordings by an AI voice. Each text explains one picture about machine learning, and its
numbers are calculated by scikit-learn from real data. A second model wrote down what it heard.

**This is synthetic speech. No person speaks here.** Each sound file says so too, in a form that programs can
read (XMP, [`trainedAlgorithmicMedia`](https://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia)). The mark has no signature.

{table(("Verdict", "Recordings"), dict(verdicts.most_common()))}

{table(("Field of life", "Texts"), dict(fields.most_common()))}

## How it was made

- Run `{studio.batch.run_id}` with the rules `{policy.name}` (fingerprint `{policy.fingerprint()}`).
  {policy.why}
- Estimated cost ${result["total_cost_usd"]:.2f} on {studio.policy.jobs.platform}, Spot.{reused}
- Models: {"; ".join(f"`{m}`" for m in models) or "none, there is no recording"}.

## What it cannot show

- The listener makes mistakes too. A `RETRY` says that voice and listener together lost a number. Who
  of them did it, only a person can hear. `labels.csv` has recordings for this, drawn by chance with
  seed {policy.seed}. At most half of them come from the failed ones, so **do not** read an error rate
  for the whole set from it without weighting.
- Texts of the same topic are alike. Count topics and not recordings when you calculate an interval.
- One speech model and English only. The fields of life are not equal in size, see the table.

## Columns of `metadata.csv`

{table(("Column", "Meaning"), COLUMNS)}

## Where the data come from

{chr(10).join(f"- {name}" for name in data)}

The first ones are from `sklearn.datasets`, the cars, jobs, stocks, airports, harvests and the weather
from `vega_datasets`. Each line of `metadata.csv` names its data and the official example.

## Check it and cite it

`sha256sum -c checksums.txt` proves that no file has changed. Please cite this data set together with
scikit-learn (Pedregosa et al., JMLR 12, 2011) and the speech model Kokoro-82M (Apache 2.0).
"""


def release(
    studio: Studio, result: Mapping[str, Any], folder: Path, *, sound: bool = True, readers: int = 8
) -> Path:
    """Write the data set of a finished run.

    Parameters
    ----------
    studio : Studio
        After `Studio.run`.
    result : mapping
        The summary that `Studio.run` returned.
    folder : Path
        Must not exist, or must be an older data set of the same run.
    sound : bool, optional
        Also load the sound files. 200 recordings are about 200 MB.
    readers : int, optional
        How many files are loaded at the same time. Only so many are in the memory.

    Returns
    -------
    Path
        The folder.

    Raises
    ------
    FileExistsError
        If the folder holds something else. Nothing is deleted then.
    """
    if folder.exists() and not (folder / "checksums.txt").exists():
        raise FileExistsError(f"{folder} exists and is no data set. Choose another folder.")
    lines = rows(studio)
    half = folder.with_name(folder.name + ".part")
    shutil.rmtree(half, ignore_errors=True)
    (half / "audio").mkdir(parents=True)
    sums: dict[str, str] = {}
    if sound:
        names: dict[str, list[dict[str, Any]]] = {t.piece.key: [] for t in studio.takes}
        for take, line in zip(studio.takes, lines, strict=True):
            if line["file_name"]:
                names[take.piece.key].append(line)

        def load(key: str) -> None:
            if names[key]:
                data = mark(studio.store.sound(key), VOICE, SAYS)  # `sound` checks the fingerprint
                for line in names[key]:
                    (half / line["file_name"]).write_bytes(data)
                    line["ai_mark"] = origin(data)
                    sums[line["file_name"]] = hashlib.sha256(data).hexdigest()

        with ThreadPoolExecutor(readers) as pool:
            list(pool.map(load, names))
    else:
        (half / "audio").rmdir()
    _write_csv(half / "metadata.csv", list(COLUMNS), lines)
    chosen = people(lines, studio.policy.people, studio.policy.seed)
    _write_csv(half / "labels.csv", _LABELS, chosen)
    (half / "README.md").write_text(_card(studio, lines, result), "utf-8")
    for name in ("README.md", "metadata.csv", "labels.csv"):
        sums[name] = hashlib.sha256((half / name).read_bytes()).hexdigest()
    sums.pop("labels.csv")  # a person fills it
    text = "".join(f"{value}  {name}\n" for name, value in sorted(sums.items()))
    (half / "checksums.txt").write_text(text, "utf-8")
    if (old := folder / "labels.csv").exists() and _filled(old):
        shutil.copyfile(old, half / "labels.csv")  # never lose the work of a person
    if folder.exists():
        shutil.rmtree(folder)
    half.replace(folder)
    return folder


def keep_answers(saved: Path, new: Path) -> None:
    """Fill the empty lines of a new ``labels.csv`` with the answers that a person gave before.

    Parameters
    ----------
    saved : Path
        The older file, for example the one in Git. Nothing happens if it is missing.
    new : Path
        The file that will replace it. Its own answers win.
    """
    if not (saved.exists() and _filled(saved)):
        return
    with saved.open(newline="", encoding="utf-8") as file:
        old = {x["file_name"]: x for x in csv.DictReader(file) if x["every_number_right"]}
    with new.open(newline="", encoding="utf-8") as file:
        lines = list(csv.DictReader(file))
    lines = [x if x["every_number_right"] else old.pop(x["file_name"], x) for x in lines]
    here = {x["file_name"] for x in lines}
    _write_csv(new, _LABELS, [*lines, *(x for name, x in old.items() if name not in here)])


def _filled(path: Path) -> bool:
    with path.open(newline="", encoding="utf-8") as file:
        return any(line.get("every_number_right") for line in csv.DictReader(file))
