"""Make the recordings of a policy: order only what is missing, check, repair, and keep the proof.

The big picture::

    plan -> what is missing? -> Job 1 speaks a few, then it is cancelled on purpose
         -> what is missing now? -> Jobs for the rest -> check -> repair in another way -> proof

Notes
-----
For users: run it again with the same name after an error or a closed notebook. An ordered Job is
never ordered twice, and a finished recording is never made twice, also not by another run.

For developers: every decision is made from the files in the bucket and in the run folder, never
from the memory of this program. A wave of Jobs is written down before it is ordered. That is why a
restart at any moment takes the same way again.

See Also
--------
plan.py, checks.py, store.py : The pure parts, and the reading.
worker.py : Runs in the cloud.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ledger import Ledger, peak, read_json

import batch_jobs
from batch_costs import write_json
from spot_resume import save_json

from .checks import Result, Verdict, check
from .plan import Piece, Take, missing, parts, plan, repair, summary
from .policy import Policy
from .records import Record
from .store import STORE, Store

if TYPE_CHECKING:
    from batch_jobs import SpotBatch

__all__ = ["Studio", "estimate"]

WORKER = Path(__file__).with_name("worker.py")
START_S = 392  # homework 3: from the order of a Job to its first saved file
POLL_S = 10
AGAIN = ("Preempted", "NotEnoughResources")  # no fault of the program, so a new Job can help
LOG_LINES = 60  # of a failed Job, without progress bars


def estimate(
    takes: Sequence[Take], policy: Policy, price: float, start_s: float = START_S
) -> dict[str, float]:
    """Estimate Jobs, minutes and dollars before anything is ordered, for a store that is empty.

    ``usd_with_repairs`` has one more Job, because nobody knows before how many recordings fail.
    """
    jobs, work = policy.jobs, missing(takes, ())
    first = jobs.interrupt_after if 0 < jobs.interrupt_after < len(work) else 0
    groups = parts(work[first:], jobs)
    longest = start_s + max(map(len, groups), default=0) * jobs.seconds_per_text
    before = (start_s + first * jobs.seconds_per_text) if first else 0
    seconds = before + len(groups) * start_s + len(work[first:]) * jobs.seconds_per_text
    return {
        "jobs": len(groups) + bool(first),
        "minutes": round((before + longest) / 60, 1),
        "usd": round(seconds / 3600 * price, 2),
        "usd_with_repairs": round((seconds + start_s * bool(policy.repairs)) / 3600 * price, 2),
    }


class Studio(Ledger):
    """One run of one policy over the records.

    The steps are the same for every kind of media. Another kind changes the class attributes and the
    four small methods below them, see `clips.Clips`.

    Parameters
    ----------
    batch : SpotBatch
        The bucket and the run folder, from the course.
    records : sequence of Record
    policy : Policy
    price : float
        US dollars per GPU hour, see `factory.spot_price`.
    now, sleep : callable, optional
        Replaced in the tests.

    Raises
    ------
    ValueError
        If this run name already has another policy or other records.
    """

    FILES: tuple[tuple[Path, str], ...] = ((WORKER, "/inputs/worker.py"),)  # the first one starts
    FOLDER, MEDIA, FORM, ORDER = STORE, "voice.wav", Result, Take
    UNIT, STEP, TOOL, JUDGE = "recordings", "speak", "voice", "listen"
    LENGTH, DONE = "sound", "every text has a recording"

    def _plan(self) -> list[Take]:
        """Return the first try of every order."""
        return plan(self.records, self.policy)

    def _again(self, failed: Sequence[Take]) -> list[Take]:
        """Return every other way to make what failed."""
        return repair(failed, self.records, self.policy)

    def _check(self, take: Take, result: Any) -> Verdict:
        """Decide about one finished piece."""
        return check(take.piece.text, result, self.policy.checks)

    def _count(self) -> dict[str, Any]:
        """Count what was ordered."""
        return summary(self._plan())

    def __init__(
        self,
        batch: SpotBatch,
        records: Sequence[Record],
        policy: Policy,
        *,
        price: float,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        super().__init__(batch, policy.limits, price, now=now, sleep=sleep)
        self.records, self.policy = list(records), policy
        self.store = Store(batch, self.FOLDER, self.MEDIA, self.FORM)
        self.takes = self._plan()
        self.results: dict[str, Result] = {}
        self._verdicts: dict[str, Verdict] = {}
        self.logs: dict[str, list[str]] = {}  # label of a broken Job -> the end of its log
        known = read_json(batch.folder / "order.json")
        if known and known["order"] != self.order:
            raise ValueError(f"{batch.run_id!r} has other rules or texts. Choose a new run name.")

    @cached_property
    def order(self) -> str:
        """Return the fingerprint of the rules and of every text."""
        keys = [take.piece.key for take in self._plan()]
        return hashlib.sha256(json.dumps([self.policy.fingerprint(), keys]).encode()).hexdigest()

    # --- what is there ----------------------------------------------------------------------

    def refresh(self) -> None:
        """Look into the bucket for new recordings."""
        self.results = dict(self.store.look({take.piece.key for take in self.takes}))

    def verdict(self, take: Take) -> Verdict | None:
        """Return the decision about a take. None: there is no recording."""
        key = take.piece.key
        if key not in self._verdicts:
            if key not in self.results:
                return None
            self._verdicts[key] = self._check(take, self.results[key])
        return self._verdicts[key]

    def good(self, take: Take) -> bool:
        """Say whether nothing speaks against this take."""
        found = self.verdict(take)
        return found is not None and found.verdict != "RETRY"

    def final(self) -> dict[str, Take]:
        """Return the take that counts for each slot: the first good one, or else the last one."""
        best: dict[str, Take] = {}
        for take in self.takes:
            if take.slot not in best or not self.good(best[take.slot]):
                best[take.slot] = take
        return best

    def broken_limit(self) -> str | None:
        """Name the limit that is reached. The share of good first recordings is one of them."""
        if reason := super().broken_limit():
            return reason
        limits = self.policy.limits
        first = [t for t in self.takes if t.attempt == 1 and t.piece.key in self.results]
        first.sort(key=lambda t: self.results[t.piece.key].made_at)
        sample = first[: limits.sample]
        good = sum(map(self.good, sample))
        if len(sample) == limits.sample and good < limits.min_pass * len(sample):
            return f"quality: {good} of the first {len(sample)} {self.UNIT} are good"
        return None

    # --- the steps --------------------------------------------------------------------------

    def _send(self, label: str, pieces: Sequence[Piece], pause: int) -> str:
        """Put the order file into the bucket and start the Job, or find the Job of before."""
        folder = f"{self.batch.prefix}/{label}"
        lines = "".join(json.dumps(p.row(), ensure_ascii=False) + "\n" for p in pieces).encode()
        ticket = {
            "orders": f"{folder}/orders.jsonl",
            "sha256": hashlib.sha256(lines).hexdigest(),
            "recordings": str(len(pieces)),
        }
        self.batch.s3.put_object(Bucket=self.batch.bucket, Key=ticket["orders"], Body=lines)
        command = (
            f"{self.FILES[0][1]} /inputs/kids.csv --store {self.FOLDER} --out {folder} "
            f"--job {self.batch.run_id}/{label} --pause-after {pause}"
        )
        return self.batch.submit(label, [ticket], worker_command=command, extra_files=self.FILES)

    def _wave(self, name: str, pieces: Sequence[Piece], pause: int = 0) -> list[str]:
        """Order the Jobs of one wave. After a restart it is the same wave, with the same Jobs."""
        path = self.batch.folder / f"wave-{name}.json"
        wave = read_json(path)
        if not wave:
            groups = [pieces] if pause else parts(pieces, self.policy.jobs)
            wave = {f"{name}-{n}": [p.key for p in group] for n, group in enumerate(groups, 1)}
            write_json(path, wave)
        by_key = {take.piece.key: take.piece for take in self.takes}
        for label, keys in wave.items():
            self.jobs[label] = self._send(label, [by_key[key] for key in keys], pause)
        return list(wave)

    def _ordered(self, name: str) -> bool:
        return (self.batch.folder / f"wave-{name}.json").exists()

    def _wait(self, labels: Sequence[str], count: int | None = None) -> str | None:
        """Wait for the Jobs, or until they have saved `count` recordings."""
        jobs = {f"{self.batch.run_id}/{label}" for label in labels}

        def enough() -> bool:
            self.refresh()
            made = sum(result.job in jobs for result in self.results.values())
            return count is not None and made >= count

        reason = self.watch(labels, enough, POLL_S)
        self.refresh()
        if reason := reason or self.broken_limit():
            return f"stopped by the limit of {reason}"
        return self._broken(labels)

    def _broken(self, labels: Sequence[str]) -> str | None:
        """Name the Jobs whose program failed, and show their logs.

        The reasons are the codes of Nebius (https://docs.nebius.com/serverless/lifecycle). A new Job helps
        if the machine was taken away or none was free. Any other Job that saved nothing at all would
        fail again and cost money again, as in lesson 2.3.
        """
        made = {result.job for result in self.results.values()}
        for label in labels:
            job = self.look(label)
            reason = job.get("reason", "")  # a run from before 1 January 2027 has none
            if reason == "Preempted":
                print(
                    f"   {label}: Nebius took the machine away. That is the risk of the low price"
                )
            if (
                reason in AGAIN
                or job["state"] != "FAILED"
                or f"{self.batch.run_id}/{label}" in made
            ):
                continue
            if reason or job["started"] != job["created"]:
                self.logs[label] = self.log(label)
                print(f"\nThe end of the log of {label}:\n" + "\n".join(self.logs[label]) + "\n")
        if self.logs:
            return f"stopped, because a program failed: {', '.join(self.logs)}. Its log says why"
        return None

    def log(self, label: str) -> list[str]:
        """Return the last lines that a Job has printed."""
        command = ("ai", "job", "logs", self.jobs[label], "--since", "24h", "--tail", "500")
        try:
            lines = re.split(r"[\r\n]+", batch_jobs.cli(*command))
        except RuntimeError as error:  # without its log the run still has to end well
            return [f"Nebius gave no log: {error}"]
        return [line for line in lines if line.strip() and "%|" not in line][-LOG_LINES:]

    def _interrupt(self) -> str | None:
        """Let the first Job make a few recordings, then cancel it and keep a picture of them."""
        count, name = self.policy.jobs.interrupt_after, "first"
        gap = missing(self.takes, self.results)
        if not count or (len(gap) <= count and not self._ordered(name)):
            return None
        print(f"1. One Job speaks {count} of {len(gap)} texts, then it is cancelled on purpose")
        (label,) = self._wave(name, gap, pause=count)
        reason = self._wait([label], count)
        self.cancel(label)
        self.refresh()
        if not (self.batch.folder / "before.json").exists():
            save_json(self.batch, "before.json", self._made_by({label}))
        return reason

    def _made_by(self, labels: set[str] | None = None) -> dict[str, dict[str, str]]:
        """Return who made each recording of this run, when, and its fingerprint."""
        jobs = {f"{self.batch.run_id}/{label}" for label in (labels or self.jobs)}
        return {
            key: {"job": r.job, "sha256": r.sha256, "written": self.store.files.get(key, "")}
            for key, r in sorted(self.results.items())
            if r.job in jobs
        }

    def _make(self, name: str, takes: Sequence[Take]) -> str | None:
        """Order what is missing. If a Job lost its GPU, order the rest again."""
        for n in range(1 + self.policy.jobs.extra_rounds):
            wave, gap = f"{name}-{n}" if n else name, missing(takes, self.results)
            if not gap and not self._ordered(wave):
                return None
            print(f"   {wave}: {len(gap)} {self.UNIT} are missing")
            if reason := self._wait(self._wave(wave, gap)):
                return reason
        return None

    def _steps(self) -> str:
        self.refresh()
        if reason := self._interrupt() or self._make(self.STEP, self.takes):
            return reason
        failed = [take for take in self.final().values() if not self.good(take)]
        self.takes += (again := self._again(failed))
        self.refresh()  # an earlier run may have tried this already
        bad = {slot for slot, take in self.final().items() if not self.good(take)}
        again = [take for take in again if take.slot in bad]
        # After a restart an open repair goes on, also if some of it is good by now.
        if bad and len(bad) < self.policy.jobs.repair_from and not self._ordered("repair"):
            print(f"2. {len(bad)} {self.UNIT} are not good. That is too few for one more Job")
            made = self.results
            self.takes = [t for t in self.takes if t.attempt == 1 or t.piece.key in made]
        elif again:
            print(f"2. {len(bad)} {self.UNIT} are not good, try each one in every other way")
            if reason := self._make("repair", again):
                return reason
        lost = [take for take in self.final().values() if self.verdict(take) is None]
        return f"{len(lost)} {self.UNIT} are missing" if lost else self.DONE

    def run(self) -> dict[str, Any]:
        """Do all steps and return the summary. After any error all open Jobs are cancelled.

        A run that has a summary is over, also if a limit stopped it. Then this only reads it.

        Raises
        ------
        RuntimeError
            If a GPU hour costs more than the limit.
        """
        if finished := read_json(self.batch.folder / "summary.json"):
            print("This run is over, nothing is ordered. For a new run choose a new name.")
            proof = read_json(self.batch.folder / "evidence.json")
            self.jobs = {label: job["id"] for label, job in proof["jobs"].items()}
            self.takes = [self.ORDER.model_validate(t["take"]) for t in proof["takes"]]
            # The decisions stay as they were, also if the check has learned something since then.
            self._verdicts = {
                t["key"]: Verdict.model_validate(t["verdict"])
                for t in proof["takes"]
                if t["verdict"]
            }
            self.refresh()
            return finished
        if self.price_now > self.policy.limits.max_price:
            raise RuntimeError(
                f"Nothing started: a GPU hour costs ${self.price_now:.2f}, more than "
                f"${self.policy.limits.max_price:.2f}."
            )
        self.keep_price()
        if not (self.batch.folder / "order.json").exists():
            self.refresh()
            old = sorted(self.results)
            write_json(self.batch.folder / "order.json", {"order": self.order, "from_before": old})
        jobs = self.policy.jobs
        batch_jobs.JOB_TIMEOUT = f"{jobs.minutes}m"
        batch_jobs.PLATFORM, batch_jobs.PRESET = jobs.platform, jobs.preset
        try:
            outcome = self._steps()
        except BaseException:  # Ctrl+C too
            self.cancel_open()
            raise
        return self._report(outcome)

    # --- the proof --------------------------------------------------------------------------

    def events(self) -> list[dict[str, Any]]:
        """Return one line for each step: speaking, and then the verdict.

        The form is the one of the course's example engine (``events.jsonl``, version 1).
        """
        lines = []
        for take in self.takes:
            key, found = take.piece.key, self.verdict(take)
            base = {"schema_version": 1, "run_id": self.batch.run_id, "record_id": take.slot}
            base |= {"attempt": take.attempt, "call_id": key, "workload": "job"}
            if found is None:
                at = self.now().isoformat()
                lines.append(base | {"event_id": f"{key[:12]}-{take.attempt}-v", "timestamp": at,
                    "kind": "gpu_tool", "name": self.TOOL, "status": "failed", "cost_usd": 0.0,
                    "reasons": ["nothing was made"]})  # fmt: skip
                continue
            result = self.results[key]
            end = datetime.fromisoformat(result.made_at)
            paid = result.job.split("/")[0] == self.batch.run_id
            voice = datetime.fromtimestamp(end.timestamp() - result.listen_s, UTC).isoformat()
            rate = self.price / 3600 if paid else 0.0
            lines.append(base | {"event_id": f"{key[:12]}-{take.attempt}-v", "timestamp": voice,
                "kind": "gpu_tool", "name": self.TOOL, "t_gen_s": result.speak_s,
                "status": "ok" if paid else "cache_hit", "workload_id": result.job,
                "cost_usd": round(result.speak_s * rate, 8)})  # fmt: skip
            lines.append(base | {"event_id": f"{key[:12]}-{take.attempt}-j", "timestamp": result.made_at,
                "kind": "judge", "name": self.JUDGE, "t_gen_s": result.listen_s,
                "status": "retry" if found.verdict == "RETRY" else "ok", "workload_id": result.job,
                "verdict": {"UNCHECKED": None}.get(found.verdict, found.verdict),
                "judge_model": take.piece.listener or None, "reasons": list(found.problems),
                "cost_usd": round(result.listen_s * rate, 8)})  # fmt: skip
        return lines

    def _report(self, outcome: str) -> dict[str, Any]:
        """Write ``evidence.json``, ``events.jsonl`` and, as the last one, ``summary.json``."""
        before = read_json(self.batch.folder / "before.json")
        made = self._made_by()
        # Another Job, another fingerprint or a newer file: each one means that it was made again.
        again = [key for key, old in before.items() if made.get(key) != old]

        final = self.final()
        verdicts = Counter(
            v.verdict if (v := self.verdict(t)) else "MISSING" for t in final.values()
        )
        pieces = {take.piece.key for take in self.takes}
        from_before = set(read_json(self.batch.folder / "order.json")["from_before"])
        resumed = made.keys() - before.keys()
        result = {
            **self._count(),
            "policy": self.policy.name,
            "outcome": outcome,
            f"completed_{self.UNIT}": sum(v for k, v in verdicts.items() if k != "MISSING"),
            "verdicts": dict(verdicts),
            "good_at_once": sum(t.attempt == 1 and self.good(t) for t in final.values()),
            "good_after_a_repair": sum(t.attempt > 1 and self.good(t) for t in final.values()),
            "needs_a_person": sorted(slot for slot, take in final.items() if not self.good(take)),
            "reused_from_earlier_runs": len(from_before & pieces),
            f"minutes_of_{self.LENGTH}": round(sum(self.results[k].seconds for k in made) / 60, 1),
            "job_ids": list(self.jobs.values()),
            "peak_parallel_jobs": peak(self.windows()),
            "actual_wall_min": round(self.minutes(), 2),
            "total_cost_usd": round(self.cost(), 4),
            "completed_before_interruption": sorted(before),
            "generated_on_resume": len(resumed),
            "regenerated_count": len(again),
        }
        takes = []
        for take in self.takes:
            found = self.verdict(take)
            takes.append({"take": take.model_dump(), "key": take.piece.key,
                          "verdict": found.model_dump(mode="json") if found else None})  # fmt: skip
        evidence = {
            "run_id": self.batch.run_id,
            "policy": self.policy.model_dump(mode="json"),
            "fingerprint": self.policy.fingerprint(),
            "usd_per_gpu_hour": self.price,
            "jobs": {label: self.look(label) for label in self.jobs},
            "logs": self.logs,
            "made": made,
            "made_again": again,
            "takes": takes,
        }
        save_json(self.batch, "evidence.json", evidence)
        lines = "".join(json.dumps(event) + "\n" for event in self.events())
        (self.batch.folder / "events.jsonl").write_text(lines, "utf-8")
        save_json(self.batch, "summary.json", result)  # last: its file says that the run is over
        return result
