"""JSON file implementation of StorageBackend."""

from __future__ import annotations

import json
from pathlib import Path

from aiml_planner.core.interfaces import StorageBackend
from aiml_planner.models import ProgressEntry


class JsonStorageBackend(StorageBackend):
    """Stores user progress entries in a local UTF-8 JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load_progress(self) -> dict[str, ProgressEntry]:
        if not self.path.exists():
            return {}

        raw = json.loads(self.path.read_text(encoding="utf-8"))
        entries: dict[str, ProgressEntry] = {}
        for task_id, payload in raw.get("entries", {}).items():
            entries[task_id] = ProgressEntry.from_dict(payload)
        return entries

    def save_progress(self, progress: dict[str, ProgressEntry]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "entries": {
                task_id: entry.to_dict()
                for task_id, entry in sorted(progress.items())
            },
        }
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()
