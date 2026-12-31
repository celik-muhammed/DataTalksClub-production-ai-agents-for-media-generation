"""Rent one GPU Endpoint, measure its start, and always delete it again.

Homework 1 needs the time from the order of the Endpoint until the model answers. On 22 December
a person pressed the button and started the clock by hand, and the clock started too late. Here
the same code orders the Endpoint and starts the clock.

Notes
-----
For users: the Endpoint is deleted when the block ends, also after an error or Ctrl+C. Only a
killed notebook or a lost connection can leave it running. Then ``leftovers`` finds it.

For developers: ``make`` and ``remove`` can be replaced, so the tests need no account and no GPU.

See Also
--------
test_gpu_run.py : The tests.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

__all__ = [
    "MACHINES",
    "PREFIX",
    "SANA_IMAGE",
    "Rental",
    "leftovers",
    "remove_endpoint",
    "rent",
    "sana",
]

PREFIX = "hw1-sana-"
SANA_IMAGE = "cr.eu-north1.nebius.cloud/e00gw2b7v3pxetvpy7/sana-serve:d315ae1"  # as in lesson 2.3

# Exact machines, because the price belongs to the machine and not only to the GPU.
MACHINES = {
    "l40s": ("gpu-l40s-a", "1gpu-8vcpu-32gb"),  # the machine of the course template (lesson 02)
    "h100": ("gpu-h100-sxm", "1gpu-16vcpu-200gb"),
}


@dataclass
class Rental:
    """A rented Endpoint and its times in seconds.

    Attributes
    ----------
    endpoint : object
        The Endpoint, with ``url`` and ``token``.
    startup_s : float
        From the order until Nebius says ``RUNNING``. Waiting for a free GPU is included.
    load_s : float
        From ``RUNNING`` until the model answers.
    total_s : float or None
        From the order until the Endpoint is deleted. None while the block runs.
    """

    endpoint: Any
    startup_s: float
    load_s: float
    total_s: float | None = None


def sana(name: str, gpu: str) -> Any:
    """Describe the Sana Endpoint on a spot GPU. This orders nothing.

    Parameters
    ----------
    name : str
        Its name. Begin it with ``PREFIX``, so that ``leftovers`` finds it.
    gpu : str
        A key of ``MACHINES``.

    Returns
    -------
    nebius_serverless.Endpoint
    """
    import nebius_serverless as ns

    platform, preset = MACHINES[gpu]
    return ns.Endpoint(
        name=name,
        image=SANA_IMAGE,
        port=8000,
        platform=platform,
        preset=preset,
        pricing="spot",
        disk="500Gi",
        shm="16Gi",
    )


def leftovers(prefix: str = PREFIX) -> list[tuple[str, str]]:
    """List the name and state of every Endpoint that begins with ``prefix``."""
    from gpu_utils import nebius

    found = nebius("ai", "endpoint", "list").get("items", [])
    return [
        (e["metadata"]["name"], e.get("status", {}).get("state", "?"))
        for e in found
        if e["metadata"]["name"].startswith(prefix)
    ]


def remove_endpoint(name: str) -> None:
    """Delete the Endpoint with this name and wait until it is gone.

    Raises
    ------
    RuntimeError
        If it is still there. It may still cost money.
    """
    import gpu_utils

    before = gpu_utils.NAME_PREFIX
    gpu_utils.NAME_PREFIX = name  # the course's cleanup deletes by prefix: only this Endpoint
    try:
        gpu_utils.delete_agent_endpoints()
        left = leftovers(name)
    finally:
        gpu_utils.NAME_PREFIX = before
    if left:
        raise RuntimeError(f"STILL THERE, it may cost money: {left}. Delete it in the console.")


@contextmanager
def rent(
    name: str,
    gpu: str,
    *,
    start_limit: str = "20m",
    load_limit: str = "15m",
    make: Callable[[str, str], Any] = sana,
    remove: Callable[[str], None] = remove_endpoint,
    clock: Callable[[], float] = time.monotonic,
) -> Iterator[Rental]:
    """Order an Endpoint, wait until its model answers, and delete it at the end.

    Parameters
    ----------
    name, gpu : str
        See `sana`.
    start_limit, load_limit : str, optional
        How long to wait for ``RUNNING`` and then for the model.
    make, remove, clock : callable, optional
        Replaced in the tests.

    Yields
    ------
    Rental

    Raises
    ------
    RuntimeError
        If the Endpoint does not run. It is deleted first.
    """
    endpoint = make(name, gpu)
    rental = None
    start = clock()
    try:
        endpoint.create()
        endpoint.wait(start_limit)
        if endpoint.status != "RUNNING":
            raise RuntimeError(f"The Endpoint is {endpoint.status}. Maybe no {gpu} is free now.")
        running = clock()
        endpoint.wait(load_limit, probe="/v1/models")
        if endpoint.status != "RUNNING":
            raise RuntimeError(f"The Endpoint is {endpoint.status} and the model never answered.")
        rental = Rental(endpoint, round(running - start, 2), round(clock() - running, 2))
        yield rental
    finally:
        remove(name)  # also if create() failed: the order may have arrived
        if rental is not None:
            rental.total_s = round(clock() - start, 2)
