"""Unit tests for the aiml_planner framework."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aiml_planner import (  # noqa: E402
    PlanConfig,
    PluginRegistry,
    ReportExporter,
    TaskStatus,
    build_default_registry,
    load_config,
)
from aiml_planner.cli import main as cli_main  # noqa: E402
from aiml_planner.web import create_server  # noqa: E402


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
        for month in plan.months:
            for week in month.weeks:
                w_hours = sum(t.hours for t in week.tasks)
                self.assertAlmostEqual(w_hours, 12.0, places=1, msg=f"Week {week.week} hours != 12.0")

    def test_mark_done_skip_todo_and_summary(self) -> None:
        initial = self.engine.get_summary()
        self.assertEqual(initial.completed_tasks, 0)
        self.assertEqual(initial.current_week, 1)

        self.engine.mark_task("W01-T1", TaskStatus.DONE, notes="Completed setup")
        self.engine.mark_task("W01-T2", TaskStatus.SKIPPED, notes="Already know basics")

        updated = self.engine.get_summary()
        self.assertEqual(updated.completed_tasks, 1)
        self.assertEqual(updated.skipped_tasks, 1)
        self.assertEqual(updated.completed_hours, 2.0)
        self.assertGreater(updated.completion_pct, 0.0)

        self.engine.mark_task("W01-T1", TaskStatus.TODO)
        reverted = self.engine.get_summary()
        self.assertEqual(reverted.completed_tasks, 0)

    def test_unknown_task_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            self.engine.mark_task("W99-T9", TaskStatus.DONE)

    def test_today_recommendation_respects_budget(self) -> None:
        today_tasks = self.engine.get_today_tasks(daily_hours=2.0)
        self.assertEqual([t.id for t in today_tasks], ["W01-T1"])

        self.engine.mark_task("W01-T1", TaskStatus.DONE)
        next_tasks = self.engine.get_today_tasks(daily_hours=2.0)
        # First remaining task (4h) exceeds 2h, so engine still returns it so you make progress.
        self.assertEqual([t.id for t in next_tasks], ["W01-T2"])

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

    def test_export_markdown_writes_file(self) -> None:
        out_path = Path(self.tmpdir.name) / "REPORT.md"
        self.engine.mark_task("W01-T1", TaskStatus.DONE, notes="Done!")
        content = self.engine.export_report(out_path)
        self.assertTrue(out_path.exists())
        self.assertIn("6-Month AI/ML Job Preparation Roadmap", content)
        self.assertIn("- [x] **Set up Python", content)
        self.assertIn("Notes: Done!", content)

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
        with self.assertRaises(KeyError):
            registry.create_engine(self.config)

    def test_load_config_validation(self) -> None:
        bad_cfg = Path(self.tmpdir.name) / "bad.json"
        bad_cfg.write_text(json.dumps({"daily_hours": 0}), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_config(bad_cfg)

        good_cfg = ROOT / "configs" / "example_config.json"
        loaded = load_config(good_cfg)
        self.assertEqual(loaded.daily_hours, 2.0)
        self.assertEqual(loaded.study_days_per_week, 6)

    def test_cli_end_to_end(self) -> None:
        out_path = Path(self.tmpdir.name) / "ROADMAP_CLI.md"
        base = ["--roadmap", str(self.roadmap_path), "--progress", str(self.progress_path)]
        self.assertEqual(cli_main([*base, "status"]), 0)
        self.assertEqual(cli_main([*base, "today", "--hours", "2"]), 0)
        self.assertEqual(cli_main([*base, "week", "1"]), 0)
        self.assertEqual(cli_main([*base, "month", "3"]), 0)
        self.assertEqual(cli_main([*base, "done", "W01-T1", "--notes", "CLI test"]), 0)
        self.assertEqual(cli_main([*base, "schedule", "--start", "2026-12-28", "--limit", "5"]), 0)
        self.assertEqual(cli_main([*base, "export", "--out", str(out_path)]), 0)
        self.assertTrue(out_path.exists())
        self.assertEqual(cli_main([*base, "reset", "--confirm"]), 0)

    def test_web_dashboard_endpoints(self) -> None:
        import threading
        import urllib.request

        export_path = Path(self.tmpdir.name) / "WEB_ROADMAP.md"
        server = create_server(self.engine, host="127.0.0.1", port=0, export_path=export_path)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f"http://127.0.0.1:{port}"
            html = urllib.request.urlopen(f"{base_url}/").read().decode("utf-8")
            self.assertIn("AI/ML 6-Month Study Planner", html)

            state = json.loads(urllib.request.urlopen(f"{base_url}/api/state?hours=2").read().decode("utf-8"))
            self.assertEqual(state["summary"]["total_tasks"], 76)

            req = urllib.request.Request(
                f"{base_url}/api/task",
                data=json.dumps({"task_id": "W01-T1", "status": "done", "notes": "via web"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            resp = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
            self.assertEqual(resp["status"], "done")

            sched = json.loads(
                urllib.request.urlopen(f"{base_url}/api/schedule?start=2026-12-28&hours=2&days=6").read().decode("utf-8")
            )
            self.assertEqual(sched["total_days"], 143)

            exp_req = urllib.request.Request(f"{base_url}/api/export", data=b"{}", method="POST")
            urllib.request.urlopen(exp_req).read()
            self.assertTrue(export_path.exists())
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
