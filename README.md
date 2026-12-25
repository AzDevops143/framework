# AI/ML 6-Month Study Planner Framework (`aiml-planner`)

A clean, modular, **zero-dependency Python framework** built for two goals:
1. Give you a concrete, job-ready **6-month AI/ML study planner** (24 weeks · 12 hrs/week · 288 hrs total).
2. Teach real **Python framework design** (Inversion of Control, abstract interfaces, config-driven architecture, plugin registry, atomic persistence, unit testing, and CLI packaging).

Full human-readable roadmap: [ROADMAP.md](ROADMAP.md)

---

## Architecture (Why This Is a Framework, Not Just a Script)

```text
framework/
├── planner.py                         # Zero-install CLI launcher
├── pyproject.toml                     # Standard Python package metadata
├── configs/
│   ├── aiml_6month_roadmap.json       # Complete 6-month (24-week) AI/ML curriculum
│   └── example_config.json            # Sample config overriding defaults
├── data/
│   └── progress.json                  # Saved atomically as you complete tasks
├── src/aiml_planner/
│   ├── models.py                      # Dataclasses: Task, WeekPlan, MonthPlan, StudyPlan, ProgressSummary
│   ├── config.py                      # Config loader & strict validator
│   ├── core/
│   │   ├── interfaces.py              # Abstract contracts (ABCs)
│   │   └── engine.py                  # PlannerEngine (IoC orchestrator, streak & ETA metrics)
│   ├── providers/json_provider.py     # Swappable roadmap loader with schema validation
│   ├── storage/json_storage.py        # Swappable progress backend with atomic writes
│   ├── schedulers/weekly_scheduler.py # Swappable daily scheduling algorithm
│   ├── exporters/
│   │   ├── markdown_exporter.py       # Markdown renderer with clickable links & category stats
│   │   └── csv_exporter.py            # CSV renderer with formula-injection protection
│   ├── plugins/registry.py            # PluginRegistry connecting config -> classes
│   ├── web.py                         # Zero-dependency local browser dashboard
│   └── cli.py                         # Hardened command-line interface
└── tests/
    └── test_framework.py              # Automated unit & integration tests (unittest)
```

```mermaid
flowchart LR
    CLI["cli.py / web.py / User Code"] --> REG["PluginRegistry"]
    CFG["PlanConfig (JSON)"] --> REG
    REG --> ENG["PlannerEngine (Core)"]
    ENG --> PROV["RoadmapProvider (ABC)"]
    ENG --> STOR["StorageBackend (ABC)"]
    ENG --> SCH["SchedulerStrategy (ABC)"]
    ENG --> EXP["ReportExporter (ABC)"]
```

**Core idea (Inversion of Control):**  
`PlannerEngine` owns the workflow (load roadmap → track progress → compute metrics, streaks & ETAs → schedule dates → export report). You can swap storage (JSON → SQLite), exporters (Markdown / CSV → HTML), or roadmaps (AI/ML → GenAI/Data Science) **without changing a single line of `engine.py`.**

---

## Quick Start (Requires Only Python 3.10+)

No `pip install` required to get started:

```bash
# Check overall progress, streak, category breakdown & monthly bars
python planner.py status

# View detailed analytics, pace config, and monthly milestone projects
python planner.py stats

# See what to study today (default: config or 2 hours/day)
python planner.py today --hours 2

# Inspect any week (1-24) or month (1-6)
python planner.py week 1
python planner.py month 3

# Mark a task complete (with optional notes or project URL)
python planner.py done W01-T1 --notes "Set up Python 3.13 + GitHub repo"

# Generate a dated 6-month schedule (2 hrs/day, 6 days/week)
python planner.py schedule --start 2026-12-28 --hours 2 --days 6 --limit 25

# Export live Markdown (default) or CSV spreadsheet report
python planner.py export --format markdown --out ROADMAP.md
python planner.py export --format csv --out ROADMAP.csv

# Or launch the interactive local web dashboard (opens in your browser)
python planner.py web
```

Optional editable install (enables the `aiml-planner` command directly):

```bash
pip install -e .
aiml-planner status
```

---

## How to Extend the Framework (Great Practice Exercise!)

Example — register your own custom `ReportExporter` plugin without modifying core code:

```python
from aiml_planner import PlanConfig, ReportExporter, build_default_registry


class OneLineExporter(ReportExporter):
    def export(self, plan, progress, summary) -> str:
        return f"{plan.name}: {summary.completed_tasks}/{summary.total_tasks} done ({summary.completion_pct}%)"


registry = build_default_registry()
registry.register_exporter("oneline", lambda _cfg: OneLineExporter())

engine = registry.create_engine(PlanConfig(exporter="oneline"))
print(engine.export_report())
```

Built-in exporter plugins: `markdown`, `csv`.

Beginner extension ideas to practice as you study:
- **Month 1:** Add an `HtmlReportExporter` plugin.
- **Month 2:** Add a `SqliteStorageBackend` plugin replacing JSON storage.
- **Month 3:** Add a custom roadmap JSON (e.g., `configs/nlp_specialist.json`).
- **Month 5:** Wrap `PlannerEngine` in a FastAPI REST API!

---

## 6-Month AI/ML Study Overview (288 Hours)

| Month | Theme | Milestone Project |
| :--- | :--- | :--- |
| **Month 1** | Python, Git & Data Foundations | Reusable EDA & Data Cleaning CLI Tool |
| **Month 2** | Math for ML & Applied Statistics | Linear & Logistic Regression from Scratch (NumPy) |
| **Month 3** | Classical Machine Learning | End-to-End Tabular ML Pipeline + SHAP + CV |
| **Month 4** | Deep Learning & NLP Fundamentals | Fine-Tuned Transformer Text Classifier vs. TF-IDF Baseline |
| **Month 5** | LLMs, RAG & Applied AI Engineering | Dockerized FastAPI RAG Assistant with Automated Evals |
| **Month 6** | MLOps, System Design & Job Readiness | Polished GitHub Portfolio + Resume + Mock Interviews |

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```
