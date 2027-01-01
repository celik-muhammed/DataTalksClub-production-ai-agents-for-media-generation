"""Decide whether a recording is good: first the sound, then the numbers, then the words.

Notes
-----
For users: ``PASS`` is good, ``RETRY`` names its problems, and ``UNCHECKED`` means that the sound is
fine but nobody listened. So a run without a listener can never claim that its texts are right.

For developers: the listener never sees the ordered text. The speech check of the course's example
engine compares the order with itself when it gets no transcript, and then it always passes. Here a
missing transcript is no pass. Everything in this file is pure.

See Also
--------
speech.py : Finds and compares the numbers.
worker.py : Measures the sound and listens.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .policy import Checks
from .speech import Comparison, _plain, compare, spoken

__all__ = ["Result", "Verdict", "by_sound", "check"]

# Words that sound the same. The sound cannot tell which one was said, so this is no mistake.
_SAME_SOUND = ({"two", "too", "to"}, {"one", "won"}, {"four", "for"}, {"eight", "ate"})
_PARTS = {"½": " one half", "¼": " one quarter", "¾": " three quarters"}


class Result(BaseModel):
    """What the worker saved for one recording. See `worker.make`.

    Attributes
    ----------
    key, job, made_at : str
        Which piece, who made it, and when.
    seconds, level, clipped : float
        Length, loudness, and the share of samples at the limit.
    sha256, bytes
        The fingerprint and the size of ``voice.wav``.
    sounds : str
        The signs for the sounds that the voice was asked to say. They show how it read a number.
    heard : str or None
        What the listener wrote down. None: nobody listened.
    """

    model_config = ConfigDict(frozen=True, extra="ignore")

    key: str
    job: str
    made_at: str
    seconds: float = Field(ge=0)
    level: float = Field(ge=0)
    clipped: float = Field(ge=0, le=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)
    sounds: str
    heard: str | None
    speak_s: float = Field(ge=0)
    listen_s: float = Field(ge=0)
    voice_revision: str
    ears_revision: str


class Verdict(BaseModel):
    """The decision about one recording, with its reasons.

    Attributes
    ----------
    verdict : {"PASS", "RETRY", "UNCHECKED"}
    problems : tuple of str
        Empty for a good recording.
    words : Comparison or None
        The numbers and the word error rate. None: nobody listened.
    """

    model_config = ConfigDict(frozen=True)

    verdict: Literal["PASS", "RETRY", "UNCHECKED"]
    problems: tuple[str, ...] = ()
    words: Comparison | None = None


def by_sound(text: str, heard: str) -> str:
    """Write what was heard with the ordered words, where both sound the same.

    Only a word at the same place of the text is changed, and only to a word with the same sound. A
    half may also be noted as one sign.

    Notes
    -----
    For developers: this is not in ``speech.py``, because each film carries a fingerprint of that
    file. A change there would make all films again.

    Examples
    --------
    >>> by_sound("Too simple, two", "Two simple, three")
    'too simple | three'
    """
    for sign, said in _PARTS.items():
        heard = heard.replace(sign, said)
    want, got = _plain(text), _plain(heard)
    for tag, i, j, a, b in SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        if tag == "replace" and j - i == b - a:
            for x, y in zip(range(i, j), range(a, b), strict=True):
                if any({want[x], got[y]} <= same for same in _SAME_SOUND):
                    got[y] = want[x]
    return " ".join(got)


def check(text: str, result: Result, rules: Checks) -> Verdict:
    """Compare a recording with its order.

    Parameters
    ----------
    text : str
        The ordered text.
    result : Result
        What the worker measured and heard.
    rules : Checks
        The limits from the policy.
    """
    problems = []
    if result.level < rules.min_level:
        problems.append(f"nearly silent: level {result.level}")
    if result.clipped > rules.max_clipped:
        problems.append(f"too loud: {result.clipped:.1%} of the sound is cut off")
    pace = len(spoken(text).replace("-", " ").split()) / max(result.seconds, 1e-9)
    slow, fast = rules.words_per_second
    if not slow <= pace <= fast:
        problems.append(f"{pace:.1f} words per second, possible are {slow} to {fast}")

    if result.heard is None:
        return Verdict(verdict="RETRY" if problems else "UNCHECKED", problems=tuple(problems))

    words = compare(text, by_sound(text, result.heard))
    if rules.all_numbers:
        problems += [f"number not heard: {n}" for n in words.missing]
        problems += [f"number not ordered: {n}" for n in words.extra]
    if words.word_errors > rules.max_word_errors:
        problems.append(f"{words.word_errors:.0%} of the words are wrong")
    return Verdict(verdict="RETRY" if problems else "PASS", problems=tuple(problems), words=words)
