"""Tests of the targets and of the commands. They read only saved files."""

from __future__ import annotations

import json
import sys

import pytest

from .. import __main__ as commands
from ..observe import numbers, targets
from ..policy import read
from ..release import release
from ..run import Studio


@pytest.fixture
def folder(cloud, records):
    rules = {"now": lambda: cloud.t, "sleep": cloud.move}
    Studio(cloud.batch(), records, read("course"), price=2.5, **rules).run()
    return cloud.folder / "hw3-test"


def test_the_three_numbers_come_from_the_files(folder):
    found = numbers(folder)
    summary = json.loads((folder / "summary.json").read_text())
    assert found["success_rate"] == 1
    assert found["cost_per_accepted_asset_usd"] == pytest.approx(
        summary["total_cost_usd"] / 30, abs=1e-5
    )
    rows = {row["key"]: row["pass"] for row in targets(folder)}
    assert rows["success_rate"] and not rows["cost_per_accepted_asset_usd"]  # 30 texts are few


def test_a_run_that_accepts_nothing_does_not_pass(folder):
    summary = json.loads((folder / "summary.json").read_text())
    (folder / "summary.json").write_text(json.dumps(summary | {"verdicts": {"UNCHECKED": 30}}))
    assert numbers(folder)["cost_per_accepted_asset_usd"] is None
    assert not any(row["pass"] for row in targets(folder) if row["key"] != "p95_time_per_asset_s")


def test_the_lines_have_the_form_of_the_course(folder):
    pytest.importorskip("mediafactory")
    from mediafactory.core.events import TraceEvent

    lines = (folder / "events.jsonl").read_text().splitlines()
    found = [TraceEvent.model_validate_json(line) for line in lines]
    assert len({event.event_id for event in found}) == len(found) == 60


def test_the_plan_of_every_policy_is_free_and_fits_to_its_limits(capsys, monkeypatch):
    for name in ("small", "course", "research"):
        monkeypatch.setattr(sys, "argv", ["studio", "plan", "--policy", name])
        commands.main()
        guess = json.loads(capsys.readouterr().out)["estimate"]
        limits = read(name).limits
        assert guess["usd"] < 0.8 * limits.budget_usd and guess["minutes"] < 0.8 * limits.minutes


def test_the_proof_of_a_run_is_copied(folder, tmp_path):
    out = commands.save_proof(folder, read("course"), tmp_path / "proof")
    assert {path.name for path in out.iterdir()} == set(commands.PROOF)


def test_the_whole_way_from_the_run_to_the_answer(cloud, records, tmp_path, capsys):
    rules = {"now": lambda: cloud.t, "sleep": cloud.move}
    policy = read("research")
    studio = Studio(cloud.batch("hw3-all"), records, policy, price=2.5, **rules)
    data = release(studio, studio.run(), tmp_path / "set")
    out = commands.save_proof(cloud.folder / "hw3-all", policy, tmp_path / "proof", data)
    assert len(list((out / "samples").iterdir())) == 3
    capsys.readouterr()
    commands._answer(data)
    said = capsys.readouterr().out
    assert "no clear difference" in said and "Nobody has listened yet" in said
    (data / "labels.csv").write_text(
        (data / "labels.csv").read_text().replace(".wav,", ".wav,yes", 1)
    )
    commands._answer(data)
    assert '"agreement": 1.0' in capsys.readouterr().out
