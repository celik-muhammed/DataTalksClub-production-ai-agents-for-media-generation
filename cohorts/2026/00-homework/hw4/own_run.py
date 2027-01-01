"""Give the run of homework 3 to the lessons of module 4, and keep the results.

The big picture::

    bucket + hw3/runs/<run>/evidence.json
        -> collect     one folder, as module 4 reads it (out/hw4/<run>/)
        -> choose      10 pictures that the judge has not seen: a person labels them first
        -> judge_rest  the same judge as in homework 3 looks at all other pictures
        -> course code agreement, traces, three numbers, SLO
        -> readiness   checklist, decision, one-page brief (hw4/runs/<run>/)

Everything that module 4 measures is done by its own files (``media_quality``, ``trace_run``,
``trace_metrics``, ``slo``, ``scan_secrets``). This file only brings our run into their form.

Notes
-----
For users: nothing here uses a GPU. Only `judge_rest` costs money, for a language model, and a verdict
is never paid twice: it is saved in ``hw4/runs/<run>/reviews.json`` at once.

For developers: the pictures in the folder are the trimmed ones, because the judge of homework 3 saw
these. Labels belong to the fingerprint of the picture in the bucket, so another version of Pillow
changes nothing.

See Also
--------
../hw3/factory.py : The run itself, its judge and its proof.
test_own_run.py : The tests, without an account.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MODULE4 = ROOT / "04-evaluation-observability-production" / "code"
for _place in (HERE.parent / "hw3", ROOT / "03-batch-media-generation-at-scale" / "code", MODULE4):
    if str(_place) not in sys.path:
        sys.path.insert(0, str(_place))

RUN = "hw3-course-2-7469c71d0c3a"  # the newest run of homework 3
OUT = ROOT / "out" / "hw4"  # not in Git
LABELS = HERE / "labels.csv"
REFERENCE = MODULE4.parent / "data" / "style" / "reference.png"
VERDICTS = {"PASS", "RETRY"}

type Order = dict[str, str]
type Review = dict[str, Any]

__all__ = [
    "answers",
    "by_gift",
    "choose",
    "collect",
    "connect",
    "consistency",
    "decide",
    "judge_cost",
    "judge_rest",
    "labels_by",
    "proof",
    "readiness",
    "ready",
    "rows",
    "save",
    "trust",
    "use_mlflow",
    "write_folder",
]


def _read(path: Path) -> Any:
    return json.loads(path.read_text("utf-8"))


def save(path: Path, data: object) -> None:
    """Write a JSON file. The old one is replaced only when the new one is complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_suffix(".tmp")
    half.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")
    half.replace(path)


