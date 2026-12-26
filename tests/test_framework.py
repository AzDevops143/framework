"""Unit and integration tests for the aiml_planner framework."""

from __future__ import annotations

import csv
import io
import json
import math
import re
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aiml_planner import (  # noqa: E402
    PlanConfig,
    PluginRegistry,
    ProgressEntry,
    ProgressSummary,
    ReportExporter,
    TaskCategory,
    TaskStatus,
    build_default_registry,
    load_config,
)
from aiml_planner.cli import main as cli_main  # noqa: E402
from aiml_planner.revision import RevisionStore  # noqa: E402
from aiml_planner.core.engine import PlannerEngine  # noqa: E402
from aiml_planner.exporters.markdown_exporter import MarkdownReportExporter  # noqa: E402
from aiml_planner.config import load_tutors  # noqa: E402
from aiml_planner.exporters.csv_exporter import CSV_COLUMNS, CsvReportExporter  # noqa: E402
from aiml_planner.exporters.markdown_exporter import _format_resource_link  # noqa: E402
from aiml_planner.providers.json_provider import JsonRoadmapProvider  # noqa: E402
from aiml_planner.schedulers.weekly_scheduler import WeeklyBudgetScheduler  # noqa: E402
from aiml_planner.storage.json_storage import JsonStorageBackend  # noqa: E402
from aiml_planner.web import create_server  # noqa: E402

_URL_IN_TEXT_RE = re.compile(r"https?://[^\s)]+")


def _minimal_roadmap(**overrides) -> dict:
    roadmap = {
        "name": "Test Roadmap",
        "version": "1.0.0",
        "description": "Mini test plan",
        "target_role": "ML Engineer",
        "duration_months": 1,
        "months": [
            {
                "month": 1,
                "title": "Month One",
                "focus": "Foundations",
                "milestone_project": "Starter CLI",
                "weeks": [
                    {
                        "week": 1,
                        "title": "Week One",
                        "goal": "Ship starter",
                        "tasks": [
                            {
                                "id": "W01-T1",
                                "title": "Setup env",
                                "hours": 2.0,
                                "category": "practice",
                                "deliverable": "Working venv",
                                "resources": [
                                    "Python Docs (https://docs.python.org/3/tutorial/)",
                                    "Local README note",
                                ],
                                "tags": ["python"],
                            }
                        ],
                    }
                ],
            }
        ],
    }
    roadmap.update(overrides)
    return roadmap


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
        code = cli_main(argv)
    return code, stdout_buf.getvalue(), stderr_buf.getvalue()


class TestRoadmapAndEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.progress_path = Path(self.tmpdir.name) / "progress.json"
        self.roadmap_path = ROOT / "configs" / "aiml_6month_roadmap.json"
        self.config = PlanConfig(
            roadmap_path=str(self.roadmap_path),
            progress_path=str(self.progress_path),
            daily_hours=2.0,
            study_days_per_week=6,
        )
        self.engine = build_default_registry().create_engine(self.config)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_roadmap_has_6_months_and_24_weeks_288_hours(self) -> None:
        plan = self.engine.plan
        self.assertEqual(plan.duration_months, 6)
        self.assertEqual(len(plan.months), 6)
        self.assertEqual(plan.total_weeks, 24)
        self.assertAlmostEqual(plan.total_hours, 288.0, places=1)
        seen_ids: set[str] = set()
        for month in plan.months:
            for week in month.weeks:
                w_hours = sum(t.hours for t in week.tasks)
                self.assertAlmostEqual(
                    w_hours, 12.0, places=1, msg=f"Week {week.week} hours != 12.0"
                )
                for task in week.tasks:
                    self.assertRegex(task.id, r"^W\d{2}-T\d+$")
                    self.assertNotIn(task.id.lower(), seen_ids)
                    seen_ids.add(task.id.lower())

    def test_roadmap_resource_urls_are_well_formed(self) -> None:
        # Works smoothly whether resources are "Label (https://...)" or plain strings.
        for task in self.engine.plan.all_tasks():
            for resource in task.resources:
                self.assertTrue(resource.strip(), f"Empty resource in {task.id}")
                for match in _URL_IN_TEXT_RE.findall(resource):
                    parsed = urlparse(match)
                    self.assertIn(parsed.scheme, ("http", "https"), f"Bad scheme in {task.id}: {match}")
                    self.assertTrue(parsed.netloc, f"Missing host in {task.id}: {match}")
                    self.assertIn(".", parsed.netloc, f"Suspicious host in {task.id}: {match}")

    def test_mark_done_skip_todo_case_insensitive_and_summary(self) -> None:
        initial = self.engine.get_summary()
        self.assertEqual(initial.completed_tasks, 0)
        self.assertEqual(initial.current_week, 1)
        self.assertEqual(initial.streak_days, 0)
        self.assertIsNone(initial.last_updated)
        self.assertIsNotNone(initial.estimated_finish_date)

        self.engine.mark_task("w01-t1", TaskStatus.DONE, notes="Completed setup")
        self.assertEqual(self.engine.get_task_status("w01-t1"), TaskStatus.DONE)
        self.assertEqual(self.engine.get_task_status("W01-T1"), TaskStatus.DONE)

        self.engine.mark_task("W01-T2", TaskStatus.SKIPPED, notes="Already know basics")

        updated = self.engine.get_summary()
        self.assertEqual(updated.completed_tasks, 1)
        self.assertEqual(updated.skipped_tasks, 1)
        self.assertEqual(updated.completed_hours, 2.0)
        self.assertGreater(updated.completion_pct, 0.0)
        self.assertEqual(updated.streak_days, 1)
        self.assertIsNotNone(updated.last_updated)
        self.assertEqual(set(updated.category_breakdown.keys()), {c.value for c in TaskCategory})
        for row in updated.month_breakdown:
            self.assertIn("milestone_project", row)
            self.assertTrue(row["milestone_project"])

        self.engine.mark_task("W01-T1", TaskStatus.TODO)
        reverted = self.engine.get_summary()
        self.assertEqual(reverted.completed_tasks, 0)
        self.assertEqual(self.engine.get_task_status("W01-T1"), TaskStatus.TODO)

    def test_todo_note_persists_and_clears_when_empty(self) -> None:
        saved = self.engine.mark_task("W01-T2", TaskStatus.TODO, notes="Pre-study")
        self.assertEqual(saved.status, TaskStatus.TODO)
        self.assertEqual(saved.notes, "Pre-study")

        progress = self.engine.get_progress()
        self.assertIn("W01-T2", progress)
        self.assertEqual(progress["W01-T2"].status, TaskStatus.TODO)
        self.assertEqual(progress["W01-T2"].notes, "Pre-study")

        summary = self.engine.get_summary()
        self.assertEqual(summary.completed_tasks, 0)
        self.assertEqual(summary.skipped_tasks, 0)
        self.assertEqual(summary.pending_tasks, summary.total_tasks)
        self.assertEqual(summary.streak_days, 0)

        scheduled_ids = {slot.task.id for slot in self.engine.generate_schedule(date(2026, 12, 28))}
        self.assertIn("W01-T2", scheduled_ids)
        today_ids = [t.id for t in self.engine.get_today_tasks(daily_hours=8.0)]
        self.assertIn("W01-T2", today_ids)

        # Clearing note on TODO removes the stored entry cleanly.
        self.engine.mark_task("W01-T2", TaskStatus.TODO, notes="")
        self.assertNotIn("W01-T2", self.engine.get_progress())

    def test_compute_streak_logic(self) -> None:
        today = date(2026, 12, 25)
        yesterday = today - timedelta(days=1)
        two_days_ago = today - timedelta(days=2)
        four_days_ago = today - timedelta(days=4)

        def _entry(tid: str, d: date, status: TaskStatus = TaskStatus.DONE) -> ProgressEntry:
            ts = datetime(d.year, d.month, d.day, 12, 0).astimezone().astimezone(timezone.utc).isoformat()
            return ProgressEntry(task_id=tid, status=status, updated_at=ts)

        # Consecutive ending today; multiple completions same day count as 1.
        progress = {
            "W01-T1": _entry("W01-T1", today),
            "W01-T2": _entry("W01-T2", today),
            "W01-T3": _entry("W01-T3", yesterday),
            "W02-T1": _entry("W02-T1", two_days_ago),
            "W02-T2": _entry("W02-T2", four_days_ago),
        }
        self.assertEqual(self.engine.compute_streak(progress=progress, as_of=today), 3)

        # Streak stays alive if latest done was yesterday.
        yest_only = {
            "W01-T1": _entry("W01-T1", yesterday),
            "W01-T2": _entry("W01-T2", two_days_ago),
        }
        self.assertEqual(self.engine.compute_streak(progress=yest_only, as_of=today), 2)

        # Broken streak (only 4 days ago).
        broken = {"W01-T1": _entry("W01-T1", four_days_ago)}
        self.assertEqual(self.engine.compute_streak(progress=broken, as_of=today), 0)

        # Skipped tasks and malformed timestamps don't count toward streak.
        mixed = {
            "W01-T1": _entry("W01-T1", today, status=TaskStatus.SKIPPED),
            "W01-T2": ProgressEntry(task_id="W01-T2", status=TaskStatus.DONE, updated_at="not-a-date"),
        }
        self.assertEqual(self.engine.compute_streak(progress=mixed, as_of=today), 0)

    def test_progress_summary_defaults_backwards_compatible(self) -> None:
        summary = ProgressSummary(
            total_tasks=10,
            completed_tasks=2,
            skipped_tasks=0,
            pending_tasks=8,
            total_hours=20.0,
            completed_hours=4.0,
            remaining_hours=16.0,
            completion_pct=20.0,
            current_week=1,
        )
        self.assertEqual(summary.streak_days, 0)
        self.assertEqual(summary.category_breakdown, {})
        self.assertIsNone(summary.last_updated)
        self.assertIsNone(summary.estimated_finish_date)

    def test_unknown_task_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            self.engine.mark_task("W99-T9", TaskStatus.DONE)

    def test_today_recommendation_respects_budget(self) -> None:
        first_task = self.engine.plan.all_tasks()[0]
        today_tasks = self.engine.get_today_tasks(daily_hours=first_task.hours)
        self.assertEqual([t.id for t in today_tasks], [first_task.id])

        self.engine.mark_task(first_task.id, TaskStatus.DONE)
        second_task = self.engine.plan.all_tasks()[1]
        next_tasks = self.engine.get_today_tasks(daily_hours=min(2.0, second_task.hours))
        self.assertEqual([t.id for t in next_tasks], [second_task.id])

        with self.assertRaises(ValueError):
            self.engine.get_today_tasks(daily_hours=float("nan"))

    def test_weekly_scheduler_spans_24_calendar_weeks(self) -> None:
        start = date(2026, 12, 28)
        slots = self.engine.generate_schedule(
            start_date=start,
            daily_hours=2.0,
            study_days_per_week=6,
        )
        unique_days = {slot.study_date for slot in slots}
        self.assertEqual(len(unique_days), 144)  # 288h / 2h per day
        total_allocated = round(sum(slot.allocated_hours for slot in slots), 1)
        self.assertEqual(total_allocated, 288.0)

        # 144 study days at 6 days/week = 24 weeks (last day = start + 23*7 + 5 days = +166 days)
        self.assertEqual((slots[-1].study_date - start).days, 166)

        scheduler = WeeklyBudgetScheduler()
        with self.assertRaises(ValueError):
            scheduler.build_schedule(self.engine.plan, {}, start, float("inf"), 6)
        with self.assertRaises(ValueError):
            scheduler.build_schedule(self.engine.plan, {}, start, True, 6)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            scheduler.build_schedule(self.engine.plan, {}, start, 2.0, 8)


