# AI/ML 6-Month Study Planner Framework (`aiml-planner`)

A clean, modular, **zero-dependency Python framework** built for two goals:
1. Give you a concrete, job-ready **6-month AI/ML study planner** (24 weeks · 12 hrs/week · 288 hrs total) paired with **free video tutors & official documentation**.
2. Teach real **Python framework design** (Inversion of Control, abstract interfaces, config-driven architecture, plugin registry, atomic persistence, unit testing, and CLI packaging).

Full human-readable roadmap: [ROADMAP.md](ROADMAP.md)

---

## Architecture (Why This Is a Framework, Not Just a Script)

```text
framework/
├── planner.py                         # Zero-install CLI launcher
├── pyproject.toml                     # Standard Python package metadata (3.10+)
├── configs/
│   ├── aiml_6month_roadmap.json       # Complete 6-month (24-week) AI/ML curriculum
│   ├── genai_nlp_fasttrack_12week.json # 12-week GenAI & Applied NLP fast-track profile
│   ├── tutors.json                    # Curated free video tutors & official docs hub
│   └── example_config.json            # Sample config overriding defaults
├── data/
│   └── progress.json                  # Saved atomically as you complete tasks
├── src/aiml_planner/
│   ├── models.py                      # Dataclasses: Task, WeekPlan, MonthPlan, StudyPlan, ProgressSummary
│   ├── config.py                      # Config & tutors directory loaders/validators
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
│   ├── web.py                         # Zero-dependency local browser dashboard + Tutors Hub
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
python planner.py done W01-T1 --notes "Set up Python 3.12+ + GitHub repo"

# Generate a dated 6-month schedule (2 hrs/day, 6 days/week)
python planner.py schedule --start 2026-12-28 --hours 2 --days 6 --limit 25

# Export live Markdown (default) or CSV spreadsheet report
python planner.py revise                  # tasks due for 3/7/21-day review
python planner.py revise --done W01-T1
python planner.py export --format markdown --out MY_PROGRESS.md
python planner.py export --format csv --out MY_PROGRESS.csv

# Launch the interactive local web dashboard (opens in your browser)
# Includes Roadmap, 6-Month Schedule, Tutors & Docs Hub, CSV/MD export, and Data & Profiles modal
python planner.py web

# Swap to the 12-Week GenAI & Applied NLP Fast-Track profile via CLI (zero code changes!)
python planner.py --roadmap configs/genai_nlp_fasttrack_12week.json --progress data/progress_genai.json status
```

Optional editable install (enables the `aiml-planner` command directly):

```bash
pip install -e .
aiml-planner status
```

---

## Tutors & Learning Hub

`configs/tutors.json` ships a curated, 100% free directory of top AI/ML **video tutors** (e.g., 3Blue1Brown, StatQuest, Andrej Karpathy, Corey Schafer, CampusX, Krish Naik, freeCodeCamp, TechWorld with Nana, NeetCode) and **official docs / interactive websites** (Kaggle Learn, Hugging Face LLM Course, PyTorch Tutorials, scikit-learn, FastAPI, SQLBolt, Exercism, MLflow).

- **Web Dashboard:** Open the **Tutors & Docs** tab to filter by type (`Video Tutors`, `Websites & Docs`, `Interactive Practice`), month (`M1`–`M6`), or keyword, and click straight into channels or official sites.
- **Task-Level Pairing:** Each roadmap task pairs authoritative docs/websites with direct video tutorials right inside the task card and exported progress report.
- **Programmatic Access:** Use `load_tutors()` from `aiml_planner.config` or query `GET /api/tutors` on the dashboard server.

---

## Roadmap Profiles & In-Browser Data Management

The framework ships two ready-to-use roadmap profiles demonstrating zero-code config swapping:

1. **6-Month AI/ML Job Preparation Roadmap** (`configs/aiml_6month_roadmap.json` — 24 weeks, 76 tasks, 288h)
2. **12-Week GenAI & Applied NLP Fast-Track** (`configs/genai_nlp_fasttrack_12week.json` — 12 weeks, 37 tasks, 144h, `GXX-TY` IDs)

