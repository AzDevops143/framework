"""Abstract interfaces (contracts) that power Inversion of Control.

Every pluggable component in the framework implements one of these ABCs:
- RoadmapProvider: loads a StudyPlan from any source (JSON, YAML, DB, API).
- StorageBackend: persists task progress (JSON, SQLite, cloud store).
- SchedulerStrategy: maps tasks onto daily study slots.
- ReportExporter: renders a StudyPlan + progress into a target format.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from aiml_planner.models import (
    ProgressEntry,
    ProgressSummary,
    ScheduleSlot,
    StudyPlan,
)


class RoadmapProvider(ABC):
    """Loads a StudyPlan definition."""

    @abstractmethod
    def load_plan(self) -> StudyPlan:
        """Return a validated StudyPlan object."""


class StorageBackend(ABC):
    """Persists and retrieves user study progress."""

    @abstractmethod
    def load_progress(self) -> dict[str, ProgressEntry]:
        """Return mapping of task_id -> ProgressEntry."""

    @abstractmethod
    def save_progress(self, progress: dict[str, ProgressEntry]) -> None:
        """Persist the full progress mapping."""

    @abstractmethod
    def clear(self) -> None:
        """Remove all saved progress entries."""


class SchedulerStrategy(ABC):
    """Schedules study tasks onto calendar dates."""

    @abstractmethod
    def build_schedule(
        self,
        plan: StudyPlan,
        progress: dict[str, ProgressEntry],
        start_date: date,
        daily_hours: float,
        study_days_per_week: int,
    ) -> list[ScheduleSlot]:
        """Generate ordered ScheduleSlot entries for remaining tasks."""


class ReportExporter(ABC):
    """Exports a StudyPlan and progress summary to text output."""

    @abstractmethod
    def export(
        self,
        plan: StudyPlan,
        progress: dict[str, ProgressEntry],
        summary: ProgressSummary,
    ) -> str:
        """Render the study report as a string."""