class TestStorageAndValidation(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tmpdir.name)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_atomic_storage_writes_and_leaves_no_temp_files(self) -> None:
        path = self.tmp / "nested" / "progress.json"
        storage = JsonStorageBackend(path)
        entry = ProgressEntry(
            task_id="W01-T1",
            status=TaskStatus.DONE,
            updated_at="2026-12-25T12:00:00+00:00",
            notes="Atomic write check",
        )
        storage.save_progress({"W01-T1": entry})
        # Overwrite to ensure os.replace works on Windows too.
        entry2 = ProgressEntry(
            task_id="W01-T1",
            status=TaskStatus.SKIPPED,
            updated_at="2026-12-25T12:05:00+00:00",
            notes="Updated",
        )
        storage.save_progress({"W01-T1": entry2})

        leftover_tmp = list(path.parent.glob("*.tmp"))
        self.assertEqual(leftover_tmp, [])
        loaded = storage.load_progress()
        self.assertEqual(loaded["W01-T1"].status, TaskStatus.SKIPPED)
        self.assertEqual(loaded["W01-T1"].notes, "Updated")

    def test_corrupt_progress_json_raises_clear_value_error(self) -> None:
        bad_cases = [
            "{not valid json",
            json.dumps(["a", "list"]),
            json.dumps({"entries": "not-a-dict"}),
            json.dumps({"entries": {"W01-T1": "not-a-dict"}}),
            json.dumps({"entries": {"W01-T1": {"task_id": "W01-T1", "status": "bogus", "updated_at": "2026-12-25"}}}),
            json.dumps({"entries": {"W01-T1": {"task_id": "W01-T2", "status": "done", "updated_at": "2026-12-25"}}}),
            json.dumps({"entries": {"W01-T1": {"task_id": "W01-T1", "status": "done"}}}),
        ]
        for idx, raw in enumerate(bad_cases):
            path = self.tmp / f"corrupt_{idx}.json"
            path.write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError, msg=f"Case {idx} should fail") as ctx:
                JsonStorageBackend(path).load_progress()
            self.assertIn(str(path), str(ctx.exception))

        # Invalid UTF-8 bytes
        bad_utf8 = self.tmp / "bad_utf8.json"
        bad_utf8.write_bytes(b"\xff\xfe\x00")
        with self.assertRaises(ValueError):
            JsonStorageBackend(bad_utf8).load_progress()

    def test_roadmap_provider_strict_validation(self) -> None:
        def _write(name: str, payload: object) -> Path:
            p = self.tmp / name
            p.write_text(json.dumps(payload), encoding="utf-8")
            return p

        # Valid minimal roadmap passes.
        valid_plan = JsonRoadmapProvider(_write("ok.json", _minimal_roadmap())).load_plan()
        self.assertEqual(valid_plan.total_hours, 2.0)

        # Duplicate task ID (case-insensitive).
        dup = _minimal_roadmap()
        dup["months"][0]["weeks"][0]["tasks"].append(
            {"id": "w01-t1", "title": "Dup", "hours": 1, "category": "concept"}
        )
        with self.assertRaisesRegex(ValueError, "Duplicate task ID"):
            JsonRoadmapProvider(_write("dup.json", dup)).load_plan()

        # Non-positive hours.
        neg = _minimal_roadmap()
        neg["months"][0]["weeks"][0]["tasks"][0]["hours"] = 0
        with self.assertRaisesRegex(ValueError, "positive hours"):
            JsonRoadmapProvider(_write("neg.json", neg)).load_plan()

        # Boolean hours rejected.
        bool_h = _minimal_roadmap()
        bool_h["months"][0]["weeks"][0]["tasks"][0]["hours"] = True
        with self.assertRaises(ValueError):
            JsonRoadmapProvider(_write("bool_h.json", bool_h)).load_plan()

        # Invalid category.
        bad_cat = _minimal_roadmap()
        bad_cat["months"][0]["weeks"][0]["tasks"][0]["category"] = "wizardry"
        with self.assertRaisesRegex(ValueError, "invalid category"):
            JsonRoadmapProvider(_write("bad_cat.json", bad_cat)).load_plan()

        # Empty title.
        empty_title = _minimal_roadmap()
        empty_title["months"][0]["weeks"][0]["tasks"][0]["title"] = "   "
        with self.assertRaisesRegex(ValueError, "non-empty string 'title'"):
            JsonRoadmapProvider(_write("empty_title.json", empty_title)).load_plan()

        # Non-sequential month number.
        bad_month = _minimal_roadmap()
        bad_month["months"][0]["month"] = 2
        with self.assertRaisesRegex(ValueError, "sequential"):
            JsonRoadmapProvider(_write("bad_month.json", bad_month)).load_plan()

        # Non-sequential week number.
        bad_week = _minimal_roadmap()
        bad_week["months"][0]["weeks"][0]["week"] = 3
        with self.assertRaisesRegex(ValueError, "sequential"):
            JsonRoadmapProvider(_write("bad_week.json", bad_week)).load_plan()

        # Duration mismatch.
        mismatch = _minimal_roadmap(duration_months=6)
        with self.assertRaisesRegex(ValueError, "duration_months"):
            JsonRoadmapProvider(_write("mismatch.json", mismatch)).load_plan()

        # Corrupt JSON.
        bad_json = self.tmp / "broken.json"
        bad_json.write_text("{broken", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            JsonRoadmapProvider(bad_json).load_plan()

    def test_load_config_validation(self) -> None:
        bad_cases = [
            {"daily_hours": 0},
            {"daily_hours": -1},
            {"daily_hours": True},
            {"study_days_per_week": 0},
            {"study_days_per_week": 8},
            {"study_days_per_week": True},
            {"start_date": "2026-13-45"},
            ["not-a-dict"],
        ]
        for idx, payload in enumerate(bad_cases):
            bad_cfg = self.tmp / f"bad_{idx}.json"
            bad_cfg.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError, msg=f"Config case {idx} should fail"):
                load_config(bad_cfg)

        good_cfg = ROOT / "configs" / "example_config.json"
        loaded = load_config(good_cfg)
        self.assertEqual(loaded.daily_hours, 2.0)
        self.assertEqual(loaded.study_days_per_week, 6)

        with self.assertRaises(FileNotFoundError):
            load_config(self.tmp / "missing.json")

    def test_load_tutors_directory_and_validation(self) -> None:
        tutors_path = ROOT / "configs" / "tutors.json"
        data = load_tutors(tutors_path)
        items = data["items"]
        self.assertGreaterEqual(len(items), 16)
        required_keys = {
            "id",
            "name",
            "type",
            "creator",
            "url",
            "website_url",
            "months",
            "topics",
            "level",
            "best_for",
            "cost",
        }
        seen_types: set[str] = set()
        for item in items:
            self.assertTrue(required_keys.issubset(item.keys()), f"Missing keys in {item}")
            seen_types.add(item["type"])
            self.assertTrue(item["url"].startswith("https://"))
            if item["website_url"]:
                self.assertTrue(item["website_url"].startswith("https://"))
            self.assertTrue(all(1 <= m <= 6 for m in item["months"]))
        self.assertIn("video", seen_types)
        self.assertTrue(seen_types.intersection({"website", "interactive"}))

        # Missing file degrades gracefully.
        missing = load_tutors(self.tmp / "no_tutors.json")
        self.assertEqual(missing["items"], [])

        # Corrupt / invalid payloads raise ValueError.
        bad_cases = [
            "{not json",
            json.dumps({"items": "nope"}),
            json.dumps({"items": [{"id": "T1", "name": "A", "type": "podcast", "url": "https://a.com"}]}),
            json.dumps({"items": [{"id": "T1", "name": "A", "type": "video", "url": "javascript:alert(1)"}]}),
            json.dumps({"items": [{"id": "T1", "name": "A", "type": "video", "url": "https://a.com", "months": [9]}]}),
            json.dumps(
                {
                    "items": [
                        {"id": "T1", "name": "A", "type": "video", "url": "https://a.com"},
                        {"id": "t1", "name": "B", "type": "video", "url": "https://b.com"},
                    ]
                }
            ),
        ]
        for idx, raw in enumerate(bad_cases):
            p = self.tmp / f"bad_tutors_{idx}.json"
            p.write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError, msg=f"Tutors case {idx} should fail"):
                load_tutors(p)


