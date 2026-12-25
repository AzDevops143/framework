"""Configuration loading and validation helpers."""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

from aiml_planner.models import PlanConfig


def load_config(config_path: str | Path | None = None) -> PlanConfig:
    """Load PlanConfig from a JSON file or return defaults."""
    if config_path is None:
        return PlanConfig()

    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    try:
        raw_text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Config file '{path}' is not valid UTF-8: {exc}") from exc

    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Config file '{path}' contains invalid JSON "
            f"({exc.msg} at line {exc.lineno}, column {exc.colno})."
        ) from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Config file '{path}' must contain a JSON object.")

    daily_raw = raw.get("daily_hours", 2.0)
    if isinstance(daily_raw, bool) or not isinstance(daily_raw, (int, float)):
        raise ValueError("daily_hours must be a number greater than 0.")
    daily_hours = float(daily_raw)
    if not math.isfinite(daily_hours) or daily_hours <= 0:
        raise ValueError("daily_hours must be a finite number greater than 0.")

    days_raw = raw.get("study_days_per_week", 6)
    if isinstance(days_raw, bool) or not isinstance(days_raw, int):
        raise ValueError("study_days_per_week must be an integer between 1 and 7.")
    study_days = days_raw
    if not (1 <= study_days <= 7):
        raise ValueError("study_days_per_week must be between 1 and 7.")

    start_date_raw = raw.get("start_date")
    start_date: str | None = None
    if start_date_raw is not None:
        start_date = str(start_date_raw).strip()
        try:
            date.fromisoformat(start_date)
        except ValueError as exc:
            raise ValueError(
                f"Invalid start_date '{start_date}' in config (expected YYYY-MM-DD)."
            ) from exc

    def _non_empty_str(key: str, default: str) -> str:
        val = str(raw.get(key, default)).strip()
        if not val:
            raise ValueError(f"Config field '{key}' must be a non-empty string.")
        return val

    return PlanConfig(
        roadmap_path=_non_empty_str("roadmap_path", "configs/aiml_6month_roadmap.json"),
        progress_path=_non_empty_str("progress_path", "data/progress.json"),
        daily_hours=daily_hours,
        study_days_per_week=study_days,
        start_date=start_date,
        provider=_non_empty_str("provider", "json"),
        storage=_non_empty_str("storage", "json"),
        scheduler=_non_empty_str("scheduler", "weekly"),
        exporter=_non_empty_str("exporter", "markdown"),
    )