def proof(run: str = RUN) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return the saved ``evidence.json`` and ``summary.json`` of homework 3."""
    folder = HERE.parent / "hw3" / "runs" / run
    return _read(folder / "evidence.json"), _read(folder / "summary.json")


def connect(run: str = RUN) -> Any:
    """Open the bucket for reading the finished run. Nothing is ordered.

    Returns
    -------
    SpotBatch
        The bucket and the run folder, from the course.

    Raises
    ------
    RuntimeError
        If the bucket is not named, the Nebius CLI is missing or the login is over.
    """
    import dotenv

    from batch_jobs import SpotBatch

    dotenv.load_dotenv(ROOT / "02-multi-agent-media-workflows" / "code" / ".env", override=True)
    if not (os.environ.get("AWS_PROFILE") or os.environ.get("AWS_ACCESS_KEY_ID")):
        os.environ["AWS_PROFILE"] = "nebius"
    bucket = os.environ.get("BUCKET", "")
    if not bucket or "://" in bucket:
        raise RuntimeError("Set BUCKET in 02-multi-agent-media-workflows/code/.env, only the name")
    if not shutil.which("nebius"):
        raise RuntimeError("The program `nebius` is not installed here")
    command = ["nebius", "iam", "whoami", "--no-browser"]
    try:
        quiet = {"capture_output": True, "stdin": subprocess.DEVNULL, "timeout": 90}
        login = subprocess.run(command, check=False, **quiet).returncode == 0
    except subprocess.TimeoutExpired:  # it waits for a login in the browser
        login = False
    if not login:
        raise RuntimeError("Log in again in a terminal: nebius iam whoami --no-browser")
    return SpotBatch(bucket, run_id=run)


def _places(evidence: Mapping[str, Any]) -> dict[str, tuple[str, str]]:
    """Return for each order the Job that drew its picture, and the fingerprint of the picture."""
    return {
        order: (label, sha)
        for label, pictures in evidence["pictures"].items()
        for order, sha in pictures.items()
    }


def collect(
    open_bucket: Callable[[], Any],
    evidence: Mapping[str, Any],
    orders: Sequence[Order],
    folder: Path,
    workers: int = 8,
) -> int:
    """Copy the run from the bucket into one folder, in the form that module 4 reads.

    Each picture must have the fingerprint of homework 3. Then the strip with the painted signature is
    cut off, as before the judge saw it. A file that is there is not loaded again.

    Parameters
    ----------
    open_bucket : callable
        Gives the bucket, see `connect`. It is only called if something is missing.
    evidence : mapping
        The ``evidence.json`` of homework 3.
    orders : sequence of dict
        All orders.
    folder : Path
        Where the files go.
    workers : int, optional
        How many pictures are loaded at the same time.

    Returns
    -------
    int
        How many pictures were loaded now.

    Raises
    ------
    RuntimeError
        If a picture is missing in the bucket or is not the one of homework 3.
    """
    import factory
    from botocore.exceptions import ClientError

    from batch_jobs import read_object

    keep, places = evidence["judged_share_of_each_side"], _places(evidence)
    by_id = {order["id"]: order for order in orders}

    def card(order: str) -> Path:
        return folder / places[order][0] / "cards" / order / "card.json"

    def there(order: str) -> bool:
        path = card(order)
        return path.exists() and _read(path)["sha256_in_bucket"] == places[order][1]

    missing = [order for order in places if not there(order)]
    done = folder / "times.json"  # which Jobs wrote their times: the interrupted one did not
    if not missing and done.exists():
        return 0

    batch = open_bucket()

    def load(order: str) -> None:
        label, right = places[order]
        key = f"{batch.prefix}/{label}/cards/{order}/illustration.png"
        try:
            found = batch.s3.get_object(Bucket=batch.bucket, Key=key)
        except ClientError as error:
            raise RuntimeError(f"{order}: {key} is not in the bucket") from error
        with found["Body"] as stream:
            data = stream.read()
        if hashlib.sha256(data).hexdigest() != right:
            raise RuntimeError(f"{order}: this is not the picture of homework 3")
        path = card(order)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.with_name("illustration.png").write_bytes(factory.trim(data, keep))
        receipt = {"kid": by_id[order], "sha256_in_bucket": right}
        save(path, {**receipt, "last_modified": found["LastModified"].isoformat()})  # last

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(load, missing))

    times = {}
    for label in evidence["pictures"]:
        data = read_object(batch.s3, batch.bucket, f"{batch.prefix}/{label}/metrics_batch.json")
        times[label] = data is not None
        if data is not None:
            save(folder / label / "metrics_batch.json", json.loads(data))
    untimed = [order for order, (label, _) in places.items() if not times[label]]
    save(
        folder / "before-resume.json",
        {order: {"last_modified": _read(card(order))["last_modified"]} for order in untimed},
    )
    save(done, times)
    return len(missing)


def choose(
    orders: Sequence[Order], evidence: Mapping[str, Any], count: int = 10, seed: int = 4
) -> list[str]:
    """Draw the pictures for the person by chance, from those that the judge has never seen.

    Many orders have the same prompt and so the same picture. Each picture can be drawn only once, and
    a picture whose twin was already judged in homework 3 is left out.
    """
    places = _places(evidence)
    seen = {places[order][1] for order in evidence["reviews"]}
    fresh: dict[str, str] = {}
    for order in orders:
        sha = places[order["id"]][1]
        if sha not in seen:
            fresh.setdefault(sha, order["id"])
    chosen = set(random.Random(seed).sample(sorted(fresh.values()), count))
    return [order["id"] for order in orders if order["id"] in chosen]


def rows(
    orders: Sequence[Order],
    evidence: Mapping[str, Any],
    golden: Iterable[str],
    brief: Callable[[Order], str],
    folder: Path,
) -> list[dict[str, Any]]:
    """Return the lines that the files of lesson 4.1 work with.

    ``split`` is ``golden`` for the pictures of the person, ``twin`` for the same picture in another
    order, and ``sample`` for all others. Lesson 4.1 wants different pictures in the two groups, so a
    twin is in none of them.
    """
    places, golden = _places(evidence), set(golden)
    labelled = {places[order][1] for order in golden}
    lines = []
    for order in orders:
        label, sha = places[order["id"]]
        split = "golden" if order["id"] in golden else "twin" if sha in labelled else "sample"
        image = folder / label / "cards" / order["id"] / "illustration.png"
        lines.append(
            {
                "id": order["id"],
                "split": split,
                "image": image,
                "image_sha256": sha,
                "brief": brief(order),
                "gift": order["wishlist"],
            }
        )
    return lines


def judge_cost(reviews: Iterable[Review], price: Mapping[str, float]) -> float:
    """Return what these verdicts cost in US dollars."""
    reviews = list(reviews)
    tokens_in = sum(r.get("tokens_in", 0) for r in reviews)
    tokens_out = sum(r.get("tokens_out", 0) for r in reviews)
    return (tokens_in * price["input_per_m"] + tokens_out * price["output_per_m"]) / 1e6


def load_reviews(evidence: Mapping[str, Any], memory: Path) -> dict[str, Review]:
    """Return the verdicts of homework 3 and all later ones."""
    return {**evidence["reviews"], **(_read(memory) if memory.exists() else {})}


async def judge_rest(
    batch: Any,
    evidence: Mapping[str, Any],
    orders: Sequence[Order],
    judge: Any,
    brief: Callable[[Order], str],
    memory: Path,
    *,
    limit_usd: float = 0.5,
    at_once: int = 4,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> dict[str, Review]:
    """Let the judge look at every picture that has no verdict yet.

    Parameters
    ----------
    batch : SpotBatch
        The bucket, see `connect`.
    evidence : mapping
        The ``evidence.json`` of homework 3. Its verdicts are not paid again.
    orders : sequence of dict
    judge : pydantic_ai.Agent
        The judge of homework 3, see ``factory.make_judge``.
    brief : callable
        Gives the checklist for one order. It must be the one of homework 3.
    memory : Path
        Where each new verdict is saved at once.
    limit_usd : float, optional
        No new picture is shown to the judge after this cost.
    at_once : int, optional
        How many pictures the judge looks at, at the same time.
    sleep, say : callable, optional
        Replaced in the tests.

    Returns
    -------
    dict
        All verdicts, by order.

    Raises
    ------
    RuntimeError
        If the limit stopped it. What was paid is saved, so the next run goes on.
    """
    import factory

    from batch_costs import review_picture

    view = factory.trimmed(batch, evidence["judged_share_of_each_side"])
    places, price = _places(evidence), evidence["usd_per_million_judge_tokens"]
    new: dict[str, Review] = _read(memory) if memory.exists() else {}
    have = load_reviews(evidence, memory)
    todo = [order for order in orders if order["id"] not in have]
    gate, skipped = asyncio.Semaphore(at_once), []

    async def look(order: Order) -> None:
        async with gate:
            if judge_cost(new.values(), price) >= limit_usd:
                skipped.append(order["id"])
                return
            label = places[order["id"]][0]
            job = evidence["jobs"][label]["id"]
            new[order["id"]] = await factory.patiently(
                lambda: review_picture(view, label, job, order, judge, brief=brief(order)), sleep
            )
            save(memory, dict(sorted(new.items())))
            if len(new) % 20 == 0:
                say(f"{len(new)} new verdicts, ${judge_cost(new.values(), price):.3f}")

    async with asyncio.TaskGroup() as group:
        for order in todo:
            group.create_task(look(order))
    if skipped:
        raise RuntimeError(
            f"Stopped by the limit of ${limit_usd}. {len(skipped)} pictures have no verdict yet"
        )
    return load_reviews(evidence, memory)


def write_folder(
    folder: Path,
    evidence: Mapping[str, Any],
    summary: Mapping[str, Any],
    reviews: Mapping[str, Review],
) -> dict[str, Any]:
    """Write the verdicts and the summary into the folder of `collect`.

    The summary is the one of homework 3 with our real prices, and with the cost of the new verdicts.
    Without the prices, module 4 would take the older ones of its file ``prices.yaml``.
    """
    places, price = _places(evidence), evidence["usd_per_million_judge_tokens"]
    for order, review in reviews.items():
        save(folder / "reviews" / places[order][0] / order / "review.json", review)
    later = [review for order, review in reviews.items() if order not in evidence["reviews"]]
    total = summary["total_cost_usd"] + judge_cost(later, price)
    result = {
        **summary,
        "run_id": evidence["run_id"],
        "jobs": {label: job["id"] for label, job in evidence["jobs"].items()},
        "judge_model": evidence["judge"],
        "spot_usd_per_hour": evidence["usd_per_gpu_hour"],
        "judge_usd_per_million": price,
        "total_cost_usd": round(total, 4),
        "accepted_illustrations": sum(r["verdict"] == "PASS" for r in reviews.values()),
        "reviewed_illustrations": len(reviews),
    }
    save(folder / "summary.json", result)
    return result


def ready(run: str = RUN, out: Path = OUT) -> Path:
    """Return the folder of a run in which every picture has a verdict.

    Raises
    ------
    RuntimeError
        If notebook 01 has not done its work yet.
    """
    folder = out / run
    summary = _read(folder / "summary.json") if (folder / "summary.json").exists() else {}
    if not summary or summary["reviewed_illustrations"] < summary["records"]:
        raise RuntimeError(
            f"{summary.get('reviewed_illustrations', 0)} of {summary.get('records', 200)} pictures have a "
            "verdict. First: bash cohorts/2026/00-homework/rerun.sh hw4/01 real"
        )
    return folder


def answers(reviews: Mapping[str, Review]) -> dict[str, dict[str, str]]:
    """Return the verdicts in the form of lesson 4.1. An answer that is no verdict is left out."""
    return {i: {"overall": r["verdict"]} for i, r in reviews.items() if r["verdict"] in VERDICTS}


def labels_by(labels: Mapping[str, Mapping[str, str]]) -> dict[str, int]:
    """Count who wrote the labels, read from the first words of each ``note``.

    An AI that labels for an AI judge shows only that two models agree. So the result has to say
    which labels a person wrote. ``label.py`` writes these notes.
    """
    found = {"person": 0, "person_after_the_ai": 0, "ai": 0}
    for label in labels.values():
        if not label["original_brief"]:
            continue
        note = label.get("note") or ""
        if note.startswith("AI proposal: "):
            found["ai"] += 1
        elif note.startswith("After the AI's proposal: "):
            found["person_after_the_ai"] += 1
        else:
            found["person"] += 1
    return found


def by_gift(lines: Sequence[Mapping[str, Any]], reviews: Mapping[str, Review]) -> list[dict]:
    """Count for each gift how many of its pictures passed, the worst first.

    This shows what the image step cannot draw. ``reason`` is the first reason of the judge.
    """
    found: dict[str, list[Review]] = defaultdict(list)
    for line in lines:
        if line["id"] in reviews:
            found[line["gift"]].append(reviews[line["id"]])
    table = []
    for gift, some in found.items():
        passed = sum(r["verdict"] == "PASS" for r in some)
        reasons = [r["reasons"][0] for r in some if r["verdict"] != "PASS" and r.get("reasons")]
        table.append(
            {
                "gift": gift,
                "judged": len(some),
                "passed": passed,
                "reason": reasons[0] if reasons else "",
            }
        )
    return sorted(table, key=lambda x: (x["passed"] / x["judged"], -x["judged"], x["gift"]))


def consistency(
    lines: Sequence[Mapping[str, Any]], reviews: Mapping[str, Review]
) -> dict[str, Any]:
    """Count how often the judge gave different verdicts for the same picture file.

    The brief of two orders with the same picture differs only in the age of the child.
    """
    looks: dict[str, list[str]] = defaultdict(list)
    for line in lines:
        if line["id"] in reviews:
            looks[line["image_sha256"]].append(reviews[line["id"]]["verdict"])
    several = {sha: some for sha, some in looks.items() if len(some) > 1}
    mixed = [sha for sha, some in several.items() if len(set(some)) > 1]
    return {
        "different_pictures": len(looks),
        "judged_more_than_once": len(several),
        "with_different_verdicts": len(mixed),
    }


def use_mlflow(out: Path = OUT, run: str = RUN) -> str:
    """Choose where the traces go, and return the address.

    Without ``MLFLOW_TRACKING_URI`` this is a file on this computer, so no server must run.
    """
    import mlflow

    given = os.environ.get("MLFLOW_TRACKING_URI")
    out.mkdir(parents=True, exist_ok=True)
    address = given or f"sqlite:///{out / 'mlflow.db'}"
    os.environ["MLFLOW_TRACKING_URI"] = address
    mlflow.set_tracking_uri(address)
    if not given and mlflow.get_experiment_by_name(run) is None:
        mlflow.create_experiment(run, artifact_location=(out / "mlflow-files").as_uri())
    return address


def decide(slo_passed: bool, checks: Mapping[str, Mapping[str, str]]) -> tuple[str, str]:
    """Apply the rule of lesson 4.4. The same function stands in the notebook of the course."""
    red = [name for name, row in checks.items() if row["status"] != "green"]
    if not slo_passed:
        return "no-go", "the SLO failed: fix the run, or change the target and say why"
    if not red:
        return "go", "the SLO passed and every row is green"
    if all(checks[n].get("owner") and checks[n].get("date") for n in red):
        return "go with conditions", "red rows, each with an owner and a date: " + ", ".join(red)
    return "no-go", "red rows without an owner or a date: " + ", ".join(red)


def trust(evals: Mapping[str, Any], judge: str = "judge", things: str = "pictures") -> str:
    """Return what the agreement of labels and judge proves, and say who wrote the labels.

    Parameters
    ----------
    evals : mapping
        The saved ``evals.json`` of notebook 01.
    judge, things : str, optional
        Who was tested, and with what.
    """
    same, by = evals["original_brief_agreement"], evals["labels_by"]
    alone = by["person"]
    text = (
        f"The {judge} agreed with {same['matched']} of {same['paired']} labels ({same['agreement']:.0%}). "
        f"It passed {same['human_retry_judge_pass']} that the labels refuse, and refused "
        f"{same['human_pass_judge_retry']} that the labels pass. "
    )
    if alone < same["paired"]:
        text += (
            f"But a person wrote only {alone} of these labels without seeing the answer of an AI first. "
            f"So this mostly shows how two AIs agree, and not yet that a person can trust the {judge}. "
        )
    return text + f"{same['paired']} {things} are few, so this is only a first look."


def readiness(
    run: str,
    checks: Mapping[str, Mapping[str, str]],
    slo_rows: Sequence[Mapping[str, Any]],
    trust: str,
    decision: tuple[str, str],
    risks: Sequence[str],
    about: str,
    source: str,
    title: str = "Christmas pictures at scale (our practice run)",
    form: str = "The form of lesson 4.4, filled by code with the run of homework 3. Our three projects can use it as a pattern.",
) -> tuple[str, str]:
    """Return the checklist and the one-page brief, in the form of the course's two templates.

    Parameters
    ----------
    run : str
        The name of the run.
    checks : mapping
        For each of the five rows: ``question``, ``status``, ``evidence``, and for a red one ``owner`` and
        ``date``.
    slo_rows : sequence of mapping
        The result of the course's ``slo.check``.
    trust : str
        One sentence about the judge and the person.
    decision : tuple of str
        The result of `decide`.
    risks : sequence of str
        What can go wrong, each with what we would do.
    about : str
        What the factory does.
    source : str
        Where the numbers come from.
    title, form : str, optional
        The head of the brief, and the sentence below it.

    Raises
    ------
    ValueError
        If a row has no evidence, or a red row has no owner or date.
    """
    for name, row in checks.items():
        if not row.get("evidence"):
            raise ValueError(f"{name}: a row needs evidence")
        if row["status"] != "green" and not (row.get("owner") and row.get("date")):
            raise ValueError(f"{name}: a red row needs an owner and a date")
    from slo import LABELS as names

    verdict, why = decision
    full, short, goals = [], [], []
    for n, (name, row) in enumerate(checks.items(), 1):
        status = row["status"] if row["status"] == "green" else f"**{row['status']}**"
        owner, date = row.get("owner", ""), row.get("date", "")
        full.append(
            f"| {n} | {name} | {row['question']} | {status} | {row['evidence']} | {owner} | {date} |"
        )
        short.append(f"| {name} | {status} | {row['evidence']} | {' '.join([owner, date]).strip()} |")
    for row in slo_rows:
        result = "yes" if row["pass"] else "**no**"
        goals.append(f"| {names[row['key']]} | {row['target']} | {row['actual']} | {result} |")
    line = "\n"
    checklist = f"""# Readiness review: {run}

| # | Row | Question | Status | Evidence | Owner | Date (if red) |
|---|---|---|---|---|---|---|
{line.join(full)}

**Judge trust.** {trust}

**Decision**, using the rule in `slo.md`: **{verdict}**, because {why}.
"""
    brief = f"""# Capstone brief: {title}

{form}

## What the factory does

{about}

## SLO and last result

| Target | Threshold | Last result | Pass? |
|---|---|---|---|
{line.join(goals)}

{source}

## Readiness checklist status

| Row | Status | Evidence | Owner and date (if red) |
|---|---|---|---|
{line.join(short)}

{trust}

## Decision

**{verdict}**: {why}.

## Known risks

{line.join(f"{n}. {risk}" for n, risk in enumerate(risks, 1))}
"""
    return checklist, brief
