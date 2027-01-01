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


def test_every_file_counts_and_an_old_table_has_no_marks(tmp_path):
    from studio.mark import FILM, mark

    def write(name, lines):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n")

    places = (tmp_path / "voices", tmp_path / "films", tmp_path)
    film = b"\0\0\0\x0cftypisom"
    (tmp_path / "films").mkdir()
    (tmp_path / "films" / "example.mp4").write_bytes(film)
    write("voices/metadata.csv", ["file_name", "a.wav", "b.wav"])
    write("films/films.csv", ["file_name", "a.mp4"])
    assert voice_run.marked(*places) == {"recordings": (0, 2), "videos": (0, 1), "example files": (0, 1)}
    (tmp_path / "films" / "example.mp4").write_bytes(mark(film, FILM, "The voice is made by AI."))
    write("voices/metadata.csv", ["file_name,ai_mark", "a.wav,yes", "b.wav,", ",", "c.wav,yes"])
    write("films/films.csv", ["file_name,ai_mark", "a.mp4,yes"])
    assert voice_run.marked(*places) == {"recordings": (2, 3), "videos": (1, 1), "example files": (1, 1)}


def test_the_notes_tell_the_saved_decision():
    notes = " ".join((HERE / "README.md").read_text("utf-8").split())
    found = voice_run.marked()
    assert ", ".join(f"{some} of {every} {name}" for name, (some, every) in found.items()) in notes
    saved = (HERE / "runs" / voice_run.RUNS[-1].name / "readiness.md").read_text("utf-8")
    decision = saved.split("**Decision**, using the rule in `slo.md`: **")[1].split("**")[0]
    assert f"- **Answer:** **{decision}.**" in notes


def test_the_sentence_about_trust_speaks_about_recordings():
    evals = voice_run.compared()
    text = voice_run.trust(evals)
    assert evals["original_brief_agreement"]["paired"] == 20
    assert "listening model agreed with" in text and "20 recordings are few" in text
    assert "picture" not in text


@pytest.mark.parametrize(
    ("videos", "decision", "row"), [((2, 3), "GO WITH CONDITIONS", "**red**"), ((3, 3), "GO", "green")]
)
def test_the_notebook_runs_and_its_pages_hold_the_measured_numbers(tmp_path, monkeypatch, videos, decision, row):
    pytest.importorskip("mlflow", reason="MLflow is not installed: add --with 'mlflow>=3.18,<3.19'")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "voice_run.py").write_text("")
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    monkeypatch.setattr(voice_run.load_traces, "__defaults__", (voice_run.RUNS, tmp_path / "out"))
    monkeypatch.setattr(voice_run, "marked", lambda: {"recordings": (2, 2), "videos": videos})
    out, space = io.StringIO(), {}
    with contextlib.redirect_stdout(out):
        for cell in json.loads((HERE / "01-go-or-no-go.ipynb").read_text("utf-8"))["cells"]:
            if cell["cell_type"] == "code":
                exec("".join(cell["source"]), space)  # noqa: S102  (our own notebook)
    numbers = voice_run.whole()
    brief = (tmp_path / "runs" / voice_run.RUNS[-1].name / "capstone_brief.md").read_text("utf-8")
    assert f"Decision: {decision} |" in out.getvalue()
    for name in ("success_rate", "p95_time_per_asset_s", "cost_per_accepted_asset_usd"):
        assert f"| {numbers[name]} | yes |" in brief
    assert "Christmas" not in brief and f"AI-content marking | {row} | With a mark: 2 of 2 recordings" in brief
    notes = " ".join((HERE / "README.md").read_text("utf-8").split())
    for text in (
        f"{numbers['success_rate']}, {numbers['accepted']} of {numbers['recordings']}",
        f"{numbers['p95_time_per_asset_s']} s",
        f"${numbers['cost_per_accepted_asset_usd']}",
        f"${numbers['total_cost_usd']}",
        *(f"${usd:.4f} | {share:.1%}" for usd, share in voice_run.money().values()),
    ):
        assert text in notes, text
