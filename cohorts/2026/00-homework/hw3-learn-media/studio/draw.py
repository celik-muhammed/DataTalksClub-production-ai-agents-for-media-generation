"""Draw all pictures, and write ``records.jsonl`` with what the voice will say about them.

Notes
-----
For users: ``python -m studio draw``. It needs about one minute and no GPU.

For developers: this is its own file and not a part of ``__main__``, because new processes cannot
import functions from there.

See Also
--------
pictures/posters.py : Draws one poster.
records.py : Makes the words.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from multiprocessing import get_context
from pathlib import Path
from typing import Any

from . import records

__all__ = ["RECORDS", "SHEETS", "contact_sheet", "draw", "ready", "sheets"]

RECORDS = Path(__file__).with_name("records.jsonl")
SHEETS = Path(__file__).with_name("sheets")  # two small pictures with all others, for Git


def _draw_one(name: str, out: Path) -> list[records.Record]:
    """Draw one poster with its plots. The words need the numbers, so both happen in one process."""
    from .pictures import posters

    facts = posters.save_all(out, [name])[name]
    return records.describe(name, posters.POSTERS[name], facts)


def draw(out: Path, workers: int, target: Path = RECORDS) -> list[records.Record]:
    """Draw all pictures and write the records. The same code gives the same files.

    Each process draws whole posters, because the plots of a poster share their models.
    """
    # Many small models at the same time: more threads for each one would only wait for each other.
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    from .pictures import posters

    names = list(posters.POSTERS)
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        parts = pool.map(_draw_one, names, [out] * len(names))
        found = [record for part in parts for record in part]
    records.save(found, target)
    return found


def _made_from(target: Path) -> str:
    """Return a fingerprint of the code, the libraries and the records that the pictures come from."""
    here = Path(__file__).parent
    code = sorted((here / "pictures").rglob("*.py")) + [Path(__file__), here / "records.py", target]
    found = hashlib.sha256()
    for path in code:
        found.update(hashlib.sha256(path.read_bytes()).digest())
    for name in ("numpy", "matplotlib", "scikit-learn"):
        found.update(f"{name} {version(name)} ".encode())
    return found.hexdigest()


def ready(out: Path, workers: int, target: Path = RECORDS) -> list[records.Record]:
    """Return the records, and draw the pictures only if they are missing or old."""
    stamp = out / "pictures.made-from"
    if target.exists() and stamp.exists() and stamp.read_text("utf-8") == _made_from(target):
        found = records.load(target)
        if all((out / f"{r.kind}s" / f"{r.id}.png").exists() for r in found):
            return found
    found = draw(out, workers, target)
    stamp.write_text(_made_from(target), "utf-8")
    return found


def contact_sheet(pictures: Sequence[Path], columns: int, width: int) -> Any:
    """Put pictures of the same shape into one small table, from left to right."""
    from PIL import Image

    gap, small = 4, []
    for path in pictures:
        with Image.open(path) as picture:
            size = (width, round(width * picture.height / picture.width))
            small.append(picture.convert("RGB").resize(size, Image.Resampling.LANCZOS))
    high = max(picture.height for picture in small)
    rows = -(-len(small) // columns)
    table = Image.new("RGB", (columns * (width + gap), rows * (high + gap)), "white")
    for n, picture in enumerate(small):
        table.paste(picture, (n % columns * (width + gap), n // columns * (high + gap)))
    return table


def sheets(texts: Sequence[records.Record], out: Path, folder: Path = SHEETS) -> tuple[Path, Path]:
    """Write one small picture with all posters and one with all plots, and return their paths."""
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    for kind, columns, width in (("poster", 10, 200), ("plot", 15, 134)):
        pictures = [
            out / f"{kind}s" / f"{record.id}.png" for record in texts if record.kind == kind
        ]
        made.append(folder / f"all-{kind}s.jpg")
        contact_sheet(pictures, columns, width).save(made[-1], quality=80)
    return made[0], made[1]
