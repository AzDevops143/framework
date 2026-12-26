"""Spaced revision: completed tasks come back after 3, 7 and 21 days."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from aiml_planner.models import ProgressEntry, TaskStatus
from aiml_planner.storage.json_storage import _atomic_write_text

INTERVALS = (3, 7, 21)  # days after completion


@dataclass(frozen=True)
class Review:
    task_id: str
    number: int  # 1, 2 or 3
    due: date


class RevisionStore:
    """Keeps review history in its own file, so progress data is unchanged."""

    def __init__(self, progress_path: str | Path) -> None:
        path = Path(progress_path)
        self.path = path.with_name(f"reviews_{path.stem}.json")

    def _load(self) -> dict[str, dict]:
        if not self.path.exists():
            return {}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Corrupt review file '{self.path}'.")
        return data

    def pending(self, progress: dict[str, ProgressEntry]) -> list[Review]:
        """Next review for every completed task, earliest first."""
        history = self._load()
        reviews: list[Review] = []
        for task_id, entry in progress.items():
            if entry.status != TaskStatus.DONE:
                continue
            completed = _local_date(entry.updated_at)
            record = history.get(task_id, {})
            # A task that was redone starts its review cycle again.
            done = record.get("reviews", []) if record.get("completed") == completed.isoformat() else []
            step = len(done)
            if step >= len(INTERVALS):
                continue
            due = completed + timedelta(days=INTERVALS[step])
            if done:  # a late review pushes the next one back
                gap = INTERVALS[step] - INTERVALS[step - 1]
                due = max(due, date.fromisoformat(done[-1]) + timedelta(days=gap))
            reviews.append(Review(task_id, step + 1, due))
        return sorted(reviews, key=lambda r: (r.due, r.task_id))

    def due(self, progress: dict[str, ProgressEntry], today: date | None = None) -> list[Review]:
        today = today or date.today()
        return [r for r in self.pending(progress) if r.due <= today]

    def mark(self, progress: dict[str, ProgressEntry], task_id: str, today: date | None = None) -> None:
        today = today or date.today()
        key = task_id.strip().upper()
        match = next((r for r in self.due(progress, today) if r.task_id.upper() == key), None)
        if match is None:
            raise ValueError(f"No review is due for '{task_id}'.")
        history = self._load()
        completed = _local_date(progress[match.task_id].updated_at).isoformat()
        record = history.get(match.task_id, {})
        done = record.get("reviews", []) if record.get("completed") == completed else []
        history[match.task_id] = {"completed": completed, "reviews": done + [today.isoformat()]}
        _atomic_write_text(self.path, json.dumps(history, indent=2) + "\n")


def _local_date(timestamp: str) -> date:
    parsed = datetime.fromisoformat(timestamp)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone().date()
