"""Zero-dependency local web dashboard powered by PlannerEngine."""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
import threading
from datetime import date, datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from aiml_planner.applications import JobApplicationStore
from aiml_planner.core.engine import PlannerEngine
from aiml_planner.exporters.csv_exporter import CsvReportExporter
from aiml_planner.exporters.ics_exporter import IcsCalendarExporter
from aiml_planner.models import ProgressEntry, TaskCategory, TaskStatus
from aiml_planner.providers.json_provider import JsonRoadmapProvider
from aiml_planner.storage.json_storage import JsonStorageBackend

NON_ROADMAP_CONFIGS = {"tutors.json", "example_config.json"}
SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9_-]+")

MAX_REQUEST_BYTES = 1_048_576  # 1 MiB safety limit for POST bodies
MAX_NOTES_LENGTH = 4000
VALID_STATUSES = {s.value for s in TaskStatus}
CATEGORY_ORDER = [
    TaskCategory.CONCEPT.value,
    TaskCategory.PRACTICE.value,
    TaskCategory.PROJECT.value,
    TaskCategory.INTERVIEW.value,
    TaskCategory.REVIEW.value,
]

SECURITY_CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AI/ML 6-Month Study Planner</title>
<script>
  (function() {
    try {
      var saved = localStorage.getItem("aiml_planner_theme");
      if (saved === "dark" || saved === "light") {
        document.documentElement.setAttribute("data-theme", saved);
      }
    } catch (_) {}
  })();