class TestExportersAndPlugins(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tmpdir.name)
        self.roadmap_path = ROOT / "configs" / "aiml_6month_roadmap.json"
        self.progress_path = self.tmp / "progress.json"

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_markdown_exporter_clickable_links_and_atomic_write(self) -> None:
        self.assertEqual(
            _format_resource_link("Python Docs (https://docs.python.org/3/tutorial/)"),
            "[Python Docs](https://docs.python.org/3/tutorial/)",
        )
        self.assertEqual(
            _format_resource_link("https://pytorch.org/tutorials/"),
            "[https://pytorch.org/tutorials/](https://pytorch.org/tutorials/)",
        )
        self.assertEqual(_format_resource_link("Local notes only"), "Local notes only")
        self.assertEqual(
            _format_resource_link("Bad (javascript:alert(1))"),
            "Bad (javascript:alert(1))",
        )

        engine = build_default_registry().create_engine(
            PlanConfig(roadmap_path=str(self.roadmap_path), progress_path=str(self.progress_path))
        )
        engine.mark_task("W01-T1", TaskStatus.DONE, notes="Done!")
        out_path = self.tmp / "REPORT.md"
        content = engine.export_report(out_path)
        self.assertTrue(out_path.exists())
        self.assertEqual(list(self.tmp.glob("*.tmp")), [])
        self.assertIn("6-Month AI/ML Job Preparation Roadmap", content)
        self.assertIn("- [x] **Set up Python", content)
        self.assertIn("Notes: Done!", content)
        self.assertIn("### Hours by Category", content)
        self.assertIn("**Study Streak:** 1 day(s)", content)

    def test_csv_exporter_plugin_and_formula_safety(self) -> None:
        registry = build_default_registry()
        cfg = PlanConfig(
            roadmap_path=str(self.roadmap_path),
            progress_path=str(self.progress_path),
            exporter="csv",
        )
        engine = registry.create_engine(cfg)
        self.assertIsInstance(engine.exporter, CsvReportExporter)

        engine.mark_task("W01-T1", TaskStatus.DONE, notes="=SUM(A1:A2)")
        out_path = self.tmp / "REPORT.csv"
        rendered = engine.export_report(out_path)
        self.assertTrue(out_path.exists())
        self.assertEqual(list(self.tmp.glob("*.tmp")), [])

        rows = list(csv.DictReader(io.StringIO(rendered)))
        self.assertEqual(list(rows[0].keys()), CSV_COLUMNS)
        self.assertEqual(len(rows), len(engine.plan.all_tasks()))
        first = rows[0]
        self.assertEqual(first["task_id"], "W01-T1")
        self.assertEqual(first["status"], "done")
        self.assertEqual(first["notes"], "'=SUM(A1:A2)")

    def test_custom_exporter_plugin(self) -> None:
        class SummaryLineExporter(ReportExporter):
            def export(self, plan, progress, summary) -> str:
                return f"{plan.name}: {summary.completed_tasks}/{summary.total_tasks}"

        registry = build_default_registry()
        registry.register_exporter("oneline", lambda _cfg: SummaryLineExporter())
        cfg = PlanConfig(
            roadmap_path=str(self.roadmap_path),
            progress_path=str(self.progress_path),
            exporter="oneline",
        )
        engine = registry.create_engine(cfg)
        self.assertTrue(engine.export_report().endswith(f"0/{engine.get_summary().total_tasks}"))

    def test_unknown_plugin_raises_key_error(self) -> None:
        registry = PluginRegistry()
        cfg = PlanConfig(
            roadmap_path=str(self.roadmap_path),
            progress_path=str(self.progress_path),
        )
        with self.assertRaises(KeyError):
            registry.create_engine(cfg)


