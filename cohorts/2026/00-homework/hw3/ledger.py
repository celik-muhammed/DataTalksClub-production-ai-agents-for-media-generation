"""Keep the time and the money of a run of Spot Jobs, and stop it when a limit is reached.

Notes
-----
For users: `factory.py` (the homework) and ``studio`` (our own project) both use this file. So both
count the cost in the same way, and both cancel their open Jobs after an error.

For developers: the clock and the price come from the caller. The tests need no account and no
waiting. A subclass adds its own costs in `other_costs` and its own limits in `broken_limit`.

See Also
--------
factory.py, studio/run.py : The two users of this file.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from batch_costs import write_json
from batch_jobs import TERMINAL, SpotBatch
from spot_resume import cancel_and_wait, finished_time, job_info

__all__ = ["Ledger", "peak", "read_json"]


class _Limits(Protocol):
    budget_usd: float
    minutes: float


def read_json(path: Path) -> dict[str, Any]:
    """Read a JSON file. A missing file is an empty one."""
    return json.loads(path.read_text("utf-8")) if path.exists() else {}


def peak(windows: Sequence[tuple[datetime, datetime]]) -> int:
    """Count how many windows were open at the same time at most."""
    # An end sorts before a start at the same moment, so a direct successor does not count.
    events = sorted([(a, 1) for a, _ in windows] + [(b, -1) for _, b in windows])
    most = now = 0
    for _, step in events:
        now += step
        most = max(most, now)
    return most


class Ledger:
    """The Jobs of one run, with their times and their cost.

    Parameters
    ----------
    batch : SpotBatch
        The bucket and the run folder, from the course.
    limits : object
        Needs `budget_usd` and `minutes`.
    price : float
        US dollars per GPU hour.
    now, sleep : callable, optional
        Replaced in the tests.
    """

    def __init__(
        self,
        batch: SpotBatch,
        limits: _Limits,
        price: float,
        *,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.batch, self.limits, self.price_now = batch, limits, price
        # The cost of a run keeps its first price, also if the notebook runs again tomorrow.
        self.price = read_json(batch.folder / "price.json").get("usd_per_gpu_hour", price)
        self.now, self.sleep = now, sleep
        self.jobs: dict[str, str] = {}  # label -> Job
        self._last: dict[str, dict[str, Any]] = {}
        self._times = read_json(batch.folder / "times.json")

    def over(self) -> bool:
        """Return if this run has its summary. Then ``run`` only reads it and orders nothing."""
        return bool(read_json(self.batch.folder / "summary.json"))

    def keep_price(self) -> None:
        """Save the price of this run."""
        write_json(self.batch.folder / "price.json", {"usd_per_gpu_hour": self.price})

    def look(self, label: str) -> dict[str, Any]:
        """Return state, reason, start and end of a Job. An end that was seen once stays.

        The reason is the word that Nebius gives for a failed Job, for example ``Preempted``.
        """
        if (known := self._times.get(label)) and known["id"] == self.jobs[label]:
            return known
        job = job_info(self.jobs[label])
        state = job["status"]["state"]
        found = {"id": self.jobs[label], "state": state, "created": job["metadata"]["created_at"]}
        found["started"] = job["status"].get("started_at") or found["created"]
        found["reason"] = (job["status"].get("state_details") or {}).get("code", "")
        if state in TERMINAL:
            try:
                end = finished_time(self.batch, label, job)
            except ValueError:  # some interrupted Jobs have no end: take the first look after it
                end = self.now()
            found["finished"] = end.isoformat()
            self._times[label] = found
            write_json(self.batch.folder / "times.json", self._times)
        self._last[label] = found
        return found

    def _known(self, label: str) -> dict[str, Any]:
        """Return the last look at a Job, so that counting money and time asks Nebius nothing."""
        return self._last.get(label) or self.look(label)

    def other_costs(self) -> float:
        """Return what the run paid besides its GPUs, in US dollars."""
        return 0.0

    def cost(self) -> float:
        """Estimate the cost until now: every attempt from its order to its end, plus the rest."""
        seconds = 0.0
        for label in self.jobs:
            job = self._known(label)
            end = datetime.fromisoformat(job["finished"]) if "finished" in job else self.now()
            seconds += (end - datetime.fromisoformat(job["created"])).total_seconds()
        return seconds / 3600 * self.price + self.other_costs()

    def minutes(self) -> float:
        """Return the minutes since the first Job was ordered. 0 without a Job."""
        if not self.jobs:
            return 0.0
        first = min(datetime.fromisoformat(self._known(label)["created"]) for label in self.jobs)
        return (self.now() - first).total_seconds() / 60

    def windows(self) -> list[tuple[datetime, datetime]]:
        """Return the start and the end of each Job. All Jobs must have ended."""
        times = [self.look(label) for label in self.jobs]
        return [
            (datetime.fromisoformat(t["started"]), datetime.fromisoformat(t["finished"]))
            for t in times
        ]

    def broken_limit(self) -> str | None:
        """Name the limit that is reached, if any."""
        if (cost := self.cost()) >= self.limits.budget_usd:
            return f"budget: ${cost:.2f} of ${self.limits.budget_usd:.2f}"
        if (minutes := self.minutes()) >= self.limits.minutes:
            return f"time: {minutes:.0f} of {self.limits.minutes:.0f} minutes"
        return None

    def watch(
        self, labels: Sequence[str], enough: Callable[[], bool] = lambda: False, every: float = 15
    ) -> str | None:
        """Wait for Jobs. Cancel them and return the reason if a limit is reached.

        Parameters
        ----------
        labels : sequence of str
        enough : callable, optional
            Ends the waiting earlier. The Jobs go on.
        every : float, optional
            Seconds between two looks.
        """
        shown: dict[str, str] = {}
        while True:
            states = {label: self.look(label)["state"] for label in labels}
            for label, state in states.items():
                if shown.get(label) != state:
                    print(
                        f"{self.minutes():5.1f} min  ${self.cost():.2f}  {label}  {state}",
                        flush=True,
                    )
            shown = states
            if enough() or all(state in TERMINAL for state in states.values()):
                return None
            if reason := self.broken_limit():
                self.cancel_open()
                return reason
            self.sleep(every)

    def cancel(self, label: str) -> None:
        """Cancel one Job, wait for its end and keep its times."""
        cancel_and_wait(self.jobs[label], label)
        self.look(label)

    def cancel_open(self) -> None:
        """Cancel every Job of this run that has not ended. One error does not stop the others."""
        for label, job in self.jobs.items():
            try:
                if self.look(label)["state"] not in TERMINAL:
                    self.cancel(label)
            except Exception as error:  # noqa: BLE001 - the next Job must be cancelled too
                print(f"COULD NOT CANCEL {label}. Run: nebius ai job cancel {job}   ({error})")