</script>
<style>
  :root,
  [data-theme="light"] {
    color-scheme: light;
    --bg: #f8fafc;
    --bg-ambient-1: rgba(79, 70, 229, 0.055);
    --bg-ambient-2: rgba(37, 99, 235, 0.045);
    --surface: #ffffff;
    --surface-subtle: #f1f5f9;
    --surface-hover: #f8fafc;
    --header-bg: rgba(255, 255, 255, 0.88);
    --border: #e2e8f0;
    --border-strong: #cbd5e1;
    --text: #0f172a;
    --text-secondary: #475569;
    --text-muted: #64748b;
    --accent: #2563eb;
    --accent-indigo: #4f46e5;
    --accent-hover: #1d4ed8;
    --accent-soft: #eff6ff;
    --accent-soft-border: #bfdbfe;
    --accent-text: #1d4ed8;
    --green: #059669;
    --green-soft: #ecfdf5;
    --green-border: #a7f3d0;
    --green-text: #065f46;
    --amber: #d97706;
    --amber-soft: #fffbeb;
    --amber-border: #fde68a;
    --amber-text: #92400e;
    --red: #dc2626;
    --red-soft: #fef2f2;
    --red-border: #fecaca;
    --red-text: #991b1b;
    --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.04);
    --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
    --shadow-md: 0 10px 28px rgba(15, 23, 42, 0.08), 0 2px 6px rgba(15, 23, 42, 0.04);
    --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.28);

    --cat-concept-bg: #ecfdf5;
    --cat-concept-text: #065f46;
    --cat-concept-border: #a7f3d0;
    --cat-concept-fill: #059669;

    --cat-practice-bg: #eff6ff;
    --cat-practice-text: #1e40af;
    --cat-practice-border: #bfdbfe;
    --cat-practice-fill: #2563eb;

    --cat-project-bg: #f5f3ff;
    --cat-project-text: #5b21b6;
    --cat-project-border: #ddd6fe;
    --cat-project-fill: #7c3aed;

    --cat-interview-bg: #fffbeb;
    --cat-interview-text: #92400e;
    --cat-interview-border: #fde68a;
    --cat-interview-fill: #d97706;

    --cat-review-bg: #f1f5f9;
    --cat-review-text: #334155;
    --cat-review-border: #cbd5e1;
    --cat-review-fill: #64748b;

    --heat-0: #eef2f6;
    --heat-1: #dbeafe;
    --heat-2: #93c5fd;
    --heat-3: #2563eb;
    --heat-4: #047857;
    --heat-border: rgba(15, 23, 42, 0.08);
    --toast-bg: #0f172a;
    --toast-text: #f8fafc;
    --toast-muted: #cbd5e1;
    --toast-border: #334155;

    --vid-bg: #fef2f2;
    --vid-text: #b91c1c;
    --vid-border: #fecaca;
    --vid-solid: #b91c1c;
    --vid-solid-hover: #991b1b;

    --code-bg: #f1f5f9;
    --code-text: #0f172a;
    --code-border: #cbd5e1;
  }

  [data-theme="dark"] {
    color-scheme: dark;
    --bg: #0b1120;
    --bg-ambient-1: rgba(79, 70, 229, 0.14);
    --bg-ambient-2: rgba(37, 99, 235, 0.10);
    --surface: #111827;
    --surface-subtle: #1e293b;
    --surface-hover: #172033;
    --header-bg: rgba(11, 17, 32, 0.86);
    --border: #243045;
    --border-strong: #334155;
    --text: #f1f5f9;
    --text-secondary: #cbd5e1;
    --text-muted: #94a3b8;
    --accent: #60a5fa;
    --accent-indigo: #818cf8;
    --accent-hover: #3b82f6;
    --accent-soft: rgba(59, 130, 246, 0.16);
    --accent-soft-border: rgba(96, 165, 250, 0.35);
    --accent-text: #93c5fd;
    --green: #34d399;
    --green-soft: rgba(16, 185, 129, 0.14);
    --green-border: rgba(52, 211, 153, 0.35);
    --green-text: #6ee7b7;
    --amber: #fbbf24;
    --amber-soft: rgba(245, 158, 11, 0.14);
    --amber-border: rgba(251, 191, 36, 0.35);
    --amber-text: #fcd34d;
    --red: #f87171;
    --red-soft: rgba(239, 68, 68, 0.14);
    --red-border: rgba(248, 113, 113, 0.38);
    --red-text: #fca5a5;
    --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.25);
    --shadow-sm: 0 2px 6px rgba(0, 0, 0, 0.3);
    --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.45);
    --focus-ring: 0 0 0 3px rgba(96, 165, 250, 0.35);

    --cat-concept-bg: rgba(16, 185, 129, 0.14);
    --cat-concept-text: #6ee7b7;
    --cat-concept-border: rgba(52, 211, 153, 0.32);
    --cat-concept-fill: #34d399;

    --cat-practice-bg: rgba(59, 130, 246, 0.16);
    --cat-practice-text: #93c5fd;
    --cat-practice-border: rgba(96, 165, 250, 0.35);
    --cat-practice-fill: #60a5fa;

    --cat-project-bg: rgba(139, 92, 246, 0.16);
    --cat-project-text: #c4b5fd;
    --cat-project-border: rgba(167, 139, 250, 0.36);
    --cat-project-fill: #a78bfa;

    --cat-interview-bg: rgba(245, 158, 11, 0.14);
    --cat-interview-text: #fcd34d;
    --cat-interview-border: rgba(251, 191, 36, 0.35);
    --cat-interview-fill: #fbbf24;

    --cat-review-bg: rgba(148, 163, 184, 0.14);
    --cat-review-text: #cbd5e1;
    --cat-review-border: rgba(148, 163, 184, 0.32);
    --cat-review-fill: #94a3b8;

    --heat-0: #1e293b;
    --heat-1: #1e3a5f;
    --heat-2: #1e40af;
    --heat-3: #2563eb;
    --heat-4: #047857;
    --heat-border: rgba(255, 255, 255, 0.08);
    --toast-bg: #1e293b;
    --toast-text: #f8fafc;
    --toast-muted: #cbd5e1;
    --toast-border: #334155;

    --vid-bg: rgba(239, 68, 68, 0.16);
    --vid-text: #fca5a5;
    --vid-border: rgba(248, 113, 113, 0.36);
    --vid-solid: #b91c1c;
    --vid-solid-hover: #991b1b;

    --code-bg: #1e293b;
    --code-text: #e2e8f0;
    --code-border: #334155;
  }

  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background-color: var(--bg);
    background-image:
      radial-gradient(ellipse 80% 420px at 12% -80px, var(--bg-ambient-1), transparent 70%),
      radial-gradient(ellipse 70% 380px at 90% -60px, var(--bg-ambient-2), transparent 65%);
    background-repeat: no-repeat;
    color: var(--text);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    min-height: 100vh;
    overflow-x: clip;
  }

  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
  .num { font-variant-numeric: tabular-nums; }
  .hidden { display: none !important; }
  .sr-only {
    position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
    overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
  }

  /* Focus accessibility */
  :focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
  }

  /* Sticky Top Header */
  .site-header {
    position: sticky;
    top: 0;
    z-index: 40;
    background: var(--header-bg);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
  }
  .header-inner {
    max-width: 1200px;
    margin: 0 auto;
    padding: 12px 20px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
    min-width: 0;
    flex: 1 1 280px;
  }
  .brand-mark {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #2563eb, #4f46e5);
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
  }
  .brand-text { min-width: 0; }
  .brand-text h1 {
    margin: 0;
    font-size: 1.12rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .brand-text p {
    margin: 1px 0 0;
    font-size: 0.78rem;
    color: var(--text-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  /* Segmented Tabs */
  .tab-group {
    display: inline-flex;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 3px;
    gap: 2px;
  }
  .tab-btn {
    border: 0;
    background: transparent;
    color: var(--text-secondary);
    font-size: 0.84rem;
    font-weight: 600;
    padding: 6px 12px;
    border-radius: 7px;
    cursor: pointer;
    transition: background 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
    white-space: nowrap;
  }
  .tab-btn:hover { color: var(--text); }
  .tab-btn.active {
    background: var(--surface);
    color: var(--accent-text);
    box-shadow: var(--shadow-xs);
  }

  /* Buttons & Inputs */
  button, select, input, textarea {
    font: inherit;
    color: var(--text);
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    border-radius: 9px;
    padding: 7px 12px;
    font-size: 0.84rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    box-shadow: var(--shadow-xs);
    transition: background 0.15s ease, border-color 0.15s ease, transform 0.1s ease, color 0.15s ease;
  }
  .btn:hover:not(:disabled) {
    background: var(--surface-hover);
    border-color: var(--border-strong);
  }
  .btn:active:not(:disabled) { transform: translateY(1px); }
  .btn:disabled { opacity: 0.55; cursor: not-allowed; }
  .btn-primary {
    background: linear-gradient(135deg, #2563eb, #4f46e5);
    color: #ffffff;
    border-color: transparent;
    box-shadow: 0 2px 6px rgba(37, 99, 235, 0.24);
  }
  .btn-primary:hover:not(:disabled) {
    background: linear-gradient(135deg, #1d4ed8, #4338ca);
    border-color: transparent;
  }
  .btn-ghost {
    background: transparent;
    border-color: transparent;
    box-shadow: none;
    color: var(--text-secondary);
  }
  .btn-ghost:hover:not(:disabled) {
    background: var(--surface-subtle);
    border-color: transparent;
    color: var(--text);
  }
  .btn-sm { padding: 5px 9px; font-size: 0.78rem; border-radius: 7px; }
  .btn-icon { width: 34px; height: 34px; padding: 0; }

  .input, .select {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 7px 11px;
    font-size: 0.86rem;
    color: var(--text);
    box-shadow: var(--shadow-xs);
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .input:hover, .select:hover { border-color: var(--border-strong); }
  .input:focus, .select:focus { border-color: var(--accent); outline: none; box-shadow: var(--focus-ring); }
  .input-sm { padding: 4px 8px; font-size: 0.82rem; border-radius: 7px; }

  /* Main Container */
  .container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px 20px 80px;
  }

  /* Alert / Error & Export Banner */
  .banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding: 11px 15px;
    border-radius: 10px;
    font-size: 0.85rem;
    margin-bottom: 16px;
    border: 1px solid var(--border);
    background: var(--surface);
  }
  .banner-error {
    background: var(--red-soft);
    border-color: var(--red-border);
    color: var(--red-text);
  }
  .banner-success {
    background: var(--green-soft);
    border-color: var(--green-border);
    color: var(--green-text);
  }
  .banner-msg { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .banner-actions { display: flex; align-items: center; gap: 8px; }

  /* Surface Cards */
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: var(--shadow-sm);
  }

  /* KPI Grid */
  .stats-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 16px;
  }
  .stat-card {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 16px 18px;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .stat-card:hover { border-color: var(--border-strong); box-shadow: var(--shadow-sm); }
  .stat-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .stat-label {
    color: var(--text-muted);
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  .stat-icon {
    width: 28px; height: 28px;
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    background: var(--surface-subtle);
    color: var(--accent-text);
    flex-shrink: 0;
  }
  .stat-value {
    font-size: 1.7rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin-top: 8px;
    color: var(--text);
  }
  .stat-sub {
    color: var(--text-secondary);
    font-size: 0.8rem;
    margin-top: 6px;
  }
  .progress-track {
    width: 100%;
    height: 7px;
    background: var(--surface-subtle);
    border-radius: 999px;
    overflow: hidden;
    margin-top: 10px;
  }
  .progress-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #2563eb, #4f46e5);
    transition: width 0.3s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .progress-fill.done { background: var(--green); }

  /* Analytics Row: Donut + Category Bars + 24-Week Heatmap */
  .viz-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
    gap: 14px;
    margin-bottom: 20px;
  }
  .viz-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 14px;
    flex-wrap: wrap;
  }
  .viz-head h2 {
    margin: 0;
    font-size: 0.94rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: var(--text);
  }
  .viz-head span {
    font-size: 0.78rem;
    color: var(--text-muted);
  }

  .cat-layout {
    display: flex;
    align-items: center;
    gap: 20px;
  }
  .donut-wrap {
    position: relative;
    width: 118px;
    height: 118px;
    flex-shrink: 0;
  }
  .donut-wrap svg { width: 100%; height: 100%; transform: rotate(-90deg); display: block; }
  .donut-center {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    pointer-events: none;
  }
  .donut-pct { font-size: 1.15rem; font-weight: 800; letter-spacing: -0.02em; color: var(--text); }
  .donut-cap { font-size: 0.68rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.04em; }

  .cat-list { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 7px; }
  .cat-row {
    display: grid;
    grid-template-columns: 84px minmax(0, 1fr) 78px;
    align-items: center;
    gap: 10px;
    padding: 4px 6px;
    border-radius: 8px;
    border: 1px solid transparent;
    background: transparent;
    cursor: pointer;
    text-align: left;
    transition: background 0.15s ease, border-color 0.15s ease;
    width: 100%;
  }
  .cat-row:hover { background: var(--surface-subtle); }
  .cat-row.active { background: var(--accent-soft); border-color: var(--accent-soft-border); }
  .cat-name {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--text);
    text-transform: capitalize;
  }
  .cat-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .cat-bar {
    height: 7px;
    border-radius: 999px;
    background: var(--surface-subtle);
    overflow: hidden;
  }
  .cat-bar-fill { height: 100%; border-radius: 999px; transition: width 0.25s ease; }
  .cat-hrs {
    font-size: 0.76rem;
    color: var(--text-secondary);
    text-align: right;
    white-space: nowrap;
  }

  /* 24-Week Roadmap Heatmap */
  .heatmap-wrap { display: flex; flex-direction: column; gap: 7px; }
  .heatmap-row {
    display: grid;
    grid-template-columns: 44px repeat(4, minmax(0, 1fr));
    gap: 6px;
    align-items: center;
  }
  .heatmap-month-lbl {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--text-muted);
    white-space: nowrap;
  }
  .heat-cell {
    position: relative;
    height: 28px;
    border-radius: 7px;
    border: 1px solid var(--heat-border);
    background: var(--heat-0);
    color: var(--text-secondary);
    font-size: 0.72rem;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 8px;
    transition: transform 0.12s ease, border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .heat-cell:hover { transform: translateY(-1px); border-color: var(--accent); box-shadow: var(--shadow-xs); }
  .heat-cell.level-1 { background: var(--heat-1); color: #1e3a8a; }
  .heat-cell.level-2 { background: var(--heat-2); color: #1e3a8a; }
  .heat-cell.level-3 { background: var(--heat-3); color: #ffffff; }
  .heat-cell.level-4 { background: var(--heat-4); color: #ffffff; }
  [data-theme="dark"] .heat-cell.level-1 { color: #dbeafe; }
  [data-theme="dark"] .heat-cell.level-2 { color: #eff6ff; }
  .heat-cell.current { outline: 2px solid var(--accent-indigo); outline-offset: 1px; }
  .heat-legend {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 5px;
    margin-top: 6px;
    font-size: 0.72rem;
    color: var(--text-muted);
  }
  .heat-swatch {
    width: 11px; height: 11px; border-radius: 3px; border: 1px solid var(--heat-border);
  }

  /* Today's Panel */
  .today-panel {
    margin-bottom: 20px;
    border-left: 4px solid var(--accent-indigo);
    padding: 16px 20px;
  }
  .today-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 12px;
  }
  .today-title { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .today-title h2 { margin: 0; font-size: 1rem; font-weight: 700; color: var(--text); }
  .today-budget {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 0.8rem;
    color: var(--text-secondary);
  }

  /* Month Selector Grid */
  .section-label {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0 0 10px;
  }
  .month-grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 8px;
    margin-bottom: 16px;
  }
  .month-card {
    text-align: left;
    padding: 11px 12px;
    border-radius: 11px;
    background: var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-xs);
    cursor: pointer;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 4px;
    transition: border-color 0.15s ease, background 0.15s ease, transform 0.1s ease, box-shadow 0.15s ease;
    min-width: 0;
  }
  .month-card:hover { border-color: var(--border-strong); transform: translateY(-1px); }
  .month-card.selected {
    border-color: var(--accent);
    background: var(--accent-soft);
    box-shadow: 0 0 0 1px var(--accent);
  }
  .month-kicker {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 4px;
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--accent-text);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .month-name {
    font-size: 0.82rem;
    font-weight: 700;
    color: var(--text);
    line-height: 1.28;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .month-meta { font-size: 0.72rem; color: var(--text-muted); }
  .month-card .progress-track { height: 5px; margin-top: 4px; }

  /* Milestone Banner */
  .milestone-card {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 14px 18px;
    border-radius: 12px;
    background: linear-gradient(135deg, var(--accent-soft), var(--surface));
    border: 1px solid var(--accent-soft-border);
    margin-bottom: 16px;
  }
  .milestone-icon {
    width: 34px; height: 34px;
    border-radius: 9px;
    background: var(--surface);
    border: 1px solid var(--accent-soft-border);
    color: var(--accent-indigo);
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
  }
  .milestone-body { min-width: 0; flex: 1; }
  .milestone-title {
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--accent-text);
  }
  .milestone-project {
    font-size: 0.94rem;
    font-weight: 700;
    color: var(--text);
    margin-top: 2px;
  }
  .milestone-focus {
    font-size: 0.82rem;
    color: var(--text-secondary);
    margin-top: 2px;
  }

  /* Filter Toolbar */
  .toolbar {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 14px 16px;
    margin-bottom: 16px;
  }
  .toolbar-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .search-wrap {
    position: relative;
    flex: 1 1 260px;
    min-width: 200px;
  }
  .search-icon {
    position: absolute;
    left: 11px;
    top: 50%;
    transform: translateY(-50%);
    color: var(--text-muted);
    pointer-events: none;
    display: flex;
  }
  .search-input {
    width: 100%;
    padding: 8px 60px 8px 34px;
  }
  .search-clear {
    position: absolute;
    right: 6px;
    top: 50%;
    transform: translateY(-50%);
    border: 0;
    background: var(--surface-subtle);
    color: var(--text-secondary);
    border-radius: 6px;
    width: 22px; height: 22px;
    cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.85rem;
  }
  .search-clear:hover { background: var(--border); color: var(--text); }
  .search-kbd {
    position: absolute;
    right: 10px;
    top: 50%;
    transform: translateY(-50%);
    font-size: 0.7rem;
    font-weight: 700;
    color: var(--text-muted);
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 5px;
    padding: 1px 6px;
    pointer-events: none;
  }
  .pill-group {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }
  .pill-label {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--text-muted);
    margin-right: 2px;
  }
  .filter-pill {
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text-secondary);
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 0.77rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.14s ease, border-color 0.14s ease, color 0.14s ease;
    white-space: nowrap;
  }
  .filter-pill:hover { border-color: var(--border-strong); color: var(--text); background: var(--surface-hover); }
  .filter-pill.active {
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent-text);
  }
  .filter-summary {
    margin-left: auto;
    font-size: 0.78rem;
    color: var(--text-muted);
  }

  /* Week Cards */
  .week-card {
    margin-bottom: 14px;
    padding: 0;
    overflow: hidden;
    scroll-margin-top: 84px;
    transition: box-shadow 0.25s ease, border-color 0.25s ease;
  }
  .week-card.pulse {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.22);
  }
  .week-head-btn {
    width: 100%;
    text-align: left;
    border: 0;
    background: transparent;
    padding: 16px 20px;
    cursor: pointer;
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 14px;
    transition: background 0.14s ease;
  }
  .week-head-btn:hover { background: var(--surface-hover); }
  .week-head-left { min-width: 0; flex: 1; }
  .week-title-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .week-num-badge {
    font-size: 0.72rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    background: var(--accent-soft);
    color: var(--accent-text);
    border: 1px solid var(--accent-soft-border);
    white-space: nowrap;
  }
  .week-head-btn h3 {
    margin: 0;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: var(--text);
  }
  .week-goal {
    margin: 5px 0 0;
    font-size: 0.84rem;
    color: var(--text-secondary);
  }
  .week-head-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
  }
  .week-progress-mini {
    text-align: right;
    min-width: 88px;
  }
  .week-progress-mini span {
    display: block;
    font-size: 0.75rem;
    font-weight: 700;
    color: var(--text-secondary);
    white-space: nowrap;
  }
  .week-progress-mini .progress-track { height: 5px; margin-top: 4px; }
  .chevron {
    color: var(--text-muted);
    transition: transform 0.2s ease;
    display: flex;
    flex-shrink: 0;
  }
  .week-card.collapsed .chevron { transform: rotate(-90deg); }
  .week-body {
    padding: 0 20px 18px;
    border-top: 1px solid var(--border);
    padding-top: 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .week-card.collapsed .week-body { display: none; }

  /* Task Item */
  .task {
    display: flex;
    gap: 12px;
    align-items: flex-start;
    padding: 13px 14px;
    border-radius: 11px;
    background: var(--bg);
    border: 1px solid var(--border);
    transition: border-color 0.15s ease, background 0.15s ease, opacity 0.15s ease;
  }
  .task:hover { border-color: var(--border-strong); }
  .task.done {
    background: var(--green-soft);
    border-color: var(--green-border);
  }
  .task.skipped {
    background: var(--amber-soft);
    border-color: var(--amber-border);
    opacity: 0.85;
  }
  .task-check {
    width: 19px;
    height: 19px;
    margin-top: 2px;
    cursor: pointer;
    accent-color: var(--green);
    flex-shrink: 0;
    border-radius: 5px;
  }
  .task-body { flex: 1; min-width: 0; }
  .task-title-line {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
  }
  .task-title {
    font-weight: 650;
    font-size: 0.93rem;
    color: var(--text);
    line-height: 1.38;
  }
  .task.done .task-title {
    text-decoration: line-through;
    color: var(--text-secondary);
  }
  .badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 5px;
    margin-top: 6px;
  }
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.71rem;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--text-secondary);
    white-space: nowrap;
  }
  .badge.cat-concept {
    background: var(--cat-concept-bg);
    color: var(--cat-concept-text);
    border-color: var(--cat-concept-border);
  }
  .badge.cat-practice {
    background: var(--cat-practice-bg);
    color: var(--cat-practice-text);
    border-color: var(--cat-practice-border);
  }
  .badge.cat-project {
    background: var(--cat-project-bg);
    color: var(--cat-project-text);
    border-color: var(--cat-project-border);
  }
  .badge.cat-interview {
    background: var(--cat-interview-bg);
    color: var(--cat-interview-text);
    border-color: var(--cat-interview-border);
  }
  .badge.cat-review {
    background: var(--cat-review-bg);
    color: var(--cat-review-text);
    border-color: var(--cat-review-border);
  }
  .badge.status-done {
    background: var(--green-soft);
    color: var(--green-text);
    border-color: var(--green-border);
  }
  .badge.status-skipped {
    background: var(--amber-soft);
    color: var(--amber-text);
    border-color: var(--amber-border);
  }
  .task-detail {
    font-size: 0.82rem;
    color: var(--text-secondary);
    margin-top: 7px;
    line-height: 1.45;
  }
  .task-detail strong { color: var(--text); font-weight: 600; }

  /* Resource Links */
  .res-list {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
    align-items: center;
  }
  .res-label-head {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--text-muted);
    margin-right: 2px;
  }
  .res-link {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 7px;
    font-size: 0.76rem;
    font-weight: 550;
    color: var(--accent-text);
    background: var(--accent-soft);
    border: 1px solid var(--accent-soft-border);
    text-decoration: none;
    max-width: 100%;
    transition: background 0.14s ease, border-color 0.14s ease;
  }
  .res-link:hover {
    background: var(--surface);
    border-color: var(--accent);
    text-decoration: underline;
  }
  .res-link.res-video {
    color: var(--vid-text);
    background: var(--vid-bg);
    border-color: var(--vid-border);
  }
  .res-link.res-video:hover {
    background: var(--surface);
    border-color: var(--vid-text);
  }
  .res-link svg { flex-shrink: 0; }
  .inline-code {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.84em;
    padding: 1px 5px;
    border-radius: 5px;
    background: var(--code-bg);
    color: var(--code-text);
    border: 1px solid var(--code-border);
    word-break: break-word;
  }

  /* Header Shortcuts Popover */
  .header-right-tools {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    position: relative;
    flex-wrap: wrap;
  }
  .popover {
    position: absolute;
    top: calc(100% + 10px);
    right: 0;
    width: 280px;
    max-width: calc(100vw - 28px);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: var(--shadow-md);
    padding: 14px 16px;
    z-index: 80;
  }
  .popover h3 {
    margin: 0 0 10px;
    font-size: 0.84rem;
    font-weight: 700;
    color: var(--text);
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .shortcut-list {
    display: flex;
    flex-direction: column;
    gap: 7px;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .shortcut-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.8rem;
    color: var(--text-secondary);
    gap: 10px;
  }
  .kbd {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--text);
    background: var(--surface-subtle);
    border: 1px solid var(--border-strong);
    border-radius: 5px;
    padding: 2px 7px;
    white-space: nowrap;
  }

  /* Tutors & Docs Hub */
  .tutors-stats {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }
  .tutor-mini-stat {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 15px;
    box-shadow: var(--shadow-xs);
  }
  .tutor-mini-stat .num {
    font-size: 1.35rem;
    font-weight: 800;
    color: var(--text);
    letter-spacing: -0.02em;
    display: block;
    margin-top: 2px;
  }
  .tutor-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
    gap: 14px;
  }
  .tutor-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px;
    box-shadow: var(--shadow-sm);
    display: flex;
    flex-direction: column;
    gap: 10px;
    transition: border-color 0.15s ease, transform 0.12s ease, box-shadow 0.15s ease;
  }
  .tutor-card:hover {
    border-color: var(--border-strong);
    transform: translateY(-1px);
    box-shadow: var(--shadow-md);
  }
  .tutor-card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }
  .type-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 999px;
    border: 1px solid var(--border);
    white-space: nowrap;
  }
  .type-badge.video {
    background: var(--vid-bg);
    color: var(--vid-text);
    border-color: var(--vid-border);
  }
  .type-badge.website {
    background: var(--accent-soft);
    color: var(--accent-text);
    border-color: var(--accent-soft-border);
  }
  .type-badge.interactive {
    background: var(--green-soft);
    color: var(--green-text);
    border-color: var(--green-border);
  }
  .tutor-card h3 {
    margin: 0;
    font-size: 1.02rem;
    font-weight: 750;
    letter-spacing: -0.01em;
    color: var(--text);
  }
  .tutor-creator {
    font-size: 0.8rem;
    color: var(--text-muted);
    margin-top: 1px;
  }
  .tutor-best {
    font-size: 0.84rem;
    color: var(--text-secondary);
    line-height: 1.46;
    margin: 0;
  }
  .tutor-meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    align-items: center;
  }
  .month-jump-pill {
    font-size: 0.71rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    background: var(--surface-subtle);
    color: var(--text-secondary);
    border: 1px solid var(--border);
    cursor: pointer;
    transition: background 0.14s ease, border-color 0.14s ease, color 0.14s ease;
  }
  .month-jump-pill:hover {
    background: var(--accent-soft);
    border-color: var(--accent-soft-border);
    color: var(--accent-text);
  }
  .tutor-actions {
    margin-top: auto;
    padding-top: 8px;
    border-top: 1px solid var(--border);
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  .tutor-link-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 7px 12px;
    border-radius: 9px;
    font-size: 0.8rem;
    font-weight: 650;
    text-decoration: none;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    transition: background 0.14s ease, border-color 0.14s ease, filter 0.14s ease;
    white-space: nowrap;
  }
  .tutor-link-btn:hover { background: var(--surface-hover); border-color: var(--border-strong); }
  .tutor-link-btn.primary-video {
    background: var(--vid-solid);
    border-color: var(--vid-solid);
    color: #ffffff;
  }
  .tutor-link-btn.primary-video:hover { background: var(--vid-solid-hover); border-color: var(--vid-solid-hover); }
  .tutor-link-btn.primary-website {
    background: #2563eb;
    border-color: #2563eb;
    color: #ffffff;
  }
  .tutor-link-btn.primary-website:hover { background: #1d4ed8; border-color: #1d4ed8; }
  .tutor-link-btn.primary-interactive {
    background: #047857;
    border-color: #047857;
    color: #ffffff;
  }
  .tutor-link-btn.primary-interactive:hover { background: #065f46; border-color: #065f46; }

  /* Data & Profiles Modal */
  .modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 90;
    background: rgba(15, 23, 42, 0.48);
    backdrop-filter: blur(4px);
    -webkit-backdrop-filter: blur(4px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
  }
  .modal {
    width: 100%;
    max-width: 620px;
    max-height: calc(100vh - 32px);
    overflow-y: auto;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    box-shadow: var(--shadow-md);
    padding: 20px 22px;
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .modal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }
  .modal-head h2 {
    margin: 0;
    font-size: 1.08rem;
    font-weight: 750;
    color: var(--text);
  }
  .modal-section {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .modal-section h3 {
    margin: 0;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted);
  }
  .profile-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .profile-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 12px 14px;
    border-radius: 11px;
    border: 1px solid var(--border);
    background: var(--bg);
    flex-wrap: wrap;
  }
  .profile-row.active {
    background: var(--accent-soft);
    border-color: var(--accent);
  }
  .profile-info { min-width: 0; flex: 1 1 240px; }
  .profile-name {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .profile-meta {
    font-size: 0.78rem;
    color: var(--text-secondary);
    margin-top: 2px;
  }
  .data-action-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .file-input {
    font-size: 0.8rem;
    color: var(--text-secondary);
    max-width: 100%;
    flex: 1 1 210px;
    min-width: 0;
  }
  .modal-msg {
    font-size: 0.82rem;
    padding: 8px 11px;
    border-radius: 8px;
    border: 1px solid var(--border);
  }
  .modal-msg.ok {
    background: var(--green-soft);
    border-color: var(--green-border);
    color: var(--green-text);
  }
  .modal-msg.err {
    background: var(--red-soft);
    border-color: var(--red-border);
    color: var(--red-text);
  }
  .danger-zone {
    padding: 13px 14px;
    border-radius: 11px;
    background: var(--red-soft);
    border: 1px solid var(--red-border);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .danger-zone p {
    margin: 0;
    font-size: 0.82rem;
    color: var(--red-text);
  }
  .btn-danger {
    background: #b91c1c;
    color: #ffffff;
    border-color: #b91c1c;
  }
  .btn-danger:hover:not(:disabled) {
    background: #991b1b;
    border-color: #991b1b;
  }
  .res-link-text {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 280px;
  }
  .res-chip {
    display: inline-flex;
    align-items: center;
    padding: 3px 9px;
    border-radius: 7px;
    font-size: 0.76rem;
    color: var(--text-secondary);
    background: var(--surface);
    border: 1px solid var(--border);
    max-width: 100%;
    word-break: break-word;
  }

  /* Notes */
  .note-preview {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-top: 8px;
    padding: 4px 10px;
    border-radius: 8px;
    background: var(--surface);
    border: 1px dashed var(--border-strong);
    color: var(--text-secondary);
    font-size: 0.79rem;
    cursor: pointer;
    text-align: left;
    max-width: 100%;
    word-break: break-word;
  }
  .note-preview:hover { border-color: var(--accent); color: var(--text); }
  .note-editor {
    display: flex;
    gap: 8px;
    margin-top: 9px;
    flex-wrap: wrap;
    align-items: center;
  }
  .note-editor input { flex: 1 1 200px; min-width: 0; }
  .task-actions {
    display: flex;
    gap: 6px;
    flex-shrink: 0;
    align-items: center;
  }

  /* Schedule View */
  .schedule-controls {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    align-items: flex-end;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 3px;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--text-muted);
  }
  .schedule-meta-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 12px 0 14px;
  }
  .table-scroll {
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    border: 1px solid var(--border);
    border-radius: 11px;
    background: var(--surface);
  }
  table.schedule-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
    min-width: 640px;
  }
  table.schedule-table th,
  table.schedule-table td {
    text-align: left;
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    vertical-align: middle;
  }
  table.schedule-table thead th {
    background: var(--surface-subtle);
    color: var(--text-secondary);
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    white-space: nowrap;
  }
  table.schedule-table tbody tr:last-child td { border-bottom: 0; }
  table.schedule-table tbody tr:hover { background: var(--surface-hover); }
  table.schedule-table .col-nowrap { white-space: nowrap; }
  table.schedule-table .col-task { min-width: 240px; }

  /* Empty State */
  .empty-state {
    text-align: center;
    padding: 36px 20px;
    color: var(--text-muted);
  }
  .empty-state h3 { margin: 8px 0 4px; color: var(--text); font-size: 1rem; }
  .empty-state p { margin: 0 0 14px; font-size: 0.86rem; }

  /* Toast Stack */
  .toast-wrap {
    position: fixed;
    right: 18px;
    bottom: 18px;
    z-index: 60;
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-width: min(390px, calc(100vw - 36px));
    pointer-events: none;
  }
  .toast {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    background: var(--toast-bg);
    color: var(--toast-text);
    border: 1px solid var(--toast-border);
    padding: 10px 14px;
    border-radius: 10px;
    font-size: 0.84rem;
    font-weight: 500;
    box-shadow: var(--shadow-md);
    pointer-events: auto;
    animation: toastIn 0.18s ease-out;
  }
  .toast.error {
    background: var(--red-soft);
    color: var(--red-text);
    border-color: var(--red-border);
  }
  .toast-btn {
    border: 1px solid rgba(255, 255, 255, 0.24);
    background: rgba(255, 255, 255, 0.12);
    color: #ffffff;
    font-size: 0.78rem;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 7px;
    cursor: pointer;
    white-space: nowrap;
  }
  .toast-btn:hover { background: rgba(255, 255, 255, 0.22); }
  .toast.error .toast-btn {
    border-color: var(--red-border);
    background: var(--surface);
    color: var(--red-text);
  }
  @keyframes toastIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
  }

  /* Responsive Breakpoints */
  @media (max-width: 1060px) {
    .month-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  }
  @media (max-width: 900px) {
    .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .tutors-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .viz-grid { grid-template-columns: 1fr; }
  }
  @media (max-width: 735px) {
    .header-inner { padding: 12px 14px; }
    .container { padding: 14px 14px 72px; }
    .month-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .task { flex-wrap: wrap; }
    .task-actions { width: 100%; justify-content: flex-end; margin-top: 2px; }
    .cat-layout { flex-direction: column; align-items: stretch; }
    .donut-wrap { margin: 0 auto; }
    .filter-summary { margin-left: 0; width: 100%; }
    .week-head-btn { flex-direction: column; align-items: stretch; }
    .week-head-right { justify-content: space-between; }
    .week-progress-mini { text-align: left; }
    .header-actions { width: 100%; justify-content: space-between; }
    .popover { right: auto; left: 0; }
  }
  @media (max-width: 440px) {
    .stats-grid { grid-template-columns: 1fr; }
    .tutors-stats { grid-template-columns: 1fr 1fr; gap: 8px; }
    .tutor-grid { grid-template-columns: 1fr; }
    .month-grid { grid-template-columns: 1fr 1fr; gap: 6px; }
    .brand-text h1 { font-size: 1rem; }
    .cat-row { grid-template-columns: 76px minmax(0, 1fr) 74px; gap: 6px; }
    .heatmap-row { grid-template-columns: 30px repeat(4, minmax(0, 1fr)); gap: 4px; }
    .heatmap-month-lbl { font-size: 0.68rem; }
    .heat-cell { padding: 0 5px; font-size: 0.68rem; height: 26px; }
    .tab-group { width: 100%; justify-content: space-between; }
    .tab-btn { flex: 1 1 0; text-align: center; padding: 6px 6px; font-size: 0.74rem; }
    .header-right-tools { width: 100%; justify-content: flex-end; }
    .res-link-text { max-width: 210px; }
    .schedule-controls .btn-primary { width: 100%; }
  }