class TestCliAndWeb(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tmpdir.name)
        self.roadmap_path = ROOT / "configs" / "aiml_6month_roadmap.json"
        self.progress_path = self.tmp / "progress.json"

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_cli_end_to_end_including_stats_and_csv_export(self) -> None:
        md_out = self.tmp / "ROADMAP_CLI.md"
        csv_out = self.tmp / "ROADMAP_CLI.csv"
        base = ["--roadmap", str(self.roadmap_path), "--progress", str(self.progress_path)]

        code, status_out, _ = _run_cli([*base, "status"])
        self.assertEqual(code, 0)
        self.assertIn("Streak", status_out)
        self.assertIn("By Category", status_out)

        code, stats_out, _ = _run_cli([*base, "stats"])
        self.assertEqual(code, 0)
        self.assertIn("Category Breakdown", stats_out)
        self.assertIn("Monthly Milestones", stats_out)

        self.assertEqual(_run_cli([*base, "today", "--hours", "2"])[0], 0)
        self.assertEqual(_run_cli([*base, "week", "1"])[0], 0)
        self.assertEqual(_run_cli([*base, "month", "3"])[0], 0)
        self.assertEqual(_run_cli([*base, "done", "W01-T1", "--notes", "CLI test"])[0], 0)
        self.assertEqual(_run_cli([*base, "schedule", "--start", "2026-12-28", "--limit", "5"])[0], 0)
        self.assertEqual(_run_cli([*base, "export", "--out", str(md_out)])[0], 0)
        self.assertTrue(md_out.exists())
        self.assertEqual(_run_cli([*base, "export", "--format", "csv", "--out", str(csv_out)])[0], 0)
        self.assertTrue(csv_out.exists())
        self.assertEqual(_run_cli([*base, "reset", "--confirm"])[0], 0)

    def test_cli_error_handling_no_tracebacks(self) -> None:
        base = ["--roadmap", str(self.roadmap_path), "--progress", str(self.progress_path)]

        error_invocations = [
            [*base, "done", "W99-T9"],
            [*base, "skip", "NOPE"],
            [*base, "week", "99"],
            [*base, "month", "9"],
            [*base, "schedule", "--start", "bad-date"],
            [*base, "schedule", "--hours", "-2"],
            [*base, "schedule", "--days", "9"],
            [*base, "schedule", "--limit", "0"],
            [*base, "today", "--hours", "0"],
            [*base, "reset"],
            [*base, "export", "--format", "yaml"],
            ["--roadmap", str(self.tmp / "missing.json"), "--progress", str(self.progress_path), "status"],
        ]
        for argv in error_invocations:
            code, _out, err = _run_cli(argv)
            self.assertNotEqual(code, 0, f"Expected failure for {argv}")
            self.assertNotIn("Traceback", err)
            self.assertTrue(err.strip(), f"Expected helpful stderr for {argv}")

        # Verify KeyError messages are unwrapped (no repr quotes).
        code, _out, err = _run_cli([*base, "done", "NOPE-99"])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("Error: Task 'NOPE-99'"), f"Unexpected stderr: {err!r}")

        # Corrupt progress JSON returns exit code 1 with friendly stderr.
        self.progress_path.write_text("{corrupt", encoding="utf-8")
        code, _out, err = _run_cli([*base, "status"])
        self.assertEqual(code, 1)
        self.assertIn("Error:", err)
        self.assertNotIn("Traceback", err)

    def test_web_dashboard_endpoints(self) -> None:
        engine = build_default_registry().create_engine(
            PlanConfig(roadmap_path=str(self.roadmap_path), progress_path=str(self.progress_path))
        )
        export_path = self.tmp / "WEB_ROADMAP.md"
        server = create_server(engine, host="127.0.0.1", port=0, export_path=export_path)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f"http://127.0.0.1:{port}"
            html = urllib.request.urlopen(f"{base_url}/").read().decode("utf-8")
            self.assertIn("AI/ML 6-Month Study Planner", html)

            expected_tasks = len(engine.plan.all_tasks())
            state = json.loads(urllib.request.urlopen(f"{base_url}/api/state?hours=2").read().decode("utf-8"))
            self.assertEqual(state["summary"]["total_tasks"], expected_tasks)

            first_task = engine.plan.all_tasks()[0]
            req = urllib.request.Request(
                f"{base_url}/api/task",
                data=json.dumps({"task_id": first_task.id, "status": "done", "notes": "via web"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            resp = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
            self.assertEqual(resp["status"], "done")

            sched = json.loads(
                urllib.request.urlopen(f"{base_url}/api/schedule?start=2026-12-28&hours=2&days=6").read().decode("utf-8")
            )
            expected_days = math.ceil((engine.plan.total_hours - first_task.hours) / 2.0)
            self.assertEqual(sched["total_days"], expected_days)

            exp_req = urllib.request.Request(
                f"{base_url}/api/export",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(exp_req).read()
            self.assertTrue(export_path.exists())

            tutors_resp = json.loads(urllib.request.urlopen(f"{base_url}/api/tutors").read().decode("utf-8"))
            self.assertIn("items", tutors_resp)
            self.assertGreaterEqual(len(tutors_resp["items"]), 16)
        finally:
            server.shutdown()
            server.server_close()

    def test_genai_fasttrack_roadmap_invariants(self) -> None:
        main_plan = JsonRoadmapProvider(self.roadmap_path).load_plan()
        main_ids = {t.id.lower() for t in main_plan.all_tasks()}

        fasttrack_path = ROOT / "configs" / "genai_nlp_fasttrack_12week.json"
        plan = JsonRoadmapProvider(fasttrack_path).load_plan()
        self.assertEqual(plan.name, "12-Week GenAI & Applied NLP Fast-Track")
        self.assertEqual(plan.duration_months, 3)
        self.assertEqual(len(plan.months), 3)
        self.assertEqual(plan.total_weeks, 12)
        self.assertAlmostEqual(plan.total_hours, 144.0, places=1)

        seen_ids: set[str] = set()
        for month in plan.months:
            for week in month.weeks:
                w_hours = sum(t.hours for t in week.tasks)
                self.assertAlmostEqual(w_hours, 12.0, places=1, msg=f"Week {week.week} hours != 12.0")
                for task in week.tasks:
                    self.assertRegex(task.id, r"^G\d{2}-T\d+$")
                    self.assertNotIn(task.id.lower(), seen_ids)
                    self.assertNotIn(task.id.lower(), main_ids)
                    seen_ids.add(task.id.lower())
                    has_video = False
                    for resource in task.resources:
                        urls = _URL_IN_TEXT_RE.findall(resource)
                        for u in urls:
                            parsed = urlparse(u)
                            self.assertEqual(parsed.scheme, "https")
                            self.assertTrue(parsed.netloc and "." in parsed.netloc)
                        if resource.startswith("Video:") and urls:
                            has_video = True
                    self.assertTrue(has_video, f"Task {task.id} missing Video: link")

    def test_web_profiles_backup_restore_reset(self) -> None:
        engine = build_default_registry().create_engine(
            PlanConfig(roadmap_path=str(self.roadmap_path), progress_path=str(self.progress_path))
        )
        export_path = self.tmp / "WEB_PROFILES_ROADMAP.md"
        server = create_server(engine, host="127.0.0.1", port=0, export_path=export_path)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def _post_json(path: str, payload: object) -> tuple[int, dict]:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}{path}",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req) as resp:
                    return resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read().decode("utf-8"))

        try:
            base_url = f"http://127.0.0.1:{port}"

            # /api/profiles discovers both roadmaps and excludes tutors/example_config.
            with urllib.request.urlopen(f"{base_url}/api/profiles") as resp:
                self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                prof_data = json.loads(resp.read().decode("utf-8"))
            profile_ids = {p["id"] for p in prof_data["profiles"]}
            self.assertIn("aiml_6month_roadmap.json", profile_ids)
            self.assertIn("genai_nlp_fasttrack_12week.json", profile_ids)
            self.assertNotIn("tutors.json", profile_ids)
            self.assertNotIn("example_config.json", profile_ids)

            # /api/profile rejects path traversal & unknown files with 400.
            for bad_id in ("../secret.json", "configs/tutors.json", "tutors.json", "missing.json"):
                status, _ = _post_json("/api/profile", {"id": bad_id})
                self.assertEqual(status, 400, f"Expected 400 for profile id {bad_id!r}")

            # Mark default profile task & verify /api/backup attachment.
            status, _ = _post_json("/api/task", {"task_id": "W01-T1", "status": "done", "notes": "bk"})
            self.assertEqual(status, 200)
            with urllib.request.urlopen(f"{base_url}/api/backup") as resp:
                self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                disp = resp.headers.get("Content-Disposition", "")
                self.assertIn("attachment;", disp)
                self.assertIn(".json", disp)
                backup_payload = json.loads(resp.read().decode("utf-8"))
            self.assertIn("W01-T1", backup_payload["entries"])

            # /api/restore rejects invalid payloads with 400.
            bad_restores = [
                {"version": 2, "entries": {}},
                {"version": 1, "entries": "nope"},
                {
                    "version": 1,
                    "entries": {
                        "UNKNOWN-9": {"task_id": "UNKNOWN-9", "status": "done", "updated_at": "2026-12-25T10:00:00+00:00"}
                    },
                },
                {
                    "version": 1,
                    "entries": {
                        "W01-T1": {
                            "task_id": "W01-T1",
                            "status": "done",
                            "updated_at": "2026-12-25T10:00:00+00:00",
                            "notes": "x" * 4001,
                        }
                    },
                },
            ]
            for idx, payload in enumerate(bad_restores):
                status, _ = _post_json("/api/restore", payload)
                self.assertEqual(status, 400, f"Expected 400 for bad restore #{idx}")

            # /api/restore succeeds with valid entries including a TODO note.
            valid_restore = {
                "version": 1,
                "entries": {
                    "W01-T1": {
                        "task_id": "W01-T1",
                        "status": "done",
                        "updated_at": "2026-12-25T10:00:00+00:00",
                        "notes": "Restored done",
                    },
                    "W01-T2": {
                        "task_id": "W01-T2",
                        "status": "todo",
                        "updated_at": "2026-12-25T10:05:00+00:00",
                        "notes": "Keep this TODO note",
                    },
                },
            }
            def _find_task_in_state(state_obj: dict, tid: str) -> dict:
                for month in state_obj["plan"]["months"]:
                    for week in month["weeks"]:
                        for task in week["tasks"]:
                            if task["id"] == tid:
                                return task
                raise AssertionError(f"Task {tid} not found in state payload")

            status, restored = _post_json("/api/restore", valid_restore)
            self.assertEqual(status, 200)
            self.assertEqual(restored["restored_count"], 2)
            state_after = json.loads(urllib.request.urlopen(f"{base_url}/api/state").read().decode("utf-8"))
            t2 = _find_task_in_state(state_after, "W01-T2")
            self.assertEqual(t2["status"], "todo")
            self.assertEqual(t2["notes"], "Keep this TODO note")

            # Switch to fast-track profile -> progress must be isolated!
            status, sw = _post_json("/api/profile", {"id": "genai_nlp_fasttrack_12week.json"})
            self.assertEqual(status, 200)
            self.assertEqual(sw["summary"]["total_tasks"], 37)
            self.assertEqual(sw["summary"]["completed_tasks"], 0)
            self.assertEqual(_post_json("/api/task", {"task_id": "G01-T1", "status": "done", "notes": "fast"})[0], 200)

            # /api/reset rejects missing or non-true confirm with 400.
            self.assertEqual(_post_json("/api/reset", {})[0], 400)
            self.assertEqual(_post_json("/api/reset", {"confirm": False})[0], 400)
            self.assertEqual(_post_json("/api/reset", {"confirm": True})[0], 200)
            ft_after_reset = json.loads(urllib.request.urlopen(f"{base_url}/api/state").read().decode("utf-8"))
            self.assertEqual(ft_after_reset["summary"]["completed_tasks"], 0)

            # Switch back -> default profile's restored progress was untouched!
            status, back = _post_json("/api/profile", {"id": "aiml_6month_roadmap.json"})
            self.assertEqual(status, 200)
            self.assertEqual(back["summary"]["completed_tasks"], 1)
            self.assertEqual(_find_task_in_state(back, "W01-T2")["notes"], "Keep this TODO note")
        finally:
            server.shutdown()
            server.server_close()

    def test_ics_calendar_exporter_and_cli_and_web(self) -> None:
        from aiml_planner.exporters.ics_exporter import IcsCalendarExporter, parse_start_time

        self.assertEqual(parse_start_time("19:30"), (19, 30))
        with self.assertRaises(ValueError):
            parse_start_time("25:00")
        with self.assertRaises(ValueError):
            parse_start_time("7pm")

        engine = build_default_registry().create_engine(
            PlanConfig(roadmap_path=str(self.roadmap_path), progress_path=str(self.progress_path))
        )
        engine.mark_task("W01-T1", TaskStatus.DONE, notes="Line 1, semi; slash\\")
        slots = engine.generate_schedule(start_date=date(2026, 12, 28), daily_hours=2.0, study_days_per_week=6)
        ics = IcsCalendarExporter(daily_start_time="19:00", reminder_minutes=15).export_schedule(
            plan=engine.plan,
            slots=slots,
            progress=engine.get_progress(),
            uid_prefix="test_plan",
        )
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(ics.endswith("END:VCALENDAR\r\n"))
        self.assertEqual(ics.count("BEGIN:VEVENT"), len(slots))
        self.assertIn("DTSTART:20261228T190000", ics)
        self.assertIn("TRIGGER:-PT15M", ics)
        for line in ics.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)

        # CLI export --format ics and bad --time check.
        out_ics = self.tmp / "schedule.ics"
        rc = cli_main(
            [
                "--roadmap",
                str(self.roadmap_path),
                "--progress",
                str(self.progress_path),
                "export",
                "--format",
                "ics",
                "--start",
                "2026-12-28",
                "--time",
                "20:00",
                "--out",
                str(out_ics),
            ]
        )
        self.assertEqual(rc, 0)
        self.assertTrue(out_ics.exists())
        self.assertIn("DTSTART:20261228T200000", out_ics.read_text(encoding="utf-8"))

        bad_rc = cli_main(
            [
                "--roadmap",
                str(self.roadmap_path),
                "--progress",
                str(self.progress_path),
                "export",
                "--format",
                "ics",
                "--time",
                "99:00",
                "--out",
                str(self.tmp / "bad.ics"),
            ]
        )
        self.assertEqual(bad_rc, 1)

        # Web endpoint GET /api/calendar.ics + 400 validation.
        server = create_server(engine, host="127.0.0.1", port=0, export_path=self.tmp / "R.md")
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(
                f"{base_url}/api/calendar.ics?start=2026-12-28&hours=2&days=6&time=18:30"
            ) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Content-Type"), "text/calendar; charset=utf-8")
                self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                self.assertIn(".ics", resp.headers.get("Content-Disposition", ""))
                body = resp.read().decode("utf-8")
                self.assertIn("BEGIN:VCALENDAR", body)
                self.assertIn("DTSTART:20261228T183000", body)

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"{base_url}/api/calendar.ics?time=bad")
            self.assertEqual(ctx.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()

    def test_velocity_eta_and_job_application_store_and_web(self) -> None:
        from aiml_planner.applications import JobApplicationStore

        engine = build_default_registry().create_engine(
            PlanConfig(roadmap_path=str(self.roadmap_path), progress_path=str(self.progress_path))
        )
        vel0 = engine.compute_velocity_eta(daily_hours=2.0, study_days_per_week=6)
        self.assertEqual(vel0["pace_status"], "starting")
        self.assertIsNone(vel0["pace_finish_date"])
        engine.mark_task("W01-T1", TaskStatus.DONE)
        engine.mark_task("W01-T2", TaskStatus.DONE)
        vel1 = engine.compute_velocity_eta(daily_hours=2.0, study_days_per_week=6)
        self.assertGreater(vel1["actual_hours_per_week"], 0.0)
        self.assertIsNotNone(vel1["pace_finish_date"])

        # JobApplicationStore unit tests.
        store = JobApplicationStore(self.tmp / "applications.json")
        self.assertEqual(store.build_payload()["summary"]["total"], 0)
        app = store.add(
            {
                "company": "Acme AI",
                "role": "Junior ML Engineer",
                "status": "applied",
                "applied_date": "2026-12-25",
                "follow_up_date": "2027-01-01",
                "jd_url": "https://example.com/jobs/1",
                "notes": "Referred",
            }
        )
        self.assertTrue(app.id.startswith("APP-"))
        self.assertEqual(store.update(app.id, {"status": "interview"}).status, "interview")
        self.assertEqual(store.build_payload()["summary"]["counts"]["interview"], 1)
        with self.assertRaises(ValueError):
            store.add({"company": "Bad", "role": "ML", "jd_url": "javascript:alert(1)"})
        store.delete(app.id)
        self.assertEqual(store.build_payload()["summary"]["total"], 0)

        # Web /api/applications CRUD + validation.
        server = create_server(engine, host="127.0.0.1", port=0, export_path=self.tmp / "R.md")
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def _post(path: str, payload: dict) -> tuple[int, dict]:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}{path}",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req) as resp:
                    return resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read().decode("utf-8"))

        try:
            base_url = f"http://127.0.0.1:{port}"
            state = json.loads(urllib.request.urlopen(f"{base_url}/api/state").read().decode("utf-8"))
            self.assertIn("velocity", state)
            self.assertIsNotNone(state["velocity"]["pace_finish_date"])

            st, created = _post(
                "/api/applications",
                {"company": "Beta Labs", "role": "NLP Engineer", "status": "applied", "jd_url": "https://example.com/nlp"},
            )
            self.assertEqual(st, 200)
            app_id = created["id"]

            self.assertEqual(_post("/api/applications", {"company": "", "role": "X"})[0], 400)
            self.assertEqual(_post("/api/applications/update", {"id": app_id, "status": "offer"})[0], 200)
            apps_payload = json.loads(urllib.request.urlopen(f"{base_url}/api/applications").read().decode("utf-8"))
            self.assertEqual(apps_payload["summary"]["counts"]["offer"], 1)
            self.assertEqual(_post("/api/applications/delete", {"id": app_id})[0], 200)
            self.assertEqual(_post("/api/applications/delete", {"id": app_id})[0], 404)
        finally:
            server.shutdown()
            server.server_close()


