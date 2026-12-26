"""PlannerEngine: the central orchestrator of the framework.

It implements Inversion of Control: the engine defines *how* planning,
tracking, scheduling, and exporting work, while delegating I/O, algorithms,
and rendering to interchangeable plugin implementations.
"""

from __future__ import annotations

import math
import os
import tempfile
from datetime import date, datetime, timedelta, timezone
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
    TaskCategory,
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
        task = self.plan.find_task(task_id)
        key = task.id if task is not None else task_id
        entry = self.get_progress().get(key)
        return entry.status if entry else TaskStatus.TODO

    def mark_task(self, task_id: str, status: TaskStatus, notes: str = "") -> ProgressEntry:
        """Update a task's status (done/skipped/todo) and persist it."""
        task = self.plan.find_task(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' was not found in roadmap '{self.plan.name}'.")

        progress = self.storage.load_progress()
        if status == TaskStatus.TODO and not notes.strip():
            progress.pop(task.id, None)
            entry = ProgressEntry(
                task_id=task.id,
                status=TaskStatus.TODO,
                updated_at=_utc_now_iso(),
                notes="",
            )
        else:
            # Editing the note on a finished task must not move its completion
            # date, which drives the streak and pace calculations.
            previous = progress.get(task.id)
            keep_date = previous is not None and previous.status == status == TaskStatus.DONE
            entry = ProgressEntry(
                task_id=task.id,
                status=status,
                updated_at=previous.updated_at if keep_date else _utc_now_iso(),
                notes=notes,
            )
            progress[task.id] = entry

        self.storage.save_progress(progress)
        return entry

    def reset_progress(self) -> None:
        """Clear all saved progress entries."""
        self.storage.clear()

    def compute_streak(
        self,
        progress: dict[str, ProgressEntry] | None = None,
        as_of: date | None = None,
    ) -> int:
        """Count consecutive study days with at least one completed task.

        A streak remains alive if the latest completion was today or yesterday
        in the user's local calendar timezone (consistent with estimate_finish_date).
        """
        entries = progress if progress is not None else self.storage.load_progress()
        done_dates: set[date] = set()
        for entry in entries.values():
            if entry.status != TaskStatus.DONE:
                continue
            parsed = _parse_iso_datetime(entry.updated_at)
            if parsed is not None:
                done_dates.add(parsed.astimezone().date())

        if not done_dates:
            return 0

        reference = as_of or date.today()
        if reference in done_dates:
            cursor = reference
        elif (reference - timedelta(days=1)) in done_dates:
            cursor = reference - timedelta(days=1)
        else:
            return 0

        streak = 0
        while cursor in done_dates:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    def estimate_finish_date(
        self,
        start_date: date | None = None,
        daily_hours: float = 2.0,
        study_days_per_week: int = 6,
        progress: dict[str, ProgressEntry] | None = None,
    ) -> str | None:
        """Project completion ISO date for remaining tasks, or None if all done."""
        entries = progress if progress is not None else self.storage.load_progress()
        effective_start = start_date or date.today()
        slots = self.scheduler.build_schedule(
            plan=self.plan,
            progress=entries,
            start_date=effective_start,
            daily_hours=daily_hours,
            study_days_per_week=study_days_per_week,
        )
        if not slots:
            return None
        return slots[-1].study_date.isoformat()

    def compute_velocity_eta(
        self,
        daily_hours: float = 2.0,
        study_days_per_week: int = 6,
        progress: dict[str, ProgressEntry] | None = None,
    ) -> dict[str, Any]:
        """Compute recent 14-day study velocity and realistic finish date ETA."""
        entries = progress if progress is not None else self.storage.load_progress()
        today = date.today()
        cutoff = today - timedelta(days=13)
        task_hours = {t.id: t.hours for t in self.plan.all_tasks()}

        hours_14d = 0.0
        remaining_hours = 0.0
        for task in self.plan.all_tasks():
            entry = entries.get(task.id)
            if entry and entry.status == TaskStatus.DONE:
                dt = _parse_iso_datetime(entry.updated_at)
                if dt is not None and cutoff <= dt.astimezone().date() <= today:
                    hours_14d += task_hours[task.id]
            elif entry and entry.status == TaskStatus.SKIPPED:
                continue
            else:
                remaining_hours += task.hours

        planned_weekly = round(daily_hours * study_days_per_week, 1)
        actual_weekly = round(hours_14d / 2.0, 1)
        remaining_hours = round(remaining_hours, 1)

        if remaining_hours <= 0:
            pace_status = "complete"
            pace_finish_date = None
        elif actual_weekly <= 0:
            pace_status = "starting"
            pace_finish_date = None
        else:
            weeks_left = remaining_hours / actual_weekly
            days_left = max(1, int(math.ceil(weeks_left * 7.0)))
            pace_finish_date = (today + timedelta(days=days_left)).isoformat()
            if actual_weekly >= planned_weekly * 1.1:
                pace_status = "ahead"
            elif actual_weekly >= planned_weekly * 0.8:
                pace_status = "on_track"
            else:
                pace_status = "behind"

        return {
            "actual_hours_last_14d": round(hours_14d, 1),
            "actual_hours_per_week": actual_weekly,
            "planned_hours_per_week": planned_weekly,
            "pace_status": pace_status,
            "pace_finish_date": pace_finish_date,
            "rebalance_start_date": today.isoformat(),
        }

    def get_summary(
        self,
        daily_hours: float = 2.0,
        study_days_per_week: int = 6,
        start_date: date | None = None,
    ) -> ProgressSummary:
        """Compute overall, per-month, and per-category progress metrics."""
        progress = self.storage.load_progress()
        all_tasks = self.plan.all_tasks()

        completed_tasks = 0
        skipped_tasks = 0
        completed_hours = 0.0
        remaining_hours = 0.0
        current_week = self.plan.total_weeks or 1
        found_pending_week = False

        cat_stats: dict[str, dict[str, Any]] = {
            cat.value: {
                "total_tasks": 0,
                "completed_tasks": 0,
                "skipped_tasks": 0,
                "hours_total": 0.0,
                "hours_done": 0.0,
                "completion_pct": 0.0,
            }
            for cat in TaskCategory
        }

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
                c_row = cat_stats[task.category.value]
                c_row["total_tasks"] += 1
                c_row["hours_total"] += task.hours

                if status == TaskStatus.DONE:
                    completed_tasks += 1
                    m_done += 1
                    completed_hours += task.hours
                    m_hours_done += task.hours
                    c_row["completed_tasks"] += 1
                    c_row["hours_done"] += task.hours
                elif status == TaskStatus.SKIPPED:
                    skipped_tasks += 1
                    m_skipped += 1
                    c_row["skipped_tasks"] += 1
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
                    "milestone_project": month.milestone_project,
                    "total_tasks": len(m_tasks),
                    "completed_tasks": m_done,
                    "skipped_tasks": m_skipped,
                    "hours_total": m_hours_total,
                    "hours_done": round(m_hours_done, 1),
                    "completion_pct": m_pct,
                }
            )

        for c_row in cat_stats.values():
            c_row["hours_total"] = round(c_row["hours_total"], 1)
            c_row["hours_done"] = round(c_row["hours_done"], 1)
            c_denom = c_row["total_tasks"] - c_row["skipped_tasks"]
            c_row["completion_pct"] = (
                round((c_row["completed_tasks"] / c_denom) * 100, 1)
                if c_denom > 0
                else 100.0
            )

        effective_total = len(all_tasks) - skipped_tasks
        completion_pct = round((completed_tasks / effective_total) * 100, 1) if effective_total > 0 else 100.0
        pending_tasks = len(all_tasks) - completed_tasks - skipped_tasks

        last_updated = _latest_timestamp(progress)
        streak_days = self.compute_streak(progress=progress)
        estimated_finish_date = (
            self.estimate_finish_date(
                start_date=start_date,
                daily_hours=daily_hours,
                study_days_per_week=study_days_per_week,
                progress=progress,
            )
            if remaining_hours > 0
            else None
        )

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
            streak_days=streak_days,
            category_breakdown=cat_stats,
            last_updated=last_updated,
            estimated_finish_date=estimated_finish_date,
        )

    def get_today_tasks(self, daily_hours: float = 2.0) -> list[Task]:
        """Recommend the next pending tasks that fit within daily_hours."""
        if isinstance(daily_hours, bool) or not math.isfinite(daily_hours) or daily_hours <= 0:
            raise ValueError("daily_hours must be a finite number greater than 0.")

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

    def export_report(
        self,
        output_path: str | Path | None = None,
        daily_hours: float = 2.0,
        study_days_per_week: int = 6,
    ) -> str:
        """Render the study report and optionally write it to disk atomically."""
        progress = self.storage.load_progress()
        summary = self.get_summary(
            daily_hours=daily_hours,
            study_days_per_week=study_days_per_week,
        )
        rendered = self.exporter.export(self.plan, progress, summary)

        if output_path is not None:
            _atomic_write_text(Path(output_path), rendered)

        return rendered


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _parse_iso_datetime(value: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _latest_timestamp(progress: dict[str, ProgressEntry]) -> str | None:
    best_dt: datetime | None = None
    best_raw: str | None = None
    for entry in progress.values():
        dt = _parse_iso_datetime(entry.updated_at)
        if dt is None:
            continue
        if best_dt is None or dt > best_dt:
            best_dt = dt
            best_raw = entry.updated_at
    return best_raw


def _atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically via temp file in the same directory + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise
