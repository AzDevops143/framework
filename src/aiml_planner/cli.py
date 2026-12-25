"""Command-line interface for the AI/ML Study Planner framework."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from typing import Sequence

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
        default="configs/aiml_6month_roadmap.json",
        help="Path to roadmap JSON file (default: configs/aiml_6month_roadmap.json).",
    )
    parser.add_argument(
        "--progress",
        default="data/progress.json",
        help="Path to progress JSON file (default: data/progress.json).",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Optional path to a JSON config file overriding defaults.",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show overall and monthly progress summary.")

    today_cmd = sub.add_parser("today", help="Recommend today's tasks for your daily hour budget.")
    today_cmd.add_argument("--hours", type=float, default=2.0, help="Available hours today (default: 2.0).")

    week_cmd = sub.add_parser("week", help="Show tasks for a specific week (default: current week).")
    week_cmd.add_argument("number", type=int, nargs="?", default=None, help="Week number (1-24).")

    month_cmd = sub.add_parser("month", help="Show overview and weeks for a specific month.")
    month_cmd.add_argument("number", type=int, help="Month number (1-6).")

    done_cmd = sub.add_parser("done", help="Mark a task as completed.")
    done_cmd.add_argument("task_id", help="Task ID, e.g. W01-T1.")
    done_cmd.add_argument("--notes", default="", help="Optional completion notes or repo link.")

    skip_cmd = sub.add_parser("skip", help="Mark a task as skipped.")
    skip_cmd.add_argument("task_id", help="Task ID, e.g. W01-T1.")
    skip_cmd.add_argument("--notes", default="", help="Optional reason for skipping.")

    undo_cmd = sub.add_parser("todo", help="Move a task back to TODO status.")
    undo_cmd.add_argument("task_id", help="Task ID, e.g. W01-T1.")

    sched_cmd = sub.add_parser("schedule", help="Generate a dated study schedule.")
    sched_cmd.add_argument("--start", default=None, help="Start date in YYYY-MM-DD (default: today).")
    sched_cmd.add_argument("--hours", type=float, default=2.0, help="Study hours per day (default: 2.0).")
    sched_cmd.add_argument("--days", type=int, default=6, help="Study days per week, 1-7 (default: 6).")
    sched_cmd.add_argument("--limit", type=int, default=20, help="Max schedule rows to display (default: 20).")

    export_cmd = sub.add_parser("export", help="Export roadmap and progress to Markdown.")
    export_cmd.add_argument("--out", default="ROADMAP.md", help="Output file path (default: ROADMAP.md).")

    reset_cmd = sub.add_parser("reset", help="Clear all saved progress.")
    reset_cmd.add_argument("--confirm", action="store_true", help="Required flag to confirm reset.")

    web_cmd = sub.add_parser("web", help="Launch the local browser dashboard.")
    web_cmd.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1).")
    web_cmd.add_argument("--port", type=int, default=8765, help="Port to bind (default: 8765).")
    web_cmd.add_argument("--out", default="ROADMAP.md", help="Export target for the Export button.")
    web_cmd.add_argument("--no-open", action="store_true", help="Do not auto-open the system browser.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = _resolve_config(args)
    registry = build_default_registry()
    engine = registry.create_engine(config)

    if args.command == "status":
        summary = engine.get_summary()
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
        print(f"Current Week: Week {summary.current_week}")
        print()
        for row in summary.month_breakdown:
            bar = _progress_bar(row["completion_pct"])
            print(
                f"Month {row['month']}: {bar} {row['completion_pct']:5.1f}% "
                f"({row['completed_tasks']:2d}/{row['total_tasks']:2d} tasks, "
                f"{row['hours_done']:4.1f}/{row['hours_total']:4.1f}h)  {row['title']}"
            )
        return 0

    if args.command == "today":
        tasks = engine.get_today_tasks(daily_hours=args.hours)
        if not tasks:
            print("All tasks are completed or skipped! You are ready to apply and interview.")
            return 0
        total = sum(t.hours for t in tasks)
        print(f"=== Today's Plan ({total:.1f}h / {args.hours:.1f}h budget) ===")
        for task in tasks:
            print(f"- [{task.id}] (W{task.week:02d}, {task.category.value}, {task.hours:.1f}h) {task.title}")
            if task.deliverable:
                print(f"    Deliverable: {task.deliverable}")
        return 0

    if args.command == "week":
        summary = engine.get_summary()
        week_num = args.number if args.number is not None else summary.current_week
        week = engine.plan.get_week(week_num)
        if week is None:
            print(f"Week {week_num} not found (valid range: 1-{engine.plan.total_weeks}).")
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
            print(f"Month {args.number} not found (valid range: 1-{engine.plan.duration_months}).")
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
        start = date.fromisoformat(args.start) if args.start else date.today()
        slots = engine.generate_schedule(
            start_date=start,
            daily_hours=args.hours,
            study_days_per_week=args.days,
        )
        if not slots:
            print("No remaining tasks to schedule.")
            return 0
        finish = slots[-1].study_date
        total_days = len({s.study_date for s in slots})
        print(
            f"=== Schedule ({start.isoformat()} -> {finish.isoformat()} | "
            f"{total_days} study days | {args.hours:.1f}h/day, {args.days} days/week) ==="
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
        out = Path(args.out)
        engine.export_report(out)
        print(f"Exported study roadmap report to {out}")
        return 0

    if args.command == "reset":
        if not args.confirm:
            print("Refusing to reset without --confirm flag.")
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
    if args.config:
        return load_config(args.config)
    return PlanConfig(
        roadmap_path=args.roadmap,
        progress_path=args.progress,
    )


def _progress_bar(pct: float, width: int = 16) -> str:
    filled = int(round((pct / 100.0) * width))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def _status_symbol(status: TaskStatus) -> str:
    if status == TaskStatus.DONE:
        return "[x]"
    if status == TaskStatus.SKIPPED:
        return "[-]"
    return "[ ]"


if __name__ == "__main__":
    raise SystemExit(main())
