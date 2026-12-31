"""A judge for pictures of lessons, and the proof that it can be trusted.

The judge answers yes or no questions about a picture. It never learns which answer is
right, and it does not decide anything: code compares its answers and gives the verdict.

Before it sees a real picture, it is tested with *controls*: pictures that code has drawn,
some right and some with one mistake. Code also works out the right answers for them, from
the same numbers that it draws. So the test needs no opinion.

Notes
-----
For users: a person is above the judge. Your answers stand in a labels file.

For developers: every answer is kept in a file under a name that is made from picture,
questions, instructions and model. The same question is asked and paid only once, and a
changed question is always asked again.

See Also
--------
media_tools.py : Makes the pictures.
test_judge_tools.py : The tests. They need no key and no GPU.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent, ModelRetry
from pydantic_ai.exceptions import ModelAPIError, UnexpectedModelBehavior
from sklearn.cluster import DBSCAN
from sklearn.svm import SVC

__all__ = [
    "Control",
    "Judge",
    "best_model",
    "final_verdict",
    "next_step",
    "SVM_EXTRA_QUESTION",
    "SVM_STREET_QUESTION",
    "SVM_STREET_RULE",
    "read_labels",
    "score",
    "svm_controls",
    "svm_questions",
    "verdict",
]

INSTRUCTIONS = """
You look at one picture from a lesson and answer questions about it.
Answer only from what is visible in this picture, not from what such a picture usually shows.
For each question, first write in one short sentence what you see, then answer yes or no.
If it cannot be seen clearly, answer unsure. The right answer can be yes or no.
""".strip()

# The four questions of learn-media do not see dots that a model has made up. On 31 December
# a picture with such dots passed three times. The right answer is "no".
SVM_EXTRA_QUESTION = (
    "Besides the one group of blue dots and the one group of green dots, "
    "is there another separate group of three or more dots?"
)

# The ringed dots of a right picture lie on the dashed lines. A judge took them for dots
# between the lines, also in a correct test picture, so the question has to name the rule.
SVM_STREET_QUESTION = "Are there dots between the two dashed lines?"
SVM_STREET_RULE = "A dot on a dashed line does not count."

BUSY = {429, 503, 529}
WAITS_S = (5, 10, 20, 40, 60, 60, 60, 60, 60)  # about 6 minutes, as in 04-judge-loop.ipynb


# --- Controls: pictures with known answers --------------------------------------------------


@dataclass(frozen=True)
class Control:
    """A picture that code has drawn, with the right answers to the questions.

    An answer is None where the question makes no sense for this picture. It is not counted.
    """

    name: str
    png: bytes
    answers: tuple[bool | None, ...]


CHANGES: dict[str, dict[str, Any]] = {
    "right-1": {},
    "right-2": {"seed": 2},
    "line-joins-the-groups": {"turn": 90},
    "line-in-the-wrong-place": {"shift": 2.5},
    "one-dashed-line": {"edges": (1,)},
    "dot-in-the-street": {"intruder": True},
    "three-rings": {"rings": 3},
    "one-ring": {"rings": 1},
    "extra-group": {"extra": True},
}


def svm_questions(record: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Repair the questions of ``svm.widest-street`` until learn-media has done it itself.

    Parameters
    ----------
    record : sequence of mapping
        The questions of learn-media, each with ``ask`` and ``yes`` (the right answer).

    Returns
    -------
    list of dict
        The same questions, with the rule for dots on a line and with the fifth question.

    Raises
    ------
    ValueError
        If learn-media has changed its questions. Then this repair has to be looked at again.
    """
    asks = [q["ask"] for q in record]
    if len(asks) != 4 or asks[2] != SVM_STREET_QUESTION:
        raise ValueError(f"learn-media has other questions now, look at svm_questions: {asks}")
    clear = [dict(q) for q in record]
    clear[2]["ask"] = f"{SVM_STREET_QUESTION} {SVM_STREET_RULE}"
    return [*clear, {"ask": SVM_EXTRA_QUESTION, "yes": False}]


def svm_controls(changes: Mapping[str, dict[str, Any]] = CHANGES) -> list[Control]:
    """Draw the controls for the idea ``svm.widest-street``.

    Parameters
    ----------
    changes : mapping, optional
        For each name the change that makes the picture wrong.

    Returns
    -------
    list of Control
        The answers belong to the four questions of the idea, in their order, and to
        ``SVM_EXTRA_QUESTION`` after them.
    """
    return [Control(name, *_street(**change)) for name, change in changes.items()]


