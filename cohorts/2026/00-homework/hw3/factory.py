"""Run the 200 orders of homework 3 as Spot Jobs, with one planned interruption and hard limits.

The big picture::

    group 1 -> 10 pictures -> cancel the Job -> judge these 10 -> too few pass? stop
    rest of group 1 + the other groups at the same time -> missing pictures? one more Job
    judge 10 others -> summary.json

Everything that the cloud does is in the files of the course (``batch_jobs``, ``spot_resume``,
``batch_costs``). This file adds the order of the steps, the limits and the proof.

Notes
-----
For users: run it again with the same run name after an error. A Job that was ordered is never
ordered twice, a saved picture is never drawn twice, and a verdict is never paid twice.

For developers: the time comes from ``now`` and the price from the caller, so the tests need no
account, no GPU and no waiting.

See Also
--------
orders.py : Writes the orders.
test_factory.py : The tests, with an imitated cloud.
"""

from __future__ import annotations

import copy
import io
import json
import re
import time
import urllib.request
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

import batch_costs
import batch_jobs
import module2
from batch_costs import review_picture, write_json
from batch_jobs import TERMINAL, SpotBatch
from module2 import LLMPrice
from spot_resume import (
    cancel_and_wait,
    drawn_order_ids,
    fingerprints,
    finished_time,
    first_snapshot,
    job_info,
    save_json,
    submit_pausing_worker,
    wait_for_pictures,
)

__all__ = [
    "Factory",
    "Limits",
    "check_judge",
    "judge_saved",
    "make_judge",
    "peak",
    "sheet",
    "prices_from_cli",
    "prices_from_page",
    "spot_price",
    "split",
    "trim",
    "trimmed",
]

PRICES = "https://api.nebius.cloud/billing/v1alpha1/spot-price"  # public, needs no login
BUSY = {429, 503, 529}
WAITS_S = (5, 10, 20, 40, 60, 60, 60, 60, 60)  # about 6 minutes, as in homework 2

# The course's judge, google/gemma-3-27b-it, was removed from Token Factory on 21 December 2026.
# Nebius names this model as the replacement, and in homework 2 it passed our test:
# https://docs.tokenfactory.nebius.com/model-deprecations-december-2026
# Old, only for information (lesson 3.3):
# JUDGE = "google/gemma-3-27b-it"
# JUDGE_PRICE = LLMPrice(input_per_m=0.10, output_per_m=0.30)
JUDGE = "zai-org/GLM-5.3-Flash"
JUDGE_PRICE = LLMPrice(input_per_m=0.15, output_per_m=0.50)  # nebius.com/models, 28 December 2026
KNOWN = module2.MODULE2_CODE.parent / "assets" / "judge-fixtures" / "02-first-image.png"
KNOWN_ANSWERS = {
    "a golden telescope on a tripod in the snow": "PASS",
    "a dog on a bicycle": "RETRY",
}
FIRST, REST = "group-1", "group-1-rest"

type Order = dict[str, str]


