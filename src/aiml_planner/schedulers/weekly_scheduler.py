"""Budget-aware weekly scheduler implementation."""

from __future__ import annotations

import math
from datetime import date, timedelta

from aiml_planner.core.interfaces import SchedulerStrategy
from aiml_planner.models import ProgressEntry, ScheduleSlot, StudyPlan, TaskStatus


class WeeklyBudgetScheduler(SchedulerStrategy):
    """Packs pending tasks into calendar days respecting daily hours and rest days."""

    def build_schedule(
        self,
        plan: StudyPlan,
        progress: dict[str, ProgressEntry],
        start_date: date,
        daily_hours: float,
        study_days_per_week: int,
    ) -> list[ScheduleSlot]:
        if isinstance(daily_hours, bool) or not math.isfinite(daily_hours) or daily_hours <= 0:
            raise ValueError("daily_hours must be a finite number greater than 0.")
        if isinstance(study_days_per_week, bool) or not (1 <= study_days_per_week <= 7):
            raise ValueError("study_days_per_week must be between 1 and 7.")

        pending_tasks = [
            task
            for task in plan.all_tasks()
            if task.id not in progress
            or progress[task.id].status == TaskStatus.TODO
        ]

        slots: list[ScheduleSlot] = []
        current_date = start_date
        used_today = 0.0
        study_days_this_week = 0

        for task in pending_tasks:
            remaining = task.hours
            while remaining > 1e-6:
                available = daily_hours - used_today
                if available <= 1e-6:
                    current_date, study_days_this_week = _advance_to_next_study_day(
                        current_date=current_date,
                        study_days_this_week=study_days_this_week,
                        study_days_per_week=study_days_per_week,
                    )
                    used_today = 0.0
                    available = daily_hours

                chunk = round(min(remaining, available), 2)
                slots.append(
                    ScheduleSlot(
                        study_date=current_date,
                        task=task,
                        allocated_hours=chunk,
                    )
                )
                used_today = round(used_today + chunk, 2)
                remaining = round(remaining - chunk, 2)

        return slots


def _advance_to_next_study_day(
    current_date: date,
    study_days_this_week: int,
    study_days_per_week: int,
) -> tuple[date, int]:
    """Move forward one day, skipping rest days at the end of a 7-day cycle."""
    study_days_this_week += 1
    next_date = current_date + timedelta(days=1)

    if study_days_per_week < 7 and study_days_this_week >= study_days_per_week:
        rest_days = 7 - study_days_per_week
        next_date += timedelta(days=rest_days)
        study_days_this_week = 0

    return next_date, study_days_this_week
