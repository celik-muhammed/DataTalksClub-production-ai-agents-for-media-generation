"""Put the films together: the AI opening, the true plots, the recording and the subtitles.

Notes
-----
For users: notebook 08 does all steps. The recordings have to be there already, from notebook 07.

For developers: nothing here needs a GPU, and nothing is ordered. A film without a good opening is made
too, only with its true part. So a judge that says no never costs a film.

See Also
--------
clips.py : Makes the openings.
film.py : Makes one film.
"""

from __future__ import annotations

import csv
import hashlib
import io
import shutil
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import film, speech
from .checks import check
from .pictures.posters import POSTERS
from .plan import plan, repair
from .policy import LENGTHS, FilmPolicy, Policy
from .records import Record
from .store import Store

if TYPE_CHECKING:
    from batch_jobs import SpotBatch

    from .clips import Clips

__all__ = ["build", "choice", "fits", "keep", "pick", "voices"]

AT_ONCE = 3  # films at the same time; each one uses more than one processor


def pick(records: Sequence[Record], names: Sequence[str]) -> list[Record]:
    """Return the posters with these names, in this order.

    Raises
    ------
    KeyError
        If one of them is no poster.
    """
    known = {record.id: record for record in records if record.kind == "poster"}
    if wrong := [name for name in names if name not in known]:
        raise KeyError(f"no posters: {', '.join(wrong)}")
    return [known[name] for name in names]


def voices(batch: SpotBatch, records: Sequence[Record], policy: Policy) -> dict[str, bytes]:
    """Read the good recording of each record from the bucket.

    Raises
    ------
    LookupError
        If a recording is missing or not good. Then notebook 07 has to run first.
    """
    store = Store(batch)
    first = plan(records, policy.model_copy(update={"records": 0}))
    tries = sorted([*first, *repair(first, records, policy)], key=lambda take: take.attempt)
    done = store.look({take.piece.key for take in tries})
    found: dict[str, bytes] = {}
    for take in tries:
        key = take.piece.key
        if take.record in found or key not in done:
            continue
        if check(take.piece.text, done[key], policy.checks).verdict != "RETRY":
            found[take.record] = store.sound(key)
    if gone := [record.id for record in records if record.id not in found]:
        raise LookupError(
            f"No good recording for: {', '.join(gone)}. Run notebook 07 with HW3_REAL=yes first."
        )
    return found


def choice(text: str) -> dict[str, int]:
    """Read which try a person wants for which film.

    Examples
    --------
    >>> choice("explain-a-model=2")
    {'explain-a-model': 2}
    >>> choice("")
    {}
    """
    found = {}
    for part in filter(None, text.replace(" ", "").split(",")):
        name, sign, number = part.partition("=")
        if not (name and sign and number.isdecimal()):
            raise ValueError(f"write it like explain-a-model=2, not {part!r}")
        found[name] = int(number)
    return found


def fits(sounds: dict[str, bytes], policy: FilmPolicy) -> dict[str, float]:
    """Return the seconds of each film, before anything is ordered.

    Raises
    ------
    ValueError
        If a film is shorter or longer than the policy wants.
    """
    low, high = LENGTHS[policy.length]
    found = {name: round(film.length(io.BytesIO(sound)), 1) for name, sound in sounds.items()}
    if wrong := [f"{name} ({s} s)" for name, s in found.items() if not low <= round(s) <= high]:
        ranges = ", ".join(f"{name} {a}-{b}" for name, (a, b) in LENGTHS.items())
        raise ValueError(
            f"not {policy.length} ({low} to {high} s): {', '.join(wrong)}. "
            f"Change length in the policy. Ready ones: {ranges}"
        )
    return found


def build(
    clips: Clips, sounds: dict[str, bytes], pictures: Path, out: Path
) -> list[dict[str, Any]]:
    """Make every film of a run and ``films.csv``, and return its lines.

    Parameters
    ----------
    clips : Clips
        A run that is over.
    sounds : dict
        From `voices`.
    pictures : Path
        The folder with the posters.
    out : Path
        Gets ``films`` with one MP4 and one VTT file for each record.
    """
    out.mkdir(parents=True, exist_ok=True)
    takes, shape = clips.final(), clips.policy.shape

    def one(record: Record) -> dict[str, Any]:
        take, path = takes[record.id], out / "films" / f"{record.id}.mp4"
        clip, result = clips.opening(record.id), clips.results.get(take.piece.key)
        with tempfile.TemporaryDirectory() as folder:
            voice, scene = Path(folder) / "voice.wav", Path(folder) / "clip.mp4"
            voice.write_bytes(sounds[record.id])
            if clip:
                scene.write_bytes(clip)
            film.save(
                POSTERS[record.id], pictures / f"{record.id}.png", voice, record.text,
                speech.spoken(record.text), path, scene if clip else None,
                film.SHAPES[shape],
            )  # fmt: skip
        found = clips.verdict(take)
        return {
            "file_name": f"films/{record.id}.mp4",
            "topic": record.topic,
            "field": record.field,
            "question": record.question,
            "seconds": round(film.length(io.BytesIO(sounds[record.id])), 1),
            "shape": shape,
            "opening": "yes" if clip else "no",
            "chosen_by": ("person" if record.id in clips.chosen else "judge") if clip else "",
            "tries": take.attempt,
            "problems": "; ".join(found.problems) if found else "nothing was made",
            "scene": take.piece.prompt,  # type: ignore[attr-defined]
            "seed": take.piece.seed,  # type: ignore[attr-defined]
            "video_model": f"{take.piece.model}@{getattr(result, 'revision', 'none')}",
            "data": record.data,
            "page": record.page,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    with ThreadPoolExecutor(AT_ONCE) as pool:
        lines = list(pool.map(one, clips.records))
    with (out / "films.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(lines[0]))
        writer.writeheader()
        writer.writerows(lines)
    return lines


def keep(clips: Clips, out: Path, folder: Path) -> Path:
    """Copy the small files of a run into the repository: the proof, the moments and one film."""
    from PIL import Image

    folder.mkdir(parents=True, exist_ok=True)
    (folder / "policy.json").write_text(clips.policy.model_dump_json(indent=2) + "\n", "utf-8")
    for name in ("summary.json", "evidence.json", "events.jsonl"):
        shutil.copyfile(clips.batch.folder / name, folder / name)
    shutil.copyfile(out / "films.csv", folder / "films.csv")
    rows = []
    for take in clips.takes:  # also the ones that are not good, because they are a result too
        if take.piece.key in clips.results:
            data = clips.store.extra(take.piece.key, "moments.png")
            picture = Image.open(io.BytesIO(data)).convert("RGB")
            rows.append(picture.resize((960, round(960 * picture.height / picture.width))))
    if rows:
        high = rows[0].height
        sheet = Image.new("RGB", (960, (high + 4) * len(rows)), "white")
        for n, row in enumerate(rows):
            sheet.paste(row, (0, n * (high + 4)))
        sheet.save(folder / "scenes.jpg", quality=85)
    films = sorted((out / "films").glob("*.mp4"), key=lambda path: path.stat().st_size)
    shutil.copyfile(films[0], folder / films[0].name)
    return folder