class TestRegressions(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        root = Path(__file__).resolve().parents[1]
        self.engine = PlannerEngine(
            JsonRoadmapProvider(root / "configs" / "aiml_6month_roadmap.json"),
            JsonStorageBackend(self.dir / "progress.json"),
            WeeklyBudgetScheduler(),
            MarkdownReportExporter(),
        )

    def test_editing_note_keeps_completion_date(self) -> None:
        task_id = self.engine.plan.all_tasks()[0].id
        old = "2020-01-01T00:00:00+00:00"
        self.engine.storage.save_progress(
            {task_id: ProgressEntry(task_id, TaskStatus.DONE, old, "")}
        )
        entry = self.engine.mark_task(task_id, TaskStatus.DONE, notes="repo link")
        self.assertEqual(entry.updated_at, old)
        self.assertEqual(entry.notes, "repo link")

    def test_foreign_host_header_is_rejected(self) -> None:
        server = create_server(self.engine, port=0, export_path=self.dir / "r.md")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/api/state"
        request = urllib.request.Request(url, headers={"Host": "evil.example"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
        with urllib.request.urlopen(url, timeout=5) as response:
            self.assertEqual(response.status, 200)


class TestSpacedRevision(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = RevisionStore(Path(tmp.name) / "progress.json")
        self.progress = {
            "W01-T1": ProgressEntry("W01-T1", TaskStatus.DONE, "2026-01-01T12:00:00+00:00", "")
        }

    def test_review_cycle(self) -> None:
        self.assertEqual(self.store.due(self.progress, date(2026, 1, 3)), [])
        for day in (date(2026, 1, 4), date(2026, 1, 8), date(2026, 1, 22)):
            self.assertEqual(len(self.store.due(self.progress, day)), 1)
            self.store.mark(self.progress, "w01-t1", day)
        self.assertEqual(self.store.pending(self.progress), [])

    def test_late_review_pushes_next_one_back(self) -> None:
        self.store.mark(self.progress, "W01-T1", date(2026, 2, 1))
        self.assertEqual(self.store.pending(self.progress)[0].due, date(2026, 2, 5))

    def test_early_review_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.store.mark(self.progress, "W01-T1", date(2026, 1, 2))


if __name__ == "__main__":
    unittest.main()
