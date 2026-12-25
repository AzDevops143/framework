"""Configuration loading and validation helpers."""

from __future__ import annotations

import json
from pathlib import Path

from aiml_planner.models import PlanConfig


def load_config(config_path: str | Path | None = None) -> PlanConfig:
    """Load PlanConfig from a JSON file or return defaults."""
    if config_path is None:
        return PlanConfig()

    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    raw = json.loads(path.read_text(encoding="utf-8"))
    daily_hours = float(raw.get("daily_hours", 2.0))
    study_days = int(raw.get("study_days_per_week", 6))

    if daily_hours <= 0:
        raise ValueError("daily_hours must be greater than 0.")
    if not (1 <= study_days <= 7):
        raise ValueError("study_days_per_week must be between 1 and 7.")

    return PlanConfig(
        roadmap_path=str(raw.get("roadmap_path", "configs/aiml_6month_roadmap.json")),
        progress_path=str(raw.get("progress_path", "data/progress.json")),
        daily_hours=daily_hours,
        study_days_per_week=study_days,
        start_date=raw.get("start_date"),
        provider=str(raw.get("provider", "json")),
        storage=str(raw.get("storage", "json")),
        scheduler=str(raw.get("scheduler", "weekly")),
        exporter=str(raw.get("exporter", "markdown")),
    )
