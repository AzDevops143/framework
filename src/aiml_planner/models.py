"""Core domain models for the AI/ML Study Planner framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Any


class TaskStatus(str, Enum):
    """Lifecycle status of a study task."""

    TODO = "todo"
    DONE = "done"
    SKIPPED = "skipped"


class TaskCategory(str, Enum):
    """Type of learning activity."""

    CONCEPT = "concept"
    PRACTICE = "practice"
    PROJECT = "project"
    INTERVIEW = "interview"
    REVIEW = "review"


@dataclass(frozen=True)
class Task:
    """A single actionable study unit within a week."""

    id: str
    title: str
    hours: float
    category: TaskCategory
    month: int
    week: int
    resources: tuple[str, ...] = ()
    deliverable: str = ""
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class WeekPlan:
    """A collection of tasks grouped into one week."""

    week: int
    month: int
    title: str
    goal: str
    tasks: tuple[Task, ...]


@dataclass(frozen=True)
class MonthPlan:
    """One month (4 weeks) of the study roadmap."""

    month: int
    title: str
    focus: str
    milestone_project: str
    weeks: tuple[WeekPlan, ...]


@dataclass(frozen=True)
class StudyPlan:
    """Complete multi-month study roadmap."""

    name: str
    version: str
    description: str
    target_role: str
    duration_months: int
    months: tuple[MonthPlan, ...]

    def all_tasks(self) -> list[Task]:
        """Return all tasks in chronological order."""
        tasks: list[Task] = []
        for month in self.months:
            for week in month.weeks:
                tasks.extend(week.tasks)
        return tasks

    def find_task(self, task_id: str) -> Task | None:
        """Find a task by its unique ID (case-insensitive)."""
        needle = task_id.strip().lower()
        if not needle:
            return None
        for task in self.all_tasks():
            if task.id.lower() == needle:
                return task
        return None

    def get_week(self, week_number: int) -> WeekPlan | None:
        """Return a WeekPlan by 1-based week number."""
        for month in self.months:
            for week in month.weeks:
                if week.week == week_number:
                    return week
        return None

    def get_month(self, month_number: int) -> MonthPlan | None:
        """Return a MonthPlan by 1-based month number."""
        for month in self.months:
            if month.month == month_number:
                return month
        return None

    @property
    def total_hours(self) -> float:
        return round(sum(t.hours for t in self.all_tasks()), 1)

    @property
    def total_weeks(self) -> int:
        return sum(len(m.weeks) for m in self.months)


@dataclass
class ProgressEntry:
    """Recorded progress state for a single task."""

    task_id: str
    status: TaskStatus
    updated_at: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "updated_at": self.updated_at,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProgressEntry:
        if not isinstance(data, dict):
            raise ValueError("Progress entry must be a JSON object.")
        for required in ("task_id", "status", "updated_at"):
            if required not in data or not str(data[required]).strip():
                raise ValueError(f"Progress entry missing required field '{required}'.")
        try:
            status = TaskStatus(data["status"])
        except ValueError as exc:
            allowed = ", ".join(s.value for s in TaskStatus)
            raise ValueError(
                f"Invalid task status '{data['status']}' (expected one of: {allowed})."
            ) from exc
        return cls(
            task_id=str(data["task_id"]).strip(),
            status=status,
            updated_at=str(data["updated_at"]).strip(),
            notes=str(data.get("notes", "")),
        )


@dataclass
class ScheduleSlot:
    """A task scheduled for a specific calendar day."""

    study_date: date
    task: Task
    allocated_hours: float


@dataclass(frozen=True)
class PlanConfig:
    """Runtime configuration for PlannerEngine."""

    roadmap_path: str = "configs/aiml_6month_roadmap.json"
    progress_path: str = "data/progress.json"
    daily_hours: float = 2.0
    study_days_per_week: int = 6
    start_date: str | None = None
    provider: str = "json"
    storage: str = "json"
    scheduler: str = "weekly"
    exporter: str = "markdown"


@dataclass
class ProgressSummary:
    """Computed metrics across the full study plan."""

    total_tasks: int
    completed_tasks: int
    skipped_tasks: int
    pending_tasks: int
    total_hours: float
    completed_hours: float
    remaining_hours: float
    completion_pct: float
    current_week: int
    month_breakdown: list[dict[str, Any]] = field(default_factory=list)
    streak_days: int = 0
    category_breakdown: dict[str, dict[str, Any]] = field(default_factory=dict)
    last_updated: str | None = None
    estimated_finish_date: str | None = None
