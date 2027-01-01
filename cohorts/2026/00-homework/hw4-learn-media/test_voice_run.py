"""Our voice runs as one product: counted once, honest about labels, and no mark is invented."""

from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import voice_run


@pytest.fixture
def runs(tmp_path):
    """Return two small runs. The second one uses text ``a`` again and repairs ``b``."""
    def event(name, number, seconds, usd, step="voice"):
        return {"record_id": name, "event_id": number, "t_gen_s": seconds, "cost_usd": usd, "name": step}

    made = []
    for name, verdicts, cost, events in (
        ("one", {"PASS": 1, "RETRY": 1}, 1.0, [event("a", "a1", 1.0, 0.1), event("b", "b1", 2.0, 0.2, "listen")]),
        ("two", {"PASS": 2}, 0.5, [event("a", "a1", 1.0, 0.0), event("b", "b2", 3.0, 0.3)]),
    ):
        folder = tmp_path / name
        folder.mkdir()
        (folder / "summary.json").write_text(
            json.dumps({"verdicts": verdicts, "recordings": 2, "total_cost_usd": cost})
        )
        (folder / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        made.append(folder)
    return made


def test_all_costs_count_and_work_that_is_used_again_counts_once(runs):
    found = voice_run.whole(runs, before_usd=0.5)
    assert found["success_rate"] == 1.0 and found["total_cost_usd"] == 2.0
    assert found["cost_per_accepted_asset_usd"] == 1.0
    assert 4.5 < found["p95_time_per_asset_s"] <= 5.0  # b: two tries, 2 + 3 seconds. a: 1 second


def test_the_parts_of_the_cost_are_the_whole_cost(runs):
    parts = voice_run.money(runs, before_usd=0.5)
    assert sum(usd for usd, _ in parts.values()) == pytest.approx(2.0)
    assert sum(share for _, share in parts.values()) == pytest.approx(1.0)
    assert parts["voice"][0] == pytest.approx(0.4)


def test_without_an_accepted_recording_there_is_no_number(runs):
    (runs[-1] / "summary.json").write_text('{"verdicts": {"RETRY": 2}, "recordings": 2, "total_cost_usd": 1}')
    with pytest.raises(ValueError, match="No recording was accepted"):
        voice_run.whole(runs)


def test_a_mark_is_found_only_if_it_is_there(tmp_path):
    plain, with_mark = tmp_path / "plain.wav", tmp_path / "mark.wav"
    plain.write_bytes(b"RIFF sound")
    with_mark.write_bytes(b"RIFF http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia")
    assert voice_run.marked([plain, with_mark]) == {"plain.wav": False, "mark.wav": True}


def test_the_sentence_about_trust_speaks_about_recordings():
    evals = voice_run.compared()
    text = voice_run.trust(evals)
    assert evals["original_brief_agreement"]["paired"] == 20
    assert "listening model agreed with" in text and "20 recordings are few" in text
    assert "picture" not in text


def test_the_notebook_runs_and_its_pages_hold_the_measured_numbers(tmp_path, monkeypatch):
    pytest.importorskip("mlflow", reason="MLflow is not installed: add --with 'mlflow>=3.18,<3.19'")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "voice_run.py").write_text("")
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    monkeypatch.setattr(voice_run.load_traces, "__defaults__", (voice_run.RUNS, tmp_path / "out"))
    out, space = io.StringIO(), {}
    with contextlib.redirect_stdout(out):
        for cell in json.loads((HERE / "01-go-or-no-go.ipynb").read_text("utf-8"))["cells"]:
            if cell["cell_type"] == "code":
                exec("".join(cell["source"]), space)  # noqa: S102  (our own notebook)
    numbers = voice_run.whole()
    brief = (tmp_path / "runs" / voice_run.RUNS[-1].name / "capstone_brief.md").read_text("utf-8")
    assert "Decision: GO WITH CONDITIONS" in out.getvalue()
    for name in ("success_rate", "p95_time_per_asset_s", "cost_per_accepted_asset_usd"):
        assert f"| {numbers[name]} | yes |" in brief
    assert "Christmas" not in brief and "AI-content marking | **red**" in brief
    notes = " ".join((HERE / "README.md").read_text("utf-8").split())
    for text in (
        f"{numbers['success_rate']}, {numbers['accepted']} of {numbers['recordings']}",
        f"{numbers['p95_time_per_asset_s']} s",
        f"${numbers['cost_per_accepted_asset_usd']}",
        f"${numbers['total_cost_usd']}",
        *(f"${usd:.4f} | {share:.1%}" for usd, share in voice_run.money().values()),
    ):
        assert text in notes, text
