"""Use the studio from a terminal.

::

    python -m studio draw                                  # pictures and records.jsonl, free
    python -m studio plan --policy course                  # what would it order and cost? free
    python -m studio run --policy course --name hw3-voice-1          # checks the account, free
    python -m studio run --policy course --name hw3-voice-1 --real   # orders the Jobs, paid
    python -m studio answer out/studio/<run>               # what does the data set say? free
    python -m studio trace runs/<run>                      # every step in MLflow, free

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
from .draw import RECORDS, draw, sheets
from .policy import Policy, read
from .study import agreement, read_rows, study

OUT = cloud.ROOT / "out" / "studio"  # not in Git
PROOF = ("summary.json", "evidence.json", "events.jsonl", "policy.json")
TABLES = ("README.md", "metadata.csv", "labels.csv")


def _show_plan(policy: Policy, texts: Path, price: float) -> None:
    cloud.use_course()
    from .plan import plan, summary
    from .run import estimate

    takes = plan(records.load(texts), policy)
    print(json.dumps(summary(takes) | {"estimate": estimate(takes, policy, price)}, indent=2))


def save_proof(batch_folder: Path, policy: Policy, folder: Path, data: Path | None = None) -> Path:
    """Copy the small files of a run into the repository, for Git.

    Parameters
    ----------
    batch_folder : Path
        The folder of the run, with its summary.
    policy : Policy
    folder : Path
        Where the files go.
    data : Path, optional
        The data set. Its tables and three recordings are copied too, but not all the sound.
    """
    folder.mkdir(parents=True, exist_ok=True)
    (batch_folder / "policy.json").write_text(policy.model_dump_json(indent=2) + "\n", "utf-8")
    for name in PROOF:
        shutil.copyfile(batch_folder / name, folder / name)
    if data:
        from .release import keep_answers

        keep_answers(folder / "labels.csv", data / "labels.csv")
        for name in TABLES:
            shutil.copyfile(data / name, folder / name)
        (folder / "samples").mkdir(exist_ok=True)
        lines = [x for x in read_rows(data / "metadata.csv") if x["verdict"] == "PASS"]
        for line in sorted(lines, key=lambda x: float(x["seconds"]))[:3]:  # short ones, for Git
            source = data / line["file_name"]
            shutil.copyfile(source, folder / "samples" / source.name)
    return folder


def _answer(data: Path) -> None:
    """Print what the data set says, and how far the listener can be trusted."""
    lines = read_rows(data / "metadata.csv")
    if {line["writing"] for line in lines} == {"figures", "words"}:
        print("Do words help?", json.dumps(study(lines), indent=2))
    labels = read_rows(data / "labels.csv")
    if any(label["every_number_right"] for label in labels):
        print("The listener against a person:", json.dumps(agreement(lines, labels), indent=2))
    else:
        print(f"Nobody has listened yet. Write yes or no into {data / 'labels.csv'}")


def _run(policy: Policy, texts: Path, name: str, real: bool) -> None:
    batch, price = cloud.connect(name, policy.jobs.platform, policy.jobs.preset)
    _show_plan(policy, texts, price)
    if not real:
        print("Only a check, nothing was ordered. Add --real for the paid run.")
        return
    from .release import release
    from .run import Studio

    studio = Studio(batch, records.load(texts), policy, price=price)
    result = studio.run()
    print(
        json.dumps(
            {k: v for k, v in result.items() if k != "completed_before_interruption"}, indent=2
        )
    )
    data = release(studio, result, OUT / batch.run_id)
    save_proof(batch.folder, policy, cloud.HERE / "runs" / batch.run_id, data)
    print("Data set:", data)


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
        one.add_argument("--records", type=Path, default=RECORDS, help="your own texts")
        if name == "plan":
            one.add_argument("--price", type=float, default=2.5, help="US dollars per GPU hour")
        else:
            one.add_argument("--name", required=True, help="the name of the run")
            one.add_argument("--real", action="store_true", help="order the Jobs, this costs money")
    one = commands.add_parser("answer", help="what does a data set say?")
    one.add_argument("data", type=Path)
    one = commands.add_parser("trace", help="load a run into MLflow, see lesson 4.3")
    one.add_argument("run", type=Path)
    args = parser.parse_args()
    if args.command == "draw":
        texts = draw(args.out, args.workers)
        sheets(texts, args.out)
        print(f"{len(texts)} records in {RECORDS}, pictures in {args.out}")
    elif args.command == "answer":
        _answer(args.data)
    elif args.command == "trace":
        from .observe import traces

        print(traces(args.run))
    elif args.command == "plan":
        _show_plan(read(args.policy), args.records, args.price)
    else:
        _run(read(args.policy), args.records, args.name, args.real)


if __name__ == "__main__":
    main()
