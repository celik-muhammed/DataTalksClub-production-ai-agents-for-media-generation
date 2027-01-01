"""Tests of media_tools.py. They need no key, no GPU and no money.

Run them from the main folder of the repository::

    uv run --with pytest --with-editable "$LEARN_MEDIA[data-science,nebius]" \
        pytest cohorts/2026/00-homework/hw2-learn-media/test_media_tools.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
pytest.importorskip("learn_media", reason="learn-media is not installed")

from learn_media import worker  # noqa: E402
from learn_media.machines import CloudError, JobInfo  # noqa: E402
from learn_media.nebius import _NotThere  # noqa: E402
from media_tools import MediaTools, Policy, close_lost_job, find_engine  # noqa: E402
from pydantic_ai import Agent, ModelRetry  # noqa: E402
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart  # noqa: E402
from pydantic_ai.models.function import FunctionModel  # noqa: E402

SVM, VOTE = "svm.widest-street", "nearest-neighbors.five-vote"
MAIN = HERE.parents[3]


class PaidMachine:
    """A machine that works at once in this process and costs one dollar per job."""

    name, fake, usd_per_hour, pause = "paid", False, 3600.0, 0.0

    def __init__(self, home: Path) -> None:
        self.home, self.started, self.trouble, self.empty = home, [], None, False

    def find(self, job: str, pack: Path) -> str | None:
        return job if job in self.started else None

    def start(self, job: str, pack: Path, store: Path) -> str:
        if self.trouble:
            raise CloudError(self.trouble)
        self.started.append(job)
        if self.empty:
            return job
        make = lambda task, plot: json.dumps(task).encode()  # noqa: E731
        worker.work(json.loads(pack.read_text()), store, lambda: make, fake=False)
        return job

    def look(self, job_id: str) -> JobInfo:
        if self.empty:
            return JobInfo("stopped", 0.0, "error", "NotEnoughResources: no machine is free")
        return JobInfo("done", 1.0)

    def stop(self, job_id: str) -> None: ...

    def bring(self, store, names, pack=None) -> None: ...


@pytest.fixture
def engine(tmp_path: Path) -> Path:
    """A copy of learn-media without its runs, so that no test can touch the real ones."""
    source = find_engine(MAIN / "out" / "learn-media", MAIN.parent / "learn-media")
    for name in ("topics", "learn-media.toml"):
        copy = shutil.copytree if (source / name).is_dir() else shutil.copy
        copy(source / name, tmp_path / name)
    return tmp_path


@pytest.fixture
def paid(tmp_path: Path) -> PaidMachine:
    return PaidMachine(tmp_path)


def make(engine: Path, machine: PaidMachine | None = None, **policy) -> MediaTools:
    values = {"ideas": (SVM, VOTE), "limit_usd": 100.0} | policy
    return MediaTools(
        engine, Policy(**values), dry=machine is None, say=lambda _: None,
        machine=(lambda folder, values: machine) if machine else None,
    )  # fmt: skip


def test_a_dry_wave_makes_both_ways_and_costs_nothing(engine):
    tools = make(engine)
    answer = tools.make_pictures([SVM], "the first look")
    assert (answer["state"], answer["ready"], answer["usd_of_this_call"]) == ("ready", 4, 0)
    assert {(p["way"], p["seed"]) for p in tools.pictures()} == {
        ("words", 101), ("words", 102), ("plot", 101), ("plot", 102),
    }  # fmt: skip
    assert all(p["fake"] for p in tools.pictures())


def test_the_same_order_is_paid_only_once_also_after_a_restart(engine, paid):
    first = make(engine, paid).make_pictures([SVM, VOTE], "both")
    again = make(engine, paid).make_pictures([VOTE, SVM], "both, other order")
    assert first["wave"] == again["wave"]
    assert (first["new"], first["usd_of_this_call"]) == (8, 1.0)
    assert (again["new"], again["usd_of_this_call"]) == (0, 0.0)
    assert len(paid.started) == 1
    assert make(engine, paid).spent() == 1.0


def test_a_larger_wave_makes_only_what_is_missing(engine, paid):
    tools = make(engine, paid)
    tools.make_pictures([SVM], "one")
    answer = tools.make_pictures([SVM, VOTE], "two")
    assert (answer["ready"], answer["new"]) == (8, 4)


def test_the_limit_counts_all_waves_together(engine, paid):
    # The worst case of one job is $1.56. After the first wave ($1.00) only $1.00 is left.
    tools = make(engine, paid, limit_usd=2.0)
    assert tools.make_pictures([SVM], "one")["state"] == "ready"
    answer = tools.make_pictures([VOTE], "two")
    assert answer["state"] == "refused"
    assert len(paid.started) == 1


def test_two_waves_at_the_same_time_cannot_spend_the_same_money(engine, paid):
    tools = make(engine, paid, limit_usd=2.0)
    with ThreadPoolExecutor(2) as pool:
        waves = pool.map(lambda idea: tools.make_pictures([idea], "now"), [SVM, VOTE])
        assert sorted(w["state"] for w in waves) == ["ready", "refused"]


def test_a_broken_cloud_reaches_the_person_and_the_wave_goes_on_later(engine, paid):
    tools = make(engine, paid)
    paid.trouble = "the login is over"
    with pytest.raises(CloudError, match="login"):
        tools.make_pictures([SVM], "one")
    assert tools.open_jobs()
    assert tools.spent() == pytest.approx(1.56)  # an open job counts with its worst case
    paid.trouble = None
    assert tools.make_pictures([SVM], "again")["state"] == "ready"
    assert not tools.open_jobs()
    assert tools.spent() == 1.0


def test_no_free_machine_stops_the_call_and_the_next_start_tries_again(engine, paid):
    paid.empty = True
    tools = make(engine, paid)
    answer = tools.make_pictures([SVM], "one")
    assert (answer["state"], answer["ready"]) == ("incomplete", 0)
    assert "NotEnoughResources" in answer["why"]
    assert tools.make_pictures([SVM], "the agent insists")["state"] == "refused"
    assert len(paid.started) == 1
    paid.empty = False  # a person has looked and starts the notebook again
    assert make(engine, paid).make_pictures([SVM], "again")["state"] == "ready"
    assert len(paid.started) == 2


def test_an_empty_job_that_was_left_open_leaves_room_for_one_more(engine, paid):
    """The night of 31 December: job 1 found no machine, job 2 was open when we stopped."""
    paid.empty = True
    make(engine, paid).make_pictures([SVM], "job 1")
    tools = make(engine, paid)
    look, paid.look = paid.look, lambda job: (_ for _ in ()).throw(CloudError("cut"))
    with pytest.raises(CloudError):
        tools.make_pictures([SVM], "job 2")
    paid.look = look
    after = make(engine, paid)
    start = paid.start

    def now_there_is_one(*order):
        paid.empty = False
        return start(*order)

    paid.start = now_there_is_one
    assert after.make_pictures([SVM], "job 2 ends empty, job 3 works")["state"] == "ready"
    assert len(paid.started) == 3


def test_a_deleted_job_is_named_and_a_person_can_close_it(engine, paid):
    look = paid.look

    def gone(job):
        raise _NotThere("nebius ai job get: NotFound")

    paid.empty, paid.look = True, gone
    with pytest.raises(CloudError, match="close JOB"):
        make(engine, paid).make_pictures([SVM], "one")
    (job,) = make(engine, paid).open_jobs()
    paid.look = look
    with pytest.raises(ValueError, match="still knows"):  # it may cost money, so it stays open
        close_lost_job(engine, job, 0.0, "x", machine=paid)
    paid.look = gone
    for usd, why in ((-1.0, "x"), (float("nan"), "x"), (0.0, " ")):
        with pytest.raises(ValueError, match="cost"):
            close_lost_job(engine, job, usd, why, machine=paid)
    close_lost_job(engine, job, 0.25, "deleted by hand", machine=paid)
    with pytest.raises(ValueError, match="no open job"):
        close_lost_job(engine, job, 0.0, "x", machine=paid)
    paid.empty, paid.look = False, look
    after = make(engine, paid)
    assert after.spent() == 0.25
    assert after.make_pictures([SVM], "again")["state"] == "ready"
    assert after.spent() == 1.25


def test_empty_jobs_have_an_end(engine, paid):
    paid.empty = True
    for _ in range(4):
        make(engine, paid, max_empty_jobs=2).make_pictures([SVM], "again")
    assert len(paid.started) == 2


def test_the_progress_can_be_read_while_a_notebook_runs(engine):
    tools = make(engine)
    tools.make_pictures([SVM], "x")
    assert "4 files to make" in tools.progress_file.read_text()


def test_an_open_wave_is_finished_before_another_one_begins(engine, paid):
    tools = make(engine, paid)
    paid.trouble = "the connection was cut"
    with pytest.raises(CloudError):
        tools.make_pictures([SVM], "one")
    paid.trouble = None
    with pytest.raises(ModelRetry, match=SVM):
        tools.make_pictures([SVM, VOTE], "a larger one")
    assert paid.started == []
    tools.make_pictures([SVM], "finish it")
    assert tools.make_pictures([SVM, VOTE], "now")["new"] == 4


def test_stand_ins_never_count_as_real_pictures(engine, paid):
    make(engine).make_pictures([SVM], "dry")
    real = make(engine, paid)
    assert real.pictures() == []
    assert real.make_pictures([SVM], "real")["new"] == 4


@pytest.mark.parametrize(
    ("ideas", "reason"),
    [([], "x"), ([SVM, SVM], "x"), (["pca.falling-bars"], "x"), (["../secret"], "x"), ([SVM], " ")],
)
def test_a_wrong_order_goes_back_to_the_agent(engine, paid, ideas, reason):
    with pytest.raises(ModelRetry):
        make(engine, paid).make_pictures(ideas, reason)
    assert paid.started == []


def test_a_wave_that_is_too_large_goes_back_to_the_agent(engine, paid):
    with pytest.raises(ModelRetry, match="at most 1"):
        make(engine, paid, max_ideas_per_wave=1).make_pictures([SVM, VOTE], "x")


def test_the_agent_never_gets_the_right_answers(engine):
    text = json.dumps(make(engine).read_idea(SVM))
    assert "between the two dashed lines?" in text
    assert "yes" not in text.split('"questions"')[1]


def test_the_price_is_named_before_and_is_zero_for_what_is_there(engine, paid):
    tools = make(engine, paid, limit_usd=2.0)
    before = tools.ask_price([SVM])
    assert (before["missing"], before["at_most_usd"]) == (4, 1.56)
    tools.make_pictures([SVM], "x")
    after = tools.ask_price([SVM])
    assert (after["missing"], after["at_most_usd"], after["left_of_limit_usd"]) == (0, 0, 1)


@pytest.mark.parametrize(
    "policy",
    [{"ideas": ()}, {"ideas": (SVM, SVM)}, {"ideas": ("no.such",)}, {"limit_usd": -1},
     {"limit_usd": float("nan")}, {"max_ideas_per_wave": 0}, {"max_empty_jobs": 0},
     {"project": "../x"},
     {"project": "a" * 13}, {"ways": ("magic",)}],
)  # fmt: skip
def test_wrong_limits_stop_before_an_agent_runs(engine, policy):
    with pytest.raises(ValueError):
        make(engine, **policy)


def test_a_wrong_folder_is_said_and_never_skipped(monkeypatch, engine):
    monkeypatch.setenv("LEARN_MEDIA", str(engine / "nothing"))
    with pytest.raises(FileNotFoundError, match="nothing"):
        find_engine(engine)


def test_a_whole_run_of_an_agent_is_written_down(engine):
    """A model that is played: it reads, asks for a forbidden idea, corrects itself."""
    script = [
        ("read_idea", {"idea": SVM}),
        ("make_pictures", {"ideas": ["svm.tube"], "reason": "a try"}),
        ("make_pictures", {"ideas": [SVM], "reason": "it is the only idea"}),
    ]

    def play(messages, info):
        step = sum(isinstance(m, ModelResponse) for m in messages)
        if step < len(script):
            return ModelResponse([ToolCallPart(*script[step])])
        return ModelResponse([TextPart("4 pictures are ready.")])

    tools = make(engine)
    result = Agent(FunctionModel(play), tools=tools.tools, retries=2).run_sync("Make them.")
    assert result.output == "4 pictures are ready."
    log = [json.loads(line) for line in tools.log_file.read_text().splitlines()]
    assert [e["tool"] for e in log] == ["read_idea"] + 3 * ["make_pictures"]
    assert [e["answer"].get("state") for e in log] == ["read", "sent back", "started", "ready"]
    assert log[-1]["asked"]["reason"] == "it is the only idea"


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.fspath(Path(__file__)), "-q"]))
