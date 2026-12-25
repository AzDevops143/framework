"""CSV implementation of ReportExporter."""

from __future__ import annotations

import csv
import io

from aiml_planner.core.interfaces import ReportExporter
from aiml_planner.models import ProgressEntry, ProgressSummary, StudyPlan, TaskStatus

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

CSV_COLUMNS = [
    "task_id",
    "month",
    "month_title",
    "week",
    "week_title",
    "title",
    "category",
    "hours",
    "status",
    "updated_at",
    "notes",
    "deliverable",
    "resources",
    "tags",
]


class CsvReportExporter(ReportExporter):
    """Exports the complete study roadmap and live progress as UTF-8 CSV."""

    def export(
        self,
        plan: StudyPlan,
        progress: dict[str, ProgressEntry],
        summary: ProgressSummary,  # noqa: ARG002 - required by ReportExporter contract
    ) -> str:
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)

        for month in plan.months:
            for week in month.weeks:
                for task in week.tasks:
                    entry = progress.get(task.id)
                    status = entry.status if entry else TaskStatus.TODO
                    updated_at = entry.updated_at if entry else ""
                    notes = entry.notes if entry else ""
                    writer.writerow(
                        [
                            _safe_cell(task.id),
                            month.month,
                            _safe_cell(month.title),
                            week.week,
                            _safe_cell(week.title),
                            _safe_cell(task.title),
                            _safe_cell(task.category.value),
                            f"{task.hours:.1f}",
                            _safe_cell(status.value),
                            _safe_cell(updated_at),
                            _safe_cell(notes),
                            _safe_cell(task.deliverable),
                            _safe_cell(" | ".join(task.resources)),
                            _safe_cell(" | ".join(task.tags)),
                        ]
                    )

        return buffer.getvalue()


def _safe_cell(value: str) -> str:
    """Neutralize spreadsheet formula injection in untrusted text fields."""
    if value and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value
