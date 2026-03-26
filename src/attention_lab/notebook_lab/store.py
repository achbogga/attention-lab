"""Persistent progress tracking for notebook exercises."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def format_seconds(value: float | None) -> str:
    if value is None:
        return "n/a"

    total_seconds = int(round(value))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def discover_repo_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    candidates = [current, *current.parents]
    markers = {"pyproject.toml", "program.md", "AGENTS.md"}

    for candidate in candidates:
        if markers.issubset({path.name for path in candidate.iterdir()}):
            return candidate

    raise FileNotFoundError("Could not discover the Attention Lab repo root from the current path.")


def exercise_key(notebook_id: str, exercise_id: str) -> str:
    return f"{notebook_id}::{exercise_id}"


@dataclass
class ExerciseSummary:
    exercise_key: str
    notebook_id: str
    exercise_id: str
    title: str
    views: int
    starts: int
    completions: int
    timed_completions: int
    total_seconds: float
    average_seconds: float | None
    best_seconds: float | None
    hint_reveals: int
    solution_reveals: int
    last_viewed_at: str | None
    last_completed_at: str | None
    last_solution_revealed_at: str | None
    last_hint_revealed_at: str | None


class NotebookProgressStore:
    """Owns the on-disk learning state and report generation."""

    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = discover_repo_root(repo_root)
        self.data_dir = self.repo_root / ".attention_lab"
        self.state_path = self.data_dir / "progress.json"
        self.report_path = self.repo_root / "report.html"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {
                "version": 1,
                "updated_at": utc_now_iso(),
                "sessions": {},
                "exercises": {},
            }

        with self.state_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _write_state(self) -> None:
        self.state["updated_at"] = utc_now_iso()
        with NamedTemporaryFile("w", encoding="utf-8", delete=False, dir=self.data_dir) as handle:
            json.dump(self.state, handle, indent=2, sort_keys=True)
            handle.write("\n")
            temp_path = Path(handle.name)
        temp_path.replace(self.state_path)

    def ensure_session(self, session_id: str, notebook_id: str) -> None:
        sessions = self.state.setdefault("sessions", {})
        if session_id not in sessions:
            sessions[session_id] = {
                "session_id": session_id,
                "notebook_id": notebook_id,
                "started_at": utc_now_iso(),
                "ended_at": None,
                "last_updated_at": utc_now_iso(),
                "event_count": 0,
                "exercise_keys": [],
            }
            self._write_state()

    def finish_session(self, session_id: str) -> None:
        session = self.state.setdefault("sessions", {}).get(session_id)
        if session is None:
            return

        session["ended_at"] = utc_now_iso()
        session["last_updated_at"] = utc_now_iso()
        self._write_state()

    def record_event(
        self,
        *,
        session_id: str,
        notebook_id: str,
        exercise_id: str,
        title: str,
        event_type: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.ensure_session(session_id=session_id, notebook_id=notebook_id)
        key = exercise_key(notebook_id, exercise_id)
        exercises = self.state.setdefault("exercises", {})
        exercise = exercises.setdefault(
            key,
            {
                "exercise_key": key,
                "notebook_id": notebook_id,
                "exercise_id": exercise_id,
                "title": title,
                "events": [],
            },
        )
        exercise["title"] = title

        event = {
            "type": event_type,
            "at": utc_now_iso(),
            "session_id": session_id,
        }
        if metadata:
            event.update(metadata)
        exercise["events"].append(event)

        session = self.state["sessions"][session_id]
        session["event_count"] += 1
        session["last_updated_at"] = utc_now_iso()
        if key not in session["exercise_keys"]:
            session["exercise_keys"].append(key)

        self._write_state()
        return event

    def get_exercise_summary(self, notebook_id: str, exercise_id: str) -> ExerciseSummary:
        key = exercise_key(notebook_id, exercise_id)
        exercise = self.state.setdefault("exercises", {}).get(key)
        if exercise is None:
            return ExerciseSummary(
                exercise_key=key,
                notebook_id=notebook_id,
                exercise_id=exercise_id,
                title=exercise_id,
                views=0,
                starts=0,
                completions=0,
                timed_completions=0,
                total_seconds=0.0,
                average_seconds=None,
                best_seconds=None,
                hint_reveals=0,
                solution_reveals=0,
                last_viewed_at=None,
                last_completed_at=None,
                last_solution_revealed_at=None,
                last_hint_revealed_at=None,
            )

        events = exercise["events"]
        timed_durations = [
            float(event["duration_seconds"])
            for event in events
            if event["type"] == "completed" and event.get("duration_seconds") is not None
        ]
        average_seconds = sum(timed_durations) / len(timed_durations) if timed_durations else None
        best_seconds = min(timed_durations) if timed_durations else None

        def last_timestamp(event_type: str) -> str | None:
            matching = [event["at"] for event in events if event["type"] == event_type]
            return matching[-1] if matching else None

        return ExerciseSummary(
            exercise_key=key,
            notebook_id=notebook_id,
            exercise_id=exercise_id,
            title=exercise["title"],
            views=sum(event["type"] == "viewed" for event in events),
            starts=sum(event["type"] == "started" for event in events),
            completions=sum(event["type"] == "completed" for event in events),
            timed_completions=len(timed_durations),
            total_seconds=sum(timed_durations),
            average_seconds=average_seconds,
            best_seconds=best_seconds,
            hint_reveals=sum(event["type"] == "hint_revealed" for event in events),
            solution_reveals=sum(event["type"] == "solution_revealed" for event in events),
            last_viewed_at=last_timestamp("viewed"),
            last_completed_at=last_timestamp("completed"),
            last_solution_revealed_at=last_timestamp("solution_revealed"),
            last_hint_revealed_at=last_timestamp("hint_revealed"),
        )

    def get_session_summary(self, session_id: str) -> dict[str, Any]:
        session = self.state.setdefault("sessions", {}).get(session_id)
        if session is None:
            return {
                "session_id": session_id,
                "exercise_count": 0,
                "event_count": 0,
                "timed_completions": 0,
                "timed_seconds": 0.0,
            }

        exercises = [self.state["exercises"][key] for key in session["exercise_keys"]]
        timed_seconds = 0.0
        timed_completions = 0
        for exercise in exercises:
            for event in exercise["events"]:
                if event["session_id"] != session_id:
                    continue
                if event["type"] == "completed" and event.get("duration_seconds") is not None:
                    timed_seconds += float(event["duration_seconds"])
                    timed_completions += 1

        return {
            "session_id": session_id,
            "exercise_count": len(session["exercise_keys"]),
            "event_count": session["event_count"],
            "timed_completions": timed_completions,
            "timed_seconds": timed_seconds,
            "started_at": session["started_at"],
            "ended_at": session["ended_at"],
        }

    def list_exercise_summaries(self) -> list[ExerciseSummary]:
        summaries = [
            self.get_exercise_summary(notebook_id=exercise["notebook_id"], exercise_id=exercise["exercise_id"])
            for exercise in self.state.setdefault("exercises", {}).values()
        ]
        return sorted(summaries, key=lambda summary: (summary.notebook_id, summary.exercise_id))
