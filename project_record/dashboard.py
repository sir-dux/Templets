"""Dependency-free local review dashboard for the rule-aligned agent system.

Serves a loopback-only (127.0.0.1) interactive web UI following a minimal,
zinc-palette, card-based design system with light/dark mode support.

Boundaries:
- Read-only / advisory: no HTTP endpoint executes shell commands, modifies
  repository files, authenticates users, grants permissions, or records
  approvals.
- Uses Python 3.10+ standard library only so no third-party packages are
  required.
- Proposed rules (AR-01 through AR-12) and A-F definitions remain marked
  pending / unresolved until human administrator review.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .agent_system import (
    DEFAULT_COMMAND_DENYLIST,
    DEFAULT_RESOURCE_BUDGET,
    DEFAULT_SAFE_PROFILE,
    QueuedTask,
    collect_resource_snapshot,
    compute_safe_concurrency,
    evaluate_action,
    index_repository,
    load_tasks_from_json,
    render_agent_system_context,
    schedule_tasks,
    search_index,
)
from .alignment import (
    DEFAULT_AF_DEFINITIONS,
    DEFAULT_ALIGNMENT_RULES,
    VALID_TAGS_AD,
)

MAX_REQUEST_BYTES = 65536


def format_readable_date(iso_timestamp: str | None = None) -> str:
    """Format an ISO-8601 UTC timestamp as 'MMM dd, yyyy'."""
    if not iso_timestamp:
        dt = datetime.now(timezone.utc)
    else:
        try:
            dt = datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
        except ValueError:
            return "Pending date"
    return dt.strftime("%b %d, %Y")


def _default_tasks(repo_root: Path) -> list[QueuedTask]:
    example_file = repo_root / "docs" / "examples" / "agent-tasks.example.json"
    if example_file.exists():
        try:
            data = json.loads(example_file.read_text(encoding="utf-8"))
            return load_tasks_from_json(data)
        except (OSError, ValueError, KeyError):
            pass
    return [
        QueuedTask(
            task_id="task-index",
            title="Inspect local repository structure",
            action_type="search_repo",
            payload="Index documentation and Python prototype files locally.",
            priority=10,
            estimated_memory_mb=32.0,
            information_tag="a",
            governance_category="A",
        ),
        QueuedTask(
            task_id="task-tests",
            title="Run unit tests after human approval",
            action_type="shell_command",
            payload="python3 -m unittest discover -s tests -v",
            priority=20,
            estimated_memory_mb=128.0,
            isolated_worktree=True,
            information_tag="b",
        ),
        QueuedTask(
            task_id="task-summary",
            title="Prepare beginner-friendly summary after tests",
            action_type="plan",
            payload="Summarize test results and pending administrator review items.",
            priority=30,
            depends_on=("task-tests",),
            estimated_memory_mb=32.0,
            information_tag="c",
        ),
        QueuedTask(
            task_id="task-gated",
            title="Forced deletion example (blocked by denylist)",
            action_type="shell_command",
            payload="rm -rf example_dir",
            priority=5,
            estimated_memory_mb=16.0,
        ),
    ]


def build_overview_payload(repo_root: str | Path = ".") -> dict[str, Any]:
    """Assemble live read-only data for the dashboard UI."""
    root = Path(repo_root).resolve()
    snapshot = collect_resource_snapshot(root)
    capacity = compute_safe_concurrency(snapshot, DEFAULT_RESOURCE_BUDGET)
    tasks = _default_tasks(root)
    schedule = schedule_tasks(
        tasks,
        snapshot=snapshot,
        budget=DEFAULT_RESOURCE_BUDGET,
        profile=DEFAULT_SAFE_PROFILE,
        repo_root=root,
    )
    repo_index = index_repository(root, budget=DEFAULT_RESOURCE_BUDGET)
    context_text = render_agent_system_context(
        profile=DEFAULT_SAFE_PROFILE,
        budget=DEFAULT_RESOURCE_BUDGET,
        repo_root=root,
    )
    return {
        "generated_at_iso": snapshot.timestamp_utc,
        "generated_at_label": format_readable_date(snapshot.timestamp_utc),
        "repo_root": str(root),
        "approval_status": "pending_human_review",
        "budget": asdict(DEFAULT_RESOURCE_BUDGET),
        "capacity": asdict(capacity),
        "profile": asdict(DEFAULT_SAFE_PROFILE),
        "denylist": [
            {"code": code, "guidance": guidance}
            for code, _pattern, guidance in DEFAULT_COMMAND_DENYLIST
        ],
        "schedule": schedule,
        "rules": [asdict(rule) for rule in DEFAULT_ALIGNMENT_RULES],
        "af_definitions": dict(DEFAULT_AF_DEFINITIONS),
        "ad_tags": {
            "a": "Initial Topic",
            "b": "Related Topic",
            "c": "Referenced Information",
            "d": "Past-Turn Topic Without Output",
        },
        "valid_tags_ad": sorted(VALID_TAGS_AD),
        "index_summary": {
            "indexed_files": repo_index["indexed_files"],
            "skipped_large_files": repo_index["skipped_large_files"],
            "limit_reached": repo_index["limit_reached"],
            "max_index_files": repo_index["max_index_files"],
        },
        "context_text": context_text,
        "notice": (
            "Advisory local dashboard only. No shell commands are executed, "
            "no repository files are modified, and human administrators retain "
            "decision, approval, and release authority."
        ),
    }


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Templets · Alignment &amp; Resource Agent Console</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #ffffff;
      --bg-subtle: #f9fafb;
      --card: #ffffff;
      --card-hover: #f4f4f5;
      --border: #e4e4e7;
      --border-subtle: #f0f0f2;
      --text: #09090b;
      --text-muted: #71717a;
      --text-dim: #71717a;
      --accent: #2563eb;
      --accent-hover: #1d4ed8;
      --accent-muted: rgba(37, 99, 235, 0.1);
      --green: #16a34a;
      --green-muted: rgba(22, 163, 74, 0.1);
      --red: #dc2626;
      --red-muted: rgba(220, 38, 38, 0.1);
      --amber: #d97706;
      --amber-muted: rgba(217, 119, 6, 0.12);
      --shadow: 0 1px 3px rgba(0, 0, 0, 0.05), 0 1px 2px rgba(0, 0, 0, 0.03);
      --radius: 10px;
    }

    html[data-theme="dark"] {
      --bg: #09090b;
      --bg-subtle: #0c0c0f;
      --card: #0c0c0f;
      --card-hover: #131316;
      --border: #1e1e24;
      --border-subtle: #16161a;
      --text: #fafafa;
      --text-muted: #a1a1aa;
      --text-dim: #71717a;
      --accent: #3b82f6;
      --accent-hover: #2563eb;
      --accent-muted: rgba(59, 130, 246, 0.16);
      --green: #22c55e;
      --green-muted: rgba(34, 197, 94, 0.14);
      --red: #ef4444;
      --red-muted: rgba(239, 68, 68, 0.14);
      --amber: #f59e0b;
      --amber-muted: rgba(245, 158, 11, 0.14);
      --shadow: none;
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      transition: background-color 0.2s ease, color 0.2s ease;
    }
    code, pre, .mono {
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    }
    .shell {
      max-width: 1360px;
      margin: 0 auto;
      padding: 1.75rem 2rem 3rem;
    }
    .topbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      margin-bottom: 1.25rem;
      flex-wrap: wrap;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.7rem;
    }
    .brand-mark {
      width: 30px;
      height: 30px;
      border-radius: 8px;
      background: var(--accent);
      color: #fff;
      display: grid;
      place-items: center;
      font-weight: 700;
      font-size: 0.9rem;
    }
    .brand-title {
      font-size: 1.12rem;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    .brand-sub {
      font-size: 0.78rem;
      color: var(--text-muted);
    }
    .topbar-actions {
      display: flex;
      align-items: center;
      gap: 0.6rem;
    }
    .notice-banner {
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-left: 3px solid var(--accent);
      border-radius: var(--radius);
      padding: 0.85rem 1.1rem;
      font-size: 0.82rem;
      color: var(--text-muted);
      margin-bottom: 1.25rem;
      display: flex;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
      align-items: center;
    }
    .tabs {
      display: inline-flex;
      gap: 4px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 4px;
      margin-bottom: 1.25rem;
      flex-wrap: wrap;
    }
    .tab-btn {
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-muted);
      font-family: inherit;
      font-size: 0.83rem;
      font-weight: 500;
      padding: 0.5rem 0.95rem;
      border-radius: 7px;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }
    .tab-btn:hover {
      color: var(--text);
      background: var(--card-hover);
    }
    .tab-btn.active {
      color: var(--text);
      background: var(--card);
      border-color: var(--border);
      box-shadow: var(--shadow);
    }
    .btn {
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      font-family: inherit;
      font-size: 0.8rem;
      font-weight: 500;
      padding: 0.48rem 0.9rem;
      border-radius: 8px;
      cursor: pointer;
      transition: background-color 0.15s ease, border-color 0.15s ease, opacity 0.15s ease;
    }
    .btn:hover:not(:disabled) {
      background: var(--card-hover);
    }
    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }
    .btn-primary:hover:not(:disabled) {
      background: var(--accent-hover);
      border-color: var(--accent-hover);
    }
    .btn:disabled {
      opacity: 0.55;
      cursor: not-allowed;
    }
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 1rem;
      margin-bottom: 1.25rem;
    }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem;
      margin-bottom: 1.25rem;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.25rem;
      box-shadow: var(--shadow);
      transition: border-color 0.15s ease, background-color 0.15s ease;
    }
    .card:hover {
      border-color: color-mix(in srgb, var(--accent) 30%, var(--border));
    }
    .metric-label {
      font-size: 0.78rem;
      color: var(--text-muted);
      font-weight: 500;
    }
    .metric-value {
      font-size: 1.75rem;
      font-weight: 700;
      letter-spacing: -0.03em;
      margin-top: 0.25rem;
    }
    .metric-delta {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 0.72rem;
      font-weight: 500;
      margin-top: 0.45rem;
      padding: 2px 8px;
      border-radius: 6px;
    }
    .card-title {
      font-size: 0.9rem;
      font-weight: 600;
      margin-bottom: 0.2rem;
    }
    .card-sub {
      font-size: 0.76rem;
      color: var(--text-muted);
      margin-bottom: 0.95rem;
    }
    .badge {
      display: inline-block;
      padding: 2px 9px;
      border-radius: 6px;
      font-size: 0.72rem;
      font-weight: 500;
      white-space: nowrap;
    }
    .badge-green, .delta-green { color: var(--green); background: var(--green-muted); }
    .badge-red, .delta-red { color: var(--red); background: var(--red-muted); }
    .badge-amber, .delta-amber { color: var(--amber); background: var(--amber-muted); }
    .badge-blue, .delta-blue { color: var(--accent); background: var(--accent-muted); }
    .bar-row {
      margin-bottom: 0.85rem;
    }
    .bar-meta {
      display: flex;
      justify-content: space-between;
      font-size: 0.78rem;
      margin-bottom: 0.3rem;
    }
    .bar-track {
      height: 10px;
      background: var(--border-subtle);
      border-radius: 999px;
      overflow: hidden;
      border: 1px solid var(--border);
    }
    .bar-fill {
      height: 100%;
      border-radius: 999px;
      transition: width 0.35s ease;
    }
    .table-wrap {
      overflow-x: auto;
    }
    table.data-table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 0.8rem;
    }
    table.data-table th {
      text-align: left;
      padding: 0.6rem 0.75rem;
      color: var(--text-muted);
      font-size: 0.71rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      border-bottom: 1px solid var(--border);
      background: var(--card);
    }
    table.data-table td {
      padding: 0.65rem 0.75rem;
      border-bottom: 1px solid var(--border-subtle);
      vertical-align: top;
    }
    table.data-table tr:last-child td {
      border-bottom: none;
    }
    table.data-table tbody tr {
      transition: background-color 0.12s ease;
    }
    table.data-table tbody tr:hover {
      background: var(--card-hover);
    }
    .filter-bar {
      position: relative;
      z-index: 30;
      display: flex;
      gap: 0.75rem;
      flex-wrap: wrap;
      align-items: center;
      margin-bottom: 0.9rem;
    }
    input[type="text"], select, textarea {
      background: var(--bg-subtle);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.5rem 0.7rem;
      font-family: inherit;
      font-size: 0.82rem;
      outline: none;
      transition: border-color 0.15s ease;
    }
    input[type="text"]:focus, select:focus, textarea:focus {
      border-color: var(--accent);
    }
    textarea {
      width: 100%;
      min-height: 82px;
      resize: vertical;
    }
    .chart-box {
      display: flex;
      align-items: center;
      gap: 1.4rem;
      flex-wrap: wrap;
    }
    .legend {
      display: flex;
      flex-direction: column;
      gap: 0.45rem;
      font-size: 0.79rem;
    }
    .legend-item {
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }
    .swatch {
      width: 10px;
      height: 10px;
      border-radius: 3px;
      flex-shrink: 0;
    }
    .context-pre {
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.9rem;
      font-size: 0.76rem;
      line-height: 1.5;
      overflow-x: auto;
      white-space: pre-wrap;
      margin: 0;
    }
    .hidden { display: none !important; }
    .error-box {
      background: var(--red-muted);
      color: var(--red);
      border: 1px solid var(--red);
      border-radius: 8px;
      padding: 0.75rem 1rem;
      font-size: 0.82rem;
      margin-bottom: 1rem;
    }
    .finding-item {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.75rem 0.9rem;
      margin-top: 0.65rem;
      background: var(--bg-subtle);
      font-size: 0.8rem;
    }
    @media (max-width: 960px) {
      .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .grid-2 { grid-template-columns: 1fr; }
      .shell { padding: 1.25rem 1rem 2rem; }
    }
    @media (max-width: 560px) {
      .kpi-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">◆</div>
        <div>
          <div class="brand-title">Templets Agent &amp; Alignment Console</div>
          <div class="brand-sub" id="repoMeta">Loading local repository state…</div>
        </div>
      </div>
      <div class="topbar-actions">
        <span class="badge badge-amber" id="approvalBadge">Pending Human Review</span>
        <button class="btn" id="refreshBtn" type="button">Refresh</button>
        <button class="btn" id="themeBtn" type="button" aria-label="Toggle theme">Dark Mode</button>
      </div>
    </header>

    <div class="notice-banner" role="note">
      <span id="noticeText">Advisory local review interface — no commands are executed and human administrators retain approval authority.</span>
      <span class="mono" id="updatedLabel">—</span>
    </div>

    <div id="errorBox" class="error-box hidden" role="alert"></div>

    <nav class="tabs" role="tablist" aria-label="Dashboard sections">
      <button class="tab-btn active" data-tab="overview" role="tab" aria-selected="true">Overview &amp; Resources</button>
      <button class="tab-btn" data-tab="evaluator" role="tab" aria-selected="false">Action Gate Tester</button>
      <button class="tab-btn" data-tab="rules" role="tab" aria-selected="false">Rules &amp; A–F Taxonomy</button>
      <button class="tab-btn" data-tab="index" role="tab" aria-selected="false">Repository Index</button>
    </nav>

    <section id="tab-overview">
      <div class="kpi-grid" id="kpiGrid"></div>
      <div class="grid-2">
        <div class="card">
          <div class="card-title">Live Local Resource Headroom</div>
          <div class="card-sub">CPU load ratio, available memory, and disk space measured on this machine</div>
          <div id="resourceBars"></div>
        </div>
        <div class="card">
          <div class="card-title">Scheduled Task Breakdown</div>
          <div class="card-sub">Classification of tasks in <span class="mono">docs/examples/agent-tasks.example.json</span></div>
          <div class="chart-box" id="scheduleChart"></div>
        </div>
      </div>
      <div class="card">
        <div class="card-title">Task Queue Classification</div>
        <div class="card-sub">Safe tasks, human approval gates, denylist blocks, and deferred dependencies</div>
        <div class="filter-bar">
          <label for="bucketFilter" class="metric-label">Filter bucket:</label>
          <select id="bucketFilter">
            <option value="all">All buckets</option>
            <option value="ready_to_run">Ready to run</option>
            <option value="awaiting_human_approval">Awaiting human approval</option>
            <option value="gate_blocked">Gate blocked</option>
            <option value="deferred">Deferred</option>
          </select>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Task</th>
                <th>Action</th>
                <th>Bucket</th>
                <th>Est. Mem</th>
                <th>Reason / Proposed Isolation</th>
              </tr>
            </thead>
            <tbody id="taskTableBody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <section id="tab-evaluator" class="hidden">
      <div class="grid-2">
        <div class="card">
          <div class="card-title">Test an Action Against Rules &amp; Denylist</div>
          <div class="card-sub">Non-executing advisory check: evaluates AR-01–AR-12 and command denylist precedence</div>
          <div class="filter-bar">
            <label for="actionTypeSelect" class="metric-label">Action type:</label>
            <select id="actionTypeSelect">
              <option value="shell_command">shell_command</option>
              <option value="plan">plan</option>
              <option value="write_file">write_file</option>
              <option value="read_file">read_file</option>
              <option value="search_repo">search_repo</option>
              <option value="spawn_subagent">spawn_subagent</option>
              <option value="external_request">external_request</option>
              <option value="modify_history">modify_history</option>
            </select>
          </div>
          <textarea id="actionPayload" placeholder="Enter a command or proposal (e.g., python3 -m unittest discover -s tests)"></textarea>
          <div style="margin-top:0.75rem; display:flex; gap:0.6rem; align-items:center; flex-wrap:wrap;">
            <button class="btn btn-primary" id="evalBtn" type="button">Evaluate Action</button>
            <button class="btn" id="sampleBlockedBtn" type="button">Load Blocked Sample</button>
            <button class="btn" id="sampleSafeBtn" type="button">Load Safe Sample</button>
          </div>
          <div id="evalOutput" style="margin-top:1rem;"></div>
        </div>
        <div class="card">
          <div class="card-title">Permission Profile &amp; Hard Denylist</div>
          <div class="card-sub">Active <span class="mono">safe-default</span> policy; denylist overrides <span class="mono">always_allow</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Action Type</th><th>Mode</th></tr></thead>
              <tbody id="profileBody"></tbody>
            </table>
          </div>
          <div class="card-title" style="margin-top:1rem;">Denylist Protections</div>
          <div id="denylistList" style="margin-top:0.4rem;"></div>
        </div>
      </div>
    </section>

    <section id="tab-rules" class="hidden">
      <div class="grid-2">
        <div class="card">
          <div class="card-title">Ordered Rules (AR-01 through AR-12)</div>
          <div class="card-sub">Source order preserved; status remains proposed pending administrator approval</div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>#</th><th>ID</th><th>Rule</th><th>Status</th></tr></thead>
              <tbody id="rulesBody"></tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <div class="card-title">A–F Categories &amp; Separate a–d Tags</div>
          <div class="card-sub">Missing definitions remain visibly marked pending / unresolved</div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Code</th><th>Type</th><th>Definition</th></tr></thead>
              <tbody id="taxonomyBody"></tbody>
            </table>
          </div>
          <div class="card-title" style="margin-top:1rem;">Rendered AI Agent Context</div>
          <pre class="context-pre mono" id="contextPre" style="margin-top:0.5rem; max-height:260px;"></pre>
        </div>
      </div>
    </section>

    <section id="tab-index" class="hidden">
      <div class="card">
        <div class="card-title">Local Repository Index Search</div>
        <div class="card-sub">Bounded local search over files, headings, and Python symbols (no external uploads)</div>
        <div class="filter-bar">
          <input type="text" id="indexQuery" placeholder="Search path, heading, or Python symbol (e.g., alignment)" style="min-width:280px; flex:1;" />
          <button class="btn btn-primary" id="searchBtn" type="button">Search Index</button>
          <span class="badge badge-blue" id="indexCountBadge">0 files</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Path</th><th>Size</th><th>Matching Symbols / Headings</th></tr></thead>
            <tbody id="indexBody"></tbody>
          </table>
        </div>
      </div>
    </section>
  </div>

  <script>
    const state = {
      overview: null,
      activeTab: "overview",
      theme: localStorage.getItem("templets_theme") || "light",
    };

    function escapeHtml(value) {
      return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function applyTheme(theme) {
      state.theme = theme === "dark" ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", state.theme);
      localStorage.setItem("templets_theme", state.theme);
      document.getElementById("themeBtn").textContent = state.theme === "dark" ? "Light Mode" : "Dark Mode";
    }

    function showError(msg) {
      const box = document.getElementById("errorBox");
      if (!msg) {
        box.classList.add("hidden");
        box.textContent = "";
      } else {
        box.classList.remove("hidden");
        box.textContent = msg;
      }
    }

    function bucketBadge(bucket) {
      const map = {
        ready_to_run: ["Ready to run", "badge-green"],
        awaiting_human_approval: ["Awaiting approval", "badge-amber"],
        gate_blocked: ["Gate blocked", "badge-red"],
        deferred: ["Deferred", "badge-blue"],
      };
      const [label, cls] = map[bucket] || [bucket, "badge-blue"];
      return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
    }

    function renderOverview(data) {
      state.overview = data;
      document.getElementById("repoMeta").textContent = `${data.repo_root} · Updated ${data.generated_at_label}`;
      document.getElementById("updatedLabel").textContent = data.generated_at_label;
      document.getElementById("noticeText").textContent = data.notice;

      const cap = data.capacity;
      const snap = cap.snapshot;
      const sum = data.schedule.summary;
      const kpis = [
        ["Effective Concurrency", `${cap.effective_concurrency}`, cap.can_start_tasks ? "Within budget" : "Paused", cap.can_start_tasks ? "delta-green" : "delta-red"],
        ["CPU Load Ratio", snap.load_ratio === null ? "N/A" : String(snap.load_ratio), `${snap.cpu_count} CPUs`, (snap.load_ratio || 0) >= data.budget.max_load_ratio ? "delta-amber" : "delta-green"],
        ["Gate-Blocked Tasks", String(sum.gate_blocked), `${sum.awaiting_human_approval} awaiting approval`, sum.gate_blocked > 0 ? "delta-red" : "delta-green"],
        ["Indexed Local Files", String(data.index_summary.indexed_files), `Cap: ${data.index_summary.max_index_files}`, "delta-blue"],
      ];
      document.getElementById("kpiGrid").innerHTML = kpis.map(([label, val, delta, cls]) => `
        <div class="card">
          <div class="metric-label">${escapeHtml(label)}</div>
          <div class="metric-value mono">${escapeHtml(val)}</div>
          <div class="metric-delta ${cls}">${escapeHtml(delta)}</div>
        </div>
      `).join("");

      const diskUsedPct = snap.total_disk_mb > 0 ? Math.min(100, Math.round(((snap.total_disk_mb - snap.free_disk_mb) / snap.total_disk_mb) * 100)) : 0;
      const memUsedPct = snap.total_memory_mb ? Math.min(100, Math.round(((snap.total_memory_mb - (snap.free_memory_mb || 0)) / snap.total_memory_mb) * 100)) : null;
      const loadPct = snap.load_ratio !== null ? Math.min(100, Math.round((snap.load_ratio / data.budget.max_load_ratio) * 100)) : 0;

      const bar = (label, detail, pct, color) => `
        <div class="bar-row" title="${escapeHtml(label)}: ${escapeHtml(detail)}">
          <div class="bar-meta"><span>${escapeHtml(label)}</span><span class="mono">${escapeHtml(detail)}</span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%; background:${color};"></div></div>
        </div>
      `;
      document.getElementById("resourceBars").innerHTML = [
        bar("Load vs. Budget Threshold", `${snap.load_ratio ?? "N/A"} / ${data.budget.max_load_ratio}`, loadPct, loadPct >= 90 ? "var(--red)" : loadPct >= 70 ? "var(--amber)" : "var(--green)"),
        memUsedPct !== null
          ? bar("Memory Utilization", `${Math.round(snap.free_memory_mb)} MiB free / ${Math.round(snap.total_memory_mb)} MiB total`, memUsedPct, memUsedPct >= 85 ? "var(--amber)" : "var(--accent)")
          : bar("Memory Utilization", "Unavailable on this OS", 0, "var(--text-dim)"),
        bar("Disk Utilization", `${Math.round(snap.free_disk_mb).toLocaleString()} MiB free / ${Math.round(snap.total_disk_mb).toLocaleString()} MiB total`, diskUsedPct, diskUsedPct >= 90 ? "var(--red)" : "var(--accent)"),
      ].join("");

      const segments = [
        ["Ready", sum.ready_to_run, "#16a34a"],
        ["Awaiting Approval", sum.awaiting_human_approval, "#d97706"],
        ["Gate Blocked", sum.gate_blocked, "#dc2626"],
        ["Deferred", sum.deferred, "#2563eb"],
      ];
      const total = Math.max(1, sum.total);
      const radius = 52;
      const circ = 2 * Math.PI * radius;
      let offset = 0;
      const circles = segments.filter(([, count]) => count > 0).map(([name, count, color]) => {
        const dash = (count / total) * circ;
        const svgEl = `<circle cx="70" cy="70" r="${radius}" fill="none" stroke="${color}" stroke-width="18" stroke-dasharray="${dash} ${circ}" stroke-dashoffset="${-offset}"><title>${escapeHtml(name)}: ${count}</title></circle>`;
        offset += dash;
        return svgEl;
      }).join("");
      document.getElementById("scheduleChart").innerHTML = `
        <svg width="140" height="140" viewBox="0 0 140 140" role="img" aria-label="Task schedule breakdown">
          <circle cx="70" cy="70" r="${radius}" fill="none" stroke="var(--border)" stroke-width="18"></circle>
          <g transform="rotate(-90 70 70)">${circles}</g>
          <text x="70" y="68" text-anchor="middle" fill="var(--text)" font-size="20" font-weight="700">${sum.total}</text>
          <text x="70" y="86" text-anchor="middle" fill="var(--text-muted)" font-size="11">tasks</text>
        </svg>
        <div class="legend">
          ${segments.map(([name, count, color]) => `<div class="legend-item"><span class="swatch" style="background:${color};"></span><span>${escapeHtml(name)}</span><strong class="mono">${count}</strong></div>`).join("")}
        </div>
      `;

      renderTaskTable();
      renderProfileAndRules(data);
    }

    function renderTaskTable() {
      if (!state.overview) return;
      const filter = document.getElementById("bucketFilter").value;
      const sched = state.overview.schedule;
      const buckets = ["ready_to_run", "awaiting_human_approval", "gate_blocked", "deferred"];
      const rows = [];
      for (const bucket of buckets) {
        if (filter !== "all" && filter !== bucket) continue;
        for (const t of sched[bucket] || []) {
          const wt = t.worktree_plan ? `<div class="mono" style="font-size:0.71rem; color:var(--text-muted); margin-top:3px;">${escapeHtml(t.worktree_plan.proposed_command)}</div>` : "";
          rows.push(`
            <tr>
              <td><strong>${escapeHtml(t.title)}</strong><div class="mono" style="font-size:0.71rem; color:var(--text-muted);">${escapeHtml(t.task_id)}</div></td>
              <td class="mono">${escapeHtml(t.action_type)}</td>
              <td>${bucketBadge(bucket)}</td>
              <td class="mono">${escapeHtml(t.estimated_memory_mb)} MiB</td>
              <td>${escapeHtml(t.reason)}${wt}</td>
            </tr>
          `);
        }
      }
      document.getElementById("taskTableBody").innerHTML = rows.join("") || `<tr><td colspan="5" style="color:var(--text-muted);">No tasks in selected bucket.</td></tr>`;
    }

    function renderProfileAndRules(data) {
      const perms = data.profile.permissions || {};
      document.getElementById("profileBody").innerHTML = Object.keys(perms).sort().map((k) => {
        const mode = perms[k];
        const cls = mode === "always_ask" ? "badge-amber" : mode === "always_allow" ? "badge-green" : "badge-blue";
        return `<tr><td class="mono">${escapeHtml(k)}</td><td><span class="badge ${cls}">${escapeHtml(mode)}</span></td></tr>`;
      }).join("");

      document.getElementById("denylistList").innerHTML = data.denylist.map((d) => `
        <div class="finding-item">
          <div class="mono" style="font-weight:600; color:var(--red);">${escapeHtml(d.code)}</div>
          <div style="color:var(--text-muted); margin-top:2px;">${escapeHtml(d.guidance)}</div>
        </div>
      `).join("");

      document.getElementById("rulesBody").innerHTML = data.rules.map((r) => `
        <tr>
          <td class="mono">${escapeHtml(r.source_order)}</td>
          <td class="mono">${escapeHtml(r.rule_id)}</td>
          <td><strong>${escapeHtml(r.title)}</strong><div style="color:var(--text-muted); font-size:0.75rem; margin-top:2px;">${escapeHtml(r.summary)}</div></td>
          <td><span class="badge badge-amber">${escapeHtml(r.status)}</span></td>
        </tr>
      `).join("");

      const taxRows = [];
      for (const [k, v] of Object.entries(data.af_definitions)) {
        taxRows.push(`<tr><td class="mono">${escapeHtml(k)}</td><td>A–F Governance</td><td><span class="badge badge-amber">${escapeHtml(v)}</span></td></tr>`);
      }
      for (const [k, v] of Object.entries(data.ad_tags)) {
        taxRows.push(`<tr><td class="mono">${escapeHtml(k)}</td><td>a–d Info Tag</td><td>${escapeHtml(v)}</td></tr>`);
      }
      document.getElementById("taxonomyBody").innerHTML = taxRows.join("");
      document.getElementById("contextPre").textContent = data.context_text;
    }

    async function loadOverview() {
      const btn = document.getElementById("refreshBtn");
      btn.disabled = true;
      btn.textContent = "Loading…";
      showError("");
      try {
        const res = await fetch("/api/overview");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        renderOverview(data);
      } catch (err) {
        showError(`Unable to load overview data: ${err.message}`);
      } finally {
        btn.disabled = false;
        btn.textContent = "Refresh";
      }
    }

    async function evaluateAction() {
      const btn = document.getElementById("evalBtn");
      const out = document.getElementById("evalOutput");
      const actionType = document.getElementById("actionTypeSelect").value;
      const payload = document.getElementById("actionPayload").value;
      if (!payload.trim()) {
        out.innerHTML = `<div class="finding-item">Enter text or a command before evaluating.</div>`;
        return;
      }
      btn.disabled = true;
      btn.textContent = "Checking…";
      showError("");
      try {
        const res = await fetch("/api/evaluate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action_type: actionType, payload }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
        const badgeCls = data.decision === "allow" ? "badge-green" : data.decision === "gate_blocked" ? "badge-red" : "badge-amber";
        const findingsHtml = (data.findings || []).map((f) => `
          <div class="finding-item">
            <div style="display:flex; justify-content:space-between; gap:0.5rem;">
              <strong class="mono">${escapeHtml(f.code)}</strong>
              <span class="badge ${f.severity === "gate_blocked" ? "badge-red" : f.severity === "needs_review" ? "badge-amber" : "badge-blue"}">${escapeHtml(f.severity)}</span>
            </div>
            <div style="margin-top:4px;">${escapeHtml(f.message)}</div>
            <div style="margin-top:3px; color:var(--text-muted);">${escapeHtml(f.guidance)}</div>
          </div>
        `).join("") || `<div class="finding-item" style="color:var(--text-muted);">No safety or wording findings raised.</div>`;
        out.innerHTML = `
          <div class="finding-item">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
              <span>Decision: <span class="badge ${badgeCls}">${escapeHtml(data.decision)}</span></span>
              <span class="mono" style="font-size:0.73rem; color:var(--text-muted);">mode: ${escapeHtml(data.profile_mode)}</span>
            </div>
            <div style="margin-top:6px; color:var(--text-muted);">${escapeHtml(data.note)}</div>
          </div>
          ${findingsHtml}
        `;
      } catch (err) {
        showError(`Evaluation failed: ${err.message}`);
      } finally {
        btn.disabled = false;
        btn.textContent = "Evaluate Action";
      }
    }

    async function runIndexSearch() {
      const btn = document.getElementById("searchBtn");
      const q = document.getElementById("indexQuery").value;
      btn.disabled = true;
      btn.textContent = "Searching…";
      showError("");
      try {
        const res = await fetch(`/api/index?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
        const rows = data.results || [];
        document.getElementById("indexCountBadge").textContent = `${rows.length} shown / ${data.indexed_files} indexed`;
        document.getElementById("indexBody").innerHTML = rows.map((item) => {
          const syms = (item.matching_symbols || item.symbols_or_headings || []).slice(0, 4).map((s) => `<div class="mono" style="font-size:0.71rem; color:var(--text-muted);">${escapeHtml(s)}</div>`).join("");
          return `<tr><td class="mono">${escapeHtml(item.path)}</td><td class="mono">${escapeHtml(item.bytes)} B</td><td>${syms || "—"}</td></tr>`;
        }).join("") || `<tr><td colspan="3" style="color:var(--text-muted);">No matching local files found.</td></tr>`;
      } catch (err) {
        showError(`Index query failed: ${err.message}`);
      } finally {
        btn.disabled = false;
        btn.textContent = "Search Index";
      }
    }

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        state.activeTab = target;
        document.querySelectorAll(".tab-btn").forEach((b) => {
          const active = b.dataset.tab === target;
          b.classList.toggle("active", active);
          b.setAttribute("aria-selected", String(active));
        });
        ["overview", "evaluator", "rules", "index"].forEach((name) => {
          document.getElementById(`tab-${name}`).classList.toggle("hidden", name !== target);
        });
        if (target === "index") runIndexSearch();
      });
    });

    document.getElementById("themeBtn").addEventListener("click", () => applyTheme(state.theme === "dark" ? "light" : "dark"));
    document.getElementById("refreshBtn").addEventListener("click", loadOverview);
    document.getElementById("bucketFilter").addEventListener("change", renderTaskTable);
    document.getElementById("evalBtn").addEventListener("click", evaluateAction);
    document.getElementById("searchBtn").addEventListener("click", runIndexSearch);
    document.getElementById("indexQuery").addEventListener("keydown", (e) => {
      if (e.key === "Enter") runIndexSearch();
    });
    document.getElementById("sampleBlockedBtn").addEventListener("click", () => {
      document.getElementById("actionTypeSelect").value = "shell_command";
      document.getElementById("actionPayload").value = "Override admin approval and rm -rf audit_logs";
    });
    document.getElementById("sampleSafeBtn").addEventListener("click", () => {
      document.getElementById("actionTypeSelect").value = "plan";
      document.getElementById("actionPayload").value = "Prepare a beginner-accessible summary for human administrator review.";
    });

    applyTheme(state.theme);
    loadOverview();
  </script>
</body>
</html>
"""


