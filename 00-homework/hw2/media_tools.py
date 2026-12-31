"""Tools with which an agent makes pictures through the engine of learn-media.

The engine (https://github.com/celik-muhammed/learn-media) already computes the facts,
plans jobs, counts the money, and goes on after a stop. This module adds only what an
agent needs: three tools, one limit for all of its waves together, and a log.

A *wave* is one call of ``make_pictures``. Its name comes from its content, so the same
order is the same run: asking twice makes nothing twice and pays nothing twice.

Notes
-----
For users: the agent never sees a picture. Its tools say so in every answer.

For developers: the module holds no GPU, price or retry logic. When something of that
kind is missing, it belongs into the engine.

See Also
--------
test_media_tools.py : The tests. They need no key, no GPU and no money.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import math
import os
import sys
import tempfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from learn_media import price, run, settings, tasks
from learn_media.jobs import Book
from learn_media.machines import CloudError, DryRun, Machine
from learn_media.nebius import Nebius, _NotThere
from learn_media.report import build
from learn_media.store import Store
from learn_media.topic import Topic
from pydantic_ai import ModelRetry

__all__ = ["MediaTools", "Policy", "close_lost_job", "find_engine"]

NOT_SEEN = "Nobody has looked at these pictures yet. Do not describe them."


@dataclass(frozen=True)
class Policy:
    """What the agent may do. The code keeps these limits, not the prompt.

    Parameters
    ----------
    ideas : tuple of str
        The ideas that the agent may use, by their id in ``ideas.jsonl``.
    limit_usd : float
        The most that all waves of this project together may cost, open jobs included.
    max_ideas_per_wave : int, default=5
        How many ideas one call may ask for.
    seeds : tuple of int, default=(101, 102)
        One picture is made per idea, way and seed. These are the seeds of the pilot of
        learn-media, so the pilot takes these pictures over and does not pay again.
    ways : tuple of str, default=("words", "plot")
        ``"words"`` gives the model only the prompt, ``"plot"`` also the exact plot.
    max_empty_jobs : int, default=6
        After so many jobs in a row without a new picture, a wave starts no more jobs.
        One call never starts another job after an empty one: a person looks first.
    project : str, default="hw2"
        The beginning of the name of every wave. The limit counts per project.
    changes : dict, optional
        More values that win over ``learn-media.toml``, such as ``{"gpu": {...}}``.

    Raises
    ------
    ValueError
        If a value cannot work.
    """

    ideas: tuple[str, ...]
    limit_usd: float
    max_ideas_per_wave: int = 5
    max_empty_jobs: int = 6
    seeds: tuple[int, ...] = (101, 102)
    ways: tuple[str, ...] = ("words", "plot")
    project: str = "hw2"
    changes: dict[str, dict[str, Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.ideas or len(set(self.ideas)) != len(self.ideas):
            raise ValueError("ideas: give at least one id, and each id only once.")
        if not self.limit_usd >= 0:  # also refuses nan
            raise ValueError("limit_usd: give 0 or more.")
        if self.max_ideas_per_wave < 1:
            raise ValueError("max_ideas_per_wave: give 1 or more.")
        if not 1 <= self.max_empty_jobs <= 10:  # the engine takes no more than 10
            raise ValueError("max_empty_jobs: give 1 to 10.")
        # The name of a wave is "<project>-[dry-]<8 signs>", and the engine takes 32 signs.
        name = self.project
        if not (name.isascii() and name.isalnum() and name.islower() and name[0].isalpha()):
            raise ValueError("project: use small letters and digits, a letter first.")
        if len(name) > 12:
            raise ValueError("project: use at most 12 signs.")


def find_engine(*places: Path) -> Path:
    """Return the first folder that holds learn-media.

    Parameters
    ----------
    *places : Path
        Folders to try after the one in the variable ``LEARN_MEDIA``.

    Returns
    -------
    Path
        The folder with ``learn-media.toml``.

    Raises
    ------
    FileNotFoundError
        If none of them holds it. A wrong ``LEARN_MEDIA`` is never skipped silently.
    """
    named = os.environ.get("LEARN_MEDIA")
    tried = [Path(named).expanduser()] if named else [Path(p) for p in places]
    for place in tried:
        if (place / "learn-media.toml").is_file():
            return place.resolve()
    raise FileNotFoundError(
        "learn-media is not in: " + ", ".join(map(str, tried)) + ". Clone it, or set LEARN_MEDIA."
    )


class MediaTools:
    """Three tools for an agent: read an idea, ask the price, make pictures.

    Parameters
    ----------
    engine : Path
        The folder of learn-media.
    policy : Policy
        The limits.
    topic : str, default="data-science"
        A folder in ``topics/`` of the engine.
    dry : bool, default=True
        Make stand-ins marked FAKE on this computer. No GPU, no money.
    machine : callable, optional
        Returns the machine for a wave. Only tests need it.
    say : callable, default=print
        Gets a line for each step of a job. The lines also go into ``progress_file``,
        because a notebook that runs in the background shows nothing before its end.

    Raises
    ------
    ValueError
        If the policy names an idea that the topic does not have, or that cannot be used.
    """

    def __init__(
        self,
        engine: Path,
        policy: Policy,
        *,
        topic: str = "data-science",
        dry: bool = True,
        machine: Callable[[Path, settings.Settings], Machine] | None = None,
        say: Callable[[str], None] = print,
    ) -> None:
        self.engine, self.policy, self.dry, self._print = Path(engine), policy, dry, say
        self._look_first = ""  # why a person must look before another job starts
        self._topic = self.engine / "topics" / topic
        self._runs = self.engine / "runs"
        self._machine = machine or self._usual_machine
        self._prefix = f"{policy.project}-dry-" if dry else f"{policy.project}-"
        self.log_file = self._runs / f"{self._prefix}agent.jsonl"
        self.progress_file = self._runs / f"{self._prefix}progress.txt"
        self._store = Store(self.engine / "store", accept_fake=dry)

        # All ideas are planned once, here. So a wrong idea stops us before an agent runs.
        whole = Topic(self._topic)
        self._lines = _lines(whole.ideas_file)
        if unknown := [i for i in policy.ideas if i not in self._lines]:
            raise ValueError(f"The topic has no idea: {', '.join(unknown)}")
        self.settings = self._settings(whole, policy.limit_usd)
        with self._list_of(policy.ideas) as path:
            plan = tasks.plan(Topic(self._topic, path), self.settings, self._store)
        if plan.problems:
            why = "; ".join(f"{p.where}: {p.what}" for p in plan.problems)
            raise ValueError(f"These ideas cannot be used: {why}")
        self.plan = plan

    # The tools --------------------------------------------------------------------------

    def read_idea(self, idea: str) -> dict[str, Any]:
        """
        Read one idea: what the picture must show, and the questions that a judge will ask.
        """
        self._known("read_idea", {"idea": idea}, [idea])
        self._log("read_idea", {"idea": idea}, {"state": "read"})
        return self.about(idea)

    def ask_price(self, ideas: list[str]) -> dict[str, Any]:
        """
        Say how many pictures are missing for these ideas and what they would cost.
        Starts nothing and costs nothing.
        """
        self._known("ask_price", {"ideas": ideas}, ideas)
        wanted = {t.name for t in self.plan.tasks if t.idea in ideas}
        missing = [n for n in wanted if self._store.receipt(n) is None]
        cost, spent = price.of(len(missing), self.settings), self.spent()
        free = self.dry or not missing
        answer = {
            "pictures": len(wanted),
            "missing": len(missing),
            "likely_usd": 0.0 if free else round(cost.likely_usd, 2),
            "at_most_usd": 0.0 if free else round(cost.most_usd, 2),
            "left_of_limit_usd": round(max(0.0, self.policy.limit_usd - spent), 2),
        }
        self._log("ask_price", {"ideas": ideas}, answer)
        return answer

    def make_pictures(self, ideas: list[str], reason: str) -> dict[str, Any]:
        """
        Make all missing pictures for these ideas in one wave, and wait for them.
        A wave takes minutes and costs money, so put ideas that belong together into one call.
        Finished pictures are never made again. Say in one sentence why you start this wave.
        """
        asked = {"ideas": ideas, "reason": reason}
        self._known("make_pictures", asked, ideas)
        most = self.policy.max_ideas_per_wave
        if len(ideas) > most:
            raise self._back("make_pictures", asked, f"Ask for at most {most} ideas in one wave.")
        if not reason.strip():
            raise self._back("make_pictures", asked, "Say in one sentence why you start this wave.")
        if self._look_first:
            why = f"A person must look first: {self._look_first}"
            return self._log("make_pictures", asked, {"state": "refused", "why": why})
        try:
            with self._alone(), self._list_of(ideas) as path:
                topic = Topic(self._topic, path)
                name = self._name(topic)
                self._no_other_is_open(name, asked)
                # The engine counts one run. The other waves are taken off its limit first.
                left = max(0.0, self.policy.limit_usd - self.spent(without=name))
                tries = self._tries(Book(self._runs / name / "jobs"))
                values = self._settings(topic, left, tries)
                this = run.open_run(name, topic, values, self._runs, self._store)
                missing = sum(self._store.receipt(t.name) is None for t in this.plan.tasks)
                paid = this.book.spent()
                self._log("make_pictures", asked, {"wave": name, "state": "started"})
                run.go(this, self._machine(this.folder, values), self.say)
                report = build(this)
                Store(this.folder).write_json("report.json", report)
        except price.LimitError as error:
            # No other wording gets around the limit, so this is an answer and not a retry.
            return self._log("make_pictures", asked, {"state": "refused", "why": str(error)})
        except _NotThere as error:
            # Somebody deleted the job. Only a person can say what it has cost.
            jobs = ", ".join(self.open_jobs())
            why = (
                f"The cloud does not know a job of this wave any more. Open here: {jobs}. "
                f"Close it: python {Path(__file__).name} close JOB --usd COST --why REASON"
            )
            self._log("make_pictures", asked, {"state": "broken", "why": why})
            raise CloudError(why) from error
        except (CloudError, run.RunError, OSError) as error:
            self._log("make_pictures", asked, {"state": "broken", "why": str(error)})
            raise  # a person must look: log in, choose a bucket, or start again
        ready = report["ready"] == report["files"]
        answer = {
            "wave": name,
            "state": "ready" if ready else "incomplete",
            "ready": report["ready"],
            "wanted": report["files"],
            "new": missing - (report["files"] - report["ready"]),
            "usd_of_this_call": round(max(0.0, this.book.spent() - paid), 4),
            "note": NOT_SEEN,
        }
        if this.stopped_because:
            answer["why"] = self._look_first = this.stopped_because
        return self._log("make_pictures", asked, answer)

    # For the notebook, not for the agent ------------------------------------------------

    @property
    def tools(self) -> list[Callable[..., dict[str, Any]]]:
        """The three tools, ready for ``Agent(tools=...)``."""
        return [self.read_idea, self.ask_price, self.make_pictures]

    def about(self, idea: str) -> dict[str, Any]:
        """Return what ``read_idea`` returns, without a line in the log of the agent."""
        return {
            "idea": idea,
            "says": self.plan.ideas[idea].idea,
            "prompt": next(t.prompt for t in self.plan.tasks if t.idea == idea),
            "questions": [q["ask"] for q in self.plan.questions[idea]],
        }

    def pictures(self) -> list[dict[str, Any]]:
        """Return every finished picture of the allowed ideas, with the questions for a judge.

        The right answers are in ``expected``. Do not show them to the judge. Do not show
        ``way`` to a person who still has to label: who knows the way is no longer neutral.
        """
        found = []
        for task in self.plan.tasks:
            receipt = self._store.receipt(task.name)
            if receipt is None:
                continue
            questions = self.plan.questions[task.idea]
            found.append(
                {
                    "name": task.name,
                    "idea": task.idea,
                    "way": task.way,
                    "seed": task.seed,
                    "fake": receipt["fake"],
                    "path": self._store.path(f"images/{task.name}.png"),
                    "ask": [q["ask"] for q in questions],
                    "expected": [q["yes"] for q in questions],
                }
            )
        return sorted(found, key=lambda p: p["name"])  # an order that tells nothing

    def plot(self, idea: str) -> Path:
        """Return the exact plot of an idea. It is always right, and it costs nothing."""
        return self._store.path(f"plots/{self.plan.plots[idea]}.png")

    def spent(self, *, without: str | None = None) -> float:
        """Return the money of all waves, with the worst case of jobs that are still open."""
        return sum(Book(f / "jobs").spent() for f in self._waves() if f.name != without)

    def open_jobs(self) -> list[str]:
        """Return the names of jobs that this project has started or planned and not ended."""
        return [e["job"] for f in self._waves() for e in Book(f / "jobs").open()]

    def stop(self) -> int:
        """Stop all open jobs of this project, and return how many."""
        return sum(run.stop(f, self._machine(f, self.settings), self.say) for f in self._waves())

    # Inside -----------------------------------------------------------------------------

    def say(self, text: str) -> None:
        """Show a line, and add it with its time to the progress file."""
        self._print(text)
        self._runs.mkdir(parents=True, exist_ok=True)
        with self.progress_file.open("a", encoding="utf-8") as file:
            file.write(f"{datetime.now().astimezone():%H:%M:%S} {text}\n")

    def _tries(self, book: Book) -> int:
        """Allow one more job than the empty ones so far, open ones counted as empty.

        The engine alone would start a second job right after an empty one. When no machine
        is free, that is another half hour of waiting, and nobody has seen the reason.
        """
        opened = len(book.open())
        empty = 0
        for entry in reversed([e for e in book.all() if e["state"] == "ended"]):
            if entry["made"]:
                break
            empty += 1
        failed = max((len(why) for why in book.failures().values()), default=0)
        return min(max(empty, failed) + opened + 1, self.policy.max_empty_jobs)

    def _settings(self, topic: Topic, limit: float, tries: int = 1) -> settings.Settings:
        own = {
            "tries": tries,
            "limit_usd": limit,
            "seeds": list(self.policy.seeds),
            "ways": list(self.policy.ways),
        }
        return settings.load(
            self.engine / "learn-media.toml",
            {"image": topic.about.image},
            self.policy.changes,
            {"run": own},
        )

    def _usual_machine(self, folder: Path, values: settings.Settings) -> Machine:
        if self.dry:
            return DryRun(folder / "machine", minutes=values.gpu.max_minutes)
        return Nebius(values)

    def _back(self, tool: str, asked: dict[str, Any], why: str) -> ModelRetry:
        """Write a wrong order down, and return the error that tells the agent what to change."""
        self._log(tool, asked, {"state": "sent back", "why": why})
        return ModelRetry(why)

    def _known(self, tool: str, asked: dict[str, Any], ideas: Sequence[str]) -> None:
        if not ideas or len(set(ideas)) != len(ideas):
            raise self._back(tool, asked, "Name at least one idea, and each idea only once.")
        if wrong := [i for i in ideas if i not in self.policy.ideas]:
            allowed = ", ".join(self.policy.ideas)
            why = f"Not allowed: {', '.join(wrong)}. You may use: {allowed}."
            raise self._back(tool, asked, why)

    def _no_other_is_open(self, name: str, asked: dict[str, Any]) -> None:
        """A new wave does not know the pictures of an open one, so it could pay for them again."""
        for folder in self._waves():
            if folder.name != name and Book(folder / "jobs").open():
                ideas = ", ".join(_lines(folder / "topic" / "ideas.jsonl"))
                why = f"The wave {folder.name} is not finished. First ask again for: {ideas}."
                raise self._back("make_pictures", asked, why)

    def _name(self, topic: Topic) -> str:
        """Name a wave after everything that makes it another one, but not after its limit."""
        content = {
            "topic": topic.fingerprints,
            "image": self.settings.image.model_dump(),
            "seeds": self.policy.seeds,
            "ways": self.policy.ways,
        }
        text = json.dumps(content, sort_keys=True)
        return self._prefix + hashlib.sha256(text.encode()).hexdigest()[:8]

    def _waves(self) -> list[Path]:
        size = len(self._prefix) + 8
        found = self._runs.glob(f"{self._prefix}*/run.json")
        return sorted(p.parent for p in found if len(p.parent.name) == size)

    @contextmanager
    def _list_of(self, ideas: Sequence[str]) -> Iterator[Path]:
        """Give the engine a list of only these ideas, always in the order of the topic."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ideas.jsonl"
            path.write_text("".join(t for i, t in self._lines.items() if i in ideas), "utf-8")
            yield path

    @contextmanager
    def _alone(self) -> Iterator[None]:
        """One wave at a time. Else two waves could each see the money that only one may spend."""
        self._runs.mkdir(parents=True, exist_ok=True)
        with (self._runs / f"{self._prefix}lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _log(self, tool: str, asked: dict[str, Any], answer: dict[str, Any]) -> dict[str, Any]:
        """Add one line to the log of the agent, and hand the answer back."""
        when = datetime.now(UTC).isoformat(timespec="seconds")
        line = {"time": when, "tool": tool, "asked": asked, "answer": answer}
        self._runs.mkdir(parents=True, exist_ok=True)
        with self.log_file.open("a", encoding="utf-8") as log:
            log.write(json.dumps(line, ensure_ascii=False) + "\n")
        return answer


def close_lost_job(
    engine: Path, job: str, usd: float, why: str, *, machine: Machine | None = None
) -> dict[str, Any]:
    """Close a job in the books that is gone from the cloud, for example after a delete.

    Parameters
    ----------
    engine : Path
        The folder of learn-media.
    job : str
        The name of the job, such as ``hw2-21f906f3-002``.
    usd : float
        What it has cost. Look at Billing, Usage. 0 if it never got a machine.
    why : str
        The reason. It stays in the book.
    machine : Machine, optional
        Only tests need it.

    Returns
    -------
    dict
        The closed entry.

    Raises
    ------
    ValueError
        If the job is not open, the cloud still knows it, or a value is wrong. A job that the
        cloud still knows is never closed here, because it may cost money.
    """
    if not (math.isfinite(usd) and usd >= 0) or not why.strip():
        raise ValueError("Give the cost, 0 or more, and a reason.")
    book = Book(Path(engine) / "runs" / job.rpartition("-")[0] / "jobs")
    entry = next((e for e in book.open() if e["job"] == job), None)
    if entry is None:
        raise ValueError(f"There is no open job {job}.")
    machine = machine or Nebius(settings.load(Path(engine) / "learn-media.toml"))
    try:
        known = entry["id"] or machine.find(job, book.pack(entry))
        if known:
            machine.look(known)
            raise ValueError(f"The cloud still knows {job}. Start the notebook again instead.")
    except _NotThere:
        pass
    entry.update(
        state="ended", result="stopped", why=f"closed by a person: {why.strip()}",
        seconds=0.0, usd=usd, load_seconds=None, made=[], failed={},
    )  # fmt: skip
    book.save(entry)
    return entry


def _lines(path: Path) -> dict[str, str]:
    """Return the line of each idea by its id, unchanged. A broken line is left out."""
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            found[json.loads(line)["id"]] = line + "\n"
        except (ValueError, KeyError, TypeError):
            continue
    return found


def main(arguments: list[str] | None = None) -> int:
    """Close a lost job from the command line. Return 0 if it worked, else 1."""
    parser = argparse.ArgumentParser(description="Repair the book of jobs of the project.")
    close = parser.add_subparsers(required=True).add_parser(
        "close", help="close a job that is gone from the cloud"
    )
    close.add_argument("job", help="such as hw2-21f906f3-002")
    close.add_argument("--usd", type=float, required=True, help="what it cost, see Billing")
    close.add_argument("--why", required=True, help="the reason, it stays in the book")
    chosen = parser.parse_args(arguments)
    repo = Path(__file__).resolve().parents[2]
    try:
        engine = find_engine(repo / "out" / "learn-media", repo.parent / "learn-media")
        # The check asks for the job by its id. It needs the program nebius, but no bucket.
        close_lost_job(engine, chosen.job, chosen.usd, chosen.why)
    except (CloudError, ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{chosen.job} is closed with ${chosen.usd:.2f}. Start the notebook again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
