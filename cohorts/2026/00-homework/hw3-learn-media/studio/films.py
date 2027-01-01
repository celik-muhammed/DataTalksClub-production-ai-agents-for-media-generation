"""Put the films together: the true plots, the recording, the subtitles, and an AI scene if it is wanted.

Notes
-----
For users: notebook 07.2 does all steps, and notebook 08 can also put an AI scene at the start. The
recordings have to be there already, from notebook 07.1.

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
import subprocess
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import film, speech
from .checks import check
from .mark import FILM, mark_file, origin
from .plan import VOICE_MODEL, plan, repair
from .policy import LENGTHS, FilmPolicy, Policy, length_of
from .records import Record
from .store import READERS, Store

if TYPE_CHECKING:
    from batch_jobs import SpotBatch

    from .clips import Clips

__all__ = ["build", "choice", "fits", "keep", "pick", "select", "voices"]

FIRST = "explain-a-model"  # the video that is made if nobody says more
SAYS = {  # with an AI scene at the start, and without one
    True: f"The voice ({VOICE_MODEL}) and the first scene are made by AI. The rest is drawn by code from real data.",
    False: f"The voice is made by AI ({VOICE_MODEL}). The pictures are drawn by code from real data.",
}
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


def voices(
    batch: SpotBatch, records: Sequence[Record], policy: Policy, *, every: bool = True
) -> dict[str, bytes]:
    """Read the good recording of each record from the bucket. Nothing is ordered.

    Parameters
    ----------
    batch : SpotBatch
        The bucket, from `cloud.connect`.
    records : sequence of Record
        The posters and plots.
    policy : Policy
        The rules that the recordings were made with.
    every : bool, optional
        With False, a record without a good recording is left out. At least one must be there.

    Raises
    ------
    LookupError
        If a recording is missing or not good. Then notebook 07.1 has to run first.
    """
    store = Store(batch)
    first = plan(records, policy.model_copy(update={"records": 0}))
    tries = sorted([*first, *repair(first, records, policy)], key=lambda take: take.attempt)
    done = store.look({take.piece.key for take in tries})
    found: dict[str, str] = {}
    for take in tries:
        key = take.piece.key
        if take.record in found or key not in done:
            continue
        if check(take.piece.text, done[key], policy.checks).verdict != "RETRY":
            found[take.record] = key
    gone = [record.id for record in records if record.id not in found]
    if gone and (every or not found):
        raise LookupError(
            f"No good recording for: {', '.join(gone)}. Run notebook 07.1 with HW3_REAL=yes first."
        )
    with ThreadPoolExecutor(READERS) as pool:
        return dict(zip(found, pool.map(store.sound, found.values()), strict=True))


def select(records: Sequence[Record], wanted: str = "") -> list[Record]:
    """Return the records that shall become a video.

    Parameters
    ----------
    records : sequence of Record
        All posters and plots.
    wanted : str, optional
        ``"all"``, or names with commas between them, for example ``"explain-a-model, ridge-2"``.
        Without it there is one, `FIRST`.

    Raises
    ------
    KeyError
        If a name is unknown.
    """
    if wanted.strip() == "all":
        return list(records)
    known = {record.id: record for record in records}
    names = list(dict.fromkeys(filter(None, wanted.replace(" ", "").split(",")))) or [FIRST]
    if wrong := [name for name in names if name not in known]:
        raise KeyError(f"no pictures with these names: {', '.join(wrong)}")
    return [known[name] for name in names]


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


def _scene(clips: Clips, name: str, used: bool) -> dict[str, Any]:
    """Return what ``films.csv`` says about the AI scene of a film."""
    take = clips.final()[name]
    found, result = clips.verdict(take), clips.results.get(take.piece.key)
    return {
        "chosen_by": ("person" if name in clips.chosen else "judge") if used else "",
        "tries": take.attempt,
        "problems": "; ".join(found.problems) if found else "nothing was made",
        "scene": take.piece.prompt,  # type: ignore[attr-defined]
        "seed": take.piece.seed,  # type: ignore[attr-defined]
        "video_model": f"{take.piece.model}@{getattr(result, 'revision', 'none')}",
    }


def build(
    records: Sequence[Record], sounds: dict[str, bytes], pictures: Path, out: Path,
    shape: str = "tall", clips: Clips | None = None,
) -> list[dict[str, Any]]:  # fmt: skip
    """Make every film and ``films.csv``, and return its lines.

    Parameters
    ----------
    records : sequence of Record
        Posters and plots. Only the ones with a recording in `sounds` become a film.
    sounds : dict
        From `voices`.
    pictures : Path
        The folder with the folders ``posters`` and ``plots``.
    out : Path
        Gets ``films`` with one MP4 and one VTT file for each record.
    shape : str, optional
        ``"tall"`` for phones, ``"wide"`` for a website. See `film.SHAPES`.
    clips : Clips, optional
        A run that is over, if the films start with an AI scene.

    Raises
    ------
    ValueError
        If not one film could be made. One bad recording alone is only told, so that the others get their
        film.

    Notes
    -----
    A film that is there is not made again. Next to it lies a fingerprint of all that it is made
    from: the picture, the recording, the texts, the scene, and the code. The mark that an AI made the
    voice is not in this list, so a film from before the mark only gets it, and is not made again.
    """
    (out / "films").mkdir(parents=True, exist_ok=True)
    here = Path(__file__).parent
    code = b"".join(
        (here / p).read_bytes() for p in ("film.py", "speech.py", "pictures/posters.py")
    )

    def one(record: Record) -> dict[str, Any]:
        path = out / "films" / f"{record.id}.mp4"
        clip = clips.opening(record.id) if clips else None
        seconds = round(film.length(io.BytesIO(sounds[record.id])), 1)
        picture = pictures / f"{record.kind}s" / f"{record.id}.png"
        words = f"{record.model_dump_json()} {speech.spoken(record.text)} {shape}".encode()
        parts = (code, words, picture.read_bytes(), sounds[record.id], clip or b"")
        made_from = hashlib.sha256(b"".join(hashlib.sha256(p).digest() for p in parts)).hexdigest()
        stamp = path.with_suffix(".made-from")
        there = path.exists() and path.with_suffix(".vtt").exists() and stamp.exists()
        if not there or stamp.read_text("utf-8") != made_from:
            stamp.unlink(missing_ok=True)
            save(record, picture, clip, path)
            stamp.write_text(made_from, "utf-8")
        data = mark_file(path, FILM, SAYS[bool(clip)])  # also a film from before the mark
        return {
            "file_name": f"films/{record.id}.mp4",
            "topic": record.topic,
            "field": record.field,
            "question": record.question,
            "seconds": seconds,
            "length": length_of(seconds),
            "shape": shape,
            **(
                {"opening": "yes" if clip else "no"} | _scene(clips, record.id, bool(clip))
                if clips
                else {}
            ),
            "data": record.data,
            "page": record.page,
            "sha256": hashlib.sha256(data).hexdigest(),
            "ai_mark": origin(data),
        }

    def attempt(record: Record) -> dict[str, Any] | None:
        try:
            return one(record)
        except ValueError as problem:  # the recording does not fit to its text
            print(f"No film for {record.id}: {problem}")
            return None

    def save(record: Record, picture: Path, clip: bytes | None, path: Path) -> None:
        with tempfile.TemporaryDirectory() as folder:
            voice, scene = Path(folder) / "voice.wav", Path(folder) / "clip.mp4"
            voice.write_bytes(sounds[record.id])
            if clip:
                scene.write_bytes(clip)
            film.save(
                record, picture, voice, speech.spoken(record.text), path,
                scene if clip else None, film.SHAPES[shape],
            )  # fmt: skip

    with ThreadPoolExecutor(AT_ONCE) as pool:
        made = pool.map(attempt, [record for record in records if record.id in sounds])
        lines = [line for line in made if line]
    if not lines:
        raise ValueError("no film could be made, the reasons are above")
    with (out / "films.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(lines[0]))
        writer.writeheader()
        writer.writerows(lines)
    return lines


def _for_vscode(source: Path, target: Path) -> None:
    """Copy a film with MP3 sound, because VS Code plays no AAC. The pictures stay as they are.

    Notes
    -----
    https://code.visualstudio.com/api/extension-guides/webview, "Supported media formats". The films in
    ``out`` keep AAC, the usual sound of an MP4 file.
    """
    half = target.with_suffix(".part.mp4")
    command = [
        film._program(),
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-map",
        "0",
        "-c:v",
        "copy",
    ]
    command += ["-c:a", "libmp3lame", "-b:a", "128k", "-movflags", "+faststart", str(half)]
    subprocess.run(command, check=True, stdin=subprocess.DEVNULL)  # noqa: S603
    half.replace(target)


def keep(out: Path, folder: Path, clips: Clips | None = None) -> Path:
    """Copy the small files into the repository: the table, the smallest film, the scenes."""
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(out / "films.csv", folder / "films.csv")
    with (out / "films.csv").open(newline="", encoding="utf-8") as file:
        films = [out / line["file_name"] for line in csv.DictReader(file)]
    smallest = min(films, key=lambda path: path.stat().st_size)
    _for_vscode(smallest, folder / "example.mp4")
    mark_file(folder / "example.mp4", FILM, SAYS[bool(clips and clips.opening(smallest.stem))])
    if clips:
        rules = clips.policy.model_dump_json(indent=2) + "\n"
        (folder / "policy.json").write_text(rules, "utf-8")
        for name in ("summary.json", "evidence.json", "events.jsonl"):
            shutil.copyfile(clips.batch.folder / name, folder / name)
        _sheet(clips, folder / "scenes.jpg")
    return folder


def _sheet(clips: Clips, path: Path) -> None:
    """Draw the three moments of every scene, one scene in each row."""
    from PIL import Image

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
        sheet.save(path, quality=85)
