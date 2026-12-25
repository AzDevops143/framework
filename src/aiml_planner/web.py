"""Zero-dependency local web dashboard powered by PlannerEngine."""

from __future__ import annotations

import json
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from aiml_planner.core.engine import PlannerEngine
from aiml_planner.models import TaskStatus

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AI/ML 6-Month Study Planner</title>
<style>
  :root {
    --bg: #0f172a;
    --panel: #1e293b;
    --panel-2: #162033;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-2: #818cf8;
    --green: #22c55e;
    --amber: #f59e0b;
    --danger: #ef4444;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at top right, #1e293b 0%, var(--bg) 55%);
    color: var(--text);
    line-height: 1.5;
  }
  .container { max-width: 1120px; margin: 0 auto; padding: 24px 20px 64px; }
  header {
    display: flex; flex-wrap: wrap; justify-content: space-between;
    align-items: center; gap: 16px; margin-bottom: 24px;
  }
  .title h1 { margin: 0; font-size: 1.65rem; letter-spacing: -0.02em; }
  .title p { margin: 4px 0 0; color: var(--muted); font-size: 0.92rem; }
  .header-actions { display: flex; gap: 10px; flex-wrap: wrap; }
  button, select, input {
    font: inherit; color: var(--text);
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px 12px;
  }
  button { cursor: pointer; transition: background 0.15s, border-color 0.15s; }
  button:hover { background: #293548; border-color: var(--accent); }
  button.primary {
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    color: #0b1120; font-weight: 600; border: none;
  }
  button.primary:hover { filter: brightness(1.08); }
  button.active-tab {
    border-color: var(--accent); background: rgba(56, 189, 248, 0.16); color: var(--accent);
  }
  .stats {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 14px; margin-bottom: 20px;
  }
  .card {
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 12px; padding: 16px 18px;
  }
  .stat-label { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; }
  .stat-value { font-size: 1.6rem; font-weight: 700; margin-top: 4px; }
  .stat-sub { color: var(--muted); font-size: 0.82rem; margin-top: 2px; }
  .bar-wrap {
    width: 100%; height: 10px; background: #0b1220;
    border-radius: 999px; overflow: hidden; margin-top: 8px;
  }
  .bar-fill {
    height: 100%; background: linear-gradient(90deg, var(--accent), var(--green));
    transition: width 0.25s ease;
  }
  .month-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 10px; margin-bottom: 22px;
  }
  .month-card {
    text-align: left; padding: 12px 14px; border-radius: 10px;
    background: var(--panel-2); border: 1px solid var(--border);
  }
  .month-card.selected {
    border-color: var(--accent); background: rgba(56, 189, 248, 0.12);
  }
  .month-card strong { display: block; font-size: 0.9rem; }
  .month-card span { color: var(--muted); font-size: 0.78rem; }
  .today-panel {
    margin-bottom: 22px; border-left: 4px solid var(--accent);
  }
  .today-header {
    display: flex; justify-content: space-between; align-items: center;
    flex-wrap: wrap; gap: 10px; margin-bottom: 10px;
  }
  .controls {
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 16px;
  }
  .controls input[type="search"] { flex: 1; min-width: 200px; }
  .week-card { margin-bottom: 18px; }
  .week-head {
    display: flex; justify-content: space-between; align-items: baseline;
    gap: 10px; flex-wrap: wrap; margin-bottom: 6px;
  }
  .week-head h3 { margin: 0; font-size: 1.05rem; }
  .week-goal { color: var(--muted); font-size: 0.86rem; margin: 0 0 12px; }
  .task {
    display: flex; gap: 12px; align-items: flex-start;
    padding: 12px; border-radius: 10px; background: var(--panel-2);
    border: 1px solid transparent; margin-bottom: 8px;
  }
  .task.done { border-color: rgba(34, 197, 94, 0.4); opacity: 0.82; }
  .task.skipped { border-color: rgba(245, 158, 11, 0.35); opacity: 0.65; }
  .task-check {
    width: 22px; height: 22px; margin-top: 2px; cursor: pointer;
    accent-color: var(--green); flex-shrink: 0;
  }
  .task-body { flex: 1; min-width: 0; }
  .task-title { font-weight: 600; font-size: 0.95rem; }
  .task.done .task-title { text-decoration: line-through; color: #cbd5e1; }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
  .badge {
    font-size: 0.72rem; padding: 2px 8px; border-radius: 999px;
    background: #0f172a; border: 1px solid var(--border); color: var(--muted);
  }
  .badge.cat-project { color: #c084fc; border-color: rgba(192, 132, 252, 0.4); }
  .badge.cat-interview { color: #fbbf24; border-color: rgba(251, 191, 36, 0.4); }
  .badge.cat-practice { color: #38bdf8; border-color: rgba(56, 189, 248, 0.4); }
  .badge.cat-concept { color: #4ade80; border-color: rgba(74, 222, 128, 0.4); }
  .badge.cat-review { color: #94a3b8; }
  .task-meta { color: var(--muted); font-size: 0.82rem; margin-top: 6px; }
  .task-actions { display: flex; gap: 6px; flex-shrink: 0; }
  .task-actions button { padding: 5px 10px; font-size: 0.78rem; }
  .note-row { display: flex; gap: 8px; margin-top: 8px; }
  .note-row input { flex: 1; padding: 5px 10px; font-size: 0.82rem; }
  .toast {
    position: fixed; right: 20px; bottom: 20px;
    background: #0b1220; border: 1px solid var(--accent);
    color: var(--text); padding: 10px 16px; border-radius: 8px;
    font-size: 0.86rem; box-shadow: 0 10px 30px rgba(0,0,0,0.4);
    opacity: 0; pointer-events: none; transition: opacity 0.2s;
  }
  .toast.show { opacity: 1; }
  table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
  .hidden { display: none; }
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="title">
      <h1 id="plan-title">AI/ML 6-Month Study Planner</h1>
      <p id="plan-subtitle">Loading your roadmap...</p>
    </div>
    <div class="header-actions">
      <button id="tab-roadmap" class="active-tab" onclick="switchView('roadmap')">Roadmap</button>
      <button id="tab-schedule" onclick="switchView('schedule')">6-Month Schedule</button>
      <button class="primary" onclick="exportRoadmap()">Export ROADMAP.md</button>
    </div>
  </header>

  <section class="stats" id="stats-grid"></section>

  <section id="view-roadmap">
    <div class="card today-panel">
      <div class="today-header">
        <div>
          <strong>Today's Recommended Plan</strong>
          <span class="stat-sub" id="today-sub"></span>
        </div>
        <label class="stat-sub">Daily hours:
          <input id="daily-hours" type="number" min="0.5" max="12" step="0.5" value="2" style="width:74px;padding:4px 8px;margin-left:6px" onchange="refreshAll()" />
        </label>
      </div>
      <div id="today-list"></div>
    </div>

    <div class="month-grid" id="month-grid"></div>

    <div class="controls">
      <input id="search-input" type="search" placeholder="Search tasks, tags, or deliverables (e.g. RAG, PyTorch, SQL)..." oninput="renderRoadmap()" />
      <select id="status-filter" onchange="renderRoadmap()">
        <option value="all">All statuses</option>
        <option value="todo">To Do only</option>
        <option value="done">Completed only</option>
        <option value="skipped">Skipped only</option>
      </select>
    </div>

    <div id="weeks-container"></div>
  </section>

  <section id="view-schedule" class="hidden">
    <div class="card">
      <div class="today-header">
        <div>
          <strong>Dated 6-Month Schedule</strong>
          <div class="stat-sub" id="schedule-summary"></div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <label class="stat-sub">Start: <input id="sched-start" type="date" style="padding:4px 8px" /></label>
          <label class="stat-sub">Hours/day: <input id="sched-hours" type="number" min="0.5" max="12" step="0.5" value="2" style="width:68px;padding:4px 8px" /></label>
          <label class="stat-sub">Days/week: <input id="sched-days" type="number" min="1" max="7" value="6" style="width:58px;padding:4px 8px" /></label>
          <button class="primary" onclick="loadSchedule()">Generate</button>
        </div>
      </div>
      <table>
        <thead><tr><th>Date</th><th>Hours</th><th>Task ID</th><th>Week</th><th>Task</th></tr></thead>
        <tbody id="schedule-body"></tbody>
      </table>
    </div>
  </section>
</div>

<div class="toast" id="toast"></div>

<script>
  let STATE = null;
  let selectedMonth = 1;

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function escapeHtml(s) {
    return String(s || "").replace(/[&<>"']/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));
  }

  async function refreshAll() {
    const hours = parseFloat(document.getElementById("daily-hours").value) || 2;
    const res = await fetch(`/api/state?hours=${encodeURIComponent(hours)}`);
    STATE = await res.json();
    document.getElementById("plan-title").textContent = STATE.plan.name;
    document.getElementById("plan-subtitle").textContent =
      `Target Role: ${STATE.plan.target_role} · ${STATE.plan.duration_months} months · ${STATE.summary.total_hours.toFixed(1)} hrs total`;
    renderStats();
    renderToday(hours);
    renderMonthGrid();
    renderRoadmap();
  }

  function renderStats() {
    const s = STATE.summary;
    document.getElementById("stats-grid").innerHTML = `
      <div class="card">
        <div class="stat-label">Overall Progress</div>
        <div class="stat-value">${s.completion_pct.toFixed(1)}%</div>
        <div class="bar-wrap"><div class="bar-fill" style="width:${s.completion_pct}%"></div></div>
      </div>
      <div class="card">
        <div class="stat-label">Tasks Completed</div>
        <div class="stat-value">${s.completed_tasks} / ${s.total_tasks}</div>
        <div class="stat-sub">${s.pending_tasks} pending · ${s.skipped_tasks} skipped</div>
      </div>
      <div class="card">
        <div class="stat-label">Study Hours</div>
        <div class="stat-value">${s.completed_hours.toFixed(1)}h</div>
        <div class="stat-sub">${s.remaining_hours.toFixed(1)}h remaining of ${s.total_hours.toFixed(1)}h</div>
      </div>
      <div class="card">
        <div class="stat-label">Current Focus</div>
        <div class="stat-value">Week ${s.current_week}</div>
        <div class="stat-sub">Month ${Math.ceil(s.current_week / 4)} of ${STATE.plan.duration_months}</div>
      </div>
    `;
  }

  function renderToday(hours) {
    const list = document.getElementById("today-list");
    const sub = document.getElementById("today-sub");
    if (!STATE.today.length) {
      sub.textContent = " · All tasks done!";
      list.innerHTML = `<div class="stat-sub">You finished every task in the roadmap!</div>`;
      return;
    }
    const total = STATE.today.reduce((a, t) => a + t.hours, 0);
    sub.textContent = ` · ${total.toFixed(1)}h scheduled (${hours.toFixed(1)}h budget)`;
    list.innerHTML = STATE.today.map(t => taskHtml(t, true)).join("");
  }

  function renderMonthGrid() {
    const grid = document.getElementById("month-grid");
    const allCard = `<button class="month-card ${selectedMonth === 0 ? 'selected' : ''}" onclick="selectMonth(0)">
      <strong>All Months</strong><span>${STATE.summary.completed_tasks}/${STATE.summary.total_tasks} tasks</span>
      <div class="bar-wrap"><div class="bar-fill" style="width:${STATE.summary.completion_pct}%"></div></div>
    </button>`;
    const cards = STATE.summary.month_breakdown.map(m => `
      <button class="month-card ${selectedMonth === m.month ? 'selected' : ''}" onclick="selectMonth(${m.month})">
        <strong>Month ${m.month}: ${escapeHtml(m.title)}</strong>
        <span>${m.completed_tasks}/${m.total_tasks} tasks · ${m.hours_done.toFixed(1)}/${m.hours_total.toFixed(1)}h</span>
        <div class="bar-wrap"><div class="bar-fill" style="width:${m.completion_pct}%"></div></div>
      </button>
    `).join("");
    grid.innerHTML = allCard + cards;
  }

  function selectMonth(m) {
    selectedMonth = m;
    renderMonthGrid();
    renderRoadmap();
  }

  function taskHtml(t, compact = false) {
    const st = t.status || "todo";
    const resources = (t.resources || []).map(escapeHtml).join(" · ");
    return `
      <div class="task ${st}">
        <input class="task-check" type="checkbox" ${st === "done" ? "checked" : ""}
          onchange="setTaskStatus('${t.id}', this.checked ? 'done' : 'todo')" title="Mark done / todo" />
        <div class="task-body">
          <div class="task-title">${escapeHtml(t.title)}</div>
          <div class="badges">
            <span class="badge">${t.id}</span>
            <span class="badge">Week ${t.week}</span>
            <span class="badge cat-${t.category}">${t.category}</span>
            <span class="badge">${t.hours.toFixed(1)}h</span>
            ${st === "skipped" ? '<span class="badge">skipped</span>' : ""}
          </div>
          ${t.deliverable ? `<div class="task-meta"><strong>Deliverable:</strong> ${escapeHtml(t.deliverable)}</div>` : ""}
          ${!compact && resources ? `<div class="task-meta"><strong>Resources:</strong> ${resources}</div>` : ""}
          ${!compact ? `
            <div class="note-row">
              <input id="note-${t.id}" type="text" placeholder="Add study note or GitHub link..." value="${escapeHtml(t.notes)}" />
              <button onclick="saveNote('${t.id}', '${st}')">Save note</button>
            </div>` : ""}
        </div>
        <div class="task-actions">
          ${st === "skipped"
            ? `<button onclick="setTaskStatus('${t.id}', 'todo')">Undo skip</button>`
            : `<button onclick="setTaskStatus('${t.id}', 'skipped')">Skip</button>`}
        </div>
      </div>
    `;
  }

  function renderRoadmap() {
    const q = document.getElementById("search-input").value.trim().toLowerCase();
    const filter = document.getElementById("status-filter").value;
    const container = document.getElementById("weeks-container");
    const blocks = [];

    for (const month of STATE.plan.months) {
      if (selectedMonth !== 0 && month.month !== selectedMonth) continue;
      for (const week of month.weeks) {
        const tasks = week.tasks.filter(t => {
          if (filter !== "all" && t.status !== filter) return false;
          if (!q) return true;
          const hay = [t.id, t.title, t.deliverable, t.category, ...(t.tags || []), ...(t.resources || [])]
            .join(" ").toLowerCase();
          return hay.includes(q);
        });
        if (!tasks.length) continue;
        const hrs = week.tasks.reduce((a, t) => a + t.hours, 0);
        blocks.push(`
          <div class="card week-card">
            <div class="week-head">
              <h3>Week ${week.week} · ${escapeHtml(week.title)}</h3>
              <span class="badge">Month ${month.month} · ${hrs.toFixed(1)}h</span>
            </div>
            <p class="week-goal">${escapeHtml(week.goal)}</p>
            ${tasks.map(t => taskHtml(t, false)).join("")}
          </div>
        `);
      }
    }
    container.innerHTML = blocks.length
      ? blocks.join("")
      : `<div class="card"><span class="stat-sub">No tasks match your current filter.</span></div>`;
  }

  async function setTaskStatus(taskId, status) {
    const noteEl = document.getElementById(`note-${taskId}`);
    const notes = noteEl ? noteEl.value : undefined;
    const res = await fetch("/api/task", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_id: taskId, status, notes }),
    });
    if (!res.ok) { showToast("Failed to update task."); return; }
    showToast(`Updated ${taskId} → ${status.toUpperCase()}`);
    await refreshAll();
  }

  async function saveNote(taskId, status) {
    const noteEl = document.getElementById(`note-${taskId}`);
    const res = await fetch("/api/task", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_id: taskId, status, notes: noteEl.value }),
    });
    if (!res.ok) { showToast("Failed to save note."); return; }
    showToast(`Saved note for ${taskId}`);
    await refreshAll();
  }

  async function exportRoadmap() {
    const res = await fetch("/api/export", { method: "POST" });
    const data = await res.json();
    showToast(`Exported to ${data.output_path}`);
  }

  function switchView(view) {
    document.getElementById("view-roadmap").classList.toggle("hidden", view !== "roadmap");
    document.getElementById("view-schedule").classList.toggle("hidden", view !== "schedule");
    document.getElementById("tab-roadmap").classList.toggle("active-tab", view === "roadmap");
    document.getElementById("tab-schedule").classList.toggle("active-tab", view === "schedule");
    if (view === "schedule") loadSchedule();
  }

  async function loadSchedule() {
    const startInput = document.getElementById("sched-start");
    if (!startInput.value) startInput.value = "2026-12-28";
    const hours = document.getElementById("sched-hours").value || 2;
    const days = document.getElementById("sched-days").value || 6;
    const res = await fetch(`/api/schedule?start=${encodeURIComponent(startInput.value)}&hours=${hours}&days=${days}`);
    const data = await res.json();
    document.getElementById("schedule-summary").textContent =
      data.total_days
        ? `${data.start_date} → ${data.end_date} · ${data.total_days} study days · ${data.total_sessions} sessions`
        : "No remaining tasks to schedule.";
    document.getElementById("schedule-body").innerHTML = data.slots.map(s => `
      <tr>
        <td>${s.date}</td>
        <td>${s.hours.toFixed(1)}h</td>
        <td><span class="badge">${s.task_id}</span></td>
        <td>W${String(s.week).padStart(2, "0")}</td>
        <td>${escapeHtml(s.title)}</td>
      </tr>
    `).join("");
  }

  refreshAll();
</script>
</body>
</html>
"""


def build_state_payload(engine: PlannerEngine, daily_hours: float = 2.0) -> dict[str, Any]:
    """Serialize full roadmap, progress, summary, and today's plan for the UI."""
    plan = engine.plan
    progress = engine.get_progress()
    summary = engine.get_summary()
    today_tasks = engine.get_today_tasks(daily_hours=daily_hours)

    def _serialize_task(task: Any) -> dict[str, Any]:
        entry = progress.get(task.id)
        return {
            "id": task.id,
            "title": task.title,
            "hours": task.hours,
            "category": task.category.value,
            "month": task.month,
            "week": task.week,
            "deliverable": task.deliverable,
            "resources": list(task.resources),
            "tags": list(task.tags),
            "status": entry.status.value if entry else TaskStatus.TODO.value,
            "notes": entry.notes if entry else "",
        }

    return {
        "plan": {
            "name": plan.name,
            "description": plan.description,
            "target_role": plan.target_role,
            "duration_months": plan.duration_months,
            "total_weeks": plan.total_weeks,
            "months": [
                {
                    "month": m.month,
                    "title": m.title,
                    "focus": m.focus,
                    "milestone_project": m.milestone_project,
                    "weeks": [
                        {
                            "week": w.week,
                            "title": w.title,
                            "goal": w.goal,
                            "tasks": [_serialize_task(t) for t in w.tasks],
                        }
                        for w in m.weeks
                    ],
                }
                for m in plan.months
            ],
        },
        "summary": {
            "total_tasks": summary.total_tasks,
            "completed_tasks": summary.completed_tasks,
            "skipped_tasks": summary.skipped_tasks,
            "pending_tasks": summary.pending_tasks,
            "total_hours": summary.total_hours,
            "completed_hours": summary.completed_hours,
            "remaining_hours": summary.remaining_hours,
            "completion_pct": summary.completion_pct,
            "current_week": summary.current_week,
            "month_breakdown": summary.month_breakdown,
        },
        "today": [_serialize_task(t) for t in today_tasks],
    }


def make_handler(engine: PlannerEngine, export_path: Path) -> type[BaseHTTPRequestHandler]:
    """Create an HTTP request handler bound to a PlannerEngine instance."""

    class DashboardHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)

            if parsed.path in ("/", "/index.html"):
                body = DASHBOARD_HTML.encode("utf-8")
                self._send(HTTPStatus.OK, body, "text/html; charset=utf-8")
                return

            if parsed.path == "/api/state":
                hours = float(qs.get("hours", ["2.0"])[0])
                payload = build_state_payload(engine, daily_hours=max(0.5, hours))
                self._send_json(HTTPStatus.OK, payload)
                return

            if parsed.path == "/api/schedule":
                start_str = qs.get("start", [date.today().isoformat()])[0]
                hours = float(qs.get("hours", ["2.0"])[0])
                days = int(qs.get("days", ["6"])[0])
                start = date.fromisoformat(start_str)
                slots = engine.generate_schedule(
                    start_date=start,
                    daily_hours=hours,
                    study_days_per_week=days,
                )
                payload = {
                    "start_date": start.isoformat(),
                    "end_date": slots[-1].study_date.isoformat() if slots else None,
                    "total_days": len({s.study_date for s in slots}),
                    "total_sessions": len(slots),
                    "slots": [
                        {
                            "date": s.study_date.isoformat(),
                            "hours": s.allocated_hours,
                            "task_id": s.task.id,
                            "week": s.task.week,
                            "title": s.task.title,
                        }
                        for s in slots
                    ],
                }
                self._send_json(HTTPStatus.OK, payload)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/task":
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                data = json.loads(raw.decode("utf-8"))
                task_id = str(data["task_id"])
                status = TaskStatus(str(data["status"]))
                existing = engine.get_progress().get(task_id)
                notes = str(data["notes"]) if data.get("notes") is not None else (existing.notes if existing else "")
                entry = engine.mark_task(task_id, status, notes=notes)
                self._send_json(HTTPStatus.OK, entry.to_dict())
                return

            if parsed.path == "/api/export":
                engine.export_report(export_path)
                self._send_json(HTTPStatus.OK, {"output_path": str(export_path)})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def log_message(self, format: str, *args: Any) -> None:
            # Keep terminal output quiet during interactive use.
            return

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self._send(status, raw, "application/json; charset=utf-8")

        def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return DashboardHandler


def create_server(
    engine: PlannerEngine,
    host: str = "127.0.0.1",
    port: int = 8765,
    export_path: str | Path = "ROADMAP.md",
) -> ThreadingHTTPServer:
    """Instantiate the local dashboard HTTP server."""
    handler = make_handler(engine, Path(export_path))
    return ThreadingHTTPServer((host, port), handler)
