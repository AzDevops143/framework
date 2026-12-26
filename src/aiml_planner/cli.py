"""Command-line interface for the AI/ML Study Planner framework."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

from aiml_planner.revision import RevisionStore
from aiml_planner.config import load_config
from aiml_planner.models import PlanConfig, TaskStatus
from aiml_planner.plugins.registry import build_default_registry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aiml-planner",
        description="Modular Python framework to track a 6-month AI/ML job preparation roadmap.",
    )
    parser.add_argument(
        "--roadmap",
        default=None,
        help="Path to roadmap JSON file (default: configs/aiml_6month_roadmap.json).",
    )
    parser.add_argument(
        "--progress",
        default=None,
        help="Path to progress JSON file (default: data/progress.json).",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Optional path to a JSON config file overriding defaults.",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show overall, streak, category, and monthly progress summary.")
    sub.add_parser("stats", help="Show detailed analytics, category breakdown, and upcoming pace.")

    today_cmd = sub.add_parser("today", help="Recommend today's tasks for your daily hour budget.")
    today_cmd.add_argument("--hours", type=float, default=None, help="Available hours today (default: config or 2.0).")

    week_cmd = sub.add_parser("week", help="Show tasks for a specific week (default: current week).")
    week_cmd.add_argument("number", type=int, nargs="?", default=None, help="Week number (1-24).")

    month_cmd = sub.add_parser("month", help="Show overview and weeks for a specific month.")
    month_cmd.add_argument("number", type=int, help="Month number (1-6).")

    revise_cmd = sub.add_parser("revise", help="Show tasks due for revision (3, 7 and 21 days).")
    revise_cmd.add_argument("--done", metavar="TASK_ID", help="Mark a due review as finished.")

    done_cmd = sub.add_parser("done", help="Mark a task as completed.")
    done_cmd.add_argument("task_id", help="Task ID, e.g. W01-T1.")
    done_cmd.add_argument("--notes", default="", help="Optional completion notes or repo link.")

    skip_cmd = sub.add_parser("skip", help="Mark a task as skipped.")
    skip_cmd.add_argument("task_id", help="Task ID, e.g. W01-T1.")
    skip_cmd.add_argument("--notes", default="", help="Optional reason for skipping.")

    undo_cmd = sub.add_parser("todo", help="Move a task back to TODO status.")
    undo_cmd.add_argument("task_id", help="Task ID, e.g. W01-T1.")

    sched_cmd = sub.add_parser("schedule", help="Generate a dated study schedule.")
    sched_cmd.add_argument("--start", default=None, help="Start date in YYYY-MM-DD (default: config or today).")
    sched_cmd.add_argument("--hours", type=float, default=None, help="Study hours per day (default: config or 2.0).")
    sched_cmd.add_argument("--days", type=int, default=None, help="Study days per week, 1-7 (default: config or 6).")
    sched_cmd.add_argument("--limit", type=int, default=20, help="Max schedule rows to display (default: 20).")

    export_cmd = sub.add_parser("export", help="Export roadmap and progress to Markdown, CSV, or iCalendar (.ics).")
    export_cmd.add_argument(
        "--format",
        choices=("markdown", "csv", "ics"),
        default=None,
        help="Report format: markdown, csv, or ics for Google Calendar (default: config or markdown).",
    )
    export_cmd.add_argument(
        "--out",
        default=None,
        help="Output file path (default: MY_PROGRESS.md, MY_PROGRESS.csv, or study_schedule.ics).",
    )
    export_cmd.add_argument("--start", default=None, help="Schedule start date for --format ics (YYYY-MM-DD).")
    export_cmd.add_argument("--hours", type=float, default=None, help="Study hours/day for --format ics.")
    export_cmd.add_argument("--days", type=int, default=None, help="Study days/week (1-7) for --format ics.")
    export_cmd.add_argument("--time", default="19:00", help="Daily start time HH:MM for --format ics (default: 19:00).")

    reset_cmd = sub.add_parser("reset", help="Clear all saved progress.")
    reset_cmd.add_argument("--confirm", action="store_true", help="Required flag to confirm reset.")

    web_cmd = sub.add_parser("web", help="Launch the local browser dashboard.")
    web_cmd.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1).")
    web_cmd.add_argument("--port", type=int, default=8765, help="Port to bind (default: 8765).")
    web_cmd.add_argument("--out", default="MY_PROGRESS.md", help="Export target for the Export button.")
    web_cmd.add_argument("--no-open", action="store_true", help="Do not auto-open the system browser.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1

    try:
        return _dispatch(args)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except (FileNotFoundError, ValueError, KeyError, OSError) as exc:
        msg = str(exc.args[0]) if isinstance(exc, KeyError) and exc.args else str(exc)
        print(f"Error: {msg}", file=sys.stderr)
        return 1


def _dispatch(args: argparse.Namespace) -> int:
    config = _resolve_config(args)

    if args.command == "export" and args.format in ("markdown", "csv"):
        config = replace(config, exporter=args.format)

    registry = build_default_registry()
    engine = registry.create_engine(config)

    if args.command == "status":
        start = _parse_start_date(config.start_date)
        summary = engine.get_summary(
            daily_hours=config.daily_hours,
            study_days_per_week=config.study_days_per_week,
            start_date=start,
        )
        plan = engine.plan
        print(f"=== {plan.name} ===")
        print(f"Target Role : {plan.target_role}")
        print(
            f"Progress    : {summary.completed_tasks}/{summary.total_tasks} tasks "
            f"({summary.completion_pct:.1f}%) | skipped: {summary.skipped_tasks}"
        )
        print(
            f"Hours       : {summary.completed_hours:.1f} done / "
            f"{summary.total_hours:.1f} total ({summary.remaining_hours:.1f} remaining)"
        )
        print(f"Current Week: Week {summary.current_week} | Streak: {summary.streak_days} day(s)")
        if summary.estimated_finish_date:
            print(f"Est. Finish : {summary.estimated_finish_date}")
        if summary.last_updated:
            print(f"Last Updated: {summary.last_updated}")
        print()
        for row in summary.month_breakdown:
            bar = _progress_bar(row["completion_pct"])
            print(
                f"Month {row['month']}: {bar} {row['completion_pct']:5.1f}% "
                f"({row['completed_tasks']:2d}/{row['total_tasks']:2d} tasks, "
                f"{row['hours_done']:4.1f}/{row['hours_total']:4.1f}h)  {row['title']}"
            )
        if summary.category_breakdown:
            print("\nBy Category:")
            for cat, row in summary.category_breakdown.items():
                bar = _progress_bar(row["completion_pct"], width=12)
                print(
                    f"  {cat:<10}: {bar} {row['completion_pct']:5.1f}% "
                    f"({row['completed_tasks']:2d}/{row['total_tasks']:2d} tasks, "
                    f"{row['hours_done']:4.1f}/{row['hours_total']:4.1f}h)"
                )
        return 0

    if args.command == "stats":
        start = _parse_start_date(config.start_date)
        summary = engine.get_summary(
            daily_hours=config.daily_hours,
            study_days_per_week=config.study_days_per_week,
            start_date=start,
        )
        plan = engine.plan
        weekly_budget = round(config.daily_hours * config.study_days_per_week, 1)
        print(f"=== Study Analytics: {plan.name} ===")
        print(
            f"Pace Config : {config.daily_hours:.1f}h/day × {config.study_days_per_week} days/week "
            f"= {weekly_budget:.1f}h/week"
        )
        print(
            f"Completion  : {summary.completion_pct:.1f}% "
            f"({summary.completed_tasks} done, {summary.pending_tasks} pending, "
            f"{summary.skipped_tasks} skipped of {summary.total_tasks})"
        )
        print(
            f"Hours       : {summary.completed_hours:.1f}h done | "
            f"{summary.remaining_hours:.1f}h remaining | {summary.total_hours:.1f}h total"
        )
        print(f"Streak      : {summary.streak_days} consecutive day(s)")
        print(f"Est. Finish : {summary.estimated_finish_date or 'Completed!'}")
        print(f"Last Update : {summary.last_updated or 'No tasks recorded yet'}")
        print("\nCategory Breakdown:")
        for cat, row in summary.category_breakdown.items():
            bar = _progress_bar(row["completion_pct"], width=16)
            print(
                f"  {cat.capitalize():<10}: {bar} {row['completion_pct']:5.1f}% "
                f"({row['hours_done']:5.1f}/{row['hours_total']:5.1f}h, "
                f"{row['completed_tasks']:2d}/{row['total_tasks']:2d} tasks)"
            )
        print("\nMonthly Milestones:")
        for row in summary.month_breakdown:
            bar = _progress_bar(row["completion_pct"], width=12)
            print(
                f"  M{row['month']} {bar} {row['completion_pct']:5.1f}%  "
                f"{row['title']}"
            )
            if row.get("milestone_project"):
                print(f"     Milestone: {row['milestone_project']}")
        return 0

    if args.command == "revise":
        store = RevisionStore(config.progress_path)
        progress = engine.get_progress()
        if args.done:
            store.mark(progress, args.done)
            print(f"Review recorded for {args.done.upper()}.")
            return 0
        due = store.due(progress)
        if not due:
            upcoming = store.pending(progress)
            when = f" Next one: {upcoming[0].due.isoformat()}." if upcoming else ""
            print(f"Nothing to revise today.{when}")
            return 0
        print("=== Revise Today ===")
        for review in due:
            task = engine.plan.find_task(review.task_id)
            if task is not None:
                print(f"- [{task.id}] review {review.number}/3 (due {review.due.isoformat()}) {task.title}")
        print("Finished one? Run: python planner.py revise --done TASK_ID")
        return 0

    if args.command == "today":
        hours = args.hours if args.hours is not None else config.daily_hours
        tasks = engine.get_today_tasks(daily_hours=hours)
        due_count = len(RevisionStore(config.progress_path).due(engine.get_progress()))
        if due_count:
            print(f"Reviews due: {due_count} (run: python planner.py revise)")
        if not tasks:
            print("All tasks are completed or skipped! You are ready to apply and interview.")
            return 0
        total = sum(t.hours for t in tasks)
        print(f"=== Today's Plan ({total:.1f}h / {hours:.1f}h budget) ===")
        for task in tasks:
            print(f"- [{task.id}] (W{task.week:02d}, {task.category.value}, {task.hours:.1f}h) {task.title}")
            if task.deliverable:
                print(f"    Deliverable: {task.deliverable}")
        return 0

    if args.command == "week":
        summary = engine.get_summary(
            daily_hours=config.daily_hours,
            study_days_per_week=config.study_days_per_week,
        )
        week_num = args.number if args.number is not None else summary.current_week
        week = engine.plan.get_week(week_num)
        if week is None:
            print(
                f"Error: Week {week_num} not found (valid range: 1-{engine.plan.total_weeks}).",
                file=sys.stderr,
            )
            return 1
        progress = engine.get_progress()
        print(f"=== Week {week.week} (Month {week.month}): {week.title} ===")
        print(f"Goal: {week.goal}\n")
        for task in week.tasks:
            entry = progress.get(task.id)
            symbol = _status_symbol(entry.status if entry else TaskStatus.TODO)
            print(f"{symbol} [{task.id}] ({task.category.value}, {task.hours:.1f}h) {task.title}")
            if task.deliverable:
                print(f"    Deliverable: {task.deliverable}")
            if task.resources:
                print(f"    Resources  : {' | '.join(task.resources)}")
            if entry and entry.notes:
                print(f"    Notes      : {entry.notes}")
        return 0

    if args.command == "month":
        month = engine.plan.get_month(args.number)
        if month is None:
            print(
                f"Error: Month {args.number} not found (valid range: 1-{engine.plan.duration_months}).",
                file=sys.stderr,
            )
            return 1
        print(f"=== Month {month.month}: {month.title} ===")
        print(f"Focus    : {month.focus}")
        print(f"Milestone: {month.milestone_project}\n")
        for week in month.weeks:
            w_hours = sum(t.hours for t in week.tasks)
            print(f"- Week {week.week:02d}: {week.title} ({len(week.tasks)} tasks, {w_hours:.1f}h)")
            print(f"    Goal: {week.goal}")
        return 0

    if args.command == "done":
        entry = engine.mark_task(args.task_id, TaskStatus.DONE, notes=args.notes)
        print(f"Marked {entry.task_id} as DONE.")
        return 0

    if args.command == "skip":
        entry = engine.mark_task(args.task_id, TaskStatus.SKIPPED, notes=args.notes)
        print(f"Marked {entry.task_id} as SKIPPED.")
        return 0

    if args.command == "todo":
        entry = engine.mark_task(args.task_id, TaskStatus.TODO)
        print(f"Moved {entry.task_id} back to TODO.")
        return 0

    if args.command == "schedule":
        if args.limit < 1:
            raise ValueError("--limit must be at least 1.")
        start_raw = args.start if args.start is not None else config.start_date
        start = _parse_start_date(start_raw) or date.today()
        daily_hours = args.hours if args.hours is not None else config.daily_hours
        study_days = args.days if args.days is not None else config.study_days_per_week
        slots = engine.generate_schedule(
            start_date=start,
            daily_hours=daily_hours,
            study_days_per_week=study_days,
        )
        if not slots:
            print("No remaining tasks to schedule.")
            return 0
        finish = slots[-1].study_date
        total_days = len({s.study_date for s in slots})
        print(
            f"=== Schedule ({start.isoformat()} -> {finish.isoformat()} | "
            f"{total_days} study days | {daily_hours:.1f}h/day, {study_days} days/week) ==="
        )
        for slot in slots[: args.limit]:
            print(
                f"{slot.study_date.isoformat()}  {slot.allocated_hours:3.1f}h  "
                f"[{slot.task.id}] {slot.task.title}"
            )
        if len(slots) > args.limit:
            print(f"... and {len(slots) - args.limit} more scheduled sessions (use --limit to view more).")
        return 0

    if args.command == "export":
        if args.format == "ics":
            import os
            import tempfile

            from aiml_planner.exporters.ics_exporter import IcsCalendarExporter

            start_raw = args.start if args.start is not None else config.start_date
            start = _parse_start_date(start_raw) or date.today()
            daily_hours = args.hours if args.hours is not None else config.daily_hours
            study_days = args.days if args.days is not None else config.study_days_per_week
            exporter = IcsCalendarExporter(daily_start_time=args.time)
            slots = engine.generate_schedule(
                start_date=start,
                daily_hours=daily_hours,
                study_days_per_week=study_days,
            )
            ics_text = exporter.export_schedule(
                plan=engine.plan,
                slots=slots,
                progress=engine.get_progress(),
                uid_prefix=Path(config.roadmap_path).stem,
            )
            out = Path(args.out if args.out is not None else "study_schedule.ics")
            out.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=out.parent, prefix=".ics_", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as tmp:
                    tmp.write(ics_text)
                    tmp.flush()
                    os.fsync(tmp.fileno())
                os.replace(tmp_name, out)
            except Exception:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise
            print(f"Exported {len(slots)} Google Calendar sessions (ics) to {out}")
            return 0

        default_out = "MY_PROGRESS.csv" if config.exporter == "csv" else "MY_PROGRESS.md"
        out = Path(args.out if args.out is not None else default_out)
        engine.export_report(
            out,
            daily_hours=config.daily_hours,
            study_days_per_week=config.study_days_per_week,
        )
        print(f"Exported study roadmap report ({config.exporter}) to {out}")
        return 0

    if args.command == "reset":
        if not args.confirm:
            print("Error: Refusing to reset without --confirm flag.", file=sys.stderr)
            return 1
        engine.reset_progress()
        print("Cleared all saved progress.")
        return 0

    if args.command == "web":
        import webbrowser

        from aiml_planner.web import create_server

        url = f"http://{args.host}:{args.port}"
        server = create_server(engine, host=args.host, port=args.port, export_path=args.out)
        print(f"Serving AI/ML Study Planner dashboard at {url} (Ctrl+C to stop)")
        if not args.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nDashboard stopped.")
        finally:
            server.server_close()
        return 0

    return 1


def _resolve_config(args: argparse.Namespace) -> PlanConfig:
    base = load_config(args.config) if args.config else PlanConfig()
    overrides: dict[str, str] = {}
    if args.roadmap is not None:
        overrides["roadmap_path"] = args.roadmap
    if args.progress is not None:
        overrides["progress_path"] = args.progress
    return replace(base, **overrides) if overrides else base


def _parse_start_date(raw: str | None) -> date | None:
    if raw is None:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid date '{raw}' (expected YYYY-MM-DD).") from exc


def _progress_bar(pct: float, width: int = 16) -> str:
    clamped = max(0.0, min(100.0, pct))
    filled = int(round((clamped / 100.0) * width))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def _status_symbol(status: TaskStatus) -> str:
    if status == TaskStatus.DONE:
        return "[x]"
    if status == TaskStatus.SKIPPED:
        return "[-]"
    return "[ ]"


if __name__ == "__main__":
    raise SystemExit(main())
