"""Notebook widgets for timed exercises with hints and solution reveal."""

from __future__ import annotations

import atexit
from html import escape
from pathlib import Path
from threading import Event, Thread
from time import monotonic
from typing import Sequence
from uuid import uuid4

import ipywidgets as widgets

from attention_lab.notebook_lab.reporting import build_push_message, publish_report
from attention_lab.notebook_lab.store import NotebookProgressStore, format_seconds


def _multiline_html_block(text: str) -> str:
    return "<pre style='white-space: pre-wrap; margin: 0;'>" + escape(text) + "</pre>"


class ExerciseWidgetController:
    """Owns the UI and local timer state for one exercise cell."""

    def __init__(
        self,
        *,
        store: NotebookProgressStore,
        session_id: str,
        notebook_id: str,
        exercise_id: str,
        title: str,
        prompt: str,
        hints: Sequence[str],
        solution: str,
    ) -> None:
        self.store = store
        self.session_id = session_id
        self.notebook_id = notebook_id
        self.exercise_id = exercise_id
        self.title = title
        self.prompt = prompt
        self.hints = list(hints)
        self.solution = solution
        self.revealed_hint_index = 0
        self.started_at: float | None = None
        self.timer_stop_event = Event()
        self.timer_thread: Thread | None = None

        self.timer_checkbox = widgets.Checkbox(
            value=True,
            description="Use timer",
            indent=False,
        )
        self.start_button = widgets.Button(description="Start timer", button_style="warning")
        self.solve_button = widgets.Button(description="Mark solved", button_style="success")
        self.hint_button = widgets.Button(description="Reveal hint")
        self.solution_button = widgets.Button(description="Reveal solution", button_style="danger")
        self.refresh_button = widgets.Button(description="Refresh stats")
        self.elapsed_html = widgets.HTML()
        self.stats_html = widgets.HTML()
        self.hint_output = widgets.Output()
        self.solution_output = widgets.Output()

        self.start_button.on_click(self._handle_start)
        self.solve_button.on_click(self._handle_solve)
        self.hint_button.on_click(self._handle_hint)
        self.solution_button.on_click(self._handle_solution)
        self.refresh_button.on_click(self._handle_refresh)

        self.store.record_event(
            session_id=self.session_id,
            notebook_id=self.notebook_id,
            exercise_id=self.exercise_id,
            title=self.title,
            event_type="viewed",
        )
        publish_report(self.store)
        self._refresh_stats()
        self._reset_elapsed_display()

        title_html = widgets.HTML(
            value=(
                "<div style='padding: 0.75rem 1rem; border-radius: 10px; "
                "background: linear-gradient(135deg, #f97316 0%, #fb923c 100%); color: white;'>"
                f"<strong>{escape(self.title)}</strong><br>"
                f"<span>{escape(self.exercise_id)}</span>"
                "</div>"
            )
        )
        prompt_html = widgets.HTML(
            value=(
                "<div style='padding: 0.75rem 1rem; border: 1px solid #fed7aa; "
                "background: #fff7ed; border-radius: 10px; margin-top: 0.5rem;'>"
                f"{_multiline_html_block(self.prompt)}"
                "</div>"
            )
        )
        controls = widgets.HBox(
            [
                self.timer_checkbox,
                self.start_button,
                self.solve_button,
                self.hint_button,
                self.solution_button,
                self.refresh_button,
            ]
        )
        self.widget = widgets.VBox(
            [
                title_html,
                prompt_html,
                self.stats_html,
                self.elapsed_html,
                controls,
                widgets.HTML("<strong>Hints</strong>"),
                self.hint_output,
                widgets.HTML("<strong>Solution</strong>"),
                self.solution_output,
            ]
        )

    def _reset_elapsed_display(self) -> None:
        self.elapsed_html.value = (
            "<div style='margin: 0.5rem 0; padding: 0.5rem 0.75rem; "
            "border-left: 4px solid #f97316; background: #fffbeb;'>Elapsed: 00:00</div>"
        )

    def _start_timer_loop(self) -> None:
        self.timer_stop_event.set()
        self.timer_stop_event = Event()

        def update_loop() -> None:
            while not self.timer_stop_event.wait(1.0):
                if self.started_at is None:
                    return
                elapsed = monotonic() - self.started_at
                self.elapsed_html.value = (
                    "<div style='margin: 0.5rem 0; padding: 0.5rem 0.75rem; "
                    "border-left: 4px solid #f97316; background: #fffbeb;'>"
                    f"Elapsed: {format_seconds(elapsed)}"
                    "</div>"
                )

        self.timer_thread = Thread(target=update_loop, daemon=True)
        self.timer_thread.start()

    def _refresh_stats(self) -> None:
        summary = self.store.get_exercise_summary(self.notebook_id, self.exercise_id)
        coach_prompt = build_push_message(summary)
        self.stats_html.value = (
            "<div style='margin: 0.75rem 0; padding: 0.75rem 1rem; border-radius: 10px; "
            "border: 1px solid #d6d3d1; background: #fafaf9;'>"
            f"<strong>History</strong><br>"
            f"Views: {summary.views} | "
            f"Completions: {summary.completions} | "
            f"Avg solve: {format_seconds(summary.average_seconds)} | "
            f"Best solve: {format_seconds(summary.best_seconds)} | "
            f"Hints: {summary.hint_reveals} | "
            f"Solutions: {summary.solution_reveals}<br>"
            f"Last solve: {escape(summary.last_completed_at or 'never')}<br>"
            f"<strong>Coach prompt:</strong> {escape(coach_prompt)}"
            "</div>"
        )

    def _handle_start(self, _: widgets.Button) -> None:
        if not self.timer_checkbox.value:
            self.elapsed_html.value = (
                "<div style='margin: 0.5rem 0; padding: 0.5rem 0.75rem; "
                "border-left: 4px solid #2563eb; background: #eff6ff;'>"
                "Timer disabled for this attempt. You can still mark the exercise as solved."
                "</div>"
            )
            return

        self.started_at = monotonic()
        self.start_button.disabled = True
        self.store.record_event(
            session_id=self.session_id,
            notebook_id=self.notebook_id,
            exercise_id=self.exercise_id,
            title=self.title,
            event_type="started",
        )
        publish_report(self.store)
        self._start_timer_loop()
        self._refresh_stats()

    def _handle_solve(self, _: widgets.Button) -> None:
        duration_seconds = None
        if self.timer_checkbox.value and self.started_at is not None:
            duration_seconds = monotonic() - self.started_at
        self.timer_stop_event.set()
        self.started_at = None
        self.start_button.disabled = False
        self.store.record_event(
            session_id=self.session_id,
            notebook_id=self.notebook_id,
            exercise_id=self.exercise_id,
            title=self.title,
            event_type="completed",
            metadata={
                "duration_seconds": duration_seconds,
                "timer_enabled": self.timer_checkbox.value,
            },
        )
        publish_report(self.store)
        if duration_seconds is not None:
            self.elapsed_html.value = (
                "<div style='margin: 0.5rem 0; padding: 0.5rem 0.75rem; "
                "border-left: 4px solid #16a34a; background: #f0fdf4;'>"
                f"Completed in {format_seconds(duration_seconds)}"
                "</div>"
            )
        else:
            self.elapsed_html.value = (
                "<div style='margin: 0.5rem 0; padding: 0.5rem 0.75rem; "
                "border-left: 4px solid #16a34a; background: #f0fdf4;'>"
                "Completed without timer."
                "</div>"
            )
        self._refresh_stats()

    def _handle_hint(self, _: widgets.Button) -> None:
        if self.revealed_hint_index >= len(self.hints):
            with self.hint_output:
                self.hint_output.clear_output()
                print("No more hints for this exercise.")
            return

        hint_text = self.hints[self.revealed_hint_index]
        self.revealed_hint_index += 1
        self.store.record_event(
            session_id=self.session_id,
            notebook_id=self.notebook_id,
            exercise_id=self.exercise_id,
            title=self.title,
            event_type="hint_revealed",
            metadata={"hint_index": self.revealed_hint_index},
        )
        publish_report(self.store)
        with self.hint_output:
            self.hint_output.clear_output()
            print(hint_text)
        self._refresh_stats()

    def _handle_solution(self, _: widgets.Button) -> None:
        self.store.record_event(
            session_id=self.session_id,
            notebook_id=self.notebook_id,
            exercise_id=self.exercise_id,
            title=self.title,
            event_type="solution_revealed",
        )
        publish_report(self.store)
        with self.solution_output:
            self.solution_output.clear_output()
            print(self.solution)
        self._refresh_stats()

    def _handle_refresh(self, _: widgets.Button) -> None:
        publish_report(self.store)
        self._refresh_stats()


class NotebookCoach:
    """High-level notebook API for timed exercises."""

    def __init__(self, notebook_id: str, repo_root: Path | None = None) -> None:
        self.notebook_id = notebook_id
        self.store = NotebookProgressStore(repo_root=repo_root)
        timestamp = self.store.state["updated_at"].replace(":", "").replace("+00:00", "Z")
        self.session_id = f"{notebook_id}-{timestamp}-{uuid4().hex[:8]}"
        self.store.ensure_session(session_id=self.session_id, notebook_id=self.notebook_id)
        publish_report(self.store)
        atexit.register(self.finish_session)

    def exercise(
        self,
        *,
        exercise_id: str,
        title: str,
        prompt: str,
        hints: Sequence[str] | None = None,
        solution: str,
    ) -> widgets.VBox:
        controller = ExerciseWidgetController(
            store=self.store,
            session_id=self.session_id,
            notebook_id=self.notebook_id,
            exercise_id=exercise_id,
            title=title,
            prompt=prompt,
            hints=hints or [],
            solution=solution,
        )
        return controller.widget

    def finish_session(self) -> Path:
        self.store.finish_session(self.session_id)
        return publish_report(self.store)