</style>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <div class="brand">
      <div class="brand-mark" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 2L2 7l10 5 10-5-10-5z"/>
          <path d="M2 17l10 5 10-5"/>
          <path d="M2 12l10 5 10-5"/>
        </svg>
      </div>
      <div class="brand-text">
        <h1 id="plan-title">AI/ML 6-Month Study Planner</h1>
        <p id="plan-subtitle">Loading your roadmap…</p>
      </div>
    </div>

    <nav class="header-actions" aria-label="Dashboard controls">
      <div class="tab-group" role="tablist" aria-label="Views">
        <button id="tab-roadmap" class="tab-btn active" role="tab" aria-selected="true" aria-controls="view-roadmap" data-view="roadmap">Roadmap</button>
        <button id="tab-schedule" class="tab-btn" role="tab" aria-selected="false" aria-controls="view-schedule" data-view="schedule">6-Month Schedule</button>
        <button id="tab-tutors" class="tab-btn" role="tab" aria-selected="false" aria-controls="view-tutors" data-view="tutors">Tutors &amp; Docs</button>
        <button id="tab-jobs" class="tab-btn" role="tab" aria-selected="false" aria-controls="view-jobs" data-view="jobs">Jobs</button>
      </div>
      <div class="header-right-tools">
        <button id="data-btn" class="btn btn-icon" type="button" aria-label="Profiles and data backup" aria-haspopup="dialog" aria-controls="data-modal" title="Profiles, backup, restore &amp; reset (d)">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
        </button>
        <button id="shortcuts-btn" class="btn btn-icon" type="button" aria-label="Keyboard shortcuts" aria-expanded="false" aria-controls="shortcuts-popover" title="Keyboard shortcuts (?)">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
        </button>
        <div id="shortcuts-popover" class="popover hidden" role="dialog" aria-label="Keyboard shortcuts">
          <h3><span>Keyboard Shortcuts</span><button id="shortcuts-close" class="btn btn-sm btn-ghost" type="button" aria-label="Close shortcuts">&times;</button></h3>
          <ul class="shortcut-list">
            <li class="shortcut-item"><span>Focus search</span><span class="kbd">/</span></li>
            <li class="shortcut-item"><span>Roadmap view</span><span class="kbd">1</span></li>
            <li class="shortcut-item"><span>Schedule view</span><span class="kbd">2</span></li>
            <li class="shortcut-item"><span>Tutors &amp; Docs</span><span class="kbd">3</span></li>
            <li class="shortcut-item"><span>Job Tracker</span><span class="kbd">4</span></li>
            <li class="shortcut-item"><span>Profiles &amp; Data</span><span class="kbd">d</span></li>
            <li class="shortcut-item"><span>Toggle light / dark</span><span class="kbd">t</span></li>
            <li class="shortcut-item"><span>Save inline note</span><span class="kbd">Enter</span></li>
            <li class="shortcut-item"><span>Close / cancel</span><span class="kbd">Esc</span></li>
          </ul>
        </div>
        <button id="theme-toggle" class="btn btn-icon" type="button" aria-label="Switch to dark theme" aria-pressed="false" title="Toggle light / dark theme (t)">
          <svg id="theme-icon-sun" class="hidden" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
          <svg id="theme-icon-moon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        </button>
        <button id="export-csv-btn" class="btn" type="button" title="Export progress as CSV">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
          <span id="export-csv-label">Export CSV</span>
        </button>
        <button id="export-btn" class="btn btn-primary" type="button">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          <span id="export-btn-label">Export MD</span>
        </button>
      </div>
    </nav>
  </div>
</header>

<main class="container">
  <div id="error-banner" class="banner banner-error hidden" role="alert">
    <div class="banner-msg">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
      <span id="error-banner-text"></span>
    </div>
    <div class="banner-actions">
      <button class="btn btn-sm" type="button" id="error-retry-btn">Retry</button>
      <button class="btn btn-sm btn-ghost" type="button" id="error-dismiss-btn" aria-label="Dismiss error">Dismiss</button>
    </div>
  </div>

  <div id="export-banner" class="banner banner-success hidden" role="status" aria-live="polite">
    <div class="banner-msg">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
      <span id="export-banner-text"></span>
    </div>
    <div class="banner-actions">
      <button class="btn btn-sm" type="button" id="export-copy-btn">Copy path</button>
      <button class="btn btn-sm btn-ghost" type="button" id="export-dismiss-btn" aria-label="Dismiss export status">Dismiss</button>
    </div>
  </div>

  <section class="stats-grid" id="stats-grid" aria-label="Progress summary"></section>

  <section class="viz-grid" id="viz-grid" aria-label="Visual analytics">
    <div class="card">
      <div class="viz-head">
        <h2>Category Breakdown</h2>
        <span id="cat-viz-sub">Click a category to filter</span>
      </div>
      <div class="cat-layout">
        <div class="donut-wrap" id="donut-wrap" aria-label="Hours completed donut chart"></div>
        <div class="cat-list" id="cat-breakdown-list"></div>
      </div>
    </div>

    <div class="card">
      <div class="viz-head">
        <h2 id="heatmap-heading">24-Week Roadmap Heatmap</h2>
        <span id="heatmap-sub">Click any week to jump</span>
      </div>
      <div class="heatmap-wrap" id="heatmap-grid"></div>
      <div class="heat-legend" aria-hidden="true">
        <span>0%</span>
        <span class="heat-swatch" style="background:var(--heat-0)"></span>
        <span class="heat-swatch" style="background:var(--heat-1)"></span>
        <span class="heat-swatch" style="background:var(--heat-2)"></span>
        <span class="heat-swatch" style="background:var(--heat-3)"></span>
        <span class="heat-swatch" style="background:var(--heat-4)"></span>
        <span>100%</span>
      </div>
    </div>
  </section>

  <section id="view-roadmap" role="tabpanel" aria-labelledby="tab-roadmap">
    <div class="card today-panel">
      <div class="today-header">
        <div class="today-title">
          <h2>Today's Recommended Plan</h2>
          <span class="badge" id="today-sub">Loading…</span>
        </div>
        <div class="today-budget">
          <label for="daily-hours">Daily budget:</label>
          <input id="daily-hours" class="input input-sm num" type="number" min="0.5" max="12" step="0.5" value="2" style="width:72px" />
          <label for="study-days">Days/wk:</label>
          <input id="study-days" class="input input-sm num" type="number" min="1" max="7" step="1" value="6" style="width:58px" />
        </div>
      </div>
      <div id="today-list"></div>
    </div>

    <h2 class="section-label">Months &amp; Milestones</h2>
    <div class="month-grid" id="month-grid" role="group" aria-label="Select month"></div>
    <div id="milestone-banner"></div>

    <div class="card toolbar">
      <div class="toolbar-row">
        <div class="search-wrap">
          <span class="search-icon" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          </span>
          <input id="search-input" class="input search-input" type="search" placeholder="Search tasks, tags, deliverables, or resources…" aria-label="Search roadmap tasks" />
          <span class="search-kbd" id="search-kbd">/</span>
          <button id="search-clear" class="search-clear hidden" type="button" aria-label="Clear search">&times;</button>
        </div>
        <select id="week-jump" class="select" aria-label="Jump to week">
          <option value="">Jump to week…</option>
        </select>
        <button id="expand-all-btn" class="btn btn-sm" type="button">Expand all</button>
        <button id="collapse-all-btn" class="btn btn-sm" type="button">Collapse all</button>
      </div>
      <div class="toolbar-row">
        <div class="pill-group" id="status-pills" role="group" aria-label="Filter by status">
          <span class="pill-label">Status:</span>
          <button class="filter-pill active" type="button" data-status="all" aria-pressed="true">All</button>
          <button class="filter-pill" type="button" data-status="todo" aria-pressed="false">To Do</button>
          <button class="filter-pill" type="button" data-status="done" aria-pressed="false">Done</button>
          <button class="filter-pill" type="button" data-status="skipped" aria-pressed="false">Skipped</button>
        </div>
        <div class="pill-group" id="category-pills" role="group" aria-label="Filter by category">
          <span class="pill-label">Category:</span>
          <button class="filter-pill active" type="button" data-category="all" aria-pressed="true">All</button>
          <button class="filter-pill" type="button" data-category="concept" aria-pressed="false">Concept</button>
          <button class="filter-pill" type="button" data-category="practice" aria-pressed="false">Practice</button>
          <button class="filter-pill" type="button" data-category="project" aria-pressed="false">Project</button>
          <button class="filter-pill" type="button" data-category="interview" aria-pressed="false">Interview</button>
          <button class="filter-pill" type="button" data-category="review" aria-pressed="false">Review</button>
        </div>
        <span class="filter-summary" id="filter-summary"></span>
      </div>
    </div>

    <div id="weeks-container"></div>
  </section>

  <section id="view-schedule" class="hidden" role="tabpanel" aria-labelledby="tab-schedule">
    <div class="card">
      <div class="today-header" style="margin-bottom:8px;">
        <div>
          <h2 id="schedule-heading" style="margin:0;font-size:1.05rem;">Dated 6-Month Study Schedule</h2>
          <p class="stat-sub" style="margin:3px 0 0;" id="schedule-summary">Plan every remaining task onto real calendar dates.</p>
        </div>
        <div class="schedule-controls">
          <label class="field">Start date
            <input id="sched-start" class="input input-sm num" type="date" />
          </label>
          <label class="field">Hours/day
            <input id="sched-hours" class="input input-sm num" type="number" min="0.5" max="12" step="0.5" value="2" style="width:78px" />
          </label>
          <label class="field">Days/week
            <input id="sched-days" class="input input-sm num" type="number" min="1" max="7" value="6" style="width:72px" />
          </label>
          <label class="field">Start time
            <input id="sched-time" class="input input-sm num" type="time" value="19:00" style="width:106px" />
          </label>
          <button id="sched-generate-btn" class="btn btn-primary btn-sm" type="button" style="height:31px">Generate</button>
          <button id="sched-rebalance-btn" class="btn btn-sm" type="button" style="height:31px" title="Missed a few days? Shift all remaining tasks to start today.">Rebalance from today</button>
          <a id="sched-ics-link" class="btn btn-sm" href="/api/calendar.ics" download style="height:31px;text-decoration:none;">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
            Export .ics (Google Calendar)
          </a>
        </div>
      </div>

      <p class="stat-sub" style="margin:0 0 10px;">Tip: Click <strong>Export .ics (Google Calendar)</strong>, then open Google Calendar → <em>Settings → Import &amp; Export → Import</em>.</p>

      <div class="schedule-meta-pills" id="schedule-pills"></div>

      <div class="table-scroll">
        <table class="schedule-table">
          <thead>
            <tr>
              <th class="col-nowrap">Date</th>
              <th class="col-nowrap">Hours</th>
              <th class="col-nowrap">Task ID</th>
              <th class="col-nowrap">Week</th>
              <th class="col-nowrap">Category</th>
              <th class="col-task">Task</th>
            </tr>
          </thead>
          <tbody id="schedule-body">
            <tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:24px;">Click Generate to build your schedule.</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <section id="view-tutors" class="hidden" role="tabpanel" aria-labelledby="tab-tutors">
    <div class="card" style="margin-bottom:16px;border-left:4px solid var(--accent-indigo);">
      <div class="today-header" style="margin-bottom:4px;">
        <div>
          <h2 style="margin:0;font-size:1.08rem;">Curated Tutors &amp; Official Docs Hub</h2>
          <p class="stat-sub" style="margin:3px 0 0;" id="tutors-desc">Free YouTube tutors, structured playlists, official documentation, and interactive practice mapped to Months 1–6.</p>
        </div>
      </div>
    </div>

    <div class="tutors-stats" id="tutors-stats"></div>

    <div class="card toolbar">
      <div class="toolbar-row">
        <div class="search-wrap">
          <span class="search-icon" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          </span>
          <input id="tutor-search-input" class="input search-input" type="search" placeholder="Search tutors, creators, topics (e.g. Karpathy, PyTorch, SQL, RAG)…" aria-label="Search tutors and docs" style="padding-right:34px" />
          <button id="tutor-search-clear" class="search-clear hidden" type="button" aria-label="Clear tutor search">&times;</button>
        </div>
        <span class="filter-summary" id="tutor-filter-summary"></span>
      </div>
      <div class="toolbar-row">
        <div class="pill-group" id="tutor-type-pills" role="group" aria-label="Filter by resource type">
          <span class="pill-label">Type:</span>
          <button class="filter-pill active" type="button" data-tutor-type="all" aria-pressed="true">All</button>
          <button class="filter-pill" type="button" data-tutor-type="video" aria-pressed="false">Video Tutors</button>
          <button class="filter-pill" type="button" data-tutor-type="website" aria-pressed="false">Websites &amp; Docs</button>
          <button class="filter-pill" type="button" data-tutor-type="interactive" aria-pressed="false">Interactive Practice</button>
        </div>
        <div class="pill-group" id="tutor-month-pills" role="group" aria-label="Filter by month">
          <span class="pill-label">Month:</span>
          <button class="filter-pill active" type="button" data-tutor-month="0" aria-pressed="true">All</button>
          <button class="filter-pill" type="button" data-tutor-month="1" aria-pressed="false">M1</button>
          <button class="filter-pill" type="button" data-tutor-month="2" aria-pressed="false">M2</button>
          <button class="filter-pill" type="button" data-tutor-month="3" aria-pressed="false">M3</button>
          <button class="filter-pill" type="button" data-tutor-month="4" aria-pressed="false">M4</button>
          <button class="filter-pill" type="button" data-tutor-month="5" aria-pressed="false">M5</button>
          <button class="filter-pill" type="button" data-tutor-month="6" aria-pressed="false">M6</button>
        </div>
      </div>
    </div>

    <div id="tutors-grid" class="tutor-grid"></div>
  </section>

  <section id="view-jobs" class="hidden" role="tabpanel" aria-labelledby="tab-jobs">
    <div class="card" style="margin-bottom:16px;border-left:4px solid var(--green);">
      <div class="today-header" style="margin-bottom:4px;">
        <div>
          <h2 style="margin:0;font-size:1.08rem;">Job Application Tracker</h2>
          <p class="stat-sub" style="margin:3px 0 0;">Track targeted AI/ML, NLP, and GenAI applications, follow-ups, and interviews in one place (saved locally in <code>data/applications.json</code>).</p>
        </div>
      </div>
    </div>

    <div class="tutors-stats" id="jobs-stats"></div>

    <div class="card" style="margin-bottom:16px;padding:16px 18px;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;">
        <h3 id="job-form-heading" style="margin:0;font-size:0.96rem;">Add Application</h3>
        <button id="job-cancel-edit" class="btn btn-sm btn-ghost hidden" type="button">Cancel edit</button>
      </div>
      <form id="job-form" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px;align-items:end;">
        <input type="hidden" id="job-edit-id" value="" />
        <label class="field">Company *
          <input id="job-company" class="input input-sm" type="text" maxlength="200" required placeholder="e.g. Acme AI" />
        </label>
        <label class="field">Role *
          <input id="job-role" class="input input-sm" type="text" maxlength="200" required placeholder="e.g. Junior ML Engineer" />
        </label>
        <label class="field">Status
          <select id="job-status" class="input input-sm">
            <option value="saved">Saved</option>
            <option value="applied" selected>Applied</option>
            <option value="screen">Screen</option>
            <option value="interview">Interview</option>
            <option value="offer">Offer</option>
            <option value="rejected">Rejected</option>
          </select>
        </label>
        <label class="field">Applied Date
          <input id="job-applied" class="input input-sm num" type="date" />
        </label>
        <label class="field">Follow-up Date
          <input id="job-followup" class="input input-sm num" type="date" />
        </label>
        <label class="field">Job Link (URL)
          <input id="job-url" class="input input-sm" type="url" maxlength="1000" placeholder="https://..." />
        </label>
        <label class="field" style="grid-column:1 / -1;">Notes / Referral / Resume Version
          <input id="job-notes" class="input input-sm" type="text" maxlength="2000" placeholder="e.g. Referred by friend; tailored RAG capstone resume v2" />
        </label>
        <div style="grid-column:1 / -1;display:flex;gap:8px;justify-content:flex-end;">
          <button id="job-submit-btn" class="btn btn-primary btn-sm" type="submit">Add Application</button>
        </div>
      </form>
    </div>

    <div class="card toolbar">
      <div class="toolbar-row">
        <div class="search-wrap">
          <span class="search-icon" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          </span>
          <input id="job-search-input" class="input search-input" type="search" placeholder="Search company, role, or notes..." aria-label="Search job applications" />
        </div>
        <div class="pill-group" id="job-status-pills" role="group" aria-label="Filter applications by status">
          <button class="filter-pill active" type="button" data-job-status="all">All</button>
          <button class="filter-pill" type="button" data-job-status="saved">Saved</button>
          <button class="filter-pill" type="button" data-job-status="applied">Applied</button>
          <button class="filter-pill" type="button" data-job-status="screen">Screen</button>
          <button class="filter-pill" type="button" data-job-status="interview">Interview</button>
          <button class="filter-pill" type="button" data-job-status="offer">Offer</button>
          <button class="filter-pill" type="button" data-job-status="rejected">Rejected</button>
        </div>
      </div>
    </div>

    <div class="card" style="padding:0;overflow:hidden;">
      <div class="table-scroll">
        <table class="schedule-table">
          <thead>
            <tr>
              <th class="col-nowrap">Company</th>
              <th>Role</th>
              <th class="col-nowrap">Status</th>
              <th class="col-nowrap">Applied</th>
              <th class="col-nowrap">Follow-up</th>
              <th>Notes &amp; Link</th>
              <th class="col-nowrap">Actions</th>
            </tr>
          </thead>
          <tbody id="jobs-body">
            <tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:24px;">No applications tracked yet. Add your first target role above!</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</main>

<div id="data-modal" class="modal-backdrop hidden" role="dialog" aria-modal="true" aria-labelledby="data-modal-title">
  <div class="modal">
    <div class="modal-head">
      <h2 id="data-modal-title">Profiles &amp; Data Management</h2>
      <button id="data-modal-close" class="btn btn-sm btn-ghost" type="button" aria-label="Close modal">&times;</button>
    </div>

    <div id="data-modal-msg" class="modal-msg hidden" role="status" aria-live="polite"></div>

    <section class="modal-section">
      <h3>Roadmap Profiles</h3>
      <div id="profile-list" class="profile-list">
        <span class="stat-sub">Loading profiles…</span>
      </div>
    </section>

    <section class="modal-section">
      <h3>Backup &amp; Restore Progress</h3>
      <div class="data-action-row">
        <a id="backup-download-link" class="btn btn-primary btn-sm" href="/api/backup" download>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          <span>Download Backup JSON</span>
        </a>
        <span class="stat-sub" style="margin:0;">Saves current profile's tasks &amp; notes.</span>
      </div>
      <div class="data-action-row">
        <label for="restore-file-input" class="sr-only">Choose backup JSON file</label>
        <input id="restore-file-input" class="file-input" type="file" accept=".json,application/json" />
        <button id="restore-btn" class="btn btn-sm" type="button">Restore JSON</button>
      </div>
    </section>

    <section class="modal-section">
      <h3>Reset Progress</h3>
      <div class="danger-zone">
        <p id="reset-desc">Clears saved progress only for the currently active profile. Other profiles remain untouched.</p>
        <div id="reset-step-1" class="data-action-row">
          <button id="reset-open-confirm" class="btn btn-sm" type="button" style="color:var(--red-text);border-color:var(--red-border);">Reset active profile…</button>
        </div>
        <div id="reset-step-2" class="data-action-row hidden">
          <span style="font-size:0.8rem;font-weight:700;color:var(--red-text);">Are you sure? This cannot be undone.</span>
          <button id="reset-confirm-btn" class="btn btn-sm btn-danger" type="button">Yes, reset progress</button>
          <button id="reset-cancel-btn" class="btn btn-sm" type="button">Cancel</button>
        </div>
      </div>
    </section>
  </div>
