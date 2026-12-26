"""Markdown implementation of ReportExporter."""

from __future__ import annotations

import re

from aiml_planner.core.interfaces import ReportExporter
from aiml_planner.models import ProgressEntry, ProgressSummary, StudyPlan, TaskStatus

_LABELED_URL_RE = re.compile(r"^(.*?)\s*\((https?://[^\s)]+)\)\s*$")
_BARE_URL_RE = re.compile(r"(https?://[^\s)]+)")


class MarkdownReportExporter(ReportExporter):
    """Renders a clean GitHub-friendly Markdown study roadmap with live checkboxes."""

    def export(
        self,
        plan: StudyPlan,
        progress: dict[str, ProgressEntry],
        summary: ProgressSummary,
    ) -> str:
        lines: list[str] = [
            f"# {plan.name}",
            "",
            f"> {plan.description}",
            "",
            f"- **Target Role:** {plan.target_role}",
            f"- **Duration:** {plan.duration_months} months ({plan.total_weeks} weeks)",
            f"- **Total Study Hours:** {summary.total_hours:.1f} hrs",
            f"- **Progress:** {summary.completed_tasks}/{summary.total_tasks} tasks "
            f"({summary.completion_pct:.1f}%) | {summary.completed_hours:.1f} hrs done, "
            f"{summary.remaining_hours:.1f} hrs remaining",
            f"- **Current Week:** Week {summary.current_week}",
            f"- **Study Streak:** {summary.streak_days} day(s)",
        ]

        if summary.estimated_finish_date:
            lines.append(f"- **Estimated Finish Date:** {summary.estimated_finish_date}")
        if summary.last_updated:
            lines.append(f"- **Last Updated:** {summary.last_updated}")

        lines.extend(
            [
                "",
                "## Progress Overview",
                "",
                "| Month | Focus Area | Tasks Done | Hours | Progress |",
                "| :--- | :--- | :---: | :---: | :---: |",
            ]
        )

        for row in summary.month_breakdown:
            lines.append(
                f"| Month {row['month']} | {row['title']} | "
                f"{row['completed_tasks']}/{row['total_tasks']} | "
                f"{row['hours_done']:.1f}/{row['hours_total']:.1f}h | "
                f"{row['completion_pct']:.1f}% |"
            )

        if summary.category_breakdown:
            lines.extend(
                [
                    "",
                    "### Hours by Category",
                    "",
                    "| Category | Tasks Done | Hours | Progress |",
                    "| :--- | :---: | :---: | :---: |",
                ]
            )
            for category, row in summary.category_breakdown.items():
                lines.append(
                    f"| {category.capitalize()} | "
                    f"{row['completed_tasks']}/{row['total_tasks']} | "
                    f"{row['hours_done']:.1f}/{row['hours_total']:.1f}h | "
                    f"{row['completion_pct']:.1f}% |"
                )

        lines.extend(["", "---", ""])

        for month in plan.months:
            lines.extend(
                [
                    f"## Month {month.month}: {month.title}",
                    "",
                    f"**Focus:** {month.focus}  ",
                    f"**Milestone Project:** {month.milestone_project}",
                    "",
                ]
            )

            for week in month.weeks:
                week_hours = round(sum(t.hours for t in week.tasks), 1)
                lines.extend(
                    [
                        f"### Week {week.week}: {week.title} ({week_hours:.1f} hrs)",
                        "",
                        f"*Goal:* {week.goal}",
                        "",
                    ]
                )

                for task in week.tasks:
                    entry = progress.get(task.id)
                    status = entry.status if entry else TaskStatus.TODO
                    box = "x" if status == TaskStatus.DONE else ("-" if status == TaskStatus.SKIPPED else " ")
                    meta = f"`{task.id}` · {task.category.value} · {task.hours:.1f}h"
                    lines.append(f"- [{box}] **{task.title}** ({meta})")
                    if task.deliverable:
                        lines.append(f"  - Deliverable: {task.deliverable}")
                    if task.resources:
                        res_text = " | ".join(_format_resource_link(r) for r in task.resources)
                        lines.append(f"  - Resources: {res_text}")
                    if entry and entry.notes:
                        lines.append(f"  - Notes: {entry.notes}")

                lines.append("")

        lines.extend(
            [
                "---",
                "",
                "*Generated automatically by `aiml-planner`. Curated video tutors & official docs live in `configs/tutors.json`. Run `python planner.py export --out MY_PROGRESS.md` after updating progress.*",
                "",
            ]
        )
        return "\n".join(lines)


def _format_resource_link(resource: str) -> str:
    """Convert 'Label (https://...)' or inline http(s) URLs to Markdown links."""
    text = resource.strip()
    match = _LABELED_URL_RE.match(text)
    if match:
        label = match.group(1).strip() or match.group(2)
        url = match.group(2)
        return f"[{label}]({url})"

    def _replace_bare(url_match: re.Match[str]) -> str:
        url = url_match.group(1)
        return f"[{url}]({url})"

    return _BARE_URL_RE.sub(_replace_bare, text)
