"""HTML reporting for notebook progress."""

from __future__ import annotations

from html import escape
from pathlib import Path
import sys

from attention_lab.notebook_lab.store import ExerciseSummary, NotebookProgressStore, format_seconds


def build_push_message(summary: ExerciseSummary) -> str:
    if summary.solution_reveals >= 2:
        return (
            "Push: you have revealed the solution multiple times here. "
            "Force one full attempt from memory before revealing it again."
        )

    if summary.hint_reveals >= 3:
        return (
            "Push: you are leaning on hints here. Start by writing tensor shapes and the data flow "
            "before touching the hint button."
        )

    if summary.average_seconds and summary.average_seconds >= 15 * 60:
        return (
            f"Push: this exercise usually takes you {format_seconds(summary.average_seconds)}. "
            "Slow down and narrate each tensor transformation."
        )

    if summary.completions == 0:
        return "Push: first clean rep. Start the timer, write the shapes, and stay off the solution."

    if summary.best_seconds is not None:
        return (
            f"Push: you have solved this before. Your best timed solve is "
            f"{format_seconds(summary.best_seconds)}. Beat it without revealing the solution."
        )

    return "Push: finish this one without revealing the full answer."


def build_report_html(store: NotebookProgressStore) -> str:
    summaries = store.list_exercise_summaries()
    total_views = sum(summary.views for summary in summaries)
    total_completions = sum(summary.completions for summary in summaries)
    total_hints = sum(summary.hint_reveals for summary in summaries)
    total_solutions = sum(summary.solution_reveals for summary in summaries)
    total_timed_seconds = sum(summary.total_seconds for summary in summaries)

    rows = []
    for summary in summaries:
        rows.append(
            "<tr>"
            f"<td>{escape(summary.notebook_id)}</td>"
            f"<td>{escape(summary.exercise_id)}</td>"
            f"<td>{escape(summary.title)}</td>"
            f"<td>{summary.views}</td>"
            f"<td>{summary.completions}</td>"
            f"<td>{format_seconds(summary.average_seconds)}</td>"
            f"<td>{format_seconds(summary.best_seconds)}</td>"
            f"<td>{summary.hint_reveals}</td>"
            f"<td>{summary.solution_reveals}</td>"
            f"<td>{escape(summary.last_completed_at or 'never')}</td>"
            f"<td>{escape(build_push_message(summary))}</td>"
            "</tr>"
        )

    if not rows:
        rows.append(
            "<tr><td colspan='11'>No notebook exercise activity has been recorded yet.</td></tr>"
        )

    sessions = store.state.get("sessions", {})
    recent_sessions = sorted(sessions.values(), key=lambda session: session["started_at"], reverse=True)[:5]
    session_items = []
    for session in recent_sessions:
        summary = store.get_session_summary(session["session_id"])
        session_items.append(
            "<li>"
            f"<strong>{escape(session['notebook_id'])}</strong> | "
            f"started {escape(summary['started_at'])} | "
            f"ended {escape(summary['ended_at'] or 'active')} | "
            f"exercises {summary['exercise_count']} | "
            f"timed solve total {format_seconds(summary['timed_seconds'])}"
            "</li>"
        )

    if not session_items:
        session_items.append("<li>No sessions recorded yet.</li>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Attention Lab Progress Report</title>
  <style>
    body {{
      margin: 2rem auto;
      max-width: 1200px;
      font-family: "IBM Plex Sans", "Segoe UI", sans-serif;
      line-height: 1.5;
      color: #1c1917;
      background: linear-gradient(180deg, #fffaf0 0%, #f5f1e8 100%);
      padding: 0 1.5rem 3rem;
    }}
    h1, h2 {{
      color: #7c2d12;
    }}
    .summary-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
      margin: 1.5rem 0;
    }}
    .card {{
      background: rgba(255, 255, 255, 0.9);
      border: 1px solid #e7d8c9;
      border-radius: 12px;
      padding: 1rem;
      box-shadow: 0 8px 24px rgba(124, 45, 18, 0.08);
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
      background: rgba(255, 255, 255, 0.9);
      border-radius: 12px;
      overflow: hidden;
    }}
    th, td {{
      border: 1px solid #ead7c5;
      padding: 0.75rem;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f4e3d0;
    }}
    ul {{
      padding-left: 1.25rem;
    }}
  </style>
</head>
<body>
  <h1>Attention Lab Progress Report</h1>
  <p>Generated from persistent notebook activity memory at <strong>{escape(store.state['updated_at'])}</strong>.</p>

  <section class="summary-grid">
    <div class="card"><strong>Total exercise views</strong><br>{total_views}</div>
    <div class="card"><strong>Total completions</strong><br>{total_completions}</div>
    <div class="card"><strong>Total timed practice</strong><br>{format_seconds(total_timed_seconds)}</div>
    <div class="card"><strong>Total hint reveals</strong><br>{total_hints}</div>
    <div class="card"><strong>Total solution reveals</strong><br>{total_solutions}</div>
  </section>

  <h2>Recent Sessions</h2>
  <ul>
    {''.join(session_items)}
  </ul>

  <h2>Exercise Table</h2>
  <table>
    <thead>
      <tr>
        <th>Notebook</th>
        <th>Exercise</th>
        <th>Title</th>
        <th>Views</th>
        <th>Completions</th>
        <th>Avg Solve</th>
        <th>Best Solve</th>
        <th>Hints</th>
        <th>Solutions</th>
        <th>Last Completed</th>
        <th>Coach Prompt</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
</body>
</html>
"""


def publish_report(store: NotebookProgressStore) -> Path:
    html = build_report_html(store)
    store.report_path.write_text(html, encoding="utf-8")
    return store.report_path


def main() -> int:
    repo_root = Path.cwd()
    if len(sys.argv) > 1:
        repo_root = Path(sys.argv[1]).resolve()
    store = NotebookProgressStore(repo_root=repo_root)
    report_path = publish_report(store)
    print(report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

