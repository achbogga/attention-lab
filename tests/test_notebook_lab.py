from pathlib import Path

from attention_lab.notebook_lab import publish_report
from attention_lab.notebook_lab.reporting import build_push_message
from attention_lab.notebook_lab.store import NotebookProgressStore, format_seconds


def test_store_persists_events_and_generates_report(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    (tmp_path / "program.md").write_text("", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("", encoding="utf-8")

    store = NotebookProgressStore(repo_root=tmp_path)
    session_id = "session-1"
    store.ensure_session(session_id=session_id, notebook_id="day1")
    store.record_event(
        session_id=session_id,
        notebook_id="day1",
        exercise_id="scores",
        title="Scaled dot-product scores",
        event_type="viewed",
    )
    store.record_event(
        session_id=session_id,
        notebook_id="day1",
        exercise_id="scores",
        title="Scaled dot-product scores",
        event_type="completed",
        metadata={"duration_seconds": 120.0, "timer_enabled": True},
    )
    report_path = publish_report(store)

    assert store.state_path.exists()
    assert report_path.exists()
    report_html = report_path.read_text(encoding="utf-8")
    assert "Scaled dot-product scores" in report_html
    assert "02:00" in report_html


def test_push_message_gets_stricter_after_solution_reveals(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    (tmp_path / "program.md").write_text("", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("", encoding="utf-8")

    store = NotebookProgressStore(repo_root=tmp_path)
    session_id = "session-2"
    store.ensure_session(session_id=session_id, notebook_id="day1")
    for _ in range(2):
        store.record_event(
            session_id=session_id,
            notebook_id="day1",
            exercise_id="module",
            title="Build the full module",
            event_type="solution_revealed",
        )

    summary = store.get_exercise_summary("day1", "module")
    message = build_push_message(summary)
    assert "revealed the solution multiple times" in message


def test_format_seconds_formats_longer_durations() -> None:
    assert format_seconds(65.0) == "01:05"
    assert format_seconds(3661.0) == "1:01:01"

