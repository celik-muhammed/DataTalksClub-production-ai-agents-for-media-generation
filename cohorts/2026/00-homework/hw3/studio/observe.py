"""Look at a finished run: does it meet its targets, and what happened to each text?

Notes
-----
For users: `targets` needs only the saved files. `traces` shows every step of every text in MLflow,
in the same view as lesson 4.3.

For developers: the steps are the ones of ``events.jsonl``. The loading into MLflow is the course's
own (`trace_run`), so there is one way to do it and not two.

See Also
--------
run.py : Writes ``events.jsonl`` and ``summary.json``.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .cloud import use_course

__all__ = ["TARGETS", "numbers", "targets", "traces"]

MODULE = "04-evaluation-observability-production"
TARGETS = {
    "success_rate": {
        "min": 0.90,
        "why": "Below 9 of 10, a person has to listen to more than 20 of 200 recordings.",
    },
    "p95_time_per_asset_s": {
        "max": 10,
        "why": "At 10 s for each text, one GPU makes more than 300 texts in an hour.",
    },
    "cost_per_accepted_asset_usd": {
        "max": 0.0075,
        "why": "The budget is $1.50 for 200 recordings, with the start of the Jobs.",
    },
}


def _read(folder: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    summary = json.loads((folder / "summary.json").read_text("utf-8"))
    lines = (folder / "events.jsonl").read_text("utf-8").splitlines()
    return summary, [json.loads(line) for line in lines]


def numbers(folder: Path) -> dict[str, float | None]:
    """Return the three numbers of lesson 4.4 for a run.

    An accepted recording has the verdict ``PASS``. If nobody listened, nothing is accepted. The time
    of a text is the work for all its tries, without the start of the Job.
    """
    summary, events = _read(folder)
    accepted = summary["verdicts"].get("PASS", 0)
    seconds: dict[str, float] = defaultdict(float)
    for event in events:
        if event["status"] != "cache_hit" and event.get("t_gen_s") is not None:
            seconds[event["record_id"]] += event["t_gen_s"]
    use_course(MODULE)
    from runfolder import percentile

    cost = summary["total_cost_usd"]
    return {
        "success_rate": round(accepted / summary["recordings"], 4),
        "p95_time_per_asset_s": round(percentile([*seconds.values()], 95), 3) if seconds else None,
        "cost_per_accepted_asset_usd": round(cost / accepted, 6) if accepted else None,
    }


def targets(folder: Path, goals: dict[str, dict[str, Any]] = TARGETS) -> list[dict[str, Any]]:
    """Compare a run with its targets. A missing number does not pass."""
    use_course(MODULE)
    import slo

    return slo.check(numbers(folder), goals)


def traces(folder: Path) -> str:
    """Load a run into MLflow, one trace for each text, and return the address.

    Running it twice changes nothing: texts that are there are skipped. Start MLflow first, as in
    lesson 4.3, and use ``uv run --extra tracing``.
    """
    use_course(MODULE)
    import mlflow

    import trace_run
    from runfolder import RunFolder, span_window_ns

    summary, events = _read(folder)
    evidence = json.loads((folder / "evidence.json").read_text("utf-8"))
    final = {}
    for event in events:
        if event["kind"] == "judge" and final.get(event["record_id"]) != "PASS":
            final[event["record_id"]] = event["verdict"]
    done = [event for event in events if event["status"] != "failed"]
    words = {"PASS": "accepted", "RETRY": "rejected", None: "unreviewed"}
    paid = sum(event["cost_usd"] for event in done)
    run = RunFolder(
        path=folder,
        summary={"run_id": evidence["run_id"], "fake": False},
        summary_json=summary,
        events=done,
        overhead={
            "jobs": summary["job_ids"],
            "load_s": 0.0,
            "fixed_usd": max(0.0, summary["total_cost_usd"] - paid),
        },
        items={
            name: {"status": words[v], "verdict": v, "timed": True} for name, v in final.items()
        },
    )
    uri = trace_run.tracking_uri()
    where = mlflow.set_experiment(run.run_id).experiment_id
    there = trace_run.loaded(where, run.run_id)
    for name, steps in run.records().items():
        if name not in there:
            trace_run.load_record(run, name, steps, where)
    if trace_run.OVERHEAD_ID not in there and done:
        trace_run.load_overhead(run, where, min(span_window_ns(event)[0] for event in done))
    return trace_run.traces_link(uri, where)
