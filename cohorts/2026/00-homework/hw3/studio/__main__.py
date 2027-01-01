"""Use the studio from a terminal.

::

    python -m studio draw                                  # pictures and records.jsonl, free
    python -m studio plan --policy course                  # what would it order and cost? free
    python -m studio run --policy course --name hw3-voice-1          # checks the account, free
    python -m studio run --policy course --name hw3-voice-1 --real   # orders the Jobs, paid

Notes
-----
For developers: each command calls the same functions as the notebook.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

from . import cloud, records
from .draw import RECORDS, draw
from .policy import Policy, read

OUT = cloud.ROOT / "out" / "studio"  # not in Git
PROOF = ("summary.json", "evidence.json", "events.jsonl", "policy.json")


def _show_plan(policy: Policy, price: float) -> None:
    cloud.use_course()
    from .plan import plan, summary
    from .run import estimate

    takes = plan(records.load(RECORDS), policy)
    print(json.dumps(summary(takes) | {"estimate": estimate(takes, policy, price)}, indent=2))


def save_proof(batch_folder: Path, policy: Policy, folder: Path) -> Path:
    """Copy the small files of a run into the repository."""
    folder.mkdir(parents=True, exist_ok=True)
    (batch_folder / "policy.json").write_text(policy.model_dump_json(indent=2) + "\n", "utf-8")
    for name in PROOF:
        shutil.copyfile(batch_folder / name, folder / name)
    return folder


def _run(policy: Policy, name: str, real: bool) -> None:
    batch, price = cloud.connect(name, policy.jobs.platform)
    _show_plan(policy, price)
    if not real:
        print("Only a check, nothing was ordered. Add --real for the paid run.")
        return
    from .release import release
    from .run import Studio

    studio = Studio(batch, records.load(RECORDS), policy, price=price)
    result = studio.run()
    save_proof(batch.folder, policy, cloud.HW3 / "runs" / batch.run_id)
    print(
        json.dumps(
            {k: v for k, v in result.items() if k != "completed_before_interruption"}, indent=2
        )
    )
    print("Data set:", release(studio, result, OUT / batch.run_id))


def main() -> None:
    """Read the command and do it."""
    parser = argparse.ArgumentParser(prog="python -m studio", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("draw", help="draw the pictures and write records.jsonl")
    one.add_argument("--out", type=Path, default=OUT)
    one.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    for name, words in (("plan", "show what would be ordered"), ("run", "make the recordings")):
        one = commands.add_parser(name, help=words)
        one.add_argument(
            "--policy", default="small", help="small, course, research or a .toml file"
        )
        if name == "plan":
            one.add_argument("--price", type=float, default=2.5, help="US dollars per GPU hour")
        else:
            one.add_argument("--name", required=True, help="the name of the run")
            one.add_argument("--real", action="store_true", help="order the Jobs, this costs money")
    args = parser.parse_args()
    if args.command == "draw":
        print(f"{len(draw(args.out, args.workers))} records in {RECORDS}, pictures in {args.out}")
    elif args.command == "plan":
        _show_plan(read(args.policy), args.price)
    else:
        _run(read(args.policy), args.name, args.real)


if __name__ == "__main__":
    main()
