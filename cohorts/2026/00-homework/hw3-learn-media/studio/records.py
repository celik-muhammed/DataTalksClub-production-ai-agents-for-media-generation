"""Make one record for each picture: what it shows, where the data come from, and what the voice says.

Notes
-----
For users: ``python -m studio draw`` writes the pictures and ``records.jsonl``.

For developers: a sentence is built from the words of the poster and the numbers of its plots. No
number is typed, so picture and voice cannot disagree.

See Also
--------
pictures/posters.py : Draws and returns the numbers.
speech.py : Writes the numbers as words.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .speech import kind, numbers

if TYPE_CHECKING:
    from .pictures.poster_types import Comparison, Topic

__all__ = ["Record", "choose", "describe", "diversity", "load", "save"]

# A word of the data and the field of life that it belongs to. The first match counts.
_FIELDS = (
    ("tumor", "medicine"), ("diabetes", "medicine"), ("wine", "food"), ("digit", "handwriting"),
    ("car", "cars"), ("Seattle", "weather"), ("airport", "places"), ("jobs", "economy"),
    ("stock", "economy"), ("barley", "farming"), ("photo", "photos"), ("fitness", "sport"),
)  # fmt: skip

_CHANGE = re.compile(r"[\d.,%]+ to [\d.,%]+")
# After a number, these words go on with the sentence.
_GOES_ON = {"of", "with", "at", "after", "for", "from", "only"}


class Record(BaseModel):
    """One picture and its spoken text.

    Attributes
    ----------
    id : str
        The name of the picture. A plot has the name of its poster and its place.
    kind : {"poster", "plot"}
    topic, title, question : str
        What it is about.
    field : str
        The field of life, for example medicine or weather.
    data, page : str
        The real data, and the official example of scikit-learn for this method.
    text : str
        What the voice says, with numbers as people write them.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,60}$")
    kind: Literal["poster", "plot"]
    topic: str = Field(min_length=1)
    title: str = Field(min_length=1)
    question: str = Field(pattern=r"\?$")
    field: str = Field(min_length=1)
    data: str = Field(min_length=1)
    page: str = Field(pattern=r"\.html$")
    text: str = Field(min_length=1, max_length=3000)


def _field(data: str) -> str:
    for word, field in _FIELDS:
        if word in data:
            return field
    raise LookupError(f"No field is known for the data {data!r}. Add a word to _FIELDS.")


def _sentence(words: str) -> str:
    words = words.strip()
    if not words:
        return ""
    return words[0].upper() + words[1:] + ("" if words[-1] in ".?!" else ".")


def _fact(value: str, words: str) -> str:
    """Return a number with its words, in the order in which a person would say them.

    Examples
    --------
    >>> _fact("95%", "of the airports are in no group"), _fact("34,503", "colors in the photo")
    ('95% of the airports are in no group', 'colors in the photo: 34,503')
    >>> _fact("192 to 1", "wrong answers")  # without "from" it would sound like a bet
    'wrong answers: from 192 to 1'
    """
    if _CHANGE.fullmatch(value):
        value = f"from {value}"
    return f"{value} {words}" if words.split()[0] in _GOES_ON else f"{words}: {value}"


def _join(*parts: str) -> str:
    return " ".join(s for s in map(_sentence, parts) if s)


def describe(
    name: str, poster: Topic | Comparison, facts: Sequence[Mapping[str, Any]]
) -> list[Record]:
    """Return the record of a poster, and one for each plot that is a picture of its own.

    Parameters
    ----------
    name : str
        The name of the poster.
    poster : Topic or Comparison
        Its words.
    facts : sequence of mapping
        The numbers that its plots returned.
    """
    from .pictures.poster_types import Topic

    question = poster.case.removeprefix("Real case: ")
    question = question[0].upper() + question[1:]
    common = {"topic": poster.title, "question": question, "field": _field(poster.data),
              "data": poster.data, "page": poster.page}  # fmt: skip
    start = _join(poster.title, poster.tagline, question)
    data = f"The data: {poster.data.split(', CC BY')[0]}"  # a licence is for reading
    if not isinstance(poster, Topic):
        text = _join(start, poster.lesson(facts), data)
        return [Record(id=name, kind="poster", title=poster.title, text=text, **common)]

    said = [_fact(value, words) for value, words in poster.numbers(facts)]
    text = _join(start, *said, f"Be careful. {poster.careful[0]}", data)
    records = [Record(id=name, kind="poster", title=poster.title, text=text, **common)]
    for n, (plot, found) in enumerate(zip(poster.plots, facts, strict=True), 1):
        text = _join(plot.title, f"{poster.title}. {question}", plot.caption(found), data)
        records.append(Record(id=f"{name}-{n}", kind="plot", title=plot.title, text=text, **common))
    return records


def save(records: Iterable[Record], path: Path) -> None:
    """Write one line for each record. An unfinished file never replaces a good one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_suffix(".part")
    with half.open("w", encoding="utf-8", newline="\n") as file:
        file.writelines(record.model_dump_json() + "\n" for record in records)
    half.replace(path)


def load(path: Path) -> list[Record]:
    """Read and check the records.

    Raises
    ------
    FileNotFoundError
        If there is no file yet.
    ValueError
        If a line is wrong or a name comes twice.
    """
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run: python -m studio draw")
    with path.open(encoding="utf-8") as file:
        records = [Record.model_validate_json(line) for line in file if line.strip()]
    twice = [name for name, n in Counter(r.id for r in records).items() if n > 1]
    if twice:
        raise ValueError(f"{path}: these names come twice: {', '.join(twice)}")
    return records


def choose(records: Sequence[Record], count: int) -> list[Record]:
    """Choose records that are as different as possible. The same input gives the same choice.

    Each step takes the record whose field, kind of number, kind of picture and topic were chosen
    least until now. So 10 records already show nearly all that 200 records can show.

    Raises
    ------
    ValueError
        If there are fewer records than wanted.
    """
    if not 0 < count <= len(records):
        raise ValueError(f"choose between 1 and {len(records)} records, not {count}")
    traits = {
        r.id: [("field", r.field), ("picture", r.kind), ("topic", r.topic)]
        + [("number", k) for k in sorted({kind(n) for n in numbers(r.text)})]
        for r in records
    }
    seen: Counter[tuple[str, str]] = Counter()
    left, chosen = list(records), []
    while len(chosen) < count:
        # A trait that was never chosen counts 1, one that was chosen once counts 1/2, and so on.
        best = max(left, key=lambda r: sum(1 / (1 + seen[t]) for t in traits[r.id]))
        left.remove(best)
        chosen.append(best)
        seen.update(traits[best.id])
    place = {r.id: n for n, r in enumerate(records)}
    return sorted(chosen, key=lambda r: place[r.id])


def diversity(records: Sequence[Record]) -> dict[str, dict[str, int]]:
    """Count the fields of life, the kinds of pictures, the topics and the kinds of numbers."""
    spoken_numbers = Counter(kind(n) for r in records for n in numbers(r.text))
    return {
        "fields": dict(Counter(r.field for r in records).most_common()),
        "pictures": dict(Counter(r.kind for r in records)),
        "topics": {"different": len({r.topic for r in records})},
        "questions": {"different": len({r.question for r in records})},
        "numbers": dict(spoken_numbers.most_common()),
    }
