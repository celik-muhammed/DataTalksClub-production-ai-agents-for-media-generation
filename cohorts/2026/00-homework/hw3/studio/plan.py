"""Turn records and a policy into pieces of work, and find out what is still missing.

A piece of work has a name that is made from its content: the text, the voice, the speed and the
model. So the same work has the same name in every run, and it is done once.

Notes
-----
For developers: everything here is pure. `plan` never looks at the cloud, `missing` gets the names
that are done. That is why a run can stop at any moment and go on with the same answer.

See Also
--------
policy.py : The rules.
run.py : Orders the work.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Collection, Iterable, Sequence
from typing import Any

from pydantic import BaseModel, ConfigDict

from .policy import Change, Jobs, Policy
from .records import Record, choose
from .speech import spoken
from .worker import VERSION

__all__ = ["VOICE_MODEL", "Piece", "Take", "missing", "parts", "plan", "repair"]

VOICE_MODEL = "hexgrad/Kokoro-82M"  # the speech model of the course


class Piece(BaseModel):
    """One recording to make. Two equal orders are one piece.

    Attributes
    ----------
    text : str
        Exactly what the voice gets.
    voice : str
    speed : float
    listener : str
        The model that writes down what it hears. Empty: nobody listens.
    model, version : str
        The speech model, and the version of the worker.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str
    voice: str
    speed: float
    listener: str
    model: str = VOICE_MODEL
    version: str = VERSION

    @property
    def key(self) -> str:
        """Return the name made from the content."""
        content = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(content.encode()).hexdigest()[:24]

    def row(self) -> dict[str, Any]:
        """Return the line of the order file."""
        return {"key": self.key, **self.model_dump()}


class Take(BaseModel):
    """One try to speak one record. Many takes can share a piece.

    Attributes
    ----------
    slot : str
        The name of the order. A repair keeps the slot of the take that it repairs.
    record : str
        The name of the record.
    writing : {"figures", "words"}
    attempt : int
        1 is the first try. Each repair counts one more.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    slot: str
    record: str
    writing: str
    piece: Piece
    attempt: int = 1


def _piece(record: Record, writing: str, voice: str, speed: float, policy: Policy) -> Piece:
    return Piece(
        text=spoken(record.text) if writing == "words" else record.text,
        voice=voice,
        speed=speed,
        listener=policy.checks.listener if policy.checks.listen else "",
    )


def plan(records: Sequence[Record], policy: Policy) -> list[Take]:
    """Return the first try for each record, each way of writing and each voice.

    The order mixes the voices and the writings. So an early look at the first recordings is a look
    at all of them.
    """
    wanted = choose(records, policy.records) if policy.records else list(records)
    voice = policy.voice
    return [
        Take(
            slot=f"{r.id}.{v}.{w}",
            record=r.id,
            writing=w,
            piece=_piece(r, w, v, voice.speed, policy),
        )
        for r in wanted
        for v in voice.names
        for w in voice.writings
    ]


def repair(
    failed: Iterable[Take], records: Sequence[Record], policy: Policy, attempt: int
) -> list[Take]:
    """Return the next try for each failed take, with the change of this attempt.

    A change that changes nothing for a take (it already has this voice) is left out, because the
    same order gives the same mistake.

    Parameters
    ----------
    attempt : int
        2 for the first repair.
    """
    by_name = {r.id: r for r in records}
    change: Change = policy.repairs[attempt - 2]
    again = []
    for take in failed:
        writing = change.writing or take.writing
        old = take.piece
        piece = _piece(
            by_name[take.record],
            writing,
            change.voice or old.voice,
            change.speed or old.speed,
            policy,
        )
        if piece != old:
            new = {"writing": writing, "piece": piece, "attempt": attempt}
            again.append(take.model_copy(update=new))
    return again


def missing(takes: Iterable[Take], done: Collection[str]) -> list[Piece]:
    """Return each piece that nobody has made yet, once, in the order of the takes."""
    left = {take.piece.key: take.piece for take in takes}
    return [piece for key, piece in left.items() if key not in done]


def parts(pieces: Sequence[Piece], jobs: Jobs) -> list[list[Piece]]:
    """Share the work between as few Jobs as make sense.

    A Job pays for its start, so a small run gets one Job. A large run gets more, until `parallel`.
    The pieces are dealt like cards, so each Job gets long and short texts.
    """
    if not pieces:
        return []
    count = math.ceil(len(pieces) * jobs.seconds_per_text / jobs.worth_seconds)
    count = min(count, jobs.parallel, len(pieces))
    return [list(pieces[n::count]) for n in range(count)]


def summary(takes: Sequence[Take]) -> dict[str, Any]:
    """Count what a plan orders."""
    return {
        "records": len({t.record for t in takes}),
        "recordings": len(takes),
        "pieces": len({t.piece.key for t in takes}),
        "voices": sorted({t.piece.voice for t in takes}),
        "writings": sorted({t.writing for t in takes}),
    }
