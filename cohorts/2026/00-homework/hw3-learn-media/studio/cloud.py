"""Connect to the files of the course and to the account of the reader. Nothing here costs money.

Notes
-----
For users: `connect` checks the login, the bucket and today's price before anything can be ordered.

For developers: the helpers of the course are single files and no package, so their folder has to be
on the import path. Only this file and the tests touch the path.

See Also
--------
run.py : Uses the connection.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from batch_jobs import SpotBatch

__all__ = ["HERE", "ROOT", "connect", "use_course"]

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[3]


def use_course(*modules: str) -> None:
    """Make the helper files of the course importable.

    Parameters
    ----------
    *modules : str
        Folders of the course. Module 3 is always there.
    """
    for folder in (
        HERE,
        HERE.with_name("hw3"),  # ledger.py and factory.py are shared with the homework
        *(ROOT / m / "code" for m in ("03-batch-media-generation-at-scale", *modules)),
    ):
        if not folder.is_dir():
            raise FileNotFoundError(f"{folder} is missing. Use this inside the course repository.")
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))


def connect(name: str, platform: str = "", preset: str = "") -> tuple[SpotBatch, float]:
    """Return the run folder in the bucket, and today's price for one GPU hour.

    Parameters
    ----------
    name : str
        The name of the run. The same name goes on with an unfinished run.
    platform : str, optional
        The GPU, see `policy.Jobs`. Without it nothing can be ordered, and the price is 0.
    preset : str, optional
        The size of the machine. Only a GPU with a fixed price needs it.

    Raises
    ------
    RuntimeError
        If the bucket is not named, the Nebius CLI is missing or the login is over.
    """
    use_course()
    import dotenv
    import factory

    from batch_jobs import SpotBatch
    from lesson_runs import live_id

    # BUCKET is in the .env file of homework 2, the storage keys are in the AWS profile "nebius".
    dotenv.load_dotenv(ROOT / "02-multi-agent-media-workflows" / "code" / ".env", override=True)
    if not (os.environ.get("AWS_PROFILE") or os.environ.get("AWS_ACCESS_KEY_ID")):
        os.environ["AWS_PROFILE"] = "nebius"
    bucket = os.environ.get("BUCKET", "")
    if not bucket or "://" in bucket:
        raise RuntimeError("Set BUCKET in 02-multi-agent-media-workflows/code/.env, only the name")
    if not shutil.which("nebius"):
        raise RuntimeError("The program `nebius` is not installed here")
    try:
        command = ["nebius", "iam", "whoami", "--no-browser"]
        quiet = {"capture_output": True, "stdin": subprocess.DEVNULL, "timeout": 90}
        login = subprocess.run(command, **quiet).returncode == 0  # noqa: S603, PLW1510
    except subprocess.TimeoutExpired:  # it waits for a login in the browser
        login = False
    if not login:
        raise RuntimeError("Log in again in a terminal: nebius iam whoami --no-browser")

    if not platform:
        with contextlib.redirect_stdout(io.StringIO()):  # it speaks about Jobs, and there are none
            return SpotBatch(bucket, run_id=live_id("hw3", name)), 0.0
    batch = SpotBatch(bucket, run_id=live_id("hw3", name))
    size = {"preset": preset} if preset else {}
    price = os.environ.get("HW3_PRICE") or factory.spot_price(batch.region, platform, **size)
    return batch, float(price)
