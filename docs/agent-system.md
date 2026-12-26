# Rule-Aligned Resource-Automated Agent System

**Status:** Proposed prototype — pending administrator review and approval.  
**Dependencies:** None (Python 3.10+ standard library only).

This prototype applies structured local workflow concepts (typed blocks, permission profiles, hard command denylist, local repository indexing, and isolated Git worktree planning) while enforcing your supplied alignment rules (`AR-01` through `AR-12`) and automated local resource controls.

## Added Files

- [`project_record/agent_system.py`](../project_record/agent_system.py) — Core block store, permission profile, hard command denylist, secret redaction, dynamic resource monitor, concurrency scaler, dependency-aware task scheduler, local repository indexer, controlled execution runner, and agent context renderer.
- [`project_record/agent_cli.py`](../project_record/agent_cli.py) — Command-line interface for inspecting resources, profiles, indexes, schedules, contexts, and explicitly approved single commands.
- [`project_record/terminal.py`](../project_record/terminal.py) — Interactive block terminal and unified dispatcher with approval prompts, resource checks, and recorded session blocks.
- [`tests/test_agent_system.py`](../tests/test_agent_system.py) — Unit tests covering denylist precedence, immutable permissions, alignment gates, secret redaction, session-step and output limits, automatic throttling, dependency scheduling, indexing, and CLI commands.
- [`tests/test_terminal.py`](../tests/test_terminal.py) — Unit tests for built-in commands, approval/edit/reject flows, step limits, safe logging, and the compiled bundle.
- [`docs/examples/agent-tasks.example.json`](examples/agent-tasks.example.json) — Illustrative task queue JSON.

## Design Capabilities Overview

| Capability | Design Pattern | This Prototype |
| --- | --- | --- |
| Interaction unit | Typed terminal blocks attached as context | Append-only `AgentBlock` JSONL entries (`SessionStore`) preserving original wording |
| Permissions | `always_ask`, `always_allow`, `agent_decides` plus command denylist | Same 3 modes, defaulting to `always_ask` for edits, shell commands, subagents, external requests, and history changes, with hard denylist and `AR-01`–`AR-12` precedence |
| Resource automation | Plan-level concurrency caps | Local CPU load, free memory, and free disk monitoring that scales concurrency down, defers over-budget tasks, enforces timeouts, caps retained output bytes, and limits each session to a configured number of blocks |
| Parallel safety | Git worktree isolation | Proposed `git worktree add` plans generated without running Git automatically |
| Repository context | Local semantic indexing (not stored on remote servers) | Local, byte- and file-capped repository indexer (`index_repository` / `search_index`) with no network calls |
| Secret handling | Client redaction | Regex redaction for common credential patterns before recording commands and output blocks |

The permission modes and denylist precedence are informed by Warp's public
[permissions and profiles documentation](https://docs.warp.dev/agents/cli/permissions-and-profiles/).
This is a limited design reference, not a claim of feature parity.

## Plain-Language Terms

- **Resource budget:** Preset safety limits for CPU load, free memory, free disk space, command runtime, and output size so automated tasks do not overload the computer.
- **Effective concurrency:** The number of ready tasks allowed to run at the same time after checking current computer load and free memory/disk.
- **Hard command denylist:** Commands routed straight to `gate_blocked` for human review even if a profile is set to `always_allow`.
- **Append-oriented session log:** A JSONL file where each block is added as a new line so earlier blocks stay intact for review.
- **Session-step budget:** A limit on the number of blocks recorded in one session; the default is 50.

## Quick Start

```bash
# View live local resources and calculated concurrency limit
python3 -m project_record.agent_cli resources

# View the safe default permission profile and command denylist
python3 -m project_record.agent_cli profile

# Build a bounded local repository index (or search it)
python3 -m project_record.agent_cli index --query alignment

# Evaluate one proposed action without executing it
python3 -m project_record.agent_cli plan-task shell_command "python3 -m unittest discover -s tests -v"

# Schedule a sample multi-task queue (no commands executed, no files written)
python3 -m project_record.agent_cli schedule docs/examples/agent-tasks.example.json

# Run the in-memory scheduling demo
python3 -m project_record.agent_cli schedule-demo

# Render unified AI-agent context (AR-01..AR-12, profile, live resources)
python3 -m project_record.agent_cli context

# Start the interactive local terminal
python3 -m project_record.terminal

# Execute one explicitly approved command with safety caps and session logging
python3 -m project_record.agent_cli run "python3 -m unittest discover -s tests -v" \
  --approver "Named administrator" \
  --method "Documented review" \
  --session-log session.jsonl
```

## Practical Boundaries and Limitations

- **Not authentication or permission enforcement:** Passing `--approver` and `--method` records operator-supplied text; it does not verify human identity or replace operating-system access controls.
- **Local-only:** The core module has no LLM provider, network client, or MCP server. The separate local dashboard is read-only and does not execute commands.
- **Denylist limits:** The pattern-based denylist covers selected command forms; it is not a general-purpose sandbox or a substitute for human review and operating-system controls.
- **Memory reading:** Free memory is read from `/proc/meminfo` on Linux. On other operating systems, memory reports as unavailable (`null`) and concurrency relies on CPU load and disk checks.
- **Output capture:** POSIX execution reads and discards excess output while retaining only the configured byte limit. The Windows subprocess fallback truncates after capture, so its temporary memory use can exceed that limit.
- **Terminal approval:** The interactive terminal asks for operator approval before a command runs under the default profile. Approval attribution is text supplied by the operator, not verified identity.
- **Pending governance items:** `AR-01`–`AR-12` approval, `A`–`F` definitions, the designated human approver, and release approval remain pending administrator review.

## Administrative Tasks Requiring Action

1. Review the default `ResourceBudget` thresholds and `DEFAULT_COMMAND_DENYLIST` rules in [`project_record/agent_system.py`](../project_record/agent_system.py).
2. Confirm whether `AR-01`–`AR-12` and `A`–`F` definitions should be approved or revised before connecting an LLM provider or UI.
3. Confirm whether to register `agent-cli` in `pyproject.toml` and index this guide in `README.md` and `docs/repo-index.md` after review.
