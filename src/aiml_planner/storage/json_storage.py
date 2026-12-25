"""JSON file implementation of StorageBackend with atomic writes."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from aiml_planner.core.interfaces import StorageBackend
from aiml_planner.models import ProgressEntry


class JsonStorageBackend(StorageBackend):
    """Stores user progress entries in a local UTF-8 JSON file atomically."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load_progress(self) -> dict[str, ProgressEntry]:
        if not self.path.exists():
            return {}

        try:
            raw_text = self.path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Corrupt progress file '{self.path}': invalid UTF-8 ({exc})."
            ) from exc

        try:
            raw = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Corrupt progress file '{self.path}': invalid JSON "
                f"({exc.msg} at line {exc.lineno}, column {exc.colno})."
            ) from exc

        if not isinstance(raw, dict):
            raise ValueError(
                f"Corrupt progress file '{self.path}': root value must be a JSON object."
            )

        raw_entries = raw.get("entries", {})
        if not isinstance(raw_entries, dict):
            raise ValueError(
                f"Corrupt progress file '{self.path}': 'entries' must be a JSON object."
            )

        entries: dict[str, ProgressEntry] = {}
        for task_id, payload in raw_entries.items():
            try:
                entry = ProgressEntry.from_dict(payload)
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(
                    f"Corrupt progress entry '{task_id}' in '{self.path}': {exc}"
                ) from exc
            if entry.task_id != task_id:
                raise ValueError(
                    f"Corrupt progress entry '{task_id}' in '{self.path}': "
                    f"key does not match entry task_id '{entry.task_id}'."
                )
            entries[task_id] = entry
        return entries

    def save_progress(self, progress: dict[str, ProgressEntry]) -> None:
        payload = {
            "version": 1,
            "entries": {
                task_id: entry.to_dict()
                for task_id, entry in sorted(progress.items())
            },
        }
        content = json.dumps(payload, indent=2) + "\n"
        _atomic_write_text(self.path, content)

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()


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
