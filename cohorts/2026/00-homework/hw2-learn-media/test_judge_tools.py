"""Tests of judge_tools.py. They need no key, no GPU and no money.

Run them from the main folder of the repository::

    uv run --with pytest --extra notebooks --with "scikit-learn>=1.5" \
        pytest cohorts/2026/00-homework/hw2-learn-media/test_judge_tools.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
pytest.importorskip("sklearn", reason="scikit-learn is not installed")

import judge_tools as jt  # noqa: E402
from pydantic_ai.exceptions import ModelHTTPError  # noqa: E402
from pydantic_ai.messages import ModelResponse, ToolCallPart  # noqa: E402
from pydantic_ai.models.function import FunctionModel  # noqa: E402

ASK = [
    "Is it separated?",
    "Two dashed lines?",
    "Dots in the street?",
    "Two rings?",
    jt.SVM_EXTRA_QUESTION,
]
EXPECTED = (True, True, False, True, False)


@pytest.fixture(scope="module")
def controls():
    return jt.svm_controls()


def judge(tmp_path, reply, name="a/model"):
    """A judge whose model is played. ``reply`` gets the number of the call and all messages."""
    calls = []

    def play(messages, info):
        calls.append(messages)
        found = reply(len(calls), messages)
        if isinstance(found, Exception):
            raise found
        rows = [{"question": n, "seen": "something", "answer": a} for n, a in found]
        return ModelResponse([ToolCallPart(info.output_tools[0].name, {"response": rows})])

    async def no_wait(_):
        return None

    made = jt.Judge(FunctionModel(play), name, tmp_path / "memory.json", sleep=no_wait)
    return made, calls


def right(*_):
    return [(1, "yes"), (2, "yes"), (3, "no"), (4, "yes"), (5, "no")]


def look(made, png=b"png", turn=0):
    return asyncio.run(made.look(png, ASK, turn))


def test_each_control_has_the_mistake_that_its_name_says(controls):
    assert {c.name: c.answers for c in controls} == {
        "right-1": EXPECTED,
        "right-2": EXPECTED,
        "line-joins-the-groups": (False, True, True, True, False),
        "line-in-the-wrong-place": (False, True, True, True, False),
        "one-dashed-line": (True, False, None, True, False),
        "dot-in-the-street": (True, True, True, True, False),
        "three-rings": (True, True, False, False, False),
        "one-ring": (True, True, False, False, False),
        "extra-group": (True, True, False, True, True),
    }


def test_the_controls_are_always_the_same_and_all_different(controls):
    again = jt.svm_controls()
    assert [c.png for c in again] == [c.png for c in controls]
    assert len({c.png for c in controls}) == len(controls)


def test_the_judge_sees_questions_but_never_the_right_answers(tmp_path):
    made, calls = judge(tmp_path, right)
    assert look(made)["answers"] == ["yes", "yes", "no", "yes", "no"]
    text = calls[0][0].parts[0].content[0]
    assert text == "\n".join(f"{n}. {q}" for n, q in enumerate(ASK, 1))


def test_the_same_question_is_asked_once_also_after_a_restart(tmp_path):
    first, calls = judge(tmp_path, right)
    look(first)
    second, more = judge(tmp_path, right)
    look(second)
    assert (len(calls), len(more)) == (1, 0)
    look(second, turn=1)
    look(second, png=b"another")
    assert len(more) == 2


def test_a_changed_question_is_asked_again(tmp_path):
    made, calls = judge(tmp_path, right)
    look(made)
    asyncio.run(made.look(b"png", [*ASK[:4], "Three rings?"]))
    assert len(calls) == 2


def test_a_busy_model_is_asked_again_and_no_other_one(tmp_path):
    busy = ModelHTTPError(529, "a/model", "overloaded")
    made, calls = judge(tmp_path, lambda n, _: busy if n < 3 else right())
    assert "error" not in look(made)
    assert len(calls) == 3


def test_a_model_that_is_gone_gives_an_error_that_is_not_remembered(tmp_path):
    made, calls = judge(tmp_path, lambda n, _: ModelHTTPError(404, "a/model", "no such model"))
    assert "404" in look(made)["error"]
    look(made)
    assert len(calls) == 2


def test_an_incomplete_answer_is_sent_back(tmp_path):
    made, calls = judge(tmp_path, lambda n, _: right()[:3] if n == 1 else right())
    assert len(look(made)["answers"]) == 5
    assert len(calls) == 2


def test_calls_that_run_together_lose_nothing(tmp_path):
    made, _ = judge(tmp_path, right)

    async def many():
        await asyncio.gather(*[made.look(str(n).encode(), ASK) for n in range(12)])

    asyncio.run(many())
    assert len(json.loads((tmp_path / "memory.json").read_text())) == 12


@pytest.mark.parametrize(
    ("answers", "result"),
    [
        (["yes", "yes", "no", "yes", "no"], "PASS"),
        (["yes", "yes", "no", "yes", "yes"], "RETRY"),
        (["yes", "yes", "no", "yes", "unsure"], "RETRY"),
    ],
)
def test_code_gives_the_verdict(answers, result):
    assert jt.verdict(answers, EXPECTED) == result


def test_no_answer_is_not_a_mistake_of_the_picture():
    good, bad = {"answers": ["yes", "yes", "no", "yes", "no"]}, {"answers": ["no"] * 5}
    gone = {"error": "busy"}
    assert jt.final_verdict([good, good], EXPECTED) == "PASS"
    assert jt.final_verdict([good, gone], EXPECTED) == "OPEN"
    assert jt.final_verdict([gone, bad], EXPECTED) == "RETRY"
    assert jt.final_verdict([], EXPECTED) == "OPEN"


def test_an_answer_too_few_is_no_verdict():
    with pytest.raises(ValueError, match="exactly one"):
        jt.verdict(["yes"], EXPECTED)


def looks(controls, answer):
    return [{"answers": answer(c), "tokens": 10} for c in controls]


def test_lazy_judges_fail_the_controls(controls):
    def perfect(c):
        return ["yes" if a else "no" for a in c.answers]

    best = jt.score(controls, looks(controls, perfect), EXPECTED)
    assert (best["false_pass"], best["false_retry"]) == (0, 0)
    assert best["right_answers"] == best["all_answers"] == 44  # one question makes no sense

    blind = jt.score(
        controls, looks(controls, lambda c: ["yes", "yes", "no", "yes", "no"]), EXPECTED
    )
    assert blind["false_pass"] == 7
    always_yes = jt.score(controls, looks(controls, lambda c: ["yes"] * 5), EXPECTED)
    assert always_yes["false_retry"] == 2


def test_a_model_with_errors_or_wrong_passes_can_never_win():
    good = {"errors": 0, "false_pass": 0, "right_answers": 20, "tokens": 900}
    scores = {
        "silent": good | {"errors": 8, "right_answers": 0, "tokens": 0},
        "careless": good | {"false_pass": 1, "right_answers": 30},
        "good": good,
        "better": good | {"right_answers": 25},
    }
    assert jt.best_model(scores) == "better"
    with pytest.raises(ValueError, match="No model"):
        jt.best_model({"silent": scores["silent"], "careless": scores["careless"]})


def test_an_empty_form_is_written_and_counts_only_when_it_is_full(tmp_path):
    path = tmp_path / "labels.json"
    assert jt.read_labels(path, ["a", "b"], 4) == {}
    form = json.loads(path.read_text())
    form["a"] = {"answers": "yyny", "use": "y", "note": ""}
    path.write_text(json.dumps(form))
    assert jt.read_labels(path, ["a", "b"], 4) == {}
    assert jt.read_labels(path, ["a"], 4)["a"]["answers"] == "yyny"
    assert jt.read_labels(path, ["a", "c"], 4) == {}  # a new picture never removes an answer
    assert json.loads(path.read_text())["a"]["answers"] == "yyny"


@pytest.mark.parametrize("wrong", [{"answers": "yyn"}, {"answers": "yynx"}, {"use": "maybe"}])
def test_a_wrong_label_is_said(tmp_path, wrong):
    path = tmp_path / "labels.json"
    path.write_text(json.dumps({"a": {"answers": "yyny", "use": "y"} | wrong}))
    with pytest.raises(ValueError, match="a: write"):
        jt.read_labels(path, ["a"], 4)


@pytest.mark.parametrize(
    ("verdicts", "use", "left", "step"),
    [
        ({"a": "PASS", "b": "RETRY"}, {"a": "y", "b": "n"}, 2, "accept"),
        ({"a": "PASS"}, {"a": "n"}, 2, "again"),  # the person is above the judge
        ({"a": "RETRY"}, {"a": "y"}, 1, "again"),  # and the judge can stop a picture, too
        ({"a": "RETRY"}, {"a": "n"}, 0, "plot"),
        ({}, {}, 0, "plot"),
        # 31 December: the judge gave no answer for the only good picture. Do not pay for a new one.
        ({"a": "RETRY", "b": "OPEN"}, {"a": "n", "b": "y"}, 2, "ask"),
        ({"a": "PASS", "b": "OPEN"}, {"a": "y", "b": "y"}, 2, "accept"),
        ({"a": "OPEN"}, {"a": "n"}, 2, "again"),
    ],
)
def test_the_next_step(verdicts, use, left, step):
    assert jt.next_step(verdicts, use, left)["step"] == step


def test_the_questions_are_repaired_and_the_record_stays_as_it_is():
    right = (True, True, False, True)
    asks = ["Line?", "Dashed?", jt.SVM_STREET_QUESTION, "Two rings?"]
    record = [{"ask": a, "yes": y} for a, y in zip(asks, right, strict=True)]
    found = jt.svm_questions(record)
    assert [q["yes"] for q in found] == [*right, False]
    assert found[2]["ask"].endswith(jt.SVM_STREET_RULE)
    assert found[4]["ask"] == jt.SVM_EXTRA_QUESTION
    assert [q["ask"] for q in record] == asks


def test_changed_questions_of_learn_media_are_not_repaired_silently():
    with pytest.raises(ValueError, match="other questions now"):
        jt.svm_questions([{"ask": "New?", "yes": True}] * 4)