</div>

<div class="toast-wrap" id="toast-wrap" aria-live="polite" aria-atomic="false"></div>

<script>
  "use strict";

  const CAT_COLORS = {
    concept: "var(--cat-concept-fill)",
    practice: "var(--cat-practice-fill)",
    project: "var(--cat-project-fill)",
    interview: "var(--cat-interview-fill)",
    review: "var(--cat-review-fill)",
  };

  let STATE = null;
  let TUTORS = null;
  let PROFILES = null;
  let selectedMonth = 1;
  let statusFilter = "all";
  let categoryFilter = "all";
  let tutorTypeFilter = "all";
  let tutorMonthFilter = 0;
  let collapsedWeeks = new Set();
  let openNoteEditors = new Set();
  let lastExportPath = "";
  let currentView = "roadmap";
  let initializedMonth = false;

  // ---------- Safe Utilities ----------
  function fmtHours(n) {
    const rounded = Math.round((Number(n) || 0) * 10) / 10;
    return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
  }

  function escapeHtml(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));
  }

  function formatInlineText(s) {
    // Strictly escape HTML FIRST so backtick formatting carries zero XSS risk.
    const escaped = escapeHtml(s);
    return escaped.replace(/`([^`\n]+)`/g, '<code class="inline-code">$1</code>');
  }

  function safeHttpUrl(raw) {
    try {
      const parsed = new URL(raw);
      if (parsed.protocol === "https:" || parsed.protocol === "http:") {
        return parsed.href;
      }
    } catch (_) {}
    return null;
  }

  const EXT_ICON = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>';
  const PLAY_ICON = '<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><polygon points="6 4 20 12 6 20 6 4"/></svg>';
  const GLOBE_ICON = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>';
  const CODE_ICON = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>';

  function isVideoResource(href, label) {
    try {
      const host = new URL(href).hostname.toLowerCase();
      if (host.includes("youtube.com") || host.includes("youtu.be") || host.includes("vimeo.com")) {
        return true;
      }
    } catch (_) {}
    return /^(video|playlist|watch)\s*:/i.test(String(label || "").trim());
  }

  function buildResourceLinkHtml(href, label) {
    const isVid = isVideoResource(href, label);
    const cls = isVid ? "res-link res-video" : "res-link";
    const leadIcon = isVid ? PLAY_ICON : GLOBE_ICON;
    return `<a class="${cls}" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(href)}">${leadIcon}<span class="res-link-text">${escapeHtml(label)}</span>${EXT_ICON}</a>`;
  }

  function trimTrailingPunct(url) {
    let out = url;
    while (/[.,;:!?]$/.test(out)) {
      out = out.slice(0, -1);
    }
    while (out.endsWith(")")) {
      const opens = (out.match(/\(/g) || []).length;
      const closes = (out.match(/\)/g) || []).length;
      if (closes > opens) out = out.slice(0, -1);
      else break;
    }
    return out;
  }

  function renderResourceHtml(raw) {
    const str = String(raw ?? "").trim();
    if (!str) return "";

    // Pattern 1: "Label (https://...)"
    const parenMatch = str.match(/^(.+?)\s*\((https?:\/\/[^\s<>]+)\)\s*$/);
    if (parenMatch) {
      const label = parenMatch[1].trim();
      const href = safeHttpUrl(trimTrailingPunct(parenMatch[2].trim()));
      if (href) {
        return buildResourceLinkHtml(href, label);
      }
    }

    // Pattern 2: inline URL(s) anywhere inside text
    const urlRe = /https?:\/\/[^\s<>"]+/g;
    if (urlRe.test(str)) {
      urlRe.lastIndex = 0;
      let match;
      let idx = 0;
      let html = "";
      let foundValid = false;
      while ((match = urlRe.exec(str)) !== null) {
        const prefix = str.slice(idx, match.index);
        if (prefix) html += escapeHtml(prefix);
        const rawCandidate = match[0];
        const cleaned = trimTrailingPunct(rawCandidate);
        const trailing = rawCandidate.slice(cleaned.length);
        const href = safeHttpUrl(cleaned);
        if (href) {
          foundValid = true;
          let shortLabel = cleaned.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");
          if (shortLabel.length > 42) shortLabel = shortLabel.slice(0, 39) + "…";
          html += buildResourceLinkHtml(href, shortLabel);
        } else {
          html += escapeHtml(rawCandidate);
        }
        if (trailing) html += escapeHtml(trailing);
        idx = match.index + rawCandidate.length;
      }
      const rest = str.slice(idx);
      if (rest) html += escapeHtml(rest);
      if (foundValid) return html;
    }

    return `<span class="res-chip">${escapeHtml(str)}</span>`;
  }

  function formatRelativeTime(iso) {
    if (!iso) return "No completions yet";
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return String(iso);
    const diffSec = Math.floor((Date.now() - dt.getTime()) / 1000);
    if (diffSec < 60) return "Just now";
    if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
    if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
    const diffDays = Math.floor(diffSec / 86400);
    if (diffDays === 1) return "Yesterday";
    if (diffDays < 30) return `${diffDays}d ago`;
    return dt.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  }

  function formatShortDate(d) {
    return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  }

  function computeProjectedFinish(remainingHours, dailyHours, daysPerWeek) {
    if (remainingHours <= 0) return { label: "Complete!", sub: "All study hours finished" };
    const dh = Math.max(0.5, Number(dailyHours) || 2);
    const dpw = Math.min(7, Math.max(1, Math.round(Number(daysPerWeek) || 6)));
    const studyDays = Math.ceil(remainingHours / dh);
    const fullWeeks = Math.floor((studyDays - 1) / dpw);
    const remDays = (studyDays - 1) % dpw;
    const calendarDays = fullWeeks * 7 + remDays;
    const target = new Date();
    target.setHours(0, 0, 0, 0);
    target.setDate(target.getDate() + calendarDays);
    return {
      label: formatShortDate(target),
      sub: `${studyDays} study days · ${dh.toFixed(1)}h × ${dpw}d/wk`,
    };
  }

  function findTaskById(taskId) {
    if (!STATE) return null;
    for (const m of STATE.plan.months) {
      for (const w of m.weeks) {
        for (const t of w.tasks) {
          if (t.id === taskId) return t;
        }
      }
    }
    return null;
  }

  // ---------- Theme ----------
  function applyTheme(theme) {
    const resolved = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", resolved);
    const btn = document.getElementById("theme-toggle");
    const sun = document.getElementById("theme-icon-sun");
    const moon = document.getElementById("theme-icon-moon");
    const isDark = resolved === "dark";
    btn.setAttribute("aria-pressed", String(isDark));
    btn.setAttribute("aria-label", isDark ? "Switch to light theme" : "Switch to dark theme");
    sun.classList.toggle("hidden", !isDark);
    moon.classList.toggle("hidden", isDark);
    try { localStorage.setItem("aiml_planner_theme", resolved); } catch (_) {}
  }

  // ---------- Error Banner & Toast ----------
  function showErrorBanner(msg) {
    const banner = document.getElementById("error-banner");
    document.getElementById("error-banner-text").textContent = msg;
    banner.classList.remove("hidden");
  }

  function hideErrorBanner() {
    document.getElementById("error-banner").classList.add("hidden");
  }

  function showToast(msg, opts = {}) {
    const wrap = document.getElementById("toast-wrap");
    const toast = document.createElement("div");
    toast.className = "toast" + (opts.error ? " error" : "");
    toast.setAttribute("role", opts.error ? "alert" : "status");

    const text = document.createElement("span");
    text.textContent = msg;
    toast.appendChild(text);

    if (opts.actionLabel && typeof opts.onAction === "function") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "toast-btn";
      btn.textContent = opts.actionLabel;
      btn.addEventListener("click", () => {
        toast.remove();
        opts.onAction();
      });
      toast.appendChild(btn);
    }

    wrap.appendChild(toast);
    while (wrap.children.length > 3) {
      wrap.removeChild(wrap.firstChild);
    }
    const timeout = opts.duration ?? (opts.actionLabel ? 6000 : 3200);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.2s ease";
      setTimeout(() => toast.remove(), 220);
    }, timeout);
  }

  // ---------- API Helper ----------
  async function apiFetch(url, options = {}) {
    let res;
    try {
      res = await fetch(url, options);
    } catch (err) {
      throw new Error("Could not reach the local planner server. Is it still running?");
    }
    let data = null;
    const ct = (res.headers.get("Content-Type") || "").toLowerCase();
    if (ct.includes("application/json")) {
      try { data = await res.json(); } catch (_) { data = null; }
    }
    if (!res.ok) {
      const detail = (data && data.error) ? data.error : `Request failed (HTTP ${res.status})`;
      throw new Error(detail);
    }
    return data;
  }

  // ---------- Data Loading ----------
  function getDailyHours() {
    const raw = parseFloat(document.getElementById("daily-hours").value);
    return Number.isFinite(raw) && raw >= 0.5 ? Math.min(12, raw) : 2;
  }

  function getStudyDays() {
    const raw = parseInt(document.getElementById("study-days").value, 10);
    return Number.isFinite(raw) && raw >= 1 ? Math.min(7, raw) : 6;
  }

  async function refreshAll() {
    const hours = getDailyHours();
    try {
      STATE = await apiFetch(`/api/state?hours=${encodeURIComponent(hours)}`);
      hideErrorBanner();
    } catch (err) {
      showErrorBanner(err.message);
      showToast(err.message, { error: true });
      return;
    }

    if (!initializedMonth && STATE.summary && STATE.summary.current_week) {
      selectedMonth = Math.min(STATE.plan.duration_months, Math.ceil(STATE.summary.current_week / 4));
      initializedMonth = true;
    }
    if (selectedMonth > STATE.plan.duration_months) {
      selectedMonth = 1;
    }

    document.title = STATE.plan.name;
    document.getElementById("plan-title").textContent = STATE.plan.name;
    document.getElementById("plan-subtitle").textContent =
      `Target: ${STATE.plan.target_role} · ${STATE.plan.duration_months} months · ${STATE.summary.total_hours.toFixed(1)} hrs`;
    const tabSched = document.getElementById("tab-schedule");
    if (tabSched) tabSched.textContent = `${STATE.plan.duration_months}-Month Schedule`;
    const schedHeading = document.getElementById("schedule-heading");
    if (schedHeading) schedHeading.textContent = `Dated ${STATE.plan.duration_months}-Month Study Schedule`;
    const resetDesc = document.getElementById("reset-desc");
    if (resetDesc) {
      resetDesc.textContent = `Clears saved progress only for "${STATE.plan.name}". Other roadmap profiles remain untouched.`;
    }

    renderStats();
    renderCategoryViz();
    renderHeatmap();
    renderToday(hours);
    renderMonthGrid();
    renderMilestoneBanner();
    populateWeekJump();
    renderRoadmap();
  }

  // ---------- Rendering ----------
  function renderStats() {
    const s = STATE.summary;
    const hours = getDailyHours();
    const days = getStudyDays();
    const finish = computeProjectedFinish(s.remaining_hours, hours, days);
    const curMonth = Math.min(STATE.plan.duration_months, Math.ceil(s.current_week / 4));
    const vel = STATE.velocity || null;
    const paceLabels = {
      ahead: { text: "Ahead of pace", color: "var(--green-text)" },
      on_track: { text: "On track", color: "var(--accent-text)" },
      behind: { text: "Behind pace", color: "var(--amber-text)" },
      complete: { text: "Complete", color: "var(--green-text)" },
      starting: { text: "Log tasks for actual ETA", color: "var(--text-muted)" },
    };
    const paceInfo = vel ? (paceLabels[vel.pace_status] || paceLabels.starting) : null;
    const paceLine = vel
      ? (vel.pace_finish_date
        ? `Actual: ${vel.actual_hours_per_week.toFixed(1)}h/wk · ETA ${vel.pace_finish_date} (${paceInfo.text})`
        : `${paceInfo.text} (target ${vel.planned_hours_per_week.toFixed(1)}h/wk)`)
      : `Focus: Week ${s.current_week} · Month ${curMonth}`;
    const streak = Number(s.streak_days || 0);
    const lastUpdated = formatRelativeTime(s.last_updated);

    document.getElementById("stats-grid").innerHTML = `
      <div class="card stat-card">
        <div>
          <div class="stat-top">
            <span class="stat-label">Overall Progress</span>
            <span class="stat-icon" aria-hidden="true">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
            </span>
          </div>
          <div class="stat-value num">${s.completion_pct.toFixed(1)}%</div>
          <div class="stat-sub num">${s.completed_tasks} done · ${s.pending_tasks} pending · ${s.skipped_tasks} skipped</div>
        </div>
        <div class="progress-track" role="progressbar" aria-valuenow="${s.completion_pct}" aria-valuemin="0" aria-valuemax="100" aria-label="Overall roadmap completion">
          <div class="progress-fill ${s.completion_pct >= 100 ? "done" : ""}" style="width:${Math.min(100, s.completion_pct)}%"></div>
        </div>
      </div>

      <div class="card stat-card">
        <div>
          <div class="stat-top">
            <span class="stat-label">Study Hours</span>
            <span class="stat-icon" aria-hidden="true" style="color:var(--green-text);background:var(--green-soft)">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            </span>
          </div>
          <div class="stat-value num">${s.completed_hours.toFixed(1)}<span style="font-size:1rem;font-weight:600;color:var(--text-muted)"> / ${s.total_hours.toFixed(1)}h</span></div>
          <div class="stat-sub num">${s.remaining_hours.toFixed(1)}h remaining across ${s.pending_tasks} tasks</div>
        </div>
        <div class="progress-track">
          <div class="progress-fill done" style="width:${s.total_hours > 0 ? Math.min(100, (s.completed_hours / s.total_hours) * 100) : 0}%"></div>
        </div>
      </div>

      <div class="card stat-card">
        <div>
          <div class="stat-top">
            <span class="stat-label">Projected Finish</span>
            <span class="stat-icon" aria-hidden="true" style="color:var(--cat-project-text);background:var(--cat-project-bg)">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
            </span>
          </div>
          <div class="stat-value num" style="font-size:1.42rem;">${escapeHtml(finish.label)}</div>
          <div class="stat-sub num">${escapeHtml(finish.sub)}</div>
        </div>
        <div class="stat-sub" style="margin-top:10px;font-weight:600;color:${paceInfo ? paceInfo.color : "var(--accent-text)"}">${escapeHtml(paceLine)}</div>
      </div>

      <div class="card stat-card">
        <div>
          <div class="stat-top">
            <span class="stat-label">Streak &amp; Activity</span>
            <span class="stat-icon" aria-hidden="true" style="color:var(--amber-text);background:var(--amber-soft)">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg>
            </span>
          </div>
          <div class="stat-value num">${streak} <span style="font-size:1rem;font-weight:600;color:var(--text-muted)">${streak === 1 ? "day" : "days"}</span></div>
          <div class="stat-sub">Last updated: ${escapeHtml(lastUpdated)}</div>
        </div>
        <div class="stat-sub" style="margin-top:10px;">${streak > 0 ? "Keep your momentum going!" : "Complete a task today to start a streak."}</div>
      </div>
    `;
  }

  function renderCategoryViz() {
    const cats = STATE.summary.category_breakdown || [];
    const totalHours = cats.reduce((acc, c) => acc + c.hours_total, 0) || 1;
    const totalDone = cats.reduce((acc, c) => acc + c.hours_done, 0);
    const pctDone = Math.round((totalDone / totalHours) * 1000) / 10;

    // SVG donut showing total hours by category (subtle track) + completed hours per category
    const r = 46;
    const circ = 2 * Math.PI * r;
    let offset = 0;
    const trackSegs = [];
    const doneSegs = [];
    for (const c of cats) {
      const segLen = (c.hours_total / totalHours) * circ;
      const doneLen = (c.hours_done / totalHours) * circ;
      const color = CAT_COLORS[c.category] || "var(--accent)";
      trackSegs.push(
        `<circle cx="60" cy="60" r="${r}" fill="none" stroke="${color}" stroke-opacity="0.18" stroke-width="14" stroke-dasharray="${Math.max(0, segLen - 2).toFixed(2)} ${(circ - Math.max(0, segLen - 2)).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" />`
      );
      if (doneLen > 0) {
        doneSegs.push(
          `<circle cx="60" cy="60" r="${r}" fill="none" stroke="${color}" stroke-width="14" stroke-dasharray="${Math.max(1.5, doneLen).toFixed(2)} ${(circ - Math.max(1.5, doneLen)).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" />`
        );
      }
      offset += segLen;
    }

    document.getElementById("donut-wrap").innerHTML = `
      <svg viewBox="0 0 120 120" role="img" aria-label="Completed hours: ${totalDone.toFixed(1)} of ${totalHours.toFixed(1)} hours">
        ${trackSegs.join("")}
        ${doneSegs.join("")}
      </svg>
      <div class="donut-center">
        <span class="donut-pct num">${pctDone.toFixed(0)}%</span>
        <span class="donut-cap">Hours</span>
      </div>
    `;

    document.getElementById("cat-breakdown-list").innerHTML = cats.map((c) => {
      const pct = c.hours_total > 0 ? Math.min(100, (c.hours_done / c.hours_total) * 100) : 0;
      const color = CAT_COLORS[c.category] || "var(--accent)";
      const active = categoryFilter === c.category;
      return `
        <button class="cat-row ${active ? "active" : ""}" type="button" data-cat-filter="${escapeHtml(c.category)}" aria-pressed="${active}" title="Filter by ${escapeHtml(c.category)} (${c.completed_tasks}/${c.total_tasks} tasks)">
          <span class="cat-name"><span class="cat-dot" style="background:${color}"></span>${escapeHtml(c.category)}</span>
          <span class="cat-bar"><span class="cat-bar-fill" style="width:${pct.toFixed(1)}%;background:${color};display:block"></span></span>
          <span class="cat-hrs num">${fmtHours(c.hours_done)}/${fmtHours(c.hours_total)}h</span>
        </button>
      `;
    }).join("");
  }

  function renderHeatmap() {
    const weeks = STATE.summary.week_breakdown || [];
    const curWeek = STATE.summary.current_week;
    const byMonth = new Map();
    for (const w of weeks) {
      if (!byMonth.has(w.month)) byMonth.set(w.month, []);
      byMonth.get(w.month).push(w);
    }

    const doneWeeks = weeks.filter((w) => w.completion_pct >= 100).length;
    const heatHeading = document.getElementById("heatmap-heading");
    if (heatHeading) heatHeading.textContent = `${weeks.length}-Week Roadmap Heatmap`;
    document.getElementById("heatmap-sub").textContent = `${doneWeeks}/${weeks.length} weeks complete · click to jump`;

    const rows = [];
    for (const [monthNum, mWeeks] of byMonth.entries()) {
      const cells = mWeeks.map((w) => {
        let lvl = 0;
        if (w.completion_pct >= 100) lvl = 4;
        else if (w.completion_pct >= 67) lvl = 3;
        else if (w.completion_pct >= 34) lvl = 2;
        else if (w.completion_pct > 0) lvl = 1;
        const isCurrent = w.week === curWeek && w.completion_pct < 100;
        const title = `Week ${w.week}: ${w.title} — ${w.completed_tasks}/${w.total_tasks} done (${w.hours_done.toFixed(1)}/${w.hours_total.toFixed(1)}h, ${w.completion_pct.toFixed(0)}%)`;
        return `
          <button class="heat-cell level-${lvl} ${isCurrent ? "current" : ""}" type="button"
            data-jump-month="${w.month}" data-jump-week="${w.week}"
            title="${escapeHtml(title)}" aria-label="${escapeHtml(title)}">
            <span class="mono">W${String(w.week).padStart(2, "0")}</span>
            <span class="num">${w.completed_tasks}/${w.total_tasks}</span>
          </button>
        `;
      }).join("");
      rows.push(`<div class="heatmap-row"><span class="heatmap-month-lbl">M${monthNum}</span>${cells}</div>`);
    }
    document.getElementById("heatmap-grid").innerHTML = rows.join("");
  }

  function renderToday(hours) {
    const list = document.getElementById("today-list");
    const sub = document.getElementById("today-sub");
    if (!STATE.today.length) {
      sub.textContent = "All tasks complete!";
      sub.className = "badge status-done";
      list.innerHTML = `<div class="stat-sub">Every task in your ${STATE.plan.duration_months}-month roadmap is complete. Huge milestone!</div>`;
      return;
    }
    const total = STATE.today.reduce((a, t) => a + t.hours, 0);
    sub.textContent = `${total.toFixed(1)}h queued · ${hours.toFixed(1)}h budget`;
    sub.className = "badge";
    list.innerHTML = `<div style="display:flex;flex-direction:column;gap:8px;">${STATE.today.map((t) => taskHtml(t, true)).join("")}</div>`;
  }

  function renderMonthGrid() {
    const s = STATE.summary;
    const allCard = `
      <button class="month-card ${selectedMonth === 0 ? "selected" : ""}" type="button" data-select-month="0" aria-pressed="${selectedMonth === 0}">
        <div>
          <span class="month-kicker"><span>Overview</span><span class="num">${s.completion_pct.toFixed(0)}%</span></span>
          <div class="month-name">All ${STATE.plan.duration_months} Months</div>
        </div>
        <div>
          <div class="month-meta num">${s.completed_tasks}/${s.total_tasks} · ${s.completed_hours.toFixed(0)}/${s.total_hours.toFixed(0)}h</div>
          <div class="progress-track"><div class="progress-fill ${s.completion_pct >= 100 ? "done" : ""}" style="width:${Math.min(100, s.completion_pct)}%"></div></div>
        </div>
      </button>
    `;
    const cards = s.month_breakdown.map((m) => `
      <button class="month-card ${selectedMonth === m.month ? "selected" : ""}" type="button" data-select-month="${m.month}" aria-pressed="${selectedMonth === m.month}">
        <div>
          <span class="month-kicker"><span>Month ${m.month}</span><span class="num">${m.completion_pct.toFixed(0)}%</span></span>
          <div class="month-name">${escapeHtml(m.title)}</div>
        </div>
        <div>
          <div class="month-meta num">${m.completed_tasks}/${m.total_tasks} · ${m.hours_done.toFixed(0)}/${m.hours_total.toFixed(0)}h</div>
          <div class="progress-track"><div class="progress-fill ${m.completion_pct >= 100 ? "done" : ""}" style="width:${Math.min(100, m.completion_pct)}%"></div></div>
        </div>
      </button>
    `).join("");
    document.getElementById("month-grid").innerHTML = allCard + cards;
  }

  function renderMilestoneBanner() {
    const el = document.getElementById("milestone-banner");
    if (selectedMonth === 0) {
      el.innerHTML = "";
      return;
    }
    const month = STATE.plan.months.find((m) => m.month === selectedMonth);
    if (!month || !month.milestone_project) {
      el.innerHTML = "";
      return;
    }
    el.innerHTML = `
      <div class="milestone-card">
        <div class="milestone-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>
        </div>
        <div class="milestone-body">
          <div class="milestone-title">Month ${month.month} Milestone Project</div>
          <div class="milestone-project">${escapeHtml(month.milestone_project)}</div>
          ${month.focus ? `<div class="milestone-focus">${escapeHtml(month.focus)}</div>` : ""}
        </div>
      </div>
    `;
  }

  function populateWeekJump() {
    const sel = document.getElementById("week-jump");
    const prev = sel.value;
    const opts = ['<option value="">Jump to week…</option>'];
    for (const m of STATE.plan.months) {
      for (const w of m.weeks) {
        opts.push(`<option value="${w.week}">W${String(w.week).padStart(2, "0")} · M${m.month}: ${escapeHtml(w.title)}</option>`);
      }
    }
    sel.innerHTML = opts.join("");
    sel.value = prev;
  }

  function taskHtml(t, compact = false) {
    const st = t.status || "todo";
    const editorKey = `${compact ? "today" : "road"}-${t.id}`;
    const isEditing = openNoteEditors.has(editorKey);
    const resourcesHtml = (!compact && t.resources && t.resources.length)
      ? `<div class="res-list"><span class="res-label-head">Resources:</span>${t.resources.map(renderResourceHtml).join("")}</div>`
      : "";
    const notePreview = (!compact && t.notes && !isEditing)
      ? `<button type="button" class="note-preview" data-toggle-note="${escapeHtml(editorKey)}" data-task-id="${escapeHtml(t.id)}" title="Click to edit note">
           <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
           <span>${formatInlineText(t.notes)}</span>
         </button>`
      : "";
    const noteEditor = (!compact && isEditing)
      ? `<div class="note-editor">
           <input class="input input-sm" id="note-input-${escapeHtml(editorKey)}" type="text"
             data-note-input="${escapeHtml(t.id)}" data-editor-key="${escapeHtml(editorKey)}"
             placeholder="Add study note, reflection, or GitHub URL… (Enter to save)"
             value="${escapeHtml(t.notes || "")}" maxlength="4000" aria-label="Note for ${escapeHtml(t.id)}" />
           <button type="button" class="btn btn-sm btn-primary" data-save-note="${escapeHtml(t.id)}" data-editor-key="${escapeHtml(editorKey)}">Save</button>
           <button type="button" class="btn btn-sm btn-ghost" data-cancel-note="${escapeHtml(editorKey)}">Cancel</button>
         </div>`
      : "";

    return `
      <div class="task ${escapeHtml(st)}">
        <input class="task-check" type="checkbox" ${st === "done" ? "checked" : ""}
          data-check-task="${escapeHtml(t.id)}"
          aria-label="Mark ${escapeHtml(t.id)} ${escapeHtml(t.title)} as ${st === "done" ? "to do" : "done"}" />
        <div class="task-body">
          <div class="task-title-line">
            <div class="task-title">${escapeHtml(t.title)}</div>
          </div>
          <div class="badges">
            <span class="badge mono">${escapeHtml(t.id)}</span>
            <span class="badge">Week ${t.week}</span>
            <span class="badge cat-${escapeHtml(t.category)}">${escapeHtml(t.category)}</span>
            <span class="badge num">${Number(t.hours).toFixed(1)}h</span>
            ${st === "done" ? '<span class="badge status-done">Done</span>' : ""}
            ${st === "skipped" ? '<span class="badge status-skipped">Skipped</span>' : ""}
            ${!compact && t.updated_at ? `<span class="badge" title="${escapeHtml(t.updated_at)}">${escapeHtml(formatRelativeTime(t.updated_at))}</span>` : ""}
          </div>
          ${t.deliverable ? `<div class="task-detail"><strong>Deliverable:</strong> ${formatInlineText(t.deliverable)}</div>` : ""}
          ${resourcesHtml}
          ${notePreview}
          ${noteEditor}
        </div>
        <div class="task-actions">
          ${!compact ? `<button type="button" class="btn btn-sm btn-ghost" data-toggle-note="${escapeHtml(editorKey)}" data-task-id="${escapeHtml(t.id)}" title="${t.notes ? "Edit note" : "Add note"}">${t.notes ? "Edit note" : "+ Note"}</button>` : ""}
          ${st === "skipped"
            ? `<button type="button" class="btn btn-sm" data-set-status="todo" data-task-id="${escapeHtml(t.id)}">Undo skip</button>`
            : `<button type="button" class="btn btn-sm" data-set-status="skipped" data-task-id="${escapeHtml(t.id)}">Skip</button>`}
        </div>
      </div>
    `;
  }

  function renderRoadmap() {
    if (!STATE) return;
    const qInput = document.getElementById("search-input");
    const q = qInput.value.trim().toLowerCase();
    document.getElementById("search-clear").classList.toggle("hidden", !q);
    document.getElementById("search-kbd").classList.toggle("hidden", !!q);

    const container = document.getElementById("weeks-container");
    const blocks = [];
    let matchedTasks = 0;

    for (const month of STATE.plan.months) {
      if (selectedMonth !== 0 && month.month !== selectedMonth) continue;
      for (const week of month.weeks) {
        const tasks = week.tasks.filter((t) => {
          if (statusFilter !== "all" && t.status !== statusFilter) return false;
          if (categoryFilter !== "all" && t.category !== categoryFilter) return false;
          if (!q) return true;
          const hay = [t.id, t.title, t.deliverable, t.category, t.notes || "", ...(t.tags || []), ...(t.resources || [])]
            .join(" ").toLowerCase();
          return hay.includes(q);
        });
        if (!tasks.length) continue;
        matchedTasks += tasks.length;

        const wTotalHrs = week.tasks.reduce((a, t) => a + t.hours, 0);
        const wDoneHrs = week.tasks.filter((t) => t.status === "done").reduce((a, t) => a + t.hours, 0);
        const wDoneCount = week.tasks.filter((t) => t.status === "done").length;
        const wPct = wTotalHrs > 0 ? Math.min(100, (wDoneHrs / wTotalHrs) * 100) : 0;
        const isCollapsed = collapsedWeeks.has(week.week) && !q;

        blocks.push(`
          <article class="card week-card ${isCollapsed ? "collapsed" : ""}" id="week-card-${week.week}">
            <button type="button" class="week-head-btn" data-toggle-week="${week.week}" aria-expanded="${!isCollapsed}">
              <div class="week-head-left">
                <div class="week-title-row">
                  <span class="week-num-badge mono">W${String(week.week).padStart(2, "0")} · M${month.month}</span>
                  <h3>${escapeHtml(week.title)}</h3>
                </div>
                <p class="week-goal">${formatInlineText(week.goal)}</p>
              </div>
              <div class="week-head-right">
                <div class="week-progress-mini">
                  <span class="num">${wDoneCount}/${week.tasks.length} · ${wDoneHrs.toFixed(1)}/${wTotalHrs.toFixed(1)}h</span>
                  <div class="progress-track"><div class="progress-fill ${wPct >= 100 ? "done" : ""}" style="width:${wPct.toFixed(1)}%"></div></div>
                </div>
                <span class="chevron" aria-hidden="true">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="6 9 12 15 18 9"/></svg>
                </span>
              </div>
            </button>
            <div class="week-body">
              ${tasks.map((t) => taskHtml(t, false)).join("")}
            </div>
          </article>
        `);
      }
    }

    const summaryEl = document.getElementById("filter-summary");
    summaryEl.textContent = `${matchedTasks} task${matchedTasks === 1 ? "" : "s"} shown`;

    if (blocks.length) {
      container.innerHTML = blocks.join("");
    } else {
      container.innerHTML = `
        <div class="card empty-state">
          <h3>No matching tasks</h3>
          <p>Try clearing your search or adjusting the status, category, or month filters.</p>
          <button type="button" class="btn btn-sm" id="reset-filters-btn">Reset filters</button>
        </div>
      `;
      const resetBtn = document.getElementById("reset-filters-btn");
      if (resetBtn) {
        resetBtn.addEventListener("click", () => {
          document.getElementById("search-input").value = "";
          setStatusFilter("all");
          setCategoryFilter("all");
          selectedMonth = 0;
          renderMonthGrid();
          renderMilestoneBanner();
          renderRoadmap();
        });
      }
    }
  }

  // ---------- Filters & Navigation ----------
  function setStatusFilter(val) {
    statusFilter = val;
    document.querySelectorAll("#status-pills .filter-pill").forEach((b) => {
      const active = b.dataset.status === val;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    renderRoadmap();
  }

  function setCategoryFilter(val) {
    categoryFilter = val;
    document.querySelectorAll("#category-pills .filter-pill").forEach((b) => {
      const active = b.dataset.category === val;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    renderCategoryViz();
    renderRoadmap();
  }

  function jumpToWeek(weekNum, monthNum) {
    const w = Number(weekNum);
    if (!w) return;
    const m = monthNum ? Number(monthNum) : Math.ceil(w / 4);
    if (selectedMonth !== 0 && selectedMonth !== m) {
      selectedMonth = m;
    }
    collapsedWeeks.delete(w);
    if (currentView !== "roadmap") switchView("roadmap");
    renderMonthGrid();
    renderMilestoneBanner();
    renderRoadmap();
    requestAnimationFrame(() => {
      const el = document.getElementById(`week-card-${w}`);
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "start" });
        el.classList.add("pulse");
        setTimeout(() => el.classList.remove("pulse"), 1400);
      }
    });
  }

  let JOBS = null;
  let jobStatusFilter = "all";
  let confirmDeleteJobId = null;

  function switchView(view) {
    currentView = view;
    const isRoadmap = view === "roadmap";
    const isSchedule = view === "schedule";
    const isTutors = view === "tutors";
    const isJobs = view === "jobs";
    document.getElementById("view-roadmap").classList.toggle("hidden", !isRoadmap);
    document.getElementById("view-schedule").classList.toggle("hidden", !isSchedule);
    document.getElementById("view-tutors").classList.toggle("hidden", !isTutors);
    document.getElementById("view-jobs").classList.toggle("hidden", !isJobs);
    const tabs = [
      ["tab-roadmap", isRoadmap],
      ["tab-schedule", isSchedule],
      ["tab-tutors", isTutors],
      ["tab-jobs", isJobs],
    ];
    for (const [id, active] of tabs) {
      const el = document.getElementById(id);
      if (!el) continue;
      el.classList.toggle("active", active);
      el.setAttribute("aria-selected", String(active));
    }
    if (isSchedule) loadSchedule();
    if (isTutors && !TUTORS) loadTutors();
    if (isJobs) loadJobs();
  }

  async function loadJobs() {
    try {
      JOBS = await apiFetch("/api/applications");
      hideErrorBanner();
      renderJobs();
    } catch (err) {
      showErrorBanner(`Job tracker error: ${err.message}`);
    }
  }

  function renderJobs() {
    if (!JOBS) return;
    const counts = (JOBS.summary && JOBS.summary.counts) || {};
    const stats = document.getElementById("jobs-stats");
    stats.innerHTML = `
      <div class="tutor-mini-stat"><span class="stat-label">Total Tracked</span><span class="num">${JOBS.summary.total}</span></div>
      <div class="tutor-mini-stat"><span class="stat-label">Applied</span><span class="num">${counts.applied || 0}</span></div>
      <div class="tutor-mini-stat"><span class="stat-label">Screens / Interviews</span><span class="num">${(counts.screen || 0) + (counts.interview || 0)}</span></div>
      <div class="tutor-mini-stat"><span class="stat-label">Offers</span><span class="num" style="color:var(--green-text)">${counts.offer || 0}</span></div>
    `;
    const q = (document.getElementById("job-search-input").value || "").trim().toLowerCase();
    const todayStr = new Date().toISOString().slice(0, 10);
    const rows = (JOBS.applications || []).filter((a) => {
      if (jobStatusFilter !== "all" && a.status !== jobStatusFilter) return false;
      if (!q) return true;
      return `${a.company} ${a.role} ${a.notes}`.toLowerCase().includes(q);
    });
    const tbody = document.getElementById("jobs-body");
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:24px;">No matching applications. Add a target role above!</td></tr>`;
      return;
    }
    const statusOpts = ["saved", "applied", "screen", "interview", "offer", "rejected"];
    tbody.innerHTML = rows.map((a) => {
      const dueBadge = a.follow_up_date && a.status !== "rejected" && a.status !== "offer" && a.follow_up_date <= todayStr
        ? ` <span class="badge" style="color:var(--amber-text);background:var(--amber-soft);border-color:var(--amber-border)">Due</span>`
        : "";
      const cleanUrl = a.jd_url ? safeHttpUrl(a.jd_url) : "";
      const linkHtml = cleanUrl
        ? `<a href="${escapeHtml(cleanUrl)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-text);font-weight:600;text-decoration:none;">Job Post ↗</a>`
        : "";
      const actionHtml = confirmDeleteJobId === a.id
        ? `<button class="btn btn-sm" style="background:var(--red-bg);color:#fff;border-color:var(--red-bg)" type="button" data-job-delete-confirm="${escapeHtml(a.id)}">Confirm</button>
           <button class="btn btn-sm btn-ghost" type="button" data-job-delete-cancel="1">Cancel</button>`
        : `<button class="btn btn-sm btn-ghost" type="button" data-job-edit="${escapeHtml(a.id)}">Edit</button>
           <button class="btn btn-sm btn-ghost" type="button" data-job-delete="${escapeHtml(a.id)}">Delete</button>`;
      return `
        <tr>
          <td class="col-nowrap"><strong>${escapeHtml(a.company)}</strong></td>
          <td>${escapeHtml(a.role)}</td>
          <td class="col-nowrap">
            <select class="input input-sm" aria-label="Status for ${escapeHtml(a.company)}" data-job-status-select="${escapeHtml(a.id)}">
              ${statusOpts.map((st) => `<option value="${st}" ${a.status === st ? "selected" : ""}>${st.charAt(0).toUpperCase() + st.slice(1)}</option>`).join("")}
            </select>
          </td>
          <td class="col-nowrap mono">${escapeHtml(a.applied_date || "—")}</td>
          <td class="col-nowrap mono">${escapeHtml(a.follow_up_date || "—")}${dueBadge}</td>
          <td style="min-width:180px;">${linkHtml}${linkHtml && a.notes ? " · " : ""}${formatInlineText(a.notes || "")}</td>
          <td class="col-nowrap" style="display:flex;gap:4px;">${actionHtml}</td>
        </tr>
      `;
    }).join("");
  }

  function resetJobForm() {
    document.getElementById("job-form").reset();
    document.getElementById("job-edit-id").value = "";
    document.getElementById("job-status").value = "applied";
    document.getElementById("job-form-heading").textContent = "Add Application";
    document.getElementById("job-submit-btn").textContent = "Add Application";
    document.getElementById("job-cancel-edit").classList.add("hidden");
  }

  async function submitJobForm(e) {
    e.preventDefault();
    const editId = document.getElementById("job-edit-id").value;
    const payload = {
      company: document.getElementById("job-company").value.trim(),
      role: document.getElementById("job-role").value.trim(),
      status: document.getElementById("job-status").value,
      applied_date: document.getElementById("job-applied").value,
      follow_up_date: document.getElementById("job-followup").value,
      jd_url: document.getElementById("job-url").value.trim(),
      notes: document.getElementById("job-notes").value.trim(),
    };
    try {
      if (editId) {
        await apiFetch("/api/applications/update", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: editId, ...payload }),
        });
        showToast("Updated application");
      } else {
        await apiFetch("/api/applications", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        showToast(`Added ${payload.company}`);
      }
      resetJobForm();
      await loadJobs();
    } catch (err) {
      showErrorBanner(`Could not save application: ${err.message}`);
    }
  }

  // ---------- Tutors & Docs Hub ----------
  async function loadTutors() {
    const grid = document.getElementById("tutors-grid");
    grid.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><p>Loading curated tutors &amp; official docs…</p></div>`;
    try {
      TUTORS = await apiFetch("/api/tutors");
      hideErrorBanner();
      if (TUTORS.description) {
        document.getElementById("tutors-desc").textContent = TUTORS.description;
      }
      renderTutorsStats();
      renderTutors();
    } catch (err) {
      showErrorBanner(`Failed to load tutors directory: ${err.message}`);
      grid.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><h3>Could not load tutors</h3><p>${escapeHtml(err.message)}</p></div>`;
    }
  }

  function renderTutorsStats() {
    const items = (TUTORS && Array.isArray(TUTORS.items)) ? TUTORS.items : [];
    const videos = items.filter((x) => x.type === "video").length;
    const websites = items.filter((x) => x.type === "website").length;
    const interactive = items.filter((x) => x.type === "interactive").length;
    document.getElementById("tutors-stats").innerHTML = `
      <div class="tutor-mini-stat"><span class="stat-label">Total Resources</span><span class="num">${items.length}</span></div>
      <div class="tutor-mini-stat"><span class="stat-label">Video Tutors</span><span class="num" style="color:var(--vid-text)">${videos}</span></div>
      <div class="tutor-mini-stat"><span class="stat-label">Websites &amp; Docs</span><span class="num" style="color:var(--accent-text)">${websites}</span></div>
      <div class="tutor-mini-stat"><span class="stat-label">Interactive</span><span class="num" style="color:var(--green-text)">${interactive}</span></div>
    `;
  }

  function setTutorTypeFilter(val) {
    tutorTypeFilter = val;
    document.querySelectorAll("#tutor-type-pills .filter-pill").forEach((b) => {
      const active = b.dataset.tutorType === val;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    renderTutors();
  }

  function setTutorMonthFilter(val) {
    tutorMonthFilter = Number(val) || 0;
    document.querySelectorAll("#tutor-month-pills .filter-pill").forEach((b) => {
      const active = Number(b.dataset.tutorMonth) === tutorMonthFilter;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    renderTutors();
  }

  function renderTutors() {
    if (!TUTORS) return;
    const items = Array.isArray(TUTORS.items) ? TUTORS.items : [];
    const searchEl = document.getElementById("tutor-search-input");
    const q = searchEl ? searchEl.value.trim().toLowerCase() : "";
    const clearBtn = document.getElementById("tutor-search-clear");
    if (clearBtn) clearBtn.classList.toggle("hidden", !q);

    const filtered = items.filter((item) => {
      if (tutorTypeFilter !== "all" && item.type !== tutorTypeFilter) return false;
      if (tutorMonthFilter !== 0 && !(Array.isArray(item.months) && item.months.includes(tutorMonthFilter))) return false;
      if (!q) return true;
      const hay = [
        item.id, item.name, item.creator, item.type, item.level, item.best_for, item.cost,
        ...(Array.isArray(item.topics) ? item.topics : []),
      ].join(" ").toLowerCase();
      return hay.includes(q);
    });

    document.getElementById("tutor-filter-summary").textContent =
      `${filtered.length} resource${filtered.length === 1 ? "" : "s"} shown`;

    const grid = document.getElementById("tutors-grid");
    if (!items.length) {
      grid.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><h3>No tutors directory found</h3><p>Add curated entries to <code class="inline-code">configs/tutors.json</code> to populate this hub.</p></div>`;
      return;
    }
    if (!filtered.length) {
      grid.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><h3>No matching resources</h3><p>Try clearing your search or picking another type or month.</p><button type="button" class="btn btn-sm" id="reset-tutor-filters">Reset filters</button></div>`;
      const btn = document.getElementById("reset-tutor-filters");
      if (btn) btn.addEventListener("click", () => {
        document.getElementById("tutor-search-input").value = "";
        setTutorTypeFilter("all");
        setTutorMonthFilter(0);
      });
      return;
    }

    grid.innerHTML = filtered.map((item) => {
      const t = item.type === "video" ? "video" : (item.type === "interactive" ? "interactive" : "website");
      const typeLabel = t === "video" ? "Video Tutor" : (t === "interactive" ? "Interactive" : "Official Docs");
      const typeIcon = t === "video" ? PLAY_ICON : (t === "interactive" ? CODE_ICON : GLOBE_ICON);
      const ctaLabel = t === "video" ? "Watch Video / Channel" : (t === "interactive" ? "Start Practice" : "Open Website");
      const ctaCls = `primary-${t}`;
      const mainHref = safeHttpUrl(item.url);
      const siteHref = safeHttpUrl(item.website_url);
      const months = Array.isArray(item.months) ? item.months : [];
      const topics = Array.isArray(item.topics) ? item.topics : [];

      return `
        <article class="tutor-card">
          <div class="tutor-card-top">
            <span class="type-badge ${t}">${typeIcon}<span>${typeLabel}</span></span>
            <div style="display:flex;gap:5px;flex-wrap:wrap;">
              ${item.level ? `<span class="badge">${escapeHtml(item.level)}</span>` : ""}
              ${item.cost ? `<span class="badge status-done">${escapeHtml(item.cost)}</span>` : ""}
            </div>
          </div>
          <div>
            <h3>${escapeHtml(item.name)}</h3>
            ${item.creator ? `<div class="tutor-creator">by ${escapeHtml(item.creator)}</div>` : ""}
          </div>
          ${item.best_for ? `<p class="tutor-best">${formatInlineText(item.best_for)}</p>` : ""}
          ${months.length ? `<div class="tutor-meta-row">${months.map((m) => `<button type="button" class="month-jump-pill" data-tutor-jump-month="${Number(m)}" title="Open Month ${Number(m)} in Roadmap">M${Number(m)}</button>`).join("")}</div>` : ""}
          ${topics.length ? `<div class="tutor-meta-row">${topics.slice(0, 6).map((tp) => `<span class="badge">${escapeHtml(tp)}</span>`).join("")}</div>` : ""}
          <div class="tutor-actions">
            ${mainHref ? `<a class="tutor-link-btn ${ctaCls}" href="${escapeHtml(mainHref)}" target="_blank" rel="noopener noreferrer">${typeIcon}<span>${ctaLabel}</span>${EXT_ICON}</a>` : ""}
            ${siteHref && siteHref !== mainHref ? `<a class="tutor-link-btn" href="${escapeHtml(siteHref)}" target="_blank" rel="noopener noreferrer">${GLOBE_ICON}<span>Official Site</span>${EXT_ICON}</a>` : ""}
          </div>
        </article>
      `;
    }).join("");
  }

  function toggleShortcutsPopover(forceState) {
    const pop = document.getElementById("shortcuts-popover");
    const btn = document.getElementById("shortcuts-btn");
    const shouldOpen = typeof forceState === "boolean" ? forceState : pop.classList.contains("hidden");
    pop.classList.toggle("hidden", !shouldOpen);
    btn.setAttribute("aria-expanded", String(shouldOpen));
  }

  // ---------- Data & Profiles Modal ----------
  function showModalMsg(text, isError = false) {
    const el = document.getElementById("data-modal-msg");
    el.textContent = text;
    el.className = "modal-msg " + (isError ? "err" : "ok");
    el.classList.remove("hidden");
  }

  function clearModalMsg() {
    const el = document.getElementById("data-modal-msg");
    el.classList.add("hidden");
    el.textContent = "";
  }

  function setResetConfirmOpen(open) {
    document.getElementById("reset-step-1").classList.toggle("hidden", open);
    document.getElementById("reset-step-2").classList.toggle("hidden", !open);
  }

  function openDataModal() {
    toggleShortcutsPopover(false);
    clearModalMsg();
    setResetConfirmOpen(false);
    document.getElementById("data-modal").classList.remove("hidden");
    loadProfiles();
  }

  function closeDataModal() {
    document.getElementById("data-modal").classList.add("hidden");
    setResetConfirmOpen(false);
  }

  async function loadProfiles() {
    const list = document.getElementById("profile-list");
    list.innerHTML = `<span class="stat-sub">Loading available roadmaps…</span>`;
    try {
      PROFILES = await apiFetch("/api/profiles");
      renderProfiles();
    } catch (err) {
      list.innerHTML = `<span class="stat-sub" style="color:var(--red-text)">${escapeHtml(err.message)}</span>`;
    }
  }

  function renderProfiles() {
    const list = document.getElementById("profile-list");
    const items = (PROFILES && Array.isArray(PROFILES.profiles)) ? PROFILES.profiles : [];
    const active = PROFILES ? PROFILES.active : "";
    if (!items.length) {
      list.innerHTML = `<span class="stat-sub">No roadmap profiles found in <code class="inline-code">configs/</code>.</span>`;
      return;
    }
    list.innerHTML = items.map((p) => {
      const isActive = p.id === active;
      return `
        <div class="profile-row ${isActive ? "active" : ""}">
          <div class="profile-info">
            <div class="profile-name">
              <span>${escapeHtml(p.name)}</span>
              ${isActive ? '<span class="badge status-done">Active</span>' : ""}
            </div>
            <div class="profile-meta num">${escapeHtml(p.target_role)} · ${p.duration_months}m · ${p.total_weeks}w · ${Number(p.total_hours).toFixed(0)}h · <code class="inline-code">${escapeHtml(p.id)}</code></div>
          </div>
          ${isActive
            ? ""
            : `<button type="button" class="btn btn-sm btn-primary" data-switch-profile="${escapeHtml(p.id)}">Switch</button>`}
        </div>
      `;
    }).join("");
  }

  async function switchProfile(profileId) {
    try {
      const nextState = await apiFetch("/api/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: profileId }),
      });
      selectedMonth = 1;
      initializedMonth = false;
      collapsedWeeks.clear();
      openNoteEditors.clear();
      await refreshAll();
      await loadProfiles();
      if (currentView === "schedule") loadSchedule();
      showModalMsg(`Switched to ${nextState.plan.name}`);
      showToast(`Active roadmap: ${nextState.plan.name}`);
    } catch (err) {
      showModalMsg(`Could not switch profile: ${err.message}`, true);
      showToast(err.message, { error: true });
    }
  }

  async function restoreBackupFile() {
    const input = document.getElementById("restore-file-input");
    const file = input.files && input.files[0];
    if (!file) {
      showModalMsg("Please select a backup .json file first.", true);
      return;
    }
    let parsed;
    try {
      const raw = await file.text();
      parsed = JSON.parse(raw);
    } catch (_) {
      showModalMsg("Selected file is not valid JSON.", true);
      return;
    }
    try {
      const resp = await apiFetch("/api/restore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      input.value = "";
      await refreshAll();
      if (currentView === "schedule") loadSchedule();
      showModalMsg(`Restored ${resp.restored_count} progress entr${resp.restored_count === 1 ? "y" : "ies"} into active profile.`);
      showToast(`Restored ${resp.restored_count} entries`);
    } catch (err) {
      showModalMsg(`Restore failed: ${err.message}`, true);
      showToast(`Restore failed: ${err.message}`, { error: true });
    }
  }

  async function confirmResetProgress() {
    try {
      await apiFetch("/api/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirm: true }),
      });
      setResetConfirmOpen(false);
      selectedMonth = 1;
      initializedMonth = false;
      await refreshAll();
      if (currentView === "schedule") loadSchedule();
      showModalMsg("Progress cleared for the active profile.");
      showToast("Active profile progress reset");
    } catch (err) {
      showModalMsg(`Reset failed: ${err.message}`, true);
      showToast(`Reset failed: ${err.message}`, { error: true });
    }
  }

  // ---------- Mutations ----------
  async function updateTask(taskId, newStatus, explicitNotes, skipUndoToast = false) {
    const existing = findTaskById(taskId);
    const prevStatus = existing ? existing.status : "todo";
    const prevNotes = existing ? (existing.notes || "") : "";
    const payload = { task_id: taskId, status: newStatus };
    if (explicitNotes !== undefined) payload.notes = explicitNotes;

    try {
      await apiFetch("/api/task", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch (err) {
      showToast(`Failed to update ${taskId}: ${err.message}`, { error: true });
      await refreshAll();
      return false;
    }

    await refreshAll();
    if (!skipUndoToast && newStatus !== prevStatus) {
      const label = newStatus === "done" ? "Completed" : (newStatus === "skipped" ? "Skipped" : "Moved to To Do");
      showToast(`${label}: ${taskId}`, {
        actionLabel: "Undo",
        onAction: () => updateTask(taskId, prevStatus, prevNotes, true),
      });
    }
    return true;
  }

  async function saveNoteForTask(taskId, editorKey) {
    const input = document.getElementById(`note-input-${editorKey}`);
    if (!input) return;
    const existing = findTaskById(taskId);
    const status = existing ? existing.status : "todo";
    const notes = input.value.trim();
    const ok = await updateTask(taskId, status, notes, true);
    if (ok) {
      openNoteEditors.delete(editorKey);
      renderRoadmap();
      showToast(notes ? `Saved note for ${taskId}` : `Cleared note for ${taskId}`);
    }
  }

  async function exportRoadmap(format = "markdown") {
    const isCsv = format === "csv";
    const btn = document.getElementById(isCsv ? "export-csv-btn" : "export-btn");
    const lbl = document.getElementById(isCsv ? "export-csv-label" : "export-btn-label");
    const defaultLabel = isCsv ? "Export CSV" : "Export MD";
    btn.disabled = true;
    lbl.textContent = "Exporting…";
    try {
      const data = await apiFetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format }),
      });
      lastExportPath = data.output_path || (isCsv ? "MY_PROGRESS.csv" : "MY_PROGRESS.md");
      const ts = data.exported_at ? new Date(data.exported_at).toLocaleTimeString() : new Date().toLocaleTimeString();
      document.getElementById("export-banner-text").textContent = `Exported ${lastExportPath} (${format.toUpperCase()}) at ${ts}`;
      document.getElementById("export-banner").classList.remove("hidden");
      showToast(`Exported ${format.toUpperCase()} to ${lastExportPath}`);
    } catch (err) {
      showErrorBanner(`Export failed: ${err.message}`);
      showToast(`Export failed: ${err.message}`, { error: true });
    } finally {
      btn.disabled = false;
      lbl.textContent = defaultLabel;
    }
  }

  async function loadSchedule() {
    const startInput = document.getElementById("sched-start");
    if (!startInput.value) {
      const today = new Date();
      startInput.value = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    }
    const hours = parseFloat(document.getElementById("sched-hours").value) || 2;
    const days = parseInt(document.getElementById("sched-days").value, 10) || 6;
    const startTime = (document.getElementById("sched-time").value || "19:00").trim();
    const icsLink = document.getElementById("sched-ics-link");
    if (icsLink) {
      icsLink.href = `/api/calendar.ics?start=${encodeURIComponent(startInput.value)}&hours=${encodeURIComponent(hours)}&days=${encodeURIComponent(days)}&time=${encodeURIComponent(startTime)}`;
    }
    const tbody = document.getElementById("schedule-body");
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:20px;">Generating schedule…</td></tr>`;

    try {
      const data = await apiFetch(
        `/api/schedule?start=${encodeURIComponent(startInput.value)}&hours=${encodeURIComponent(hours)}&days=${encodeURIComponent(days)}`
      );
      hideErrorBanner();
      const pills = document.getElementById("schedule-pills");
      if (!data.total_days) {
        document.getElementById("schedule-summary").textContent = "No remaining tasks to schedule.";
        pills.innerHTML = "";
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:24px;">All roadmap tasks are complete!</td></tr>`;
        return;
      }
      document.getElementById("schedule-summary").textContent =
        `${data.start_date} → ${data.end_date} · ${hours}h/day · ${days} days/week`;
      pills.innerHTML = `
        <span class="badge mono">${escapeHtml(data.start_date)} → ${escapeHtml(data.end_date)}</span>
        <span class="badge num">${data.total_days} study days</span>
        <span class="badge num">${data.total_sessions} sessions</span>
      `;
      tbody.innerHTML = data.slots.map((s) => `
        <tr>
          <td class="col-nowrap mono">${escapeHtml(s.date)}</td>
          <td class="col-nowrap num">${Number(s.hours).toFixed(1)}h</td>
          <td class="col-nowrap"><span class="badge mono">${escapeHtml(s.task_id)}</span></td>
          <td class="col-nowrap num">W${String(s.week).padStart(2, "0")}</td>
          <td class="col-nowrap">${s.category ? `<span class="badge cat-${escapeHtml(s.category)}">${escapeHtml(s.category)}</span>` : "—"}</td>
          <td class="col-task">${escapeHtml(s.title)}</td>
        </tr>
      `).join("");
    } catch (err) {
      showErrorBanner(`Schedule error: ${err.message}`);
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--red-text);padding:20px;">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  // ---------- Event Wiring (Delegated, Safe) ----------
  document.addEventListener("DOMContentLoaded", () => {
    // Sync initial theme icon
    applyTheme(document.documentElement.getAttribute("data-theme") || "light");

    document.getElementById("theme-toggle").addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme");
      applyTheme(cur === "dark" ? "light" : "dark");
    });

    document.getElementById("tab-roadmap").addEventListener("click", () => switchView("roadmap"));
    document.getElementById("tab-schedule").addEventListener("click", () => switchView("schedule"));
    document.getElementById("tab-tutors").addEventListener("click", () => switchView("tutors"));
    document.getElementById("tab-jobs").addEventListener("click", () => switchView("jobs"));
    document.getElementById("job-form").addEventListener("submit", submitJobForm);
    document.getElementById("job-cancel-edit").addEventListener("click", resetJobForm);
    document.getElementById("job-search-input").addEventListener("input", renderJobs);
    document.querySelectorAll("#job-status-pills .filter-pill").forEach((b) => {
      b.addEventListener("click", () => {
        jobStatusFilter = b.dataset.jobStatus;
        document.querySelectorAll("#job-status-pills .filter-pill").forEach((p) => {
          p.classList.toggle("active", p.dataset.jobStatus === jobStatusFilter);
        });
        renderJobs();
      });
    });
    document.getElementById("sched-rebalance-btn").addEventListener("click", () => {
      const today = new Date();
      document.getElementById("sched-start").value =
        `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
      loadSchedule();
      showToast("Schedule rebalanced starting today");
    });
    document.getElementById("export-btn").addEventListener("click", () => exportRoadmap("markdown"));
    document.getElementById("export-csv-btn").addEventListener("click", () => exportRoadmap("csv"));
    document.getElementById("data-btn").addEventListener("click", openDataModal);
    document.getElementById("data-modal-close").addEventListener("click", closeDataModal);
    document.getElementById("data-modal").addEventListener("click", (e) => {
      if (e.target.id === "data-modal") closeDataModal();
    });
    document.getElementById("restore-btn").addEventListener("click", restoreBackupFile);
    document.getElementById("reset-open-confirm").addEventListener("click", () => setResetConfirmOpen(true));
    document.getElementById("reset-cancel-btn").addEventListener("click", () => setResetConfirmOpen(false));
    document.getElementById("reset-confirm-btn").addEventListener("click", confirmResetProgress);
    document.getElementById("shortcuts-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      toggleShortcutsPopover();
    });
    document.getElementById("shortcuts-close").addEventListener("click", () => toggleShortcutsPopover(false));
    document.addEventListener("click", (e) => {
      const pop = document.getElementById("shortcuts-popover");
      const btn = document.getElementById("shortcuts-btn");
      if (!pop.classList.contains("hidden") && !pop.contains(e.target) && !btn.contains(e.target)) {
        toggleShortcutsPopover(false);
      }
    });
    document.getElementById("sched-generate-btn").addEventListener("click", loadSchedule);
    document.getElementById("error-retry-btn").addEventListener("click", () => {
      if (currentView === "schedule") loadSchedule();
      else if (currentView === "tutors") loadTutors();
      else refreshAll();
    });
    document.getElementById("tutor-search-input").addEventListener("input", renderTutors);
    document.getElementById("tutor-search-clear").addEventListener("click", () => {
      const input = document.getElementById("tutor-search-input");
      input.value = "";
      input.focus();
      renderTutors();
    });
    document.querySelectorAll("#tutor-type-pills .filter-pill").forEach((b) => {
      b.addEventListener("click", () => setTutorTypeFilter(b.dataset.tutorType));
    });
    document.querySelectorAll("#tutor-month-pills .filter-pill").forEach((b) => {
      b.addEventListener("click", () => setTutorMonthFilter(b.dataset.tutorMonth));
    });
    document.getElementById("error-dismiss-btn").addEventListener("click", hideErrorBanner);
    document.getElementById("export-dismiss-btn").addEventListener("click", () => {
      document.getElementById("export-banner").classList.add("hidden");
    });
    document.getElementById("export-copy-btn").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(lastExportPath);
        showToast("Copied export path to clipboard");
      } catch (_) {
        showToast(`Path: ${lastExportPath}`);
      }
    });

    document.getElementById("daily-hours").addEventListener("change", () => {
      document.getElementById("sched-hours").value = getDailyHours();
      refreshAll();
    });
    document.getElementById("study-days").addEventListener("change", () => {
      document.getElementById("sched-days").value = getStudyDays();
      renderStats();
    });

    document.getElementById("search-input").addEventListener("input", renderRoadmap);
    document.getElementById("search-clear").addEventListener("click", () => {
      const input = document.getElementById("search-input");
      input.value = "";
      input.focus();
      renderRoadmap();
    });
    document.getElementById("week-jump").addEventListener("change", (e) => {
      if (e.target.value) jumpToWeek(e.target.value);
      e.target.value = "";
    });
    document.getElementById("expand-all-btn").addEventListener("click", () => {
      collapsedWeeks.clear();
      renderRoadmap();
    });
    document.getElementById("collapse-all-btn").addEventListener("click", () => {
      if (!STATE) return;
      for (const m of STATE.plan.months) {
        for (const w of m.weeks) collapsedWeeks.add(w.week);
      }
      renderRoadmap();
    });

    document.querySelectorAll("#status-pills .filter-pill").forEach((b) => {
      b.addEventListener("click", () => setStatusFilter(b.dataset.status));
    });
    document.querySelectorAll("#category-pills .filter-pill").forEach((b) => {
      b.addEventListener("click", () => setCategoryFilter(b.dataset.category));
    });

    // Delegated clicks for dynamic elements
    document.body.addEventListener("click", (e) => {
      const monthBtn = e.target.closest("[data-select-month]");
      if (monthBtn) {
        selectedMonth = Number(monthBtn.dataset.selectMonth);
        renderMonthGrid();
        renderMilestoneBanner();
        renderRoadmap();
        return;
      }
      const heatBtn = e.target.closest("[data-jump-week]");
      if (heatBtn) {
        jumpToWeek(heatBtn.dataset.jumpWeek, heatBtn.dataset.jumpMonth);
        return;
      }
      const tutorMonthJump = e.target.closest("[data-tutor-jump-month]");
      if (tutorMonthJump) {
        const m = Number(tutorMonthJump.dataset.tutorJumpMonth);
        const maxM = STATE ? STATE.plan.duration_months : 6;
        selectedMonth = Math.min(maxM, Math.max(1, m));
        switchView("roadmap");
        renderMonthGrid();
        renderMilestoneBanner();
        renderRoadmap();
        return;
      }
      const profileBtn = e.target.closest("[data-switch-profile]");
      if (profileBtn) {
        switchProfile(profileBtn.dataset.switchProfile);
        return;
      }
      const catBtn = e.target.closest("[data-cat-filter]");
      if (catBtn) {
        const next = categoryFilter === catBtn.dataset.catFilter ? "all" : catBtn.dataset.catFilter;
        setCategoryFilter(next);
        return;
      }
      const weekToggle = e.target.closest("[data-toggle-week]");
      if (weekToggle) {
        const w = Number(weekToggle.dataset.toggleWeek);
        if (collapsedWeeks.has(w)) collapsedWeeks.delete(w);
        else collapsedWeeks.add(w);
        renderRoadmap();
        return;
      }
      const statusBtn = e.target.closest("[data-set-status]");
      if (statusBtn) {
        updateTask(statusBtn.dataset.taskId, statusBtn.dataset.setStatus);
        return;
      }
      const noteToggle = e.target.closest("[data-toggle-note]");
      if (noteToggle) {
        const key = noteToggle.dataset.toggleNote;
        if (openNoteEditors.has(key)) openNoteEditors.delete(key);
        else openNoteEditors.add(key);
        renderRoadmap();
        const input = document.getElementById(`note-input-${key}`);
        if (input) { input.focus(); input.setSelectionRange(input.value.length, input.value.length); }
        return;
      }
      const saveBtn = e.target.closest("[data-save-note]");
      if (saveBtn) {
        saveNoteForTask(saveBtn.dataset.saveNote, saveBtn.dataset.editorKey);
        return;
      }
      const cancelBtn = e.target.closest("[data-cancel-note]");
      if (cancelBtn) {
        openNoteEditors.delete(cancelBtn.dataset.cancelNote);
        renderRoadmap();
        return;
      }
      const editJobBtn = e.target.closest("[data-job-edit]");
      if (editJobBtn && JOBS) {
        const app = (JOBS.applications || []).find((a) => a.id === editJobBtn.dataset.jobEdit);
        if (app) {
          document.getElementById("job-edit-id").value = app.id;
          document.getElementById("job-company").value = app.company;
          document.getElementById("job-role").value = app.role;
          document.getElementById("job-status").value = app.status;
          document.getElementById("job-applied").value = app.applied_date || "";
          document.getElementById("job-followup").value = app.follow_up_date || "";
          document.getElementById("job-url").value = app.jd_url || "";
          document.getElementById("job-notes").value = app.notes || "";
          document.getElementById("job-form-heading").textContent = `Edit ${app.company}`;
          document.getElementById("job-submit-btn").textContent = "Save Changes";
          document.getElementById("job-cancel-edit").classList.remove("hidden");
          document.getElementById("job-company").focus();
        }
        return;
      }
      const delJobBtn = e.target.closest("[data-job-delete]");
      if (delJobBtn) {
        confirmDeleteJobId = delJobBtn.dataset.jobDelete;
        renderJobs();
        return;
      }
      if (e.target.closest("[data-job-delete-cancel]")) {
        confirmDeleteJobId = null;
        renderJobs();
        return;
      }
      const delConfirm = e.target.closest("[data-job-delete-confirm]");
      if (delConfirm) {
        apiFetch("/api/applications/delete", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: delConfirm.dataset.jobDeleteConfirm }),
        }).then(() => {
          confirmDeleteJobId = null;
          showToast("Deleted application");
          loadJobs();
        }).catch((err) => showErrorBanner(`Delete failed: ${err.message}`));
      }
    });

    document.body.addEventListener("change", async (e) => {
      const check = e.target.closest("[data-check-task]");
      if (check) {
        updateTask(check.dataset.checkTask, check.checked ? "done" : "todo");
        return;
      }
      const jobSelect = e.target.closest("[data-job-status-select]");
      if (jobSelect) {
        try {
          await apiFetch("/api/applications/update", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: jobSelect.dataset.jobStatusSelect, status: jobSelect.value }),
          });
          showToast(`Status → ${jobSelect.value}`);
          await loadJobs();
        } catch (err) {
          showErrorBanner(`Status update failed: ${err.message}`);
        }
      }
    });

    document.body.addEventListener("keydown", (e) => {
      const noteInput = e.target.closest("[data-note-input]");
      if (noteInput) {
        if (e.key === "Enter") {
          e.preventDefault();
          saveNoteForTask(noteInput.dataset.noteInput, noteInput.dataset.editorKey);
        } else if (e.key === "Escape") {
          openNoteEditors.delete(noteInput.dataset.editorKey);
          renderRoadmap();
        }
        return;
      }
      // Global keyboard shortcuts (disabled while typing inside inputs/selects)
      if (e.key === "Escape") {
        toggleShortcutsPopover(false);
        closeDataModal();
        return;
      }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = (document.activeElement && document.activeElement.tagName) || "";
      if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;

      if (e.key === "/") {
        if (currentView === "roadmap") {
          e.preventDefault();
          document.getElementById("search-input").focus();
        } else if (currentView === "tutors") {
          e.preventDefault();
          document.getElementById("tutor-search-input").focus();
        }
      } else if (e.key === "1") {
        switchView("roadmap");
      } else if (e.key === "2") {
        switchView("schedule");
      } else if (e.key === "3") {
        switchView("tutors");
      } else if (e.key === "4") {
        switchView("jobs");
      } else if (e.key === "d" || e.key === "D") {
        const modal = document.getElementById("data-modal");
        if (modal.classList.contains("hidden")) openDataModal();
        else closeDataModal();
      } else if (e.key === "t" || e.key === "T") {
        const cur = document.documentElement.getAttribute("data-theme");
        applyTheme(cur === "dark" ? "light" : "dark");
      } else if (e.key === "?") {
        toggleShortcutsPopover();
      }
    });

    refreshAll();
  });
</script>
</body>
</html>
"""


def _compute_streak_days(progress: dict[str, Any]) -> int:
    """Compute consecutive UTC days with at least one completed task."""
    done_dates: set[date] = set()
    for entry in progress.values():
        if getattr(entry, "status", None) != TaskStatus.DONE:
            continue
        raw = getattr(entry, "updated_at", "")
        if not raw:
            continue
        try:
            dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                dt = dt.astimezone()
            done_dates.add(dt.date())
        except ValueError:
            continue

    if not done_dates:
        return 0

    today = date.today()
    cursor = today if today in done_dates else (today - timedelta(days=1))
    if cursor not in done_dates:
        return 0

    streak = 0
    while cursor in done_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _compute_last_updated(progress: dict[str, Any]) -> str:
    """Return the latest updated_at ISO timestamp across progress entries."""
    timestamps = [
        str(entry.updated_at)
        for entry in progress.values()
        if getattr(entry, "updated_at", "")
    ]
    if not timestamps:
        return ""
    return max(timestamps)


def _compute_breakdowns(plan: Any, progress: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compute per-category and per-week completion stats for UI visualizations."""
    cat_stats: dict[str, dict[str, Any]] = {
        cat: {
            "category": cat,
            "total_tasks": 0,
            "completed_tasks": 0,
            "skipped_tasks": 0,
            "hours_total": 0.0,
            "hours_done": 0.0,
            "completion_pct": 0.0,
        }
        for cat in CATEGORY_ORDER
    }
    week_breakdown: list[dict[str, Any]] = []

    for month in plan.months:
        for week in month.weeks:
            w_total = len(week.tasks)
            w_done = 0
            w_skipped = 0
            w_hrs_total = 0.0
            w_hrs_done = 0.0

            for task in week.tasks:
                cat = task.category.value
                bucket = cat_stats.setdefault(
                    cat,
                    {
                        "category": cat,
                        "total_tasks": 0,
                        "completed_tasks": 0,
                        "skipped_tasks": 0,
                        "hours_total": 0.0,
                        "hours_done": 0.0,
                        "completion_pct": 0.0,
                    },
                )
                entry = progress.get(task.id)
                st = entry.status if entry else TaskStatus.TODO
                bucket["total_tasks"] += 1
                bucket["hours_total"] += task.hours
                w_hrs_total += task.hours

                if st == TaskStatus.DONE:
                    bucket["completed_tasks"] += 1
                    bucket["hours_done"] += task.hours
                    w_done += 1
                    w_hrs_done += task.hours
                elif st == TaskStatus.SKIPPED:
                    bucket["skipped_tasks"] += 1
                    w_skipped += 1

            denom = w_total - w_skipped
            w_pct = round((w_done / denom) * 100, 1) if denom > 0 else 100.0
            week_breakdown.append(
                {
                    "week": week.week,
                    "month": month.month,
                    "title": week.title,
                    "total_tasks": w_total,
                    "completed_tasks": w_done,
                    "skipped_tasks": w_skipped,
                    "hours_total": round(w_hrs_total, 1),
                    "hours_done": round(w_hrs_done, 1),
                    "completion_pct": w_pct,
                }
            )

    category_breakdown: list[dict[str, Any]] = []
    for bucket in cat_stats.values():
        denom = bucket["total_tasks"] - bucket["skipped_tasks"]
        bucket["hours_total"] = round(bucket["hours_total"], 1)
        bucket["hours_done"] = round(bucket["hours_done"], 1)
        bucket["completion_pct"] = round((bucket["completed_tasks"] / denom) * 100, 1) if denom > 0 else 100.0
        category_breakdown.append(bucket)

    return category_breakdown, week_breakdown


def build_state_payload(engine: PlannerEngine, daily_hours: float = 2.0) -> dict[str, Any]:
    """Serialize full roadmap, progress, summary, and today's plan for the UI."""
    plan = engine.plan
    progress = engine.get_progress()
    summary = engine.get_summary()
    today_tasks = engine.get_today_tasks(daily_hours=daily_hours)
    category_breakdown, week_breakdown = _compute_breakdowns(plan, progress)

    streak_days = getattr(summary, "streak_days", None)
    if not isinstance(streak_days, int):
        streak_days = _compute_streak_days(progress)

    last_updated = getattr(summary, "last_updated", None)
    if not last_updated:
        last_updated = _compute_last_updated(progress)

    def _serialize_task(task: Any) -> dict[str, Any]:
        entry = progress.get(task.id)
        return {
            "id": task.id,
            "title": task.title,
            "hours": task.hours,
            "category": task.category.value,
            "month": task.month,
            "week": task.week,
            "deliverable": task.deliverable,
            "resources": list(task.resources),
            "tags": list(task.tags),
            "status": entry.status.value if entry else TaskStatus.TODO.value,
            "notes": entry.notes if entry else "",
            "updated_at": entry.updated_at if entry else "",
        }

    return {
        "plan": {
            "name": plan.name,
            "description": plan.description,
            "target_role": plan.target_role,
            "duration_months": plan.duration_months,
            "total_weeks": plan.total_weeks,
            "months": [
                {
                    "month": m.month,
                    "title": m.title,
                    "focus": m.focus,
                    "milestone_project": m.milestone_project,
                    "weeks": [
                        {
                            "week": w.week,
                            "title": w.title,
                            "goal": w.goal,
                            "tasks": [_serialize_task(t) for t in w.tasks],
                        }
                        for w in m.weeks
                    ],
                }
                for m in plan.months
            ],
        },
        "summary": {
            "total_tasks": summary.total_tasks,
            "completed_tasks": summary.completed_tasks,
            "skipped_tasks": summary.skipped_tasks,
            "pending_tasks": summary.pending_tasks,
            "total_hours": summary.total_hours,
            "completed_hours": summary.completed_hours,
            "remaining_hours": summary.remaining_hours,
            "completion_pct": summary.completion_pct,
            "current_week": summary.current_week,
            "month_breakdown": summary.month_breakdown,
            "category_breakdown": category_breakdown,
            "week_breakdown": week_breakdown,
            "streak_days": streak_days,
            "last_updated": last_updated,
        },
        "today": [_serialize_task(t) for t in today_tasks],
        "velocity": engine.compute_velocity_eta(daily_hours=daily_hours, study_days_per_week=6, progress=progress)
        if hasattr(engine, "compute_velocity_eta")
        else None,
    }


def _parse_bounded_float(raw: str, name: str, minimum: float, maximum: float) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid {name}: expected a number.") from exc
    if not math.isfinite(value) or value < minimum or value > maximum:
        raise ValueError(f"Invalid {name}: must be between {minimum} and {maximum}.")
    return value


def _parse_bounded_int(raw: str, name: str, minimum: int, maximum: int) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid {name}: expected an integer.") from exc
    if value < minimum or value > maximum:
        raise ValueError(f"Invalid {name}: must be between {minimum} and {maximum}.")
    return value


def _content_type_media(header_value: str | None) -> str:
    if not header_value:
        return ""
    return header_value.split(";", 1)[0].strip().lower()


def _resolve_tutors_path(engine: PlannerEngine, explicit_path: Path | None = None) -> Path:
    """Resolve the path to configs/tutors.json relative to roadmap or cwd."""
    if explicit_path is not None:
        return explicit_path
    provider_path = getattr(engine.provider, "path", None)
    if provider_path is not None:
        candidate = Path(provider_path).parent / "tutors.json"
        if candidate.exists():
            return candidate
    return Path("configs/tutors.json")


def _load_tutors_payload(tutors_path: Path) -> dict[str, Any]:
    """Load curated tutors & docs directory JSON cleanly."""
    if not tutors_path.exists():
        return {"version": "1.0.0", "description": "", "items": []}
    try:
        data = json.loads(tutors_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Malformed tutors directory JSON: {tutors_path.name}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("items", []), list):
        raise ValueError(f"Invalid tutors directory schema in {tutors_path.name}")
    return {
        "version": str(data.get("version", "1.0.0")),
        "description": str(data.get("description", "")),
        "items": list(data.get("items", [])),
    }


def _write_atomic_text(path: Path, content: str) -> None:
    """Write UTF-8 text atomically using temp file + fsync + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _discover_profiles(configs_dir: Path) -> tuple[dict[str, Path], list[dict[str, Any]]]:
    """Discover valid roadmap JSON profiles in configs_dir (excluding tutors/config)."""
    allowlist: dict[str, Path] = {}
    items: list[dict[str, Any]] = []
    if not configs_dir.exists() or not configs_dir.is_dir():
        return allowlist, items

    for candidate in sorted(configs_dir.glob("*.json")):
        if not candidate.is_file() or candidate.name in NON_ROADMAP_CONFIGS:
            continue
        try:
            plan = JsonRoadmapProvider(candidate).load_plan()
        except Exception:
            continue
        allowlist[candidate.name] = candidate
        items.append(
            {
                "id": candidate.name,
                "name": plan.name,
                "target_role": plan.target_role,
                "duration_months": plan.duration_months,
                "total_weeks": plan.total_weeks,
                "total_hours": plan.total_hours,
            }
        )
    return allowlist, items


def make_handler(
    engine: PlannerEngine,
    export_path: Path,
    tutors_path: Path | None = None,
) -> type[BaseHTTPRequestHandler]:
    """Create an HTTP request handler bound to a PlannerEngine instance."""

    state_lock = threading.RLock()
    raw_roadmap = getattr(engine.provider, "path", None)
    initial_roadmap_path = Path(raw_roadmap) if raw_roadmap is not None else Path("configs/aiml_6month_roadmap.json")
    configs_dir = initial_roadmap_path.parent
    raw_progress = getattr(engine.storage, "path", None)
    initial_progress_path = Path(raw_progress) if raw_progress is not None else Path("data/progress.json")
    default_profile_id = initial_roadmap_path.name
    profile_state = {"active": default_profile_id}
    applications_store = JobApplicationStore(initial_progress_path.parent / "applications.json")

    def _progress_path_for(profile_id: str) -> Path:
        if profile_id == default_profile_id:
            return initial_progress_path
        safe_stem = SAFE_FILENAME_RE.sub("_", Path(profile_id).stem).strip("_") or "profile"
        return initial_progress_path.parent / f"progress_{safe_stem}.json"

    class DashboardHandler(BaseHTTPRequestHandler):
        def _is_allowed_host(self) -> bool:
            """Block DNS rebinding when the server is bound to loopback."""
            bound = str(self.server.server_address[0])
            if not (bound.startswith("127.") or bound == "::1"):
                return True  # The user deliberately exposed the server.
            host = (self.headers.get("Host") or "").strip()
            if not host:
                return True
            try:
                name = urlparse(f"//{host}").hostname
            except ValueError:
                return False
            return name in {"localhost", "127.0.0.1", "::1", bound}

        def do_GET(self) -> None:
            if not self._is_allowed_host():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Host not allowed."})
                return
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)

            try:
                if parsed.path in ("/", "/index.html"):
                    body = DASHBOARD_HTML.encode("utf-8")
                    self._send(
                        HTTPStatus.OK,
                        body,
                        "text/html; charset=utf-8",
                        cache_control="no-cache",
                    )
                    return

                if parsed.path == "/api/state":
                    hours = _parse_bounded_float(qs.get("hours", ["2.0"])[0], "hours", 0.5, 24.0)
                    with state_lock:
                        payload = build_state_payload(engine, daily_hours=hours)
                        payload["active_profile"] = profile_state["active"]
                    self._send_json(HTTPStatus.OK, payload)
                    return

                if parsed.path == "/api/profiles":
                    with state_lock:
                        _, profiles = _discover_profiles(configs_dir)
                        active = profile_state["active"]
                    self._send_json(HTTPStatus.OK, {"active": active, "profiles": profiles})
                    return

                if parsed.path == "/api/backup":
                    with state_lock:
                        progress = engine.get_progress()
                        active = profile_state["active"]
                    safe_stem = SAFE_FILENAME_RE.sub("_", Path(active).stem).strip("_") or "roadmap"
                    filename = f"aiml_progress_{safe_stem}_{date.today().isoformat()}.json"
                    backup_payload = {
                        "version": 1,
                        "profile": active,
                        "exported_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                        "entries": {tid: entry.to_dict() for tid, entry in sorted(progress.items())},
                    }
                    raw_backup = json.dumps(backup_payload, indent=2).encode("utf-8")
                    self._send(
                        HTTPStatus.OK,
                        raw_backup,
                        "application/json; charset=utf-8",
                        cache_control="no-store",
                        extra_headers={"Content-Disposition": f'attachment; filename="{filename}"'},
                    )
                    return

                if parsed.path == "/api/applications":
                    with state_lock:
                        payload = applications_store.build_payload()
                    self._send_json(HTTPStatus.OK, payload)
                    return

                if parsed.path == "/api/tutors":
                    with state_lock:
                        resolved = _resolve_tutors_path(engine, tutors_path)
                    payload = _load_tutors_payload(resolved)
                    self._send_json(HTTPStatus.OK, payload)
                    return

                if parsed.path == "/api/export":
                    fmt = qs.get("format", ["csv"])[0].strip().lower()
                    if fmt == "csv":
                        with state_lock:
                            csv_text = CsvReportExporter().export(
                                engine.plan,
                                engine.get_progress(),
                                engine.get_summary(),
                            )
                        self._send(
                            HTTPStatus.OK,
                            csv_text.encode("utf-8"),
                            "text/csv; charset=utf-8",
                            cache_control="no-store",
                            extra_headers={"Content-Disposition": 'attachment; filename="aiml_roadmap.csv"'},
                        )
                        return
                    raise ValueError("Unsupported export format for GET: expected 'csv'.")

                if parsed.path == "/api/calendar.ics":
                    start_str = qs.get("start", [date.today().isoformat()])[0]
                    hours = _parse_bounded_float(qs.get("hours", ["2.0"])[0], "hours", 0.5, 24.0)
                    days = _parse_bounded_int(qs.get("days", ["6"])[0], "days", 1, 7)
                    time_str = qs.get("time", ["19:00"])[0]
                    try:
                        start = date.fromisoformat(start_str)
                    except ValueError as exc:
                        raise ValueError("Invalid start date: expected YYYY-MM-DD.") from exc
                    exporter = IcsCalendarExporter(daily_start_time=time_str)
                    with state_lock:
                        active = profile_state["active"]
                        slots = engine.generate_schedule(
                            start_date=start,
                            daily_hours=hours,
                            study_days_per_week=days,
                        )
                        ics_text = exporter.export_schedule(
                            plan=engine.plan,
                            slots=slots,
                            progress=engine.get_progress(),
                            uid_prefix=Path(active).stem,
                        )
                    safe_stem = SAFE_FILENAME_RE.sub("_", Path(active).stem).strip("_") or "roadmap"
                    filename = f"{safe_stem}_schedule_{start.isoformat()}.ics"
                    self._send(
                        HTTPStatus.OK,
                        ics_text.encode("utf-8"),
                        "text/calendar; charset=utf-8",
                        cache_control="no-store",
                        extra_headers={"Content-Disposition": f'attachment; filename="{filename}"'},
                    )
                    return

                if parsed.path == "/api/schedule":
                    start_str = qs.get("start", [date.today().isoformat()])[0]
                    hours = _parse_bounded_float(qs.get("hours", ["2.0"])[0], "hours", 0.5, 24.0)
                    days = _parse_bounded_int(qs.get("days", ["6"])[0], "days", 1, 7)
                    try:
                        start = date.fromisoformat(start_str)
                    except ValueError as exc:
                        raise ValueError("Invalid start date: expected YYYY-MM-DD.") from exc
                    with state_lock:
                        slots = engine.generate_schedule(
                            start_date=start,
                            daily_hours=hours,
                            study_days_per_week=days,
                        )
                    payload = {
                        "start_date": start.isoformat(),
                        "end_date": slots[-1].study_date.isoformat() if slots else None,
                        "total_days": len({s.study_date for s in slots}),
                        "total_sessions": len(slots),
                        "slots": [
                            {
                                "date": s.study_date.isoformat(),
                                "hours": s.allocated_hours,
                                "task_id": s.task.id,
                                "week": s.task.week,
                                "category": s.task.category.value,
                                "title": s.task.title,
                            }
                            for s in slots
                        ],
                    }
                    self._send_json(HTTPStatus.OK, payload)
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            except Exception:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Internal server error"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)

            if not self._is_allowed_host() or not self._is_same_origin():
                self._drain_bounded()
                self.close_connection = True
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Cross-origin requests are not allowed."}, close_conn=True)
                return

            try:
                if parsed.path == "/api/task":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return

                    raw = self._read_body()
                    if raw is None:
                        return

                    data = self._parse_json_object(raw)
                    task_id = data.get("task_id")
                    if not isinstance(task_id, str) or not task_id.strip():
                        raise ValueError("Invalid task_id: must be a non-empty string.")
                    task_id = task_id.strip()

                    status_raw = data.get("status")
                    if not isinstance(status_raw, str) or status_raw not in VALID_STATUSES:
                        raise ValueError("Invalid status: must be one of todo, done, skipped.")
                    status = TaskStatus(status_raw)

                    with state_lock:
                        canonical_task = engine.plan.find_task(task_id)
                        if canonical_task is None:
                            raise ValueError(f"Unknown task_id: {task_id}")

                        notes_raw = data.get("notes")
                        if notes_raw is None:
                            existing = engine.get_progress().get(canonical_task.id)
                            notes = existing.notes if existing else ""
                        elif isinstance(notes_raw, str):
                            if len(notes_raw) > MAX_NOTES_LENGTH:
                                raise ValueError(f"Notes must be at most {MAX_NOTES_LENGTH} characters.")
                            notes = notes_raw
                        else:
                            raise ValueError("Invalid notes: must be a string.")

                        entry = engine.mark_task(canonical_task.id, status, notes=notes)

                    self._send_json(HTTPStatus.OK, entry.to_dict())
                    return

                if parsed.path == "/api/profile":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return
                    raw = self._read_body()
                    if raw is None:
                        return
                    data = self._parse_json_object(raw)
                    profile_id = data.get("id")
                    if (
                        not isinstance(profile_id, str)
                        or not profile_id.strip()
                        or "/" in profile_id
                        or "\\" in profile_id
                        or ".." in profile_id
                    ):
                        raise ValueError("Invalid profile id.")
                    profile_id = profile_id.strip()
                    with state_lock:
                        allowlist, _ = _discover_profiles(configs_dir)
                        if profile_id not in allowlist:
                            raise ValueError(f"Unknown roadmap profile: {profile_id}")
                        target_roadmap = allowlist[profile_id]
                        target_progress = _progress_path_for(profile_id)
                        engine.provider = JsonRoadmapProvider(target_roadmap)
                        engine.storage = JsonStorageBackend(target_progress)
                        engine._plan = None  # Force reload from the newly selected provider.
                        _ = engine.plan
                        profile_state["active"] = profile_id
                        payload = build_state_payload(engine)
                        payload["active_profile"] = profile_id
                    self._send_json(HTTPStatus.OK, payload)
                    return

                if parsed.path == "/api/restore":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return
                    raw = self._read_body()
                    if raw is None:
                        return
                    data = self._parse_json_object(raw)
                    if "version" in data:
                        ver = data["version"]
                        if isinstance(ver, bool) or ver != 1:
                            raise ValueError("Unsupported backup version: expected 1.")
                    if "entries" not in data or not isinstance(data["entries"], dict):
                        raise ValueError("Invalid backup JSON: 'entries' must be an object.")
                    raw_entries = data["entries"]

                    with state_lock:
                        restored: dict[str, ProgressEntry] = {}
                        for key, item in raw_entries.items():
                            if not isinstance(key, str) or not key.strip():
                                raise ValueError("Invalid backup entry key.")
                            if not isinstance(item, dict):
                                raise ValueError(f"Invalid backup entry for '{key}': expected an object.")
                            tid_raw = item.get("task_id", key)
                            if not isinstance(tid_raw, str) or not tid_raw.strip():
                                raise ValueError(f"Invalid task_id in backup entry '{key}'.")
                            if tid_raw.strip().lower() != key.strip().lower():
                                raise ValueError(f"Backup entry key '{key}' does not match task_id '{tid_raw}'.")
                            canonical_task = engine.plan.find_task(tid_raw.strip())
                            if canonical_task is None:
                                raise ValueError(f"Unknown task_id in backup for active profile: {tid_raw}")
                            st_raw = item.get("status")
                            if not isinstance(st_raw, str) or st_raw not in VALID_STATUSES:
                                raise ValueError(f"Invalid status for '{canonical_task.id}'.")
                            status = TaskStatus(st_raw)
                            updated_raw = item.get("updated_at")
                            if not isinstance(updated_raw, str) or not updated_raw.strip():
                                raise ValueError(f"Invalid updated_at for '{canonical_task.id}'.")
                            notes_raw = item.get("notes", "")
                            if not isinstance(notes_raw, str):
                                raise ValueError(f"Invalid notes for '{canonical_task.id}': must be a string.")
                            if len(notes_raw) > MAX_NOTES_LENGTH:
                                raise ValueError(
                                    f"Notes for '{canonical_task.id}' exceed {MAX_NOTES_LENGTH} characters."
                                )
                            if status == TaskStatus.TODO and not notes_raw.strip():
                                continue
                            restored[canonical_task.id] = ProgressEntry(
                                task_id=canonical_task.id,
                                status=status,
                                updated_at=updated_raw.strip(),
                                notes=notes_raw,
                            )
                        engine.storage.save_progress(restored)
                        active = profile_state["active"]

                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "restored_count": len(restored),
                            "profile": active,
                            "restored_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                        },
                    )
                    return

                if parsed.path == "/api/applications":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return
                    raw = self._read_body()
                    if raw is None:
                        return
                    data = self._parse_json_object(raw)
                    with state_lock:
                        record = applications_store.add(data)
                    self._send_json(HTTPStatus.OK, record.to_dict())
                    return

                if parsed.path == "/api/applications/update":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return
                    raw = self._read_body()
                    if raw is None:
                        return
                    data = self._parse_json_object(raw)
                    app_id = str(data.get("id") or "").strip()
                    if not app_id:
                        raise ValueError("Missing required field 'id'.")
                    try:
                        with state_lock:
                            updated = applications_store.update(app_id, data)
                    except KeyError as exc:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc.args[0])})
                        return
                    self._send_json(HTTPStatus.OK, updated.to_dict())
                    return

                if parsed.path == "/api/applications/delete":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return
                    raw = self._read_body()
                    if raw is None:
                        return
                    data = self._parse_json_object(raw)
                    app_id = str(data.get("id") or "").strip()
                    if not app_id:
                        raise ValueError("Missing required field 'id'.")
                    try:
                        with state_lock:
                            applications_store.delete(app_id)
                    except KeyError as exc:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc.args[0])})
                        return
                    self._send_json(HTTPStatus.OK, {"deleted": app_id})
                    return

                if parsed.path == "/api/reset":
                    media_type = _content_type_media(self.headers.get("Content-Type"))
                    if media_type != "application/json":
                        self._drain_bounded()
                        self.close_connection = True
                        self._send_json(
                            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                            {"error": "Content-Type must be application/json."},
                            close_conn=True,
                        )
                        return
                    raw = self._read_body()
                    if raw is None:
                        return
                    data = self._parse_json_object(raw)
                    if data.get("confirm") is not True:
                        raise ValueError('Reset requires {"confirm": true}.')
                    with state_lock:
                        engine.storage.save_progress({})
                        active = profile_state["active"]
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "reset": True,
                            "profile": active,
                            "reset_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                        },
                    )
                    return

                if parsed.path == "/api/export":
                    raw = self._read_body()
                    if raw is None:
                        return
                    qs = parse_qs(parsed.query)
                    export_format = qs.get("format", ["markdown"])[0].strip().lower()
                    # Preserve backwards compatibility for empty / "{}" POST without explicit header.
                    stripped = raw.strip()
                    if stripped and stripped != b"{}":
                        media_type = _content_type_media(self.headers.get("Content-Type"))
                        if media_type != "application/json":
                            self.close_connection = True
                            self._send_json(
                                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                                {"error": "Content-Type must be application/json."},
                                close_conn=True,
                            )
                            return
                        body_obj = self._parse_json_object(stripped)
                        if body_obj.get("format") is not None:
                            export_format = str(body_obj["format"]).strip().lower()

                    if export_format not in ("markdown", "csv"):
                        raise ValueError("Invalid format: must be 'markdown' or 'csv'.")

                    with state_lock:
                        if export_format == "csv":
                            target_path = export_path.with_suffix(".csv")
                            rendered_csv = CsvReportExporter().export(
                                engine.plan,
                                engine.get_progress(),
                                engine.get_summary(),
                            )
                            _write_atomic_text(target_path, rendered_csv)
                        else:
                            target_path = export_path
                            engine.export_report(target_path)

                    exported_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
                    size = target_path.stat().st_size if target_path.exists() else 0
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "output_path": str(target_path),
                            "format": export_format,
                            "exported_at": exported_at,
                            "bytes": size,
                        },
                    )
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            except Exception:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Internal server error"})

        def _is_same_origin(self) -> bool:
            origin = self.headers.get("Origin")
            if not origin:
                return True
            parsed_origin = urlparse(origin)
            host_header = (self.headers.get("Host") or "").strip().lower()
            return parsed_origin.netloc.lower() == host_header

        def _drain_bounded(self, max_bytes: int = 4 * 1024 * 1024) -> None:
            """Drain a bounded unread POST body so clients receive error JSON cleanly."""
            raw_len = self.headers.get("Content-Length", "0")
            try:
                remaining = int(raw_len)
            except ValueError:
                return
            if remaining <= 0:
                return
            to_read = min(remaining, max_bytes)
            chunk_size = 65536
            while to_read > 0:
                chunk = self.rfile.read(min(chunk_size, to_read))
                if not chunk:
                    break
                to_read -= len(chunk)

        def _read_body(self) -> bytes | None:
            raw_len = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_len)
            except ValueError:
                self.close_connection = True
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."}, close_conn=True)
                return None
            if length < 0:
                self.close_connection = True
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."}, close_conn=True)
                return None
            if length > MAX_REQUEST_BYTES:
                self._drain_bounded()
                self.close_connection = True
                self._send_json(
                    HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                    {"error": f"Request body exceeds {MAX_REQUEST_BYTES} bytes."},
                    close_conn=True,
                )
                return None
            return self.rfile.read(length) if length > 0 else b""

        def _parse_json_object(self, raw: bytes) -> dict[str, Any]:
            if not raw:
                raise ValueError("Request body must be a JSON object.")
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Malformed JSON payload.") from exc
            if not isinstance(parsed, dict):
                raise ValueError("Request body must be a JSON object.")
            return parsed

        def log_message(self, format: str, *args: Any) -> None:
            # Keep terminal output quiet during interactive use.
            return

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any], close_conn: bool = False) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self._send(status, raw, "application/json; charset=utf-8", cache_control="no-store", close_conn=close_conn)

        def _send(
            self,
            status: HTTPStatus,
            body: bytes,
            content_type: str,
            cache_control: str = "no-store",
            close_conn: bool = False,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", SECURITY_CSP)
            self.send_header("Cache-Control", cache_control)
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            if close_conn:
                self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

    return DashboardHandler


def create_server(
    engine: PlannerEngine,
    host: str = "127.0.0.1",
    port: int = 8765,
    export_path: str | Path = "MY_PROGRESS.md",
    tutors_path: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Instantiate the local dashboard HTTP server."""
    resolved_tutors = Path(tutors_path) if tutors_path is not None else None
    handler = make_handler(engine, Path(export_path), tutors_path=resolved_tutors)
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server
