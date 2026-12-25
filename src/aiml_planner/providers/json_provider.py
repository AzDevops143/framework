"""JSON implementation of RoadmapProvider with strict schema validation."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from aiml_planner.core.interfaces import RoadmapProvider
from aiml_planner.models import MonthPlan, StudyPlan, Task, TaskCategory, WeekPlan


class JsonRoadmapProvider(RoadmapProvider):
    """Loads and strictly validates a StudyPlan from a structured JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load_plan(self) -> StudyPlan:
        if not self.path.exists():
            raise FileNotFoundError(f"Roadmap file not found: {self.path}")

        try:
            raw_text = self.path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Roadmap file '{self.path}' is not valid UTF-8: {exc}"
            ) from exc

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Roadmap file '{self.path}' contains invalid JSON "
                f"({exc.msg} at line {exc.lineno}, column {exc.colno})."
            ) from exc

        if not isinstance(data, dict):
            raise ValueError(f"Roadmap file '{self.path}' must contain a JSON object.")

        plan_name = _require_non_empty_str(data, "name", "roadmap")
        raw_months = data.get("months")
        if not isinstance(raw_months, list) or not raw_months:
            raise ValueError("Roadmap JSON must contain a non-empty 'months' list.")

        seen_ids: set[str] = set()
        seen_months: set[int] = set()
        seen_weeks: set[int] = set()
        expected_month = 1
        expected_week = 1
        months: list[MonthPlan] = []

        for m_idx, m_raw in enumerate(raw_months, start=1):
            if not isinstance(m_raw, dict):
                raise ValueError(f"Month entry #{m_idx} must be a JSON object.")

            month_num = _require_positive_int(m_raw, "month", f"month entry #{m_idx}")
            if month_num in seen_months:
                raise ValueError(f"Duplicate month number found in roadmap: {month_num}.")
            if month_num != expected_month:
                raise ValueError(
                    f"Month numbers must be sequential starting at 1 "
                    f"(expected {expected_month}, got {month_num})."
                )
            seen_months.add(month_num)
            expected_month += 1

            month_title = _require_non_empty_str(m_raw, "title", f"Month {month_num}")
            raw_weeks = m_raw.get("weeks")
            if not isinstance(raw_weeks, list) or not raw_weeks:
                raise ValueError(f"Month {month_num} must contain a non-empty 'weeks' list.")

            weeks: list[WeekPlan] = []
            for w_idx, w_raw in enumerate(raw_weeks, start=1):
                if not isinstance(w_raw, dict):
                    raise ValueError(
                        f"Week entry #{w_idx} in Month {month_num} must be a JSON object."
                    )

                week_num = _require_positive_int(
                    w_raw, "week", f"Month {month_num} week entry #{w_idx}"
                )
                if week_num in seen_weeks:
                    raise ValueError(f"Duplicate week number found in roadmap: {week_num}.")
                if week_num != expected_week:
                    raise ValueError(
                        f"Week numbers must be sequential starting at 1 "
                        f"(expected {expected_week}, got {week_num})."
                    )
                seen_weeks.add(week_num)
                expected_week += 1

                week_title = _require_non_empty_str(w_raw, "title", f"Week {week_num}")
                raw_tasks = w_raw.get("tasks")
                if not isinstance(raw_tasks, list) or not raw_tasks:
                    raise ValueError(f"Week {week_num} must contain a non-empty 'tasks' list.")

                tasks: list[Task] = []
                for t_idx, t_raw in enumerate(raw_tasks, start=1):
                    if not isinstance(t_raw, dict):
                        raise ValueError(
                            f"Task entry #{t_idx} in Week {week_num} must be a JSON object."
                        )

                    task_id = _require_non_empty_str(
                        t_raw, "id", f"Week {week_num} task entry #{t_idx}"
                    )
                    task_id_key = task_id.lower()
                    if task_id_key in seen_ids:
                        raise ValueError(f"Duplicate task ID found in roadmap: '{task_id}'.")
                    seen_ids.add(task_id_key)

                    title = _require_non_empty_str(t_raw, "title", f"Task '{task_id}'")
                    hours = _require_positive_hours(t_raw, task_id)
                    category = _require_category(t_raw, task_id)
                    resources = _parse_string_tuple(t_raw.get("resources", []), "resources", task_id)
                    tags = _parse_string_tuple(t_raw.get("tags", []), "tags", task_id)

                    tasks.append(
                        Task(
                            id=task_id,
                            title=title,
                            hours=hours,
                            category=category,
                            month=month_num,
                            week=week_num,
                            resources=resources,
                            deliverable=str(t_raw.get("deliverable", "")).strip(),
                            tags=tags,
                        )
                    )

                weeks.append(
                    WeekPlan(
                        week=week_num,
                        month=month_num,
                        title=week_title,
                        goal=str(w_raw.get("goal", "")).strip(),
                        tasks=tuple(tasks),
                    )
                )

            months.append(
                MonthPlan(
                    month=month_num,
                    title=month_title,
                    focus=str(m_raw.get("focus", "")).strip(),
                    milestone_project=str(m_raw.get("milestone_project", "")).strip(),
                    weeks=tuple(weeks),
                )
            )

        duration_raw = data.get("duration_months", len(months))
        if isinstance(duration_raw, bool) or not isinstance(duration_raw, int) or duration_raw <= 0:
            raise ValueError("Roadmap 'duration_months' must be a positive integer.")
        if duration_raw != len(months):
            raise ValueError(
                f"Roadmap 'duration_months' ({duration_raw}) does not match "
                f"actual month count ({len(months)})."
            )

        return StudyPlan(
            name=plan_name,
            version=str(data.get("version", "1.0.0")).strip() or "1.0.0",
            description=str(data.get("description", "")).strip(),
            target_role=str(data.get("target_role", "AI/ML Engineer")).strip() or "AI/ML Engineer",
            duration_months=duration_raw,
            months=tuple(months),
        )


def _require_non_empty_str(obj: dict[str, Any], key: str, context: str) -> str:
    if key not in obj or not isinstance(obj[key], str) or not obj[key].strip():
        raise ValueError(f"{context} must have a non-empty string '{key}'.")
    return obj[key].strip()


def _require_positive_int(obj: dict[str, Any], key: str, context: str) -> int:
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{context} must have a positive integer '{key}'.")
    return value


def _require_positive_hours(task_raw: dict[str, Any], task_id: str) -> float:
    value = task_raw.get("hours")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Task '{task_id}' must have numeric positive hours.")
    hours = float(value)
    if not math.isfinite(hours) or hours <= 0:
        raise ValueError(f"Task '{task_id}' must have positive hours.")
    return hours


def _require_category(task_raw: dict[str, Any], task_id: str) -> TaskCategory:
    if "category" not in task_raw:
        allowed = ", ".join(c.value for c in TaskCategory)
        raise ValueError(f"Task '{task_id}' is missing required 'category' ({allowed}).")
    raw_cat = task_raw["category"]
    try:
        return TaskCategory(str(raw_cat).strip())
    except ValueError as exc:
        allowed = ", ".join(c.value for c in TaskCategory)
        raise ValueError(
            f"Task '{task_id}' has invalid category '{raw_cat}'. Valid categories: {allowed}."
        ) from exc


def _parse_string_tuple(value: Any, field_name: str, task_id: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"Task '{task_id}' field '{field_name}' must be a list of strings.")
    return tuple(item.strip() for item in value if item.strip())