def _street(
    *,
    seed: int = 1,
    turn: float = 0,
    shift: float = 0,
    edges: tuple[int, ...] = (-1, 1),
    intruder: bool = False,
    rings: int = 2,
    extra: bool = False,
) -> tuple[bytes, tuple[bool | None, ...]]:
    """Draw one street, and answer the five questions from the numbers of the drawing."""
    points, groups, model = _groups(seed)
    normal, offset = model.coef_[0], model.intercept_[0]
    half = 1 / np.linalg.norm(normal)  # half of the width of the street
    normal = normal * half
    foot = -normal * offset * half
    ringed = list(model.support_)
    if intruder:
        points = np.vstack([points, foot + 0.45 * half * normal + 0.8 * _left(normal)])
        groups = np.append(groups, 1)
    if extra:  # smaller, like those that the picture model made up
        spots = 0.32 * np.random.default_rng(seed).standard_normal((10, 2)) + (3.6, 4.1)
        points = np.vstack([points, np.clip(spots, None, 4.8)])
        groups = np.append(groups, [1] * len(spots))
    others = [i for i in np.argsort(-np.abs((points - foot) @ normal)) if i not in ringed]
    ringed = (ringed + others)[:rings]

    angle = np.radians(turn)
    spin = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    normal, foot = spin @ normal, foot + shift * normal  # the line moves, the dots stay
    away = (points - foot) @ normal

    figure = Figure(figsize=(10.24, 10.24), dpi=100, facecolor="white")
    FigureCanvasAgg(figure)
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set(xlim=(-5, 5), ylim=(-5, 5))
    axes.axis("off")
    for level in (0, *edges):
        ends = np.array([foot + level * half * normal + s * 20 * _left(normal) for s in (-1, 1)])
        style = {"lw": 7} if level == 0 else {"lw": 3.5, "ls": (0, (3, 2))}
        axes.plot(*ends.T, color="#222222", **style)
    for group, colour in enumerate(("#1f6fd8", "#2a9d50")):
        axes.scatter(*points[groups == group].T, s=360, color=colour, zorder=3)
    axes.scatter(*points[ringed].T, s=1150, facecolor="none", edgecolor="#d64545", lw=4, zorder=4)
    out = io.BytesIO()
    figure.savefig(out, format="png", metadata={"Software": None})

    left, right = away[groups == 0], away[groups == 1]
    separates = left.max() < 0 < right.min() or right.max() < 0 < left.min()
    between = bool((np.abs(away) < half * 0.98).any())
    both = set(edges) == {-1, 1}
    more = any(_clusters(points[groups == g], least=3) > 1 for g in (0, 1))
    return out.getvalue(), (
        bool(separates), both, between if both else None, len(ringed) == 2, more,
    )  # fmt: skip


APART = 1.2  # dots with a larger gap than this look like two groups


def _clusters(points: np.ndarray, least: int = 1) -> int:
    """Count the groups of at least ``least`` dots; a chain of small gaps joins a group."""
    names = DBSCAN(eps=APART, min_samples=1).fit_predict(points)
    return int((np.bincount(names) >= least).sum())


def _left(normal: np.ndarray) -> np.ndarray:
    return np.array([-normal[1], normal[0]])


def _groups(seed: int) -> tuple[np.ndarray, np.ndarray, SVC]:
    """Return two groups whose picture nobody can misread: two dots on the edges, no near miss."""
    random = np.random.default_rng(seed)
    groups = np.repeat([0, 1], 16)
    for _ in range(5000):
        middles = np.array([(-2.2, -1.4), (2.2, 1.4)])[groups]
        points = middles + 0.8 * random.standard_normal((32, 2))
        model = SVC(kernel="linear", C=1e6, tol=1e-7).fit(points, groups)
        beside = np.abs(model.decision_function(points)) - 1
        gap = np.delete(beside, model.support_).min() / np.linalg.norm(model.coef_)
        wide = 1 / np.linalg.norm(model.coef_) > 0.6
        one = all(_clusters(points[groups == g]) == 1 for g in (0, 1))
        high = points[:, 1].max() < 2.7  # room for the extra group
        clear = len(model.support_) == 2 and wide and gap > 0.3 and one and high
        if clear and np.abs(points).max() < 4.6:
            return points, groups, model
    raise RuntimeError("No clear picture was found.")  # pragma: no cover