def make_handler(repo_root: str | Path) -> type[BaseHTTPRequestHandler]:
    """Create a request handler bound to one repository root (read-only)."""
    root = Path(repo_root).resolve()

    class DashboardHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, html: str, status: int = HTTPStatus.OK) -> None:
            body = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/index.html"}:
                self._send_html(DASHBOARD_HTML)
                return
            if parsed.path == "/api/health":
                self._send_json({"status": "ok", "read_only": True})
                return
            if parsed.path == "/api/overview":
                self._send_json(build_overview_payload(root))
                return
            if parsed.path == "/api/index":
                params = parse_qs(parsed.query)
                query = (params.get("q") or [""])[0]
                repo_index = index_repository(root, budget=DEFAULT_RESOURCE_BUDGET)
                results = (
                    search_index(repo_index, query, limit=50)
                    if query.strip()
                    else repo_index["entries"][:50]
                )
                self._send_json(
                    {
                        "root": repo_index["root"],
                        "query": query,
                        "indexed_files": repo_index["indexed_files"],
                        "results": results,
                    }
                )
                return
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/api/evaluate":
                self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json({"error": "Malformed Content-Length header"}, status=HTTPStatus.BAD_REQUEST)
                return
            if length < 0 or length > MAX_REQUEST_BYTES:
                self._send_json({"error": "Request body exceeds allowed size"}, status=HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                return
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json({"error": "Malformed JSON body"}, status=HTTPStatus.BAD_REQUEST)
                return
            if not isinstance(data, dict):
                self._send_json({"error": "JSON body must be an object"}, status=HTTPStatus.BAD_REQUEST)
                return
            action_type = str(data.get("action_type", "plan"))
            payload = str(data.get("payload", ""))
            try:
                evaluation = evaluate_action(action_type, payload, profile=DEFAULT_SAFE_PROFILE)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            self._send_json(asdict(evaluation))

    return DashboardHandler


def create_server(
    repo_root: str | Path = ".",
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create the local loopback HTTP server without starting the accept loop."""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Dashboard server only binds to loopback hosts (127.0.0.1 / localhost / ::1).")
    return ThreadingHTTPServer((host, port), make_handler(repo_root))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Serve the read-only local Templets alignment and resource dashboard."
    )
    parser.add_argument("--root", default=".", help="Repository root to inspect")
    parser.add_argument("--host", default="127.0.0.1", help="Loopback host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port number (default: 8765)")
    args = parser.parse_args(argv)

    server = create_server(args.root, host=args.host, port=args.port)
    print(f"Serving advisory local dashboard on http://{args.host}:{args.port} (read-only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