class Limits(BaseModel):
    """What stops the run. The owner chose these numbers before the start.

    Attributes
    ----------
    budget_usd : float
        The estimated cost of all Jobs and reviews.
    minutes : float
        From the first Job to the end.
    max_price : float
        No Job starts if one GPU hour costs more.
    min_pass : float
        The smallest share of the first sample that must pass the judge.
    sample : int
        Pictures in each of the two samples. Also when group 1 is interrupted.
    job_minutes : int
        Each Job ends by itself after this time, also if this computer is off.
    extra_rounds : int
        How often missing pictures are ordered again after a real interruption.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    budget_usd: float = Field(3.0, gt=0)
    minutes: float = Field(60, gt=0)
    max_price: float = Field(3.0, gt=0)
    min_pass: float = Field(0.4, ge=0, le=1)
    sample: int = Field(10, ge=1)
    job_minutes: int = Field(15, ge=5)
    extra_rounds: int = Field(1, ge=0)


def _snake(data: Any) -> Any:
    """Write all keys as ``unit_title``. The page writes ``unitTitle`` and the CLI may not."""
    if isinstance(data, dict):
        return {re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower(): _snake(v) for k, v in data.items()}
    return [_snake(item) for item in data] if isinstance(data, list) else data


def _get(url: str) -> dict[str, Any]:
    # The page answered 403 to a request that did not name its program.
    request = urllib.request.Request(url, headers={"User-Agent": "hw3-factory/1.0"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def prices_from_page(get: Callable[[str], dict[str, Any]] = _get) -> list[dict[str, Any]]:
    """Read all spot prices from the public page of Nebius."""
    items, token = [], ""
    while True:
        page = get(f"{PRICES}?pageSize=100" + (f"&pageToken={token}" if token else ""))
        items += page.get("items", [])
        token = page.get("nextPageToken")
        if not token:
            return items


def prices_from_cli() -> list[dict[str, Any]]:
    """Read the same prices with the Nebius CLI and its login."""
    command = ("billing", "v1alpha1", "spot-price", "list", "--all", "--format", "json")
    return json.loads(batch_jobs.cli(*command))["items"]


def spot_price(
    region: str,
    platform: str,
    sources: Sequence[Callable[[], list[dict[str, Any]]]] = (prices_from_page, prices_from_cli),
) -> float:
    """Read today's spot price for one GPU hour in US dollars.

    The sources are asked in their order, until one of them names exactly one price.
    Both ways are from https://docs.nebius.com/signup-billing/spot-prices.

    Raises
    ------
    LookupError
        If no source names exactly one price for this GPU in this region.
    """
    problems = []
    for source in sources:
        try:
            fits = [
                item["price"]
                for item in _snake(source())
                if item.get("region") == region
                and (item.get("compute_instance") or {}).get("platform") == platform
                and item["price"]["currency"].lower() == "usd"
                and item["price"]["unit_title"] == "GPU hour"
            ]
            if len(fits) == 1:
                return float(fits[0]["value"])
            problems.append(f"{source.__name__}: {len(fits)} prices")
        except (OSError, RuntimeError, ValueError, LookupError, TypeError, AttributeError) as error:
            problems.append(f"{source.__name__}: {type(error).__name__} {error}")
    raise LookupError(
        f"No clear price for {platform} in {region} ({'; '.join(problems)}). Look at "
        "https://nebius.com/spot-prices and put HW3_PRICE=<price> before the command."
    )


def make_judge(model: str = JUDGE) -> Any:
    """Return the course's judge with another model.

    The instructions and the form of the answer are the course's. Its files read the name of the
    model from a constant, so both places are set here and the files stay unchanged. The answer
    comes through a tool call, as in lesson 2.4, because that is how this model was tested.
    """
    from pydantic_ai import Agent

    module2.VISION_MODEL = batch_costs.VISION_MODEL = model  # the second one names saved verdicts
    return Agent(
        module2.judge_model(), output_type=module2.Review, instructions=module2.INSTRUCTIONS
    )


async def _patiently(ask: Callable[[], Awaitable[Any]], sleep: Callable[[float], None]) -> Any:
    """Ask the judge. If it is busy, wait and ask the same judge again."""
    from pydantic_ai.exceptions import ModelHTTPError

    for wait in (*WAITS_S, None):
        try:
            return await ask()
        except ModelHTTPError as error:
            if error.status_code not in BUSY or wait is None:
                raise
            print(f"The judge is busy, asking again in {wait} s", flush=True)
            sleep(wait)


async def check_judge(
    judge: Any,
    brief: Callable[[Order], str],
    *,
    picture: Path = KNOWN,
    answers: Mapping[str, str] = KNOWN_ANSWERS,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Show the judge a picture with known answers, before any GPU is paid.

    Raises
    ------
    RuntimeError
        If a verdict is wrong. Then the judge may not decide about our pictures.
    """
    from pydantic_ai import BinaryContent

    seen = BinaryContent(data=picture.read_bytes(), media_type="image/png")
    for scene, right in answers.items():
        text = brief({"wishlist": scene})
        answer = (await _patiently(lambda text=text: judge.run([text, seen]), sleep)).output
        if answer.verdict != right:
            raise RuntimeError(
                f"The judge said {answer.verdict} and not {right} for '{scene}': {answer.problems}"
            )
        print(f"The judge is right: {right} for '{scene}'")


