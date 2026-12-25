"""Zero-dependency local web dashboard powered by PlannerEngine."""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from aiml_planner.core.engine import PlannerEngine
from aiml_planner.models import TaskCategory, TaskStatus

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
    gap: 4px;
    padding: 3px 9px;
    border-radius: 7px;
    font-size: 0.76rem;
    font-weight: 500;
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
  }
  @media (max-width: 440px) {
    .stats-grid { grid-template-columns: 1fr; }
    .month-grid { grid-template-columns: 1fr 1fr; gap: 6px; }
    .brand-text h1 { font-size: 1rem; }
    .cat-row { grid-template-columns: 76px minmax(0, 1fr) 74px; gap: 6px; }
    .heatmap-row { grid-template-columns: 30px repeat(4, minmax(0, 1fr)); gap: 4px; }
    .heatmap-month-lbl { font-size: 0.68rem; }
    .heat-cell { padding: 0 5px; font-size: 0.68rem; height: 26px; }
    .tab-btn { padding: 6px 9px; font-size: 0.79rem; }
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
      </div>
      <button id="theme-toggle" class="btn btn-icon" type="button" aria-label="Switch to dark theme" aria-pressed="false" title="Toggle light / dark theme">
        <svg id="theme-icon-sun" class="hidden" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
        <svg id="theme-icon-moon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
      </button>
      <button id="export-btn" class="btn btn-primary" type="button">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        <span id="export-btn-label">Export ROADMAP.md</span>
      </button>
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
        <h2>24-Week Roadmap Heatmap</h2>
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
          <h2 style="margin:0;font-size:1.05rem;">Dated 6-Month Study Schedule</h2>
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
          <button id="sched-generate-btn" class="btn btn-primary btn-sm" type="button" style="height:31px">Generate</button>
        </div>
      </div>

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
</main>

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
  let selectedMonth = 1;
  let statusFilter = "all";
  let categoryFilter = "all";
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
        return `<a class="res-link" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(href)}"><span class="res-link-text">${escapeHtml(label)}</span>${EXT_ICON}</a>`;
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
          html += `<a class="res-link" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(href)}"><span class="res-link-text">${escapeHtml(shortLabel)}</span>${EXT_ICON}</a>`;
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

    document.getElementById("plan-title").textContent = STATE.plan.name;
    document.getElementById("plan-subtitle").textContent =
      `Target: ${STATE.plan.target_role} · ${STATE.plan.duration_months} months · ${STATE.summary.total_hours.toFixed(1)} hrs`;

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
        <div class="stat-sub" style="margin-top:10px;font-weight:600;color:var(--accent-text)">Focus: Week ${s.current_week} · Month ${curMonth}</div>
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
      list.innerHTML = `<div class="stat-sub">Every task in your 6-month roadmap is complete. Huge milestone!</div>`;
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
          <div class="month-name">All 6 Months</div>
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
           <span>${escapeHtml(t.notes)}</span>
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
          ${t.deliverable ? `<div class="task-detail"><strong>Deliverable:</strong> ${escapeHtml(t.deliverable)}</div>` : ""}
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
                <p class="week-goal">${escapeHtml(week.goal)}</p>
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

  function switchView(view) {
    currentView = view;
    const isRoadmap = view === "roadmap";
    document.getElementById("view-roadmap").classList.toggle("hidden", !isRoadmap);
    document.getElementById("view-schedule").classList.toggle("hidden", isRoadmap);
    const tRoad = document.getElementById("tab-roadmap");
    const tSched = document.getElementById("tab-schedule");
    tRoad.classList.toggle("active", isRoadmap);
    tRoad.setAttribute("aria-selected", String(isRoadmap));
    tSched.classList.toggle("active", !isRoadmap);
    tSched.setAttribute("aria-selected", String(!isRoadmap));
    if (!isRoadmap) loadSchedule();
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

  async function exportRoadmap() {
    const btn = document.getElementById("export-btn");
    const lbl = document.getElementById("export-btn-label");
    btn.disabled = true;
    lbl.textContent = "Exporting…";
    try {
      const data = await apiFetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      lastExportPath = data.output_path || "ROADMAP.md";
      const ts = data.exported_at ? new Date(data.exported_at).toLocaleTimeString() : new Date().toLocaleTimeString();
      document.getElementById("export-banner-text").textContent = `Exported ${lastExportPath} at ${ts}`;
      document.getElementById("export-banner").classList.remove("hidden");
      showToast(`Exported to ${lastExportPath}`);
    } catch (err) {
      showErrorBanner(`Export failed: ${err.message}`);
      showToast(`Export failed: ${err.message}`, { error: true });
    } finally {
      btn.disabled = false;
      lbl.textContent = "Export ROADMAP.md";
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
    document.getElementById("export-btn").addEventListener("click", exportRoadmap);
    document.getElementById("sched-generate-btn").addEventListener("click", loadSchedule);
    document.getElementById("error-retry-btn").addEventListener("click", () => {
      if (currentView === "schedule") loadSchedule();
      else refreshAll();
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
      }
    });

    document.body.addEventListener("change", (e) => {
      const check = e.target.closest("[data-check-task]");
      if (check) {
        updateTask(check.dataset.checkTask, check.checked ? "done" : "todo");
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
      // Global "/" shortcut to focus search
      if (e.key === "/" && !e.ctrlKey && !e.metaKey && !e.altKey) {
        const tag = (document.activeElement && document.activeElement.tagName) || "";
        if (!["INPUT", "TEXTAREA", "SELECT"].includes(tag) && currentView === "roadmap") {
          e.preventDefault();
          document.getElementById("search-input").focus();
        }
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
            done_dates.add(dt.date())
        except ValueError:
            continue

    if not done_dates:
        return 0

    today = datetime.now(timezone.utc).date()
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


def make_handler(engine: PlannerEngine, export_path: Path) -> type[BaseHTTPRequestHandler]:
    """Create an HTTP request handler bound to a PlannerEngine instance."""

    class DashboardHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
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
                    payload = build_state_payload(engine, daily_hours=hours)
                    self._send_json(HTTPStatus.OK, payload)
                    return

                if parsed.path == "/api/schedule":
                    start_str = qs.get("start", [date.today().isoformat()])[0]
                    hours = _parse_bounded_float(qs.get("hours", ["2.0"])[0], "hours", 0.5, 24.0)
                    days = _parse_bounded_int(qs.get("days", ["6"])[0], "days", 1, 7)
                    try:
                        start = date.fromisoformat(start_str)
                    except ValueError as exc:
                        raise ValueError("Invalid start date: expected YYYY-MM-DD.") from exc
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

            if not self._is_same_origin():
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

                if parsed.path == "/api/export":
                    raw = self._read_body()
                    if raw is None:
                        return
                    # Preserve backwards compatibility for empty / "{}" POST without explicit header.
                    stripped = raw.strip()
                    if stripped and stripped != b"{}":
                        media_type = _content_type_media(self.headers.get("Content-Type"))
                        if media_type != "application/json":
                            self._send_json(
                                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                                {"error": "Content-Type must be application/json."},
                            )
                            return
                        self._parse_json_object(stripped)

                    engine.export_report(export_path)
                    exported_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
                    size = export_path.stat().st_size if export_path.exists() else 0
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "output_path": str(export_path),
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
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", SECURITY_CSP)
            self.send_header("Cache-Control", cache_control)
            if close_conn:
                self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

    return DashboardHandler


def create_server(
    engine: PlannerEngine,
    host: str = "127.0.0.1",
    port: int = 8765,
    export_path: str | Path = "ROADMAP.md",
) -> ThreadingHTTPServer:
    """Instantiate the local dashboard HTTP server."""
    handler = make_handler(engine, Path(export_path))
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server
