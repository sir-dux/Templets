# Local Alignment & Resource Dashboard

**Status:** Proposed local prototype — pending administrator review and approval.  
**Dependencies:** None (Python 3.10+ standard library only).

## Framework Choice

Because this environment has `/usr/bin/python3` only (without `streamlit`, `plotly`, `pandas`, `pip3`, `node`, or `npm` installed) and [pyproject.toml](../pyproject.toml) declares zero third-party dependencies, this prototype uses Python's built-in `http.server` bound to `127.0.0.1` or `localhost` (loopback). It follows a minimal zinc-palette, card-based layout with light/dark mode support, responsive breakpoints, readable `MMM dd, yyyy` dates, hover transitions, and dropdown stacking (`z-index: 30`). The page uses system fonts and does not request external font or script assets.

If you later want a **Streamlit** (`streamlit`, `plotly`, `pandas`, `numpy`) or **React + Vite** version inside a dedicated virtual environment, confirm the framework choice and package installation approval first.

## Added Files

- [`project_record/dashboard.py`](../project_record/dashboard.py) — Read-only loopback HTTP server and single-page UI backed by `project_record.agent_system` and `project_record.alignment`.
- [`tests/test_dashboard.py`](../tests/test_dashboard.py) — Automated tests covering loopback binding, date formatting, HTML design elements, `/api/overview`, `/api/index`, and `/api/evaluate`.

## Start the Dashboard

```bash
python3 -m project_record.dashboard --port 8765
```

Then open `http://127.0.0.1:8765` in your browser. Press `Ctrl+C` in the terminal to stop the server.

## Sections Included

1. **Overview & Resources** — Live KPI cards, CPU load / memory / disk progress bars, SVG task-schedule donut chart, and filterable task table sourced from [`docs/examples/agent-tasks.example.json`](examples/agent-tasks.example.json).
2. **Action Gate Tester** — Interactive, non-executing form that evaluates any proposed action against `safe-default` permissions, the hard command denylist, and `AR-01`–`AR-12` checks.
3. **Rules & A–F Taxonomy** — Ordered `AR-01`–`AR-12` rules, unresolved `A`–`F` category placeholders, separate `a`–`d` info tags, and the live rendered agent context prompt.
4. **Repository Index** — Resource-bounded local file/heading/symbol search (no external uploads).

## Practical Boundaries

- **Read-only / non-executing:** No endpoint executes shell commands, modifies repository files, authenticates users, grants permissions, or approves decisions.
- **Loopback only:** `create_server` accepts `127.0.0.1` or `localhost` and refuses other hosts. IPv6 loopback (`::1`) is not supported by the current IPv4 server class.
- **Optional chat interface:** No Gemini Data Analytics chat interface is included because no BigQuery data source or API approval has been supplied.

## Acceptance Criteria Checklist

- [x] Smooth CSS hover transitions (`transition` on buttons, tabs, cards, and table rows)
- [x] Readable date formatting (`MMM dd, yyyy` via `format_readable_date`)
- [x] Dropdown z-index stacking above table headers (`position: relative; z-index: 30;`)
- [x] Loading and disabled states on interactive buttons (`Refresh`, `Evaluate Action`, `Search Index`)
- [x] Responsive layout breakpoints (`960px` and `560px`)
- [x] Error handling on API fetch calls and malformed JSON requests (`400` / `413` responses)
- [x] Light/dark theme toggle persisted in `localStorage`
- [x] Interactive SVG task-schedule chart and live resource headroom bars
- [ ] Visual browser screenshot check — not run; automated HTML and API tests cover the current review.