def trim(data: bytes, keep: float) -> bytes:
    """Cut a strip off the right and the bottom of a PNG, where Sana paints a signature.

    ``keep`` is the share of each side that stays. The rest is enlarged to the old size, because the
    course's check accepts only that size. A PNG that is not complete comes back unchanged, so that
    this check still finds it.
    """
    from PIL import Image

    if not 0 < keep <= 1:
        raise ValueError(f"keep must be above 0 and at most 1, not {keep}")
    try:
        batch_costs.validate_png(data)
    except (OSError, ValueError):
        return data
    out = io.BytesIO()
    with Image.open(io.BytesIO(data)) as picture:
        width, height = picture.size
        left = picture.crop((0, 0, round(width * keep), round(height * keep)))
        left.resize((width, height), Image.Resampling.LANCZOS).save(out, "PNG")
    return out.getvalue()


class _TrimmingReader:
    """Read pictures from the bucket and trim them. It cannot write."""

    def __init__(self, s3: Any, keep: float) -> None:
        self._s3, self._keep = s3, keep

    def get_object(self, **where: Any) -> dict[str, Any]:
        found = self._s3.get_object(**where)
        with found["Body"] as stream:
            return {**found, "Body": io.BytesIO(trim(stream.read(), self._keep))}


def trimmed(batch: SpotBatch, keep: float) -> SpotBatch:
    """Return the same run, but its pictures are read without the strip. The bucket stays as it is.

    The course's `review_picture` names a verdict after the bytes that the judge saw. So a
    trimmed picture gets its own verdict, and the one of the whole picture is not used for it.
    """
    view = copy.copy(batch)
    view.s3 = _TrimmingReader(batch.s3, keep)
    return view


async def judge_saved(
    batch: SpotBatch,
    jobs: Mapping[str, tuple[str, Sequence[Order]]],
    judge: Any,
    brief: Callable[[Order], str],
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, dict[str, Any]]:
    """Judge pictures of an earlier run. This needs no GPU, and a verdict is paid only once.

    ``jobs`` holds the label of each Job, its ID and its orders.
    """
    reviews = {}
    for label, (job, orders) in jobs.items():
        for order in orders:
            reviews[order["id"]] = await _patiently(
                lambda label=label, job=job, order=order: review_picture(
                    batch, label, job, order, judge, brief=brief(order)
                ),
                sleep,
            )
    return reviews


def split(orders: Sequence[Order], groups: int) -> list[list[Order]]:
    """Cut the orders into equal groups, in their order."""
    if groups < 1 or len(orders) % groups:
        raise ValueError(f"{len(orders)} orders do not fit into {groups} equal groups")
    size = len(orders) // groups
    return [list(orders[n : n + size]) for n in range(0, len(orders), size)]


def peak(windows: Sequence[tuple[datetime, datetime]]) -> int:
    """Count how many windows were open at the same time at most."""
    # An end sorts before a start at the same moment, so a direct successor does not count.
    events = sorted([(a, 1) for a, _ in windows] + [(b, -1) for _, b in windows])
    most = now = 0
    for _, step in events:
        now += step
        most = max(most, now)
    return most