# --- The judge ------------------------------------------------------------------------------


class Answer(BaseModel):
    """The answer to one question. What was seen comes first, so it is not made up after."""

    question: int = Field(description="number of the question, beginning with 1")
    seen: str = Field(min_length=3, max_length=400, description="what is visible, in one sentence")
    answer: Literal["yes", "no", "unsure"]


class Judge:
    """One pinned model that answers questions about pictures.

    There is no second model that helps out when the first one is busy. It would be a judge
    that nobody has tested.

    Parameters
    ----------
    model : pydantic_ai model
        The model.
    name : str
        Its full name. It goes into the record.
    memory : Path
        A JSON file that keeps all answers.
    sleep : callable, optional
        Only tests need it.
    """

    def __init__(
        self, model: Any, name: str, memory: Path, *, sleep: Callable[[float], Any] = asyncio.sleep
    ) -> None:
        self.name, self.memory, self._sleep = name, Path(memory), sleep
        self._agent = Agent(
            model, name="picture_judge", instructions=INSTRUCTIONS, output_type=list[Answer],
            deps_type=int, retries=2,
        )  # fmt: skip

        @self._agent.output_validator
        def each_question_once(ctx: Any, found: list[Answer]) -> list[Answer]:
            if sorted(a.question for a in found) != list(range(1, ctx.deps + 1)):
                raise ModelRetry(f"Answer each of the {ctx.deps} questions exactly once.")
            return found

    async def look(self, png: bytes, questions: Sequence[str], turn: int = 0) -> dict[str, Any]:
        """Ask the questions about one picture, or take the answers from the memory.

        Parameters
        ----------
        png : bytes
            The picture.
        questions : sequence of str
            Only the questions. Never give the right answers to a judge.
        turn : int, default=0
            Another number asks the same again, to see if the judge is stable.

        Returns
        -------
        dict
            ``answers`` (list of "yes", "no" or "unsure"), ``seen`` and ``tokens``. When the
            model gave no usable answer, ``error`` instead. An error is not remembered.
        """
        order = {
            "picture": hashlib.sha256(png).hexdigest(),
            "questions": list(questions),
            "instructions": INSTRUCTIONS,
            "model": self.name,
            "turn": turn,
        }
        key = hashlib.sha256(json.dumps(order, sort_keys=True).encode()).hexdigest()[:16]
        if known := _read(self.memory).get(key):
            return known
        text = "\n".join(f"{n}. {q}" for n, q in enumerate(questions, 1))
        prompt = [text, BinaryContent(data=png, media_type="image/png")]
        try:
            result = await self._ask(prompt, len(questions))
        except (ModelAPIError, UnexpectedModelBehavior) as error:
            return {"error": f"{type(error).__name__}: {str(error)[:200]}"}
        found = sorted(result.output, key=lambda a: a.question)
        answer = {
            "model": self.name,
            "picture": order["picture"],
            "questions": order["questions"],
            "turn": turn,
            "answers": [a.answer for a in found],
            "seen": [a.seen for a in found],
            "tokens": result.usage.total_tokens,
        }
        # No await between reading and writing, so calls that run together lose nothing.
        _write(self.memory, {**_read(self.memory), key: answer})
        return answer

    async def _ask(self, prompt: list[Any], questions: int) -> Any:
        for wait in (*WAITS_S, None):
            try:
                return await self._agent.run(prompt, deps=questions)
            except ModelAPIError as error:
                if getattr(error, "status_code", None) not in BUSY or wait is None:
                    raise
                print(f"{self.name} is busy, asking again in {wait} s")
                await self._sleep(wait)
        raise AssertionError("The last wait is None, so this is never reached.")


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _write(path: Path, value: dict[str, Any]) -> None:
    """Write the whole file or nothing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(path)


# --- Decisions, all in code -----------------------------------------------------------------


def verdict(answers: Sequence[str], expected: Sequence[bool | None]) -> str:
    """Return ``PASS`` only if every answer is the expected one. "unsure" is never enough."""
    if len(answers) != len(expected):
        raise ValueError("Each question needs exactly one answer.")
    fits = (a == ("yes" if e else "no") for a, e in zip(answers, expected, strict=True))
    return "PASS" if all(fits) else "RETRY"


def final_verdict(looks: Sequence[dict[str, Any]], expected: Sequence[bool | None]) -> str:
    """Put several looks at one picture together.

    Returns
    -------
    str
        ``RETRY`` if one look found a mistake, ``PASS`` if every look passed, and ``OPEN`` if a
        look has no answer. No answer is not a mistake of the picture.
    """
    if not looks:
        return "OPEN"
    answered = [verdict(one["answers"], expected) for one in looks if "error" not in one]
    if "RETRY" in answered:
        return "RETRY"
    return "PASS" if len(answered) == len(looks) else "OPEN"


def score(
    controls: Sequence[Control], looks: Sequence[dict[str, Any]], expected: Sequence[bool]
) -> dict[str, Any]:
    """Compare a judge with the controls.

    Returns
    -------
    dict
        ``errors``, ``false_pass`` (a wrong picture was let through, the worse mistake),
        ``false_retry``, ``right_answers`` of ``all_answers``, and ``tokens``.
    """
    result = dict.fromkeys(
        ("errors", "false_pass", "false_retry", "right_answers", "all_answers", "tokens"), 0
    )
    for control, look in zip(controls, looks, strict=True):
        if "error" in look:
            result["errors"] += 1
            continue
        good = control.answers == tuple(expected)
        passed = verdict(look["answers"], expected) == "PASS"
        result["false_pass"] += passed and not good
        result["false_retry"] += good and not passed
        for said, true in zip(look["answers"], control.answers, strict=True):
            if true is not None:
                result["all_answers"] += 1
                result["right_answers"] += said == ("yes" if true else "no")
        result["tokens"] += look["tokens"]
    return result


def best_model(scores: Mapping[str, dict[str, Any]]) -> str:
    """Choose by fewest wrong passes, then most right answers, then fewest tokens.

    Raises
    ------
    ValueError
        If no model may judge: each one gave an error or let a wrong picture through.
    """
    able = {m: s for m, s in scores.items() if not s["errors"] and not s["false_pass"]}
    if not able:
        raise ValueError(f"No model may judge. Look at the scores: {dict(scores)}")
    return min(able, key=lambda m: (-able[m]["right_answers"], able[m]["tokens"], m))


def read_labels(path: Path, pictures: Sequence[str], questions: int) -> dict[str, Any]:
    """Read the answers of a person, and write an empty form if there is none yet.

    Parameters
    ----------
    path : Path
        A JSON file: for each picture ``answers`` such as ``"ynny"``, ``use`` ("y" or "n"),
        and a ``note``.
    pictures : sequence of str
        The names of the pictures.
    questions : int
        How many questions each picture has.

    Returns
    -------
    dict
        The labels, or an empty dict if a ``?`` is left.

    Raises
    ------
    ValueError
        If an entry is wrong. A half form is never used.
    """
    form = {"answers": "?" * questions, "use": "?", "note": ""}
    labels = _read(path)
    if new := {p: dict(form) for p in pictures if p not in labels}:
        labels |= new
        _write(path, labels)
    mine = {p: labels[p] for p in pictures}
    for name, label in mine.items():
        given, use = str(label.get("answers")), str(label.get("use"))
        if len(given) != questions or set(given) - set("yn?") or use not in ("y", "n", "?"):
            raise ValueError(
                f"{path.name}, {name}: write {questions} times y or n, and use y or n."
            )
    if any("?" in label["answers"] + label["use"] for label in mine.values()):
        return {}
    return mine


def next_step(verdicts: Mapping[str, str], use: Mapping[str, str], rounds_left: int) -> dict:
    """Say what happens with an idea. A person is above the judge.

    Returns
    -------
    dict
        ``step`` is "accept", "ask", "again" or "plot", and ``pictures`` holds what it is about.
        "ask" comes before "again": a missing answer is cheaper than a new picture.
    """
    good = [p for p, v in verdicts.items() if v == "PASS" and use.get(p) == "y"]
    if good:
        return {"step": "accept", "pictures": good}
    if unknown := [p for p, v in verdicts.items() if v == "OPEN" and use.get(p) == "y"]:
        return {"step": "ask", "pictures": unknown}
    return {"step": "again" if rounds_left > 0 else "plot", "pictures": []}
