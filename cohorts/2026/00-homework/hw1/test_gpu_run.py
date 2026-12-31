"""Tests of gpu_run.py. They need no account and no GPU."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import gpu_run


class Fake:
    """An Endpoint that needs 100 s to start and 50 s to load."""

    def __init__(self, now, status="RUNNING", fail=None):
        self.now, self.status, self.fail = now, status, fail

    def create(self):
        if self.fail == "create":
            raise ConnectionError("no answer")

    def wait(self, limit, probe=None):
        if self.fail == ("probe" if probe else "wait"):
            raise TimeoutError(limit)
        self.now[0] += 50 if probe else 100


def rent(fake, now, removed):
    def remove(name):
        now[0] += 7
        removed.append(name)

    return gpu_run.rent(
        "hw1-sana-x", "l40s", make=lambda name, gpu: fake, remove=remove, clock=lambda: now[0]
    )


def test_the_times_begin_with_the_order_and_end_with_the_delete():
    now, removed = [0.0], []
    with rent(Fake(now), now, removed) as rental:
        assert (rental.startup_s, rental.load_s, rental.total_s) == (100, 50, None)
        assert removed == []
        now[0] += 20
    assert (rental.total_s, removed) == (177, ["hw1-sana-x"])


@pytest.mark.parametrize("fail", ["create", "wait", "probe"])
def test_a_failed_start_is_deleted(fail):
    now, removed = [0.0], []
    with pytest.raises((ConnectionError, TimeoutError)), rent(Fake(now, fail=fail), now, removed):
        pytest.fail("the block must not run")
    assert removed == ["hw1-sana-x"]


def test_an_endpoint_that_does_not_run_is_deleted():
    now, removed = [0.0], []
    with pytest.raises(RuntimeError, match="STOPPED"):
        with rent(Fake(now, status="STOPPED"), now, removed):
            pytest.fail("the block must not run")
    assert removed == ["hw1-sana-x"]


@pytest.mark.parametrize("error", [ValueError, KeyboardInterrupt])
def test_an_error_while_making_pictures_deletes_the_endpoint(error):
    now, removed = [0.0], []
    with pytest.raises(error), rent(Fake(now), now, removed):
        raise error
    assert removed == ["hw1-sana-x"]


@pytest.fixture
def cloud(monkeypatch):
    """Imitate gpu_utils of the course with two Endpoints in the project."""
    names = ["hw1-sana-1", "agent-sana-2"]
    utils = SimpleNamespace(NAME_PREFIX="agent-", works=True)
    utils.nebius = lambda *a: {
        "items": [{"metadata": {"name": n}, "status": {"state": "RUNNING"}} for n in names]
    }

    def delete():
        if utils.works:
            names[:] = [n for n in names if not n.startswith(utils.NAME_PREFIX)]

    utils.delete_agent_endpoints = delete
    monkeypatch.setitem(sys.modules, "gpu_utils", utils)
    return utils, names


def test_only_our_endpoint_is_deleted(cloud):
    utils, names = cloud
    assert gpu_run.leftovers() == [("hw1-sana-1", "RUNNING")]
    gpu_run.remove_endpoint("hw1-sana-1")
    assert names == ["agent-sana-2"]
    assert utils.NAME_PREFIX == "agent-"


def test_an_endpoint_that_stays_is_an_error(cloud):
    cloud[0].works = False
    with pytest.raises(RuntimeError, match="STILL THERE"):
        gpu_run.remove_endpoint("hw1-sana-1")


@pytest.mark.parametrize("gpu", list(gpu_run.MACHINES))
def test_the_order_names_the_exact_spot_machine(gpu):
    command = gpu_run.sana("hw1-sana-1", gpu).to_cli()
    for part in (*gpu_run.MACHINES[gpu], "--preemptible"):
        assert part in command