Click the **Profiles & Data** (`⚙`, shortcut `d`) button in the dashboard header to:
- **Switch Profiles** live (`GET /api/profiles`, `POST /api/profile`) — each profile stores progress in its own isolated JSON file so check-offs never collide.
- **Backup Progress JSON** (`GET /api/backup`) as a dated download (`aiml_progress_<profile>_YYYY-MM-DD.json`).
- **Restore Progress JSON** (`POST /api/restore`) with strict validation against the active profile's task IDs.
- **Reset Progress** (`POST /api/reset` with inline confirmation) clearing only the active profile's saved state.

---

## Google Calendar Export (`.ics`) & Team Cloud Blueprint

- **One-Click Calendar Import (Zero Setup):**
  - Open the **Schedule** tab in the dashboard, choose your start date, daily hours, days/week, and study start time (default `19:00`), then click **`Export .ics (Google Calendar)`**.
  - Import the downloaded `.ics` file in Google Calendar via **Settings → Import & Export → Import** (also works with Apple & Outlook calendars; includes 15-minute reminders, deliverables, and resource links).
  - Or run from CLI:
    ```bash
    python planner.py export --format ics --start 2026-12-28 --hours 2 --days 6 --time 19:00 --out study_schedule.ics
    ```
- **Multi-User Teams (Gmail Sign-In) & Live Calendar Sync:** See [docs/TEAM_CLOUD_ARCHITECTURE.md](docs/TEAM_CLOUD_ARCHITECTURE.md) for the full production architecture (Supabase Auth/Postgres/RLS + FastAPI + optional Google Calendar API) designed as a Month 5–6 capstone.

---

## Actual-Pace ETA, Rebalancer & Job Application Tracker

- **Actual-Pace ETA:** The **Projected Finish** card compares your real 14-day completed hours against your target weekly pace (`Ahead`, `On track`, or `Behind`) and shows a realistic finish date.
- **Rebalance from today:** Missed a few days? Click **`Rebalance from today`** on the **Schedule** tab to shift all remaining tasks cleanly starting today (and refresh the `.ics` export link).
- **Job Application Tracker (`Jobs` tab / key `4`):** Track target companies, roles, status (`Saved`, `Applied`, `Screen`, `Interview`, `Offer`, `Rejected`), follow-up due badges, job links, and notes — stored atomically in `data/applications.json` via `JobApplicationStore`.

---

## What You Might Miss (Common Beginner Traps)

Even the best roadmap won't get you hired if you fall into these traps:

- **Tutorial hell:** Follow a **1:2 rule** — for every 1 hour of video, spend 2 hours building the task's `Done when:` deliverable from memory without copying line by line.
- **Undeployed projects:** Recruiters rarely clone local repos. Push clean GitHub repos with tests, screenshots, and **1–2 live public demos** (Hugging Face Spaces, Streamlit Community Cloud, or Render/Dockerized FastAPI).
- **Skipping SQL & DSA until Month 6:** Don't wait until Week 22 — add 2 easy Python DSA problems and 2 SQL window-function queries per week starting Month 2–3.
- **Unrealistic pacing:** 288 hours assumes **12 focused hrs/week** with zero friction. Budget **7–9 months** (2–4 buffer weeks) if balancing work, classes, or hard modules (math/PyTorch/RAG).
- **Ignoring communication & trade-offs:** Interviews test *why* (TF-IDF vs. DistilBERT, BM25 vs. dense, precision vs. recall). Record a 2-minute walkthrough explaining design decisions for each milestone project.
- **Cloud & Postgres depth:** Many junior JDs expect basic cloud storage/IAM/serving (AWS/GCP/Azure) and Postgres/`pgvector` alongside SQLite. Treat those as high-ROI Month 5–6 stretch goals.
- **Free GPU & API surprises:** Keep CPU baselines ready alongside Kaggle/Colab free GPU tiers (Month 4) and local **Ollama** or free API tiers (Month 5).
- **Forgetting to back up progress (and git hygiene):** Your progress lives locally in `data/progress.json` (timestamps stored as UTC ISO-8601 and evaluated in your local timezone). Click **Export CSV** / **Export progress report** regularly to back it up, and run `git update-index --skip-worktree data/progress.json` if you don't want daily check-offs to dirty `git status`.
- **Role scope:** Intuition-first math fits Applied AI/ML & NLP Engineer roles—not PhD/Research Scientist or custom CUDA kernel roles.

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

Built-in exporters: `markdown`, `csv`, and `ics` (RFC 5545 Google/Apple/Outlook calendar via `IcsCalendarExporter`).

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
