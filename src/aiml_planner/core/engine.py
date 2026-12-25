"""PlannerEngine: the central orchestrator of the framework.

It implements Inversion of Control: the engine defines *how* planning,
tracking, scheduling, and exporting work, while delegating I/O, algorithms,
and rendering to interchangeable plugin implementations.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from aiml_planner.core.interfaces import (
    ReportExporter,
    RoadmapProvider,
    SchedulerStrategy,
    StorageBackend,
)
from aiml_planner.models import (
    ProgressEntry,
    ProgressSummary,
    ScheduleSlot,
    StudyPlan,
    Task,
    TaskStatus,
)


class PlannerEngine:
    """Coordinates a RoadmapProvider, StorageBackend, SchedulerStrategy, and ReportExporter."""

    def __init__(
        self,
        provider: RoadmapProvider,
        storage: StorageBackend,
        scheduler: SchedulerStrategy,
        exporter: ReportExporter,
    ) -> None:
        self.provider = provider
        self.storage = storage
        self.scheduler = scheduler
        self.exporter = exporter
        self._plan: StudyPlan | None = None

    @property
    def plan(self) -> StudyPlan:
        """Lazily load and cache the StudyPlan."""
        if self._plan is None:
            self._plan = self.provider.load_plan()
        return self._plan

    def reload_plan(self) -> StudyPlan:
        """Force reloading the StudyPlan from the provider."""
        self._plan = self.provider.load_plan()
        return self._plan

    def get_progress(self) -> dict[str, ProgressEntry]:
        """Return persisted progress entries."""
        return self.storage.load_progress()

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Return the current status of a task."""
        entry = self.get_progress().get(task_id)
        return entry.status if entry else TaskStatus.TODO

    def mark_task(self, task_id: str, status: TaskStatus, notes: str = "") -> ProgressEntry:
        """Update a task's status (done/skipped/todo) and persist it."""
        task = self.plan.find_task(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' was not found in roadmap '{self.plan.name}'.")

        progress = self.storage.load_progress()
        if status == TaskStatus.TODO:
            progress.pop(task.id, None)
            entry = ProgressEntry(
                task_id=task.id,
                status=TaskStatus.TODO,
                updated_at=_utc_now_iso(),
                notes=notes,
            )
        else:
            entry = ProgressEntry(
                task_id=task.id,
                status=status,
                updated_at=_utc_now_iso(),
                notes=notes,
            )
            progress[task.id] = entry

        self.storage.save_progress(progress)
        return entry

    def reset_progress(self) -> None:
        """Clear all saved progress entries."""
        self.storage.clear()

    def get_summary(self) -> ProgressSummary:
        """Compute overall and per-month progress metrics."""
        progress = self.storage.load_progress()
        all_tasks = self.plan.all_tasks()

        completed_tasks = 0
        skipped_tasks = 0
        completed_hours = 0.0
        remaining_hours = 0.0
        current_week = self.plan.total_weeks or 1
        found_pending_week = False

        month_breakdown: list[dict[str, Any]] = []
        for month in self.plan.months:
            m_tasks = [t for w in month.weeks for t in w.tasks]
            m_done = 0
            m_skipped = 0
            m_hours_total = round(sum(t.hours for t in m_tasks), 1)
            m_hours_done = 0.0

            for task in m_tasks:
                entry = progress.get(task.id)
                status = entry.status if entry else TaskStatus.TODO
                if status == TaskStatus.DONE:
                    completed_tasks += 1
                    m_done += 1
                    completed_hours += task.hours
                    m_hours_done += task.hours
                elif status == TaskStatus.SKIPPED:
                    skipped_tasks += 1
                    m_skipped += 1
                else:
                    remaining_hours += task.hours
                    if not found_pending_week:
                        current_week = task.week
                        found_pending_week = True

            denom = len(m_tasks) - m_skipped
            m_pct = round((m_done / denom) * 100, 1) if denom > 0 else 100.0
            month_breakdown.append(
                {
                    "month": month.month,
                    "title": month.title,
                    "total_tasks": len(m_tasks),
                    "completed_tasks": m_done,
                    "skipped_tasks": m_skipped,
                    "hours_total": m_hours_total,
                    "hours_done": round(m_hours_done, 1),
                    "completion_pct": m_pct,
                }
            )

        effective_total = len(all_tasks) - skipped_tasks
        completion_pct = round((completed_tasks / effective_total) * 100, 1) if effective_total > 0 else 100.0
        pending_tasks = len(all_tasks) - completed_tasks - skipped_tasks

        return ProgressSummary(
            total_tasks=len(all_tasks),
            completed_tasks=completed_tasks,
            skipped_tasks=skipped_tasks,
            pending_tasks=pending_tasks,
            total_hours=self.plan.total_hours,
            completed_hours=round(completed_hours, 1),
            remaining_hours=round(remaining_hours, 1),
            completion_pct=completion_pct,
            current_week=current_week,
            month_breakdown=month_breakdown,
        )

    def get_today_tasks(self, daily_hours: float = 2.0) -> list[Task]:
        """Recommend the next pending tasks that fit within daily_hours."""
        if daily_hours <= 0:
            raise ValueError("daily_hours must be greater than 0.")

        progress = self.storage.load_progress()
        recommended: list[Task] = []
        used_hours = 0.0

        for task in self.plan.all_tasks():
            entry = progress.get(task.id)
            if entry and entry.status in (TaskStatus.DONE, TaskStatus.SKIPPED):
                continue

            if not recommended:
                recommended.append(task)
                used_hours += task.hours
                if used_hours >= daily_hours:
                    break
            elif used_hours + task.hours <= daily_hours + 0.01:
                recommended.append(task)
                used_hours += task.hours
            else:
                break

        return recommended

    def generate_schedule(
        self,
        start_date: date | None = None,
        daily_hours: float = 2.0,
        study_days_per_week: int = 6,
    ) -> list[ScheduleSlot]:
        """Delegate calendar scheduling to the configured SchedulerStrategy."""
        progress = self.storage.load_progress()
        effective_start = start_date or date.today()
        return self.scheduler.build_schedule(
            plan=self.plan,
            progress=progress,
            start_date=effective_start,
            daily_hours=daily_hours,
            study_days_per_week=study_days_per_week,
        )

    def export_report(self, output_path: str | Path | None = None) -> str:
        """Render the study report and optionally write it to disk."""
        progress = self.storage.load_progress()
        summary = self.get_summary()
        rendered = self.exporter.export(self.plan, progress, summary)

        if output_path is not None:
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(rendered, encoding="utf-8")

        return rendered


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
