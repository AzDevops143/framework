"""Zero-dependency persistent store for tracking AI/ML job applications."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

APPLICATION_STATUSES: tuple[str, ...] = (
    "saved",
    "applied",
    "screen",
    "interview",
    "offer",
    "rejected",
)
MAX_APP_TEXT = 200
MAX_APP_NOTES = 2000


@dataclass
class JobApplication:
    """One tracked job application record."""

    id: str
    company: str
    role: str
    status: str = "saved"
    applied_date: str = ""
    follow_up_date: str = ""
    jd_url: str = ""
    notes: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "company": self.company,
            "role": self.role,
            "status": self.status,
            "applied_date": self.applied_date,
            "follow_up_date": self.follow_up_date,
            "jd_url": self.jd_url,
            "notes": self.notes,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> JobApplication:
        if not isinstance(data, dict):
            raise ValueError("Job application record must be a JSON object.")
        app_id = _require_non_empty(data.get("id"), "id", 64)
        company = _require_non_empty(data.get("company"), "company", MAX_APP_TEXT)
        role = _require_non_empty(data.get("role"), "role", MAX_APP_TEXT)
        status = _validate_status(data.get("status", "saved"))
        applied_date = _validate_optional_date(data.get("applied_date", ""), "applied_date")
        follow_up_date = _validate_optional_date(data.get("follow_up_date", ""), "follow_up_date")
        jd_url = _validate_optional_url(data.get("jd_url", ""))
        notes = _validate_optional_str(data.get("notes", ""), "notes", MAX_APP_NOTES)
        updated_at = str(data.get("updated_at") or _utc_now_iso())
        return cls(
            id=app_id,
            company=company,
            role=role,
            status=status,
            applied_date=applied_date,
            follow_up_date=follow_up_date,
            jd_url=jd_url,
            notes=notes,
            updated_at=updated_at,
        )


class JobApplicationStore:
    """Atomically stores job applications in a local UTF-8 JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load_all(self) -> list[JobApplication]:
        if not self.path.exists():
            return []
        try:
            raw_text = self.path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Applications file '{self.path}' is not valid UTF-8.") from exc
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Applications file '{self.path}' contains invalid JSON: {exc.msg}") from exc
        if not isinstance(payload, dict):
            raise ValueError(f"Applications file '{self.path}' must contain a JSON object.")
        items = payload.get("applications", [])
        if not isinstance(items, list):
            raise ValueError(f"Applications file '{self.path}' field 'applications' must be a list.")
        return [JobApplication.from_dict(item) for item in items]

    def save_all(self, apps: list[JobApplication]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "applications": [app.to_dict() for app in apps],
        }
        serialized = json.dumps(payload, indent=2) + "\n"
        fd, tmp_name = tempfile.mkstemp(dir=self.path.parent, prefix=".apps_", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp:
                tmp.write(serialized)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_name, self.path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    def add(self, data: dict[str, Any]) -> JobApplication:
        apps = self.load_all()
        now = _utc_now_iso()
        record = JobApplication.from_dict(
            {
                "id": f"APP-{uuid.uuid4().hex[:8].upper()}",
                "company": data.get("company"),
                "role": data.get("role"),
                "status": data.get("status", "saved"),
                "applied_date": data.get("applied_date", ""),
                "follow_up_date": data.get("follow_up_date", ""),
                "jd_url": data.get("jd_url", ""),
                "notes": data.get("notes", ""),
                "updated_at": now,
            }
        )
        apps.insert(0, record)
        self.save_all(apps)
        return record

    def update(self, app_id: str, data: dict[str, Any]) -> JobApplication:
        apps = self.load_all()
        target_id = app_id.strip()
        for idx, existing in enumerate(apps):
            if existing.id == target_id:
                merged = existing.to_dict()
                for field_name in ("company", "role", "status", "applied_date", "follow_up_date", "jd_url", "notes"):
                    if field_name in data:
                        merged[field_name] = data[field_name]
                merged["updated_at"] = _utc_now_iso()
                updated = JobApplication.from_dict(merged)
                apps[idx] = updated
                self.save_all(apps)
                return updated
        raise KeyError(f"Application '{target_id}' was not found.")

    def delete(self, app_id: str) -> None:
        apps = self.load_all()
        target_id = app_id.strip()
        remaining = [a for a in apps if a.id != target_id]
        if len(remaining) == len(apps):
            raise KeyError(f"Application '{target_id}' was not found.")
        self.save_all(remaining)

    def build_payload(self) -> dict[str, Any]:
        apps = self.load_all()
        counts = {status: 0 for status in APPLICATION_STATUSES}
        for app in apps:
            counts[app.status] = counts.get(app.status, 0) + 1
        return {
            "applications": [a.to_dict() for a in apps],
            "summary": {
                "total": len(apps),
                "counts": counts,
            },
        }


def _require_non_empty(value: Any, field_name: str, max_len: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Field '{field_name}' must be a non-empty string.")
    cleaned = value.strip()
    if len(cleaned) > max_len:
        raise ValueError(f"Field '{field_name}' must be at most {max_len} characters.")
    return cleaned


def _validate_optional_str(value: Any, field_name: str, max_len: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"Field '{field_name}' must be a string.")
    cleaned = value.strip()
    if len(cleaned) > max_len:
        raise ValueError(f"Field '{field_name}' must be at most {max_len} characters.")
    return cleaned


def _validate_status(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Field 'status' must be a string.")
    normalized = value.strip().lower()
    if normalized not in APPLICATION_STATUSES:
        allowed = ", ".join(APPLICATION_STATUSES)
        raise ValueError(f"Invalid status '{value}'. Allowed: {allowed}.")
    return normalized


def _validate_optional_date(value: Any, field_name: str) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise ValueError(f"Field '{field_name}' must be a YYYY-MM-DD date string.")
    cleaned = value.strip()
    if not cleaned:
        return ""
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"Field '{field_name}' must be a valid YYYY-MM-DD date.") from exc
    return cleaned


def _validate_optional_url(value: Any) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise ValueError("Field 'jd_url' must be a string.")
    cleaned = value.strip()
    if not cleaned:
        return ""
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Field 'jd_url' must be a valid http:// or https:// URL.")
    if len(cleaned) > 1000:
        raise ValueError("Field 'jd_url' is too long (max 1000 characters).")
    return cleaned


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
