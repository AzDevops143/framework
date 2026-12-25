"""RFC 5545 iCalendar (.ics) exporter for Google, Apple, and Outlook calendars."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Sequence

from aiml_planner.models import ProgressEntry, ScheduleSlot, StudyPlan


def parse_start_time(value: str) -> tuple[int, int]:
    """Parse HH:MM (24-hour) into (hour, minute) with strict validation."""
    raw = value.strip()
    parts = raw.split(":")
    if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        raise ValueError(f"Invalid start time '{value}'. Expected HH:MM (24-hour), e.g. 19:00.")
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Invalid start time '{value}'. Hour must be 00-23 and minute 00-59.")
    return hour, minute


class IcsCalendarExporter:
    """Renders scheduled study sessions as a standards-compliant .ics calendar."""

    def __init__(
        self,
        daily_start_time: str = "19:00",
        reminder_minutes: int = 15,
        calendar_name: str | None = None,
    ) -> None:
        self.start_hour, self.start_minute = parse_start_time(daily_start_time)
        if reminder_minutes < 0 or reminder_minutes > 10080:
            raise ValueError("reminder_minutes must be between 0 and 10080.")
        self.reminder_minutes = reminder_minutes
        self.calendar_name = calendar_name

    def export_schedule(
        self,
        plan: StudyPlan,
        slots: Sequence[ScheduleSlot],
        progress: dict[str, ProgressEntry] | None = None,
        uid_prefix: str = "aiml-planner",
    ) -> str:
        """Render ordered ScheduleSlot entries into an RFC 5545 .ics string."""
        cal_name = self.calendar_name or plan.name
        dtstamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        safe_prefix = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in uid_prefix.lower()).strip("-") or "aiml-planner"

        lines: list[str] = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//aiml-planner//AI/ML Study Planner//EN",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
            _fold_ics_line(f"X-WR-CALNAME:{_escape_ics(cal_name)}"),
        ]

        progress_map = progress or {}
        day_offsets: dict[date, int] = {}

        for idx, slot in enumerate(slots, start=1):
            offset_minutes = day_offsets.get(slot.study_date, 0)
            start_dt = datetime(
                slot.study_date.year,
                slot.study_date.month,
                slot.study_date.day,
                self.start_hour,
                self.start_minute,
            ) + timedelta(minutes=offset_minutes)

            duration_minutes = max(15, int(round(slot.allocated_hours * 60)))
            end_dt = start_dt + timedelta(minutes=duration_minutes)
            day_offsets[slot.study_date] = offset_minutes + duration_minutes

            task = slot.task
            entry = progress_map.get(task.id)
            summary = f"[{task.id}] {task.title}"

            desc_lines = [
                f"Month {task.month} | Week {task.week} | {task.category.value.title()} ({slot.allocated_hours:.1f}h)",
            ]
            if task.deliverable:
                desc_lines.append(f"Deliverable: {task.deliverable}")
            if task.resources:
                desc_lines.append("Resources:")
                desc_lines.extend(f"- {res}" for res in task.resources)
            if entry and entry.notes:
                desc_lines.append(f"Notes: {entry.notes}")

            uid = f"{safe_prefix}-{task.id.lower()}-{slot.study_date.strftime('%Y%m%d')}-{idx}@aiml-planner.local"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    _fold_ics_line(f"UID:{uid}"),
                    f"DTSTAMP:{dtstamp}",
                    f"DTSTART:{start_dt.strftime('%Y%m%dT%H%M%S')}",
                    f"DTEND:{end_dt.strftime('%Y%m%dT%H%M%S')}",
                    _fold_ics_line(f"SUMMARY:{_escape_ics(summary)}"),
                    _fold_ics_line(f"DESCRIPTION:{_escape_ics(chr(10).join(desc_lines))}"),
                    _fold_ics_line(f"CATEGORIES:{_escape_ics(task.category.value.upper())},AIML-PLANNER"),
                    "STATUS:CONFIRMED",
                ]
            )
            if self.reminder_minutes > 0:
                lines.extend(
                    [
                        "BEGIN:VALARM",
                        f"TRIGGER:-PT{self.reminder_minutes}M",
                        "ACTION:DISPLAY",
                        _fold_ics_line(f"DESCRIPTION:Study session: {_escape_ics(summary)}"),
                        "END:VALARM",
                    ]
                )
            lines.append("END:VEVENT")

        lines.append("END:VCALENDAR")
        return "\r\n".join(lines) + "\r\n"


def _escape_ics(text: str) -> str:
    """Escape text values according to RFC 5545 section 3.3.11."""
    return (
        text.replace("\\", "\\\\")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def _fold_ics_line(line: str, limit: int = 75) -> str:
    """Fold content lines to at most 75 UTF-8 octets without splitting characters."""
    encoded = line.encode("utf-8")
    if len(encoded) <= limit:
        return line

    chunks: list[str] = []
    current = ""
    current_bytes = 0
    max_bytes = limit

    for ch in line:
        ch_bytes = len(ch.encode("utf-8"))
        if current and current_bytes + ch_bytes > max_bytes:
            chunks.append(current)
            current = " " + ch
            current_bytes = 1 + ch_bytes
        else:
            current += ch
            current_bytes += ch_bytes

    if current:
        chunks.append(current)

    return "\r\n".join(chunks)
