"""JSON implementation of RoadmapProvider."""

from __future__ import annotations

import json
from pathlib import Path

from aiml_planner.core.interfaces import RoadmapProvider
from aiml_planner.models import MonthPlan, StudyPlan, Task, TaskCategory, WeekPlan


class JsonRoadmapProvider(RoadmapProvider):
    """Loads and validates a StudyPlan from a structured JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load_plan(self) -> StudyPlan:
        if not self.path.exists():
            raise FileNotFoundError(f"Roadmap file not found: {self.path}")

        data = json.loads(self.path.read_text(encoding="utf-8"))
        seen_ids: set[str] = set()
        months: list[MonthPlan] = []

        for m_raw in data.get("months", []):
            month_num = int(m_raw["month"])
            weeks: list[WeekPlan] = []

            for w_raw in m_raw.get("weeks", []):
                week_num = int(w_raw["week"])
                tasks: list[Task] = []

                for t_raw in w_raw.get("tasks", []):
                    task_id = str(t_raw["id"]).strip()
                    if task_id in seen_ids:
                        raise ValueError(f"Duplicate task ID found in roadmap: '{task_id}'")
                    seen_ids.add(task_id)

                    hours = float(t_raw["hours"])
                    if hours <= 0:
                        raise ValueError(f"Task '{task_id}' must have positive hours.")

                    tasks.append(
                        Task(
                            id=task_id,
                            title=str(t_raw["title"]),
                            hours=hours,
                            category=TaskCategory(t_raw.get("category", "concept")),
                            month=month_num,
                            week=week_num,
                            resources=tuple(str(r) for r in t_raw.get("resources", [])),
                            deliverable=str(t_raw.get("deliverable", "")),
                            tags=tuple(str(tag) for tag in t_raw.get("tags", [])),
                        )
                    )

                weeks.append(
                    WeekPlan(
                        week=week_num,
                        month=month_num,
                        title=str(w_raw["title"]),
                        goal=str(w_raw.get("goal", "")),
                        tasks=tuple(tasks),
                    )
                )

            months.append(
                MonthPlan(
                    month=month_num,
                    title=str(m_raw["title"]),
                    focus=str(m_raw.get("focus", "")),
                    milestone_project=str(m_raw.get("milestone_project", "")),
                    weeks=tuple(weeks),
                )
            )

        if not months:
            raise ValueError("Roadmap JSON must contain at least one month.")

        return StudyPlan(
            name=str(data["name"]),
            version=str(data.get("version", "1.0.0")),
            description=str(data.get("description", "")),
            target_role=str(data.get("target_role", "AI/ML Engineer")),
            duration_months=int(data.get("duration_months", len(months))),
            months=tuple(months),
        )
