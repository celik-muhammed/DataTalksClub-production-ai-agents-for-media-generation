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

import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from . import records

__all__ = ["RECORDS", "draw"]

RECORDS = Path(__file__).with_name("records.jsonl")


def _draw_one(name: str, out: Path) -> list[records.Record]:
    """Draw one poster with its plots. The words need the numbers, so both happen in one process."""
    from .pictures import posters

    facts = posters.save_all(out, [name])[name]
    return records.describe(name, posters.POSTERS[name], facts)


def draw(out: Path, workers: int, target: Path = RECORDS) -> list[records.Record]:
    """Draw all pictures and write the records. The same code gives the same files.

    Each process draws whole posters, because the plots of a poster share their models.
    """
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(
            name, "1"
        )  # many small models: threads would only wait for each other
    from .pictures import posters

    names = list(posters.POSTERS)
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        found = []
        for name, some in zip(names, pool.map(_draw_one, names, [out] * len(names)), strict=True):
            print(f"{name}: {len(some)} pictures", flush=True)
            found += some
    records.save(found, target)
    return found
