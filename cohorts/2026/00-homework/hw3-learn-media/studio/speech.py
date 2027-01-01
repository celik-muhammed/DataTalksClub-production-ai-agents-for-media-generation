"""Write numbers as words, and compare the numbers of two texts.

A voice should say ``91%`` as "ninety-one percent". And a listener may write down ``91 percent``,
``91%`` or ``ninety one percent`` for the same sound. So both texts are first brought into one form.

Notes
-----
For users: `spoken` turns a text with numbers and signs into plain words.

For developers: `numbers` is the base of every verdict. It uses the same `spoken` for the text that
was ordered and for the text that was heard, so the way of writing can never cause a mistake. All
functions are pure. Nothing here guesses: a sign without a rule stays, and `unknown_signs` names it.

See Also
--------
checks.py : Uses `compare` for the verdict.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

__all__ = ["Comparison", "compare", "kind", "numbers", "spoken", "unknown_signs", "words"]

_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_BIG = ((10**9, "billion"), (10**6, "million"), (1000, "thousand"), (100, "hundred"))
_MONTHS = (
    "January February March April May June July August September October November December"
).split()
_DAYS = (
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
    "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth"
).split()

# Names and signs that a voice cannot read, longest first. The words are what a person would say.
_SIGNS = {
    "R²": "R squared", "°C": " degrees Celsius", "m/s": " meters per second", "±": "plus or minus ",
    "=": " is ", "1/2": "one half", "mpg": " miles per gallon", "BMI": "body mass index",
}  # fmt: skip
_UNITS = {"kg": "kilograms", "km": "kilometers", "mm": "millimeters", "hp": "horsepower"}
_NUMBER_WORDS = {
    *_ONES, *_TENS, *_DAYS, "thirtieth", "oh", "hundred", "thousand", "million", "billion",
    "minus", "plus", "point", "percent",
}  # fmt: skip

_MONTH = "|".join(_MONTHS)
_MONTH_DAY = re.compile(
    rf"\b({_MONTH}) (\d{{1,2}})(?![\d%.]|st|nd|rd|th)|\b(\d{{1,2}})(?= (?:{_MONTH})\b)"
)
_RANGE = re.compile(r"(?<=\d)(?:[-–]| [-–] )(?=\d)")  # 2012-2015, but not 5 -3
_BARE_POINT = re.compile(r"(?<![\w.])\.(?=\d)")  # .5
_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_YEAR = re.compile(r"(?<![\d.,])(19\d\d|20\d\d)(?![\d%]|[.,]\d)")
_ORDER = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\b")
_DIGITS = re.compile(r"(?<![\w.])(?:([−+-])\s?)?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?")
_UNIT = re.compile(rf"(?<=[\d\s])({'|'.join(_UNITS)})\b")


def words(value: int) -> str:
    """Return a whole number as English words.

    Raises
    ------
    ValueError
        If the number is negative or a trillion and more.
    """
    if not 0 <= value < 10**12:
        raise ValueError(f"{value} is outside of 0 to 999,999,999,999")
    if value < 20:
        return _ONES[value]
    if value < 100:
        tens, ones = divmod(value, 10)
        return _TENS[tens - 2] + (f"-{_ONES[ones]}" if ones else "")
    size, name = next((s, n) for s, n in _BIG if value >= s)
    count, rest = divmod(value, size)
    return f"{words(count)} {name}" + (f" {words(rest)}" if rest else "")


def _year(year: int) -> str:
    """Return a year as people say it: nineteen seventy, two thousand ten."""
    if 2000 <= year < 2010:
        return words(year)
    early, late = divmod(year, 100)
    if late == 0:
        return f"{words(early)} hundred"
    return f"{words(early)} {'oh ' if late < 10 else ''}{words(late)}"


def kind(number: str) -> str:
    """Say what kind of number this is. `number` has the form that `numbers` returns.

    Examples
    --------
    >>> [kind(numbers(n)[0]) for n in ("91%", "0.5", "1,461", "1970", "-3", "18th", "20")]
    ['percent', 'decimal', 'large', 'year', 'signed', 'order', 'whole']
    """
    said = number.split()
    if "percent" in said:
        return "percent"
    if "point" in said:
        return "decimal"
    if said[0] in ("minus", "plus"):
        return "signed"
    if {"thousand", "million", "billion"} & set(said):
        return "large"
    if said[-1] in {*_DAYS, "thirtieth"}:
        return "order"
    late = {*_ONES[10:], *_TENS, "oh", "hundred"}
    if len(said) > 1 and said[0] in ("nineteen", "twenty") and said[1] in late:
        return "year"
    return "whole"


def _day(day: int) -> str:
    if day <= 20:
        return _DAYS[day - 1]
    return {30: "thirtieth"}.get(day) or f"{_TENS[day // 10 - 2]}-{_DAYS[day % 10 - 1]}"


def _month_day(match: re.Match[str]) -> str:
    """Return ``July 4`` as "July fourth". People say it in this way, and a listener writes 4."""
    month, after, before = match.groups()
    day = int(after or before)
    if not 0 < day < 32:
        return match[0]
    return f"{month} {_day(day)}" if month else _day(day)


def _number(match: re.Match[str]) -> str:
    sign, whole, part = match.groups()
    said = {"−": "minus ", "-": "minus ", "+": "plus ", None: ""}[sign]
    said += words(int(whole.replace(",", "")))
    return said + (" point " + " ".join(_ONES[int(d)] for d in part) if part else "")


def spoken(text: str) -> str:
    """Write all numbers and signs of a text as words.

    Examples
    --------
    >>> spoken("91% of 1,461 days, R² = 0.69")
    'Ninety-one percent of one thousand four hundred sixty-one days, R squared is zero point six nine'
    """
    text = _DATE.sub(
        lambda m: f"{_MONTHS[int(m[2]) - 1]} {_day(int(m[3]))}, {_year(int(m[1]))}", text
    )
    text = _BARE_POINT.sub("0.", _RANGE.sub(" to ", text))
    text = _MONTH_DAY.sub(_month_day, text)
    for sign, said in _SIGNS.items():
        text = text.replace(sign, said)
    text = _UNIT.sub(lambda m: f" {_UNITS[m[1]]}", text)
    text = _ORDER.sub(lambda m: _day(int(m[1])) if 0 < int(m[1]) < 32 else m[0], text)
    text = _YEAR.sub(lambda m: _year(int(m[1])), text)
    text = re.sub(r"(?<=\d)\s?%", " percent", text)
    text = _DIGITS.sub(_number, text)
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"(?:^|(?<=[.?!] ))[a-z]", lambda m: m[0].upper(), text)


def unknown_signs(text: str) -> list[str]:
    """Return the signs that are left and that a voice may read in a strange way."""
    return sorted(set(re.findall(r"[^A-Za-zÀ-ÿ\s.,:;?!'’()\-]", spoken(text))))


def _plain(text: str) -> list[str]:
    """Return the words of a text in one form. ``|`` stands where a sentence or a part ends."""
    text = spoken(text).lower().replace("per cent", "percent").replace("’", "'")
    text = re.sub(r"[.,:;?!()]", " | ", text).replace("-", " ")
    said = re.findall(r"[a-zà-ÿ']+|\|", text)
    # British English says "two hundred and five".
    return [
        w
        for i, w in enumerate(said)
        if not (w == "and" and i and said[i - 1] in ("hundred", "thousand") and said[i + 1 : i + 2]
                and said[i + 1] in _NUMBER_WORDS)
    ]  # fmt: skip


def numbers(text: str) -> list[str]:
    """Return each number of a text in one form, in the order of the text.

    Examples
    --------
    >>> numbers("91% is 0.91") == numbers("ninety-one percent is zero point nine one")
    True
    """
    found: list[list[str]] = [[]]
    for word in _plain(text):
        if word in _NUMBER_WORDS:
            found[-1].append(word)
            if word == "percent":
                found.append([])
        elif found[-1]:
            found.append([])
    # "plus", "minus", "point" and "percent" alone are normal words.
    signs = {"plus", "minus", "point", "percent", "oh"}
    return [" ".join(n) for n in found if set(n) - signs]


@dataclass(frozen=True)
class Comparison:
    """What is different between the ordered and the heard text.

    Attributes
    ----------
    expected, found : tuple of str
        The numbers of both texts.
    right : tuple of bool
        For each expected number: was it heard?
    extra : tuple of str
        Heard but not ordered.
    word_errors : float
        Word error rate: wrong, lost and added words for each ordered word. 0 is perfect.
    """

    expected: tuple[str, ...]
    found: tuple[str, ...]
    right: tuple[bool, ...]
    extra: tuple[str, ...]
    word_errors: float

    @property
    def missing(self) -> tuple[str, ...]:
        """Return the numbers that were ordered but not heard."""
        return tuple(n for n, ok in zip(self.expected, self.right, strict=True) if not ok)


def _distance(a: list[str], b: list[str]) -> int:
    """Return the smallest number of changes that turn one list into the other (Levenshtein)."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1]


def compare(ordered: str, heard: str) -> Comparison:
    """Compare the text that was ordered with the text that was heard.

    Raises
    ------
    ValueError
        If the ordered text has no words.
    """
    want, got = numbers(ordered), numbers(heard)
    steps = SequenceMatcher(None, want, got, autojunk=False).get_opcodes()
    right = tuple(tag == "equal" for tag, i, j, _, _ in steps for _ in range(i, j))
    extra = tuple(n for tag, _, _, i, j in steps if tag != "equal" for n in got[i:j])
    a, b = ([w for w in _plain(t) if w != "|"] for t in (ordered, heard))
    if not a:
        raise ValueError("the ordered text has no words")
    return Comparison(tuple(want), tuple(got), right, extra, _distance(a, b) / len(a))
