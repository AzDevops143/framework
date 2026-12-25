"""Configuration loading and validation helpers."""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from aiml_planner.models import PlanConfig

_VALID_TUTOR_TYPES = frozenset({"video", "website", "interactive"})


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


def load_tutors(path: str | Path = "configs/tutors.json") -> dict[str, Any]:
    """Load and validate the curated tutors & official docs directory.

    Returns an empty directory structure when the file does not exist so
    callers degrade gracefully. Raises ValueError on corrupt or invalid JSON.
    """
    tutors_path = Path(path)
    if not tutors_path.exists():
        return {"version": "1.0.0", "description": "", "items": []}

    try:
        raw_text = tutors_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Tutors file '{tutors_path}' is not valid UTF-8: {exc}") from exc

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Tutors file '{tutors_path}' contains invalid JSON "
            f"({exc.msg} at line {exc.lineno}, column {exc.colno})."
        ) from exc

    if not isinstance(data, dict):
        raise ValueError(f"Tutors file '{tutors_path}' must contain a JSON object.")

    items = data.get("items")
    if not isinstance(items, list):
        raise ValueError(f"Tutors file '{tutors_path}' must contain an 'items' list.")

    seen_ids: set[str] = set()
    validated_items: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Tutor entry #{idx} in '{tutors_path}' must be a JSON object.")

        item_id = _require_tutor_str(item, "id", f"Tutor entry #{idx}", tutors_path)
        if item_id.lower() in seen_ids:
            raise ValueError(f"Duplicate tutor id '{item_id}' in '{tutors_path}'.")
        seen_ids.add(item_id.lower())

        _require_tutor_str(item, "name", f"Tutor '{item_id}'", tutors_path)
        item_type = _require_tutor_str(item, "type", f"Tutor '{item_id}'", tutors_path)
        if item_type not in _VALID_TUTOR_TYPES:
            allowed = ", ".join(sorted(_VALID_TUTOR_TYPES))
            raise ValueError(
                f"Tutor '{item_id}' in '{tutors_path}' has invalid type '{item_type}' "
                f"(expected one of: {allowed})."
            )

        url = _require_tutor_str(item, "url", f"Tutor '{item_id}'", tutors_path)
        _validate_http_url(url, f"Tutor '{item_id}' url", tutors_path)

        website_url = item.get("website_url")
        if website_url is not None and str(website_url).strip():
            _validate_http_url(str(website_url).strip(), f"Tutor '{item_id}' website_url", tutors_path)

        months = item.get("months", [])
        if not isinstance(months, list) or not all(
            isinstance(m, int) and not isinstance(m, bool) and 1 <= m <= 6 for m in months
        ):
            raise ValueError(
                f"Tutor '{item_id}' in '{tutors_path}' field 'months' must be a list of ints 1-6."
            )

        topics = item.get("topics", [])
        if not isinstance(topics, list) or not all(isinstance(t, str) for t in topics):
            raise ValueError(
                f"Tutor '{item_id}' in '{tutors_path}' field 'topics' must be a list of strings."
            )

        validated_items.append(dict(item))

    return {
        "version": str(data.get("version", "1.0.0")),
        "description": str(data.get("description", "")),
        "items": validated_items,
    }


def _require_tutor_str(obj: dict[str, Any], key: str, context: str, path: Path) -> str:
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{context} in '{path}' must have a non-empty string '{key}'.")
    return val.strip()


def _validate_http_url(url: str, label: str, path: Path) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or "." not in parsed.netloc:
        raise ValueError(f"{label} in '{path}' must be a valid http(s) URL (got '{url}').")