def sheet(pictures: Sequence[Any], columns: int, size: int) -> Any:
    """Put pictures into one table, from left to right. ``None`` stays an empty grey field."""
    from PIL import Image

    rows = -(-len(pictures) // columns)
    table = Image.new("RGB", (columns * size, rows * size), "#dddddd")
    for n, picture in enumerate(pictures):
        if picture is not None:
            place = (n % columns * size, n // columns * size)
            table.paste(picture.resize((size - 4, size - 4)), place)
    return table


class Factory:
    """One run over all orders.

    Parameters
    ----------
    batch : SpotBatch
        The bucket and the run folder, from the course.
    orders : sequence of dict
        All orders.
    judge : pydantic_ai.Agent
        The judge, see `make_judge`.
    brief : callable
        Gives the text for the judge for one order.
    price : float
        US dollars per GPU hour, see `spot_price`.
    tokens : LLMPrice
        The price of the judge.
    limits : Limits, optional
    groups : int, optional
        How many groups, so also how many Jobs run at the same time.
    keep : float, optional
        The share of each side that the judge and the reader see, see `trim`. 1 cuts nothing.
    now, sleep : callable, optional
        Replaced in the tests.
    """

    def __init__(
        self,
        batch: SpotBatch,
        orders: Sequence[Order],
        judge: Any,
        brief: Callable[[Order], str],
        *,
        price: float,
        tokens: LLMPrice,
        limits: Limits | None = None,
        groups: int = 4,
        keep: float = 1.0,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.batch, self.orders, self.judge, self.brief = batch, list(orders), judge, brief
        self.keep, self.seen = keep, trimmed(batch, keep) if keep != 1 else batch
        self.price_now, self.tokens, self.limits = price, tokens, limits or Limits()
        # The cost of a run keeps its first price, also if the notebook runs again tomorrow.
        self.price = _read(batch.folder / "price.json").get("usd_per_gpu_hour", price)
        self.groups = split(self.orders, groups)
        self.now, self.sleep = now, sleep
        self.jobs: dict[str, str] = {}  # label -> Job
        self.members: dict[str, list[Order]] = {}  # label -> its orders
        self.reviews: dict[str, dict[str, Any]] = {}  # order -> verdict
        self.before: dict[str, dict[str, str]] = {}  # pictures from before the interruption
        self._last: dict[str, dict[str, Any]] = {}
        self._saved: dict[str, dict[str, dict[str, str]]] = {}
        self._times = _read(batch.folder / "times.json")
        if len({o["id"] for o in self.orders}) != len(self.orders):
            raise ValueError("An order ID comes twice")
        if self.limits.sample >= len(self.groups[0]):
            raise ValueError("The first sample must be smaller than a group")

    # --- time and money ---------------------------------------------------------------------

    def _look(self, label: str) -> dict[str, Any]:
        """Return state, start and end of a Job. An end that was seen once stays."""
        if (known := self._times.get(label)) and known["id"] == self.jobs[label]:
            return known
        job = job_info(self.jobs[label])
        state = job["status"]["state"]
        found = {"id": self.jobs[label], "state": state, "created": job["metadata"]["created_at"]}
        found["started"] = job["status"].get("started_at") or found["created"]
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
        return self._last.get(label) or self._look(label)

    def cost(self) -> float:
        """Estimate the cost until now: every attempt from its order to its end, plus reviews."""
        seconds = 0.0
        for label in self.jobs:
            job = self._known(label)
            end = datetime.fromisoformat(job["finished"]) if "finished" in job else self.now()
            seconds += (end - datetime.fromisoformat(job["created"])).total_seconds()
        reviews = self.reviews.values()
        judge = self.tokens.cost(
            sum(r["tokens_in"] for r in reviews), sum(r["tokens_out"] for r in reviews)
        )
        return seconds / 3600 * self.price + judge

    def minutes(self) -> float:
        """Return the minutes since the first Job was ordered."""
        first = min(datetime.fromisoformat(self._known(label)["created"]) for label in self.jobs)
        return (self.now() - first).total_seconds() / 60

    def broken_limit(self) -> str | None:
        """Name the limit that is reached, if any."""
        if (cost := self.cost()) >= self.limits.budget_usd:
            return f"budget: ${cost:.2f} of ${self.limits.budget_usd:.2f}"
        if (minutes := self.minutes()) >= self.limits.minutes:
            return f"time: {minutes:.0f} of {self.limits.minutes:.0f} minutes"
        return None

    # --- the steps --------------------------------------------------------------------------

    def _order(self, label: str, members: list[Order]) -> None:
        self.members[label] = members
        self.jobs[label] = self.batch.submit(label, members)

    def _watch(self, labels: Sequence[str]) -> str | None:
        """Wait for Jobs. Cancel them and return the reason if a limit is reached."""
        shown: dict[str, str] = {}
        while True:
            states = {label: self._look(label)["state"] for label in labels}
            for label, state in states.items():
                if shown.get(label) != state:
                    print(
                        f"{self.minutes():5.1f} min  ${self.cost():.2f}  {label}  {state}",
                        flush=True,
                    )
            shown = states
            if all(state in TERMINAL for state in states.values()):
                return None
            if reason := self.broken_limit():
                self.cancel_open()
                return reason
            self.sleep(15)

    def cancel_open(self) -> None:
        """Cancel every Job of this run that has not ended. One error does not stop the others."""
        for label, job in self.jobs.items():
            try:
                if self._look(label)["state"] not in TERMINAL:
                    cancel_and_wait(job, label)
                    self._look(label)
            except Exception as error:  # noqa: BLE001 - the next Job must be cancelled too
                print(f"COULD NOT CANCEL {label}. Run: nebius ai job cancel {job}   ({error})")

    async def _review(self, order: Order) -> None:
        """Judge one saved picture."""
        label = next(x for x, ids in self.saved().items() if order["id"] in ids)
        self.reviews[order["id"]] = await _patiently(
            lambda: review_picture(
                self.seen, label, self.jobs[label], order, self.judge, brief=self.brief(order)
            ),
            self.sleep,
        )

    async def _sample(self, orders: Sequence[Order]) -> None:
        for order in orders:
            await self._review(order)
            print(
                f"  {order['id']:<5} {self.reviews[order['id']]['verdict']:<6} {order['wishlist']}"
            )

    def saved(self) -> dict[str, dict[str, dict[str, str]]]:
        """Return the complete pictures of each Job, with their fingerprints.

        A Job that has ended cannot change its pictures, so it is read once.
        """
        for label in self.jobs:
            if label not in self._saved and self._look(label)["state"] in TERMINAL:
                self._saved[label] = fingerprints(self.batch, label)
        return self._saved

    def missing(self) -> list[Order]:
        """Return the orders without a complete picture."""
        done = {order for pictures in self.saved().values() for order in pictures}
        return [order for order in self.orders if order["id"] not in done]

    def pictures(self) -> list[Any]:
        """Load one picture for each order, in their order, and None where one is missing."""
        where = {i: label for label, found in self.saved().items() for i in found}
        return [
            self.seen.image(where[o["id"]], o["id"]) if o["id"] in where else None
            for o in self.orders
        ]

    async def run(self) -> dict[str, Any]:
        """Do all steps and return the summary. After any error all open Jobs are cancelled.

        A run that has a summary is over, also if a limit stopped it. Then this only reads it.
        """
        if finished := _read(self.batch.folder / "summary.json"):
            print("This run is over, nothing is ordered. For a new run choose a new name.")
            proof = _read(self.batch.folder / "evidence.json")
            self.jobs = {label: job["id"] for label, job in proof["jobs"].items()}
            self.reviews = proof["reviews"]
            return finished
        if self.price_now > self.limits.max_price:
            raise RuntimeError(
                f"Nothing started: a GPU hour costs ${self.price_now:.2f}, more than "
                f"${self.limits.max_price:.2f}."
            )
        write_json(self.batch.folder / "price.json", {"usd_per_gpu_hour": self.price})
        batch_jobs.JOB_TIMEOUT = f"{self.limits.job_minutes}m"
        try:
            outcome = await self._steps()
        except BaseException:  # Ctrl+C too
            self.cancel_open()
            raise
        return self._report(outcome)

    async def _steps(self) -> str:
        limits, first = self.limits, self.groups[0]

        print(f"1. {FIRST}: draw {limits.sample} of {len(first)}, then interrupt the Job")
        self.members[FIRST] = first
        self.jobs[FIRST] = submit_pausing_worker(self.batch, FIRST, first, limits.sample)
        wait_for_pictures(self.batch, self.jobs[FIRST], FIRST, limits.sample)
        cancel_and_wait(self.jobs[FIRST], FIRST)  # first cancel, then judge: a waiting GPU costs
        self._look(FIRST)
        self.before = first_snapshot(self.batch, FIRST)
        print(f"   saved before the interruption: {len(self.before)}")

        print("2. The judge looks at these pictures")
        sample = [o for o in first if o["id"] in self.before][: limits.sample]
        await self._sample(sample)
        passed = sum(self.reviews[o["id"]]["verdict"] == "PASS" for o in sample)
        print(f"   {passed} of {len(sample)} passed, needed: {limits.min_pass:.0%}")
        if passed < limits.min_pass * len(sample):
            return f"stopped by the quality limit: {passed} of {len(sample)} passed"
        if reason := self.broken_limit():
            return f"stopped by the limit of {reason}"

        print("3. Only the missing pictures of group 1, and the other groups")
        rest = [o for o in first if o["id"] not in self.before]
        wave = {REST: rest} | {f"group-{n}": g for n, g in enumerate(self.groups[1:], 2)}
        for label, members in wave.items():
            self._order(label, members)
        reason = self._watch(list(wave))

        for n in range(1, limits.extra_rounds + 1):
            if reason or not (gap := self.missing()):
                break
            print(f"4. {len(gap)} pictures are missing, one more Job for them")
            self._order(f"extra-{n}", gap)
            reason = self._watch([f"extra-{n}"])
        if reason:
            return f"stopped by the limit of {reason}"

        print("5. The judge looks at a second sample")
        gap = {o["id"] for o in self.missing()}
        step = len(self.orders) // limits.sample + 1  # another topic and another animal each time
        second = [
            o for o in self.orders[limits.sample :: step] if o["id"] not in gap | set(self.reviews)
        ]
        await self._sample(second[: limits.sample])
        return "all orders have a picture" if not gap else f"{len(gap)} orders have no picture"

    # --- the proof --------------------------------------------------------------------------

    def _report(self, outcome: str) -> dict[str, Any]:
        """Write ``summary.json`` as the homework wants it, and ``evidence.json`` with the proof."""
        saved = self.saved()
        now = fingerprints(self.batch, FIRST)
        changed = sorted(
            i for i, p in self.before.items() if now.get(i, {}).get("sha256") != p["sha256"]
        )
        if changed:
            raise RuntimeError(f"Pictures from before the interruption have changed: {changed}")

        drawn: set[str] = set()
        for label in self.jobs:
            if label != FIRST:
                try:  # what the worker says that it drew, not only what is in the bucket
                    drawn |= drawn_order_ids(self.batch, label)
                except RuntimeError:  # an interrupted worker writes no times
                    drawn |= set(saved.get(label, {}))
        of_first = {o["id"] for o in self.groups[0]}
        again = sorted(drawn & set(self.before))

        times = {label: self._look(label) for label in self.jobs}
        windows = [
            (datetime.fromisoformat(t["started"]), datetime.fromisoformat(t["finished"]))
            for t in times.values()
        ]
        done = {i for pictures in saved.values() for i in pictures}
        summary = {
            "records": len(self.orders),
            "completed_records": len(done),
            "outcome": outcome,
            "job_ids": list(self.jobs.values()),
            "peak_parallel_jobs": peak(windows),
            "actual_wall_min": round(self.minutes(), 2),
            "total_cost_usd": round(self.cost(), 4),
            "accepted_illustrations": sum(r["verdict"] == "PASS" for r in self.reviews.values()),
            "reviewed_illustrations": len(self.reviews),
            "completed_before_interruption": sorted(self.before),
            "generated_on_resume": sorted(drawn & of_first),
            "regenerated_count": len(again),
        }
        evidence = {
            "run_id": self.batch.run_id,
            "limits": self.limits.model_dump(),
            "usd_per_gpu_hour": self.price,
            "judge": module2.VISION_MODEL,
            "judged_share_of_each_side": self.keep,
            "usd_per_million_judge_tokens": self.tokens.model_dump(),
            "jobs": times,
            "orders_of_each_job": {k: [o["id"] for o in v] for k, v in self.members.items()},
            "drawn_again": again,
            "pictures": {k: {i: p["sha256"] for i, p in v.items()} for k, v in saved.items()},
            "reviews": self.reviews,
        }
        save_json(self.batch, "evidence.json", evidence)
        save_json(self.batch, "summary.json", summary)  # last: its file says that the run is over
        return summary


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text("utf-8")) if path.exists() else {}
