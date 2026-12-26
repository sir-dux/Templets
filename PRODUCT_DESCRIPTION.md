# Templets — Detailed Product Description

**Product Name:** templets  
**Package Name:** `project-record-review` (distribution) / `project_record` (import package)  
**Version:** 0.1.0  
**Platform:** Python 3.10+ (dependency-free — no third-party packages required)  
**License:** To be supplied by the administrator  
**Repository:** Templets Git repository (branch `main`)

## 1. Overview

**templets** is a documentation repository with dependency-free Python prototypes for
append-oriented records and alignment review. It supports project review and
administrator-controlled code-generation gating; it is **not** a finished application
product. The record store preserves original statement text and records changes as
separate JSON Lines (JSONL) events. The alignment module organizes supplied items and
prepares advisory review packets; neither prototype authenticates users or approves
releases.

The repository's primary output to date is **documentation**, not application code. Every major area — architecture, technology stack, configuration, deployment, user capabilities, customer commitments, benchmarks, qualifications, approval process, code-generation gate — is explicitly marked **pending**, **unresolved**, or **not supplied** pending administrator review and approval.

## 2. What the Product Does

The prototype provides the following capabilities through a command-line interface (CLI) and a Python API:

| Capability | Description |
| --- | --- |
| **Capture statements** | Record original wording with source, date, chronological position, tag (a–d), tag rationale, status, related IDs, and evidence. Original wording is immutable — it cannot be overwritten by updates. |
| **Create requirements** | Record requirements with organized statement, interpretation, status, rationale, dependencies, conflicts, verification method, evidence, and approval tracking (unapproved by default). |
| **Record questions** | Log open/unanswered questions with related IDs and reason. Questions remain open until answered; they are never auto-resolved. |
| **Create decisions** | Record decisions with linked requirements, rationale, alternatives, risks, dependencies, owner, and status. Decisions start as `proposed` and require human approval to become `approved`. |
| **Approve decisions** | Record human approval with named approver, approval method, and date. Approver and method are both required; empty values are rejected. |
| **Update records** | Append change events (reason, timestamp) without overwriting original wording or identifier. Update events are tracked in a per-record `change_history`. |
| **List records** | Output all current records as JSON, sorted by chronological position. |
| **Show history** | Output the full append-only event log as JSON. |
| **Review unresolved items** | Filter and display records whose status is `open`, `proposed`, `unresolved`, `assumed`, or `disputed`. |
| **Review alignment items** | Check text or structured items and prepare a source-ordered review packet for human review. Checks are advisory and may require contextual review. |

## 3. Core Module: `project_record.store`

**File:** `project_record/store.py`  
**Exported class:** `RecordStore`

The `RecordStore` is the central data-access component. It manages a single JSONL file (default `.project-record.jsonl`) where every record creation and update is appended as an immutable event.

### Constructor

```python
RecordStore(path: str | Path)
```

Creates the parent directory and touches the file if it does not exist.

### Public Methods

| Method | Purpose |
| --- | --- |
| `append(event)` | Appends a JSON event with auto-generated `event_id` (UUID4) and `event_timestamp` (UTC ISO-8601). |
| `read_events()` | Reads and parses all JSONL events, raising `ValueError` on malformed JSON. |
| `records()` | Replays all events to reconstruct current record state, sorted by `chronological_position`. Supports `create` and `update` actions. |
| `create_statement(...)` | Creates a statement record. Validates non-empty wording, tag (a–d), and status. |
| `create_requirement(...)` | Creates a requirement record with organized statement, interpretation, status, dependencies, conflicts, etc. |
| `create_question(...)` | Creates a question record (statuses: open, answered, deferred). |
| `create_decision(...)` | Creates a decision as `proposed`; later states include approved, rejected, or deferred. |
| `update_record(record_id, changes, *, reason)` | Appends an update event. Rejects changes to identity, original wording, approval metadata, and invalid statuses. |
| `approve_decision(record_id, *, approver, method, date)` | Records approval for a decision only. Requires a decision record and non-empty approver and method. |

### Validation Constants

```python
VALID_STATUSES = {
    "statement":  {"supplied", "confirmed", "proposed", "assumed", "disputed", "unresolved"},
    "requirement":{"confirmed", "proposed", "assumed", "disputed", "unresolved"},
    "question":   {"open", "answered", "deferred"},
    "decision":   {"proposed", "approved", "rejected", "deferred"},
}
VALID_TAGS = {"a", "b", "c", "d"}
```

## 4. Command-Line Interface: `project_record.cli`

**File:** `project_record/cli.py`  
**Entry point:** `project-record = "project_record.cli:main"` (registered in `pyproject.toml`)

The CLI is built with Python's standard-library `argparse` and exposes these subcommands:

```text
project_record.cli <subcommand> [options]

statement   Capture an original statement
requirement Create a requirement
question    Create an unresolved question
decision    Create a decision
approve     Record human approval on a decision
list        List current records (JSON)
history     List append-only events (JSON)
review      Show unresolved and proposed records (JSON)
```

### Global option

| Option | Default | Description |
| --- | --- | --- |
| `--store` | `.project-record.jsonl` | Path to the JSONL record history file |

### Example invocations (from README)

```bash
# Capture a statement
python3 -m project_record.cli statement "Preserve the original wording" \
  --source "Pasted text #1" --tag a --status supplied

# Record a question
python3 -m project_record.cli question "Who has approval authority?" \
  --reason "The administrator and approver are unresolved"

# Record a decision
python3 -m project_record.cli decision "Approve implementation after review" \
  --owner unresolved --rationale "Requires the administrator review gate"

# Approve a decision (human gate)
python3 -m project_record.cli approve DECISION_ID \
  --approver "Named administrator" --method "Documented review"

# View records and unresolved items
python3 -m project_record.cli list
python3 -m project_record.cli review
```

## 5. Package Initialization: `project_record.__init__.py`

**File:** `project_record/__init__.py`

Exposes `RecordStore` and the alignment models, rule definitions, validation
constants, and review/check functions as the package public API. See
`project_record/__init__.py` for the complete export list.

```python
from project_record import RecordStore, ReasoningItem, build_review_packet
```

## 6. Build Configuration: `pyproject.toml`

**File:** `pyproject.toml`

```toml
[project]
name = "project-record-review"
version = "0.1.0"
description = "Append-oriented project record and administrator review workflow"
requires-python = ">=3.10"

[project.scripts]
project-record = "project_record.cli:main"
alignment-cli = "project_record.alignment_cli:main"
agent-cli = "project_record.agent_cli:main"
agent-dashboard = "project_record.dashboard:main"
templets-terminal = "project_record.terminal:dispatch_main"
```

No dependencies are declared (dependency-free prototypes). Five console script entry
points are registered: `project-record`, `alignment-cli`, `agent-cli`,
`agent-dashboard`, and `templets-terminal`.

## 7. Tests

**Files:** `tests/test_store.py`, `tests/test_alignment.py`, `tests/test_agent_system.py`, `tests/test_dashboard.py`, and `tests/test_terminal.py`  
**Framework:** Python standard-library `unittest` (45 tests)

| Test | What it verifies |
| --- | --- |
| `test_statement_preserves_original_text_and_history` | Statement creation preserves original text; update creates change history; 2 events total. |
| `test_invalid_tag_is_rejected` | Tag `"z"` raises `ValueError` with "Invalid tag". |
| `test_decision_requires_approval_details` | `approve_decision` with empty approver/method raises `ValueError` containing "required". |
| `test_decision_approval_is_recorded` | Approval records status, approver, method, and date correctly. |
| Approval guard tests | Prevent generic approval updates, approval of non-decisions, and decisions created in an approved state. |
| Alignment tests | Check source-order rules, unresolved taxonomies, text safeguards, review packets, persistence, CLI behavior, and public exports. |
| Agent system tests | Check denylist precedence, immutable permissions, alignment gates, secret redaction, session-step and output limits, automatic concurrency throttling, dependency scheduling, local indexing, worktree plans, and CLI commands. |
| Dashboard tests | Check readable dates, loopback-only binding, absence of external font requests, HTML design elements, overview/index APIs, and action evaluation error handling. |
| Terminal tests | Check built-in commands, approval/edit/reject flows, denylist rechecks, session limits, secret redaction, and the compiled bundle. |

**Test command:**

```bash
python3 -m unittest discover -s tests -v
```

## 8. JSON Schemas

Four draft-07 JSON schemas are provided in `schema/`. All are explicitly marked as **not approved** until administrator sign-off.

### `schema/project-requirements.schema.json`

- **Title:** Project Requirements Record
- **Required fields:** `identifier`, `originalWording`, `status`
- **Status enum:** `confirmed`, `proposed`, `assumed`, `disputed`, `unresolved`
- **Key properties:** source, dateOrTimestamp, organizedRequirementStatement, interpretation, rationale, relatedQuestions, dependencies, conflicts, verificationMethod, evidenceReferences, approvalStatus, approvalRecord, changeHistory
- **Approval rule:** An approved record requires an approver, method, and date in `approvalRecord`.
- **Note:** "This schema is not an approved machine-readable schema until the administrator approves it."

### `schema/code-generation-records.schema.json`

- **Title:** Code Generation Records Record
- **Required fields:** `identifier`, `decisionStatement`, `status`
- **Status enum:** `proposed`, `approved`, `rejected`, `deferred`
- **Key properties:** source, dateOrTimestamp, linkedRequirements, rationale, alternativesConsidered, risks, mitigations, dependencies, decisionOwner, authorizedApprover, approvalMethod, approvalDate, changeHistory
- **Note:** "Code generation is out of scope unless separately approved per section 4.2."
- **Approval rule:** An approved decision requires a non-empty authorized approver, method, and approval date.

These schemas are reference formats and are not used to validate the current Python
`RecordStore` JSONL output. They remain unapproved pending administrator review.

### `schema/documentation-structure.schema.json`

- **Title:** Documentation Structure (Specification Reference)
- **Purpose:** reference/enforcement schema for the 8-section documentation structure
- **Status:** reference only; not approved until administrator sign-off

### `schema/information-structuring-framework.schema.json`

- **Title:** Information Structuring Framework (Specification Reference)
- **Purpose:** reference/enforcement schema for the Information Structuring Framework (version 1.0)
- **Status:** reference only; not approved until administrator sign-off

## 9. Documentation Structure

The repository contains 20 Markdown documents in `docs/` (including
`docs/examples/README.md`) plus root `README.md` and `PRODUCT_DESCRIPTION.md`:

| Document | Path | Purpose |
| --- | --- | --- |
| README | `README.md` | Project overview, setup, roles, unresolved items |
| Repository index | `docs/repo-index.md` | Documentation index and term definitions |
| Repository layout | `docs/repository-layout.md` | Directory tree description |
| Architecture | `docs/architecture.md` | System architecture (all pending) |
| Modules | `docs/modules.md` | Module documentation (9 proposed, 1 implemented prototype, 1 pending) |
| Technical specifications | `docs/specification.md` | Technical specifications (all pending) |
| Configuration | `docs/configuration.md` | Configuration settings (all pending) |
| Requirements & dependencies | `docs/requirements.md` | Requirements and dependencies |
| Setup instructions | `docs/setup.md` | Setup instructions |
| Code examples | `docs/examples/README.md` | Code examples (all pending) |
| Alignment engine | `docs/alignment-engine.md` | Alignment reasoning prototype, usage, and review boundaries |
| Agent system | `docs/agent-system.md` | Rule-aligned, resource-automated local agent system prototype |
| Local dashboard | `docs/dashboard.md` | Read-only loopback local governance dashboard prototype |
| AI operating guidelines | `docs/ai-operating-guidelines.md` | Operating guidelines for the Artificial Intelligence Assistant |
| Supplied source record | `docs/source-pasted-text-1.md` | Source provenance, tag definitions, conflicts, unresolved items |
| Guidance for users | `docs/users.md` | Role-based guidance for users |
| Guidance for customers | `docs/customers.md` | Role-based guidance for customers |
| Guidance for engineers | `docs/engineers.md` | Role-based guidance for engineers |
| Guidance for administrators | `docs/administrators.md` | Role-based guidance for administrators |
| Project management | `docs/project-management.md` | Five-stage review process (proposed) |
| Publication | `docs/publication.md` | Publication process (pending) |
| Modification | `docs/modification.md` | Modification process (proposed append-oriented) |
| Administrator continuity | `docs/administrator-continuity.md` | Continuity protocol (pending) |

## 10. Supplied Process Requirements (FR-1 to FR-10)

From `docs/requirements.md`:

| ID | Requirement | Status |
| --- | --- | --- |
| FR-1 | Capture original submissions with source and date when available. | Supplied |
| FR-2 | Assign identifiers and preserve chronological source order. | Supplied |
| FR-3 | Ask focused questions for unclear or unmeasurable items. | Supplied |
| FR-4 | Keep original wording separate from summaries and interpretations. | Supplied |
| FR-5 | Record assumptions, conflicts, dependencies, risks, and missing evidence. | Supplied |
| FR-6 | Preserve append-oriented change history with attribution and dates. | Supplied |
| FR-7 | Record decisions with rationale, alternatives, risks, and approval details. | Supplied |
| FR-8 | Present a review point before code-generation decisions. | Supplied |
| FR-9 | Keep the Artificial Intelligence Assistant in an advisory and support role. | Supplied |
| FR-10 | Do not mark code generation ready until the approval gate is defined and satisfied. | Proposed |

### Information Tags (a–d)

| Tag | Meaning | Status |
| --- | --- | --- |
| `a` | Initial Topic | Supplied |
| `b` | Related Topic | Supplied |
| `c` | Referenced Information | Supplied |
| `d` | Past-Turn Topic Without Output | Supplied |

## 11. Roles and Responsibilities

The documentation defines four roles, all with activities pending administrator supply except where noted:

### Administrator

- Authority to configure, maintain, oversee, and approve changes.
- Responsibilities: confirm unresolved project details; approve/reject technology stack and architecture; approve/reject code generation; keep disputed/unapproved items visible.
- The supplied source mentions **Grossi** as a designated human approver, but the holder, approval method, and authority boundary must be confirmed.

### Engineer

- Designs, builds, maintains, or reviews the system and documentation.
- Supporting tasks only; no independent authority; code generation out of scope unless separately approved.

### User

- Interacts with the system or documentation.
- Specific capabilities (view, submit input, review decisions) are pending.

### Customer

- Person or organization receiving value from the project.
- Expectations (documentation access, support, feedback) are pending.

### Artificial Intelligence Assistant

- Advisory support only; no independent decision-making authority.
- Artificial Intelligence is software; it does not replace humans in approval or decision-making.
- Final human design and approval authority remains with the designated human approver.

## 12. Proposed Five-Stage Review Process

From `docs/project-management.md`:

1. **Capture** — Record source text, provenance, identifier, date, and source position.
2. **Clarify** — Identify ambiguity and create open questions without resolving unanswered items.
3. **Organize** — Group information and keep original text separate from interpretation.
4. **Validate** — Present records to the administrator and append attributable corrections.
5. **Prepare** — Assemble requirements, unresolved items, assumptions, dependencies, decisions, risks, and evidence for a pre-code-generation review.

**Constraint:** Code generation must not proceed until the approval gate and authorized approver are established and the gate is satisfied.

## 13. Proposed Modification Process

From `docs/modification.md` (append-oriented change history):

1. Preserve the original text.
2. Record a proposed change separately.
3. Link the change to the source, requirement, question, or decision it affects.
4. Record the rationale and attributable author.
5. Present the change for human review.
6. Append the result instead of overwriting earlier records.

## 14. Restricted Language Policy

From `docs/source-pasted-text-1.md` and `docs/specification.md`, writers are instructed to avoid:

- `"ingest"`, `"probabilistic"`, `"deterministic"`, `"descriptive characteristics"`
- Phrasing that attributes physical actions to software
- Marking missing details as anything other than pending, unresolved, or not supplied

## 15. Unresolved / Not-Supplied Project Details

From `README.md`, the following items are **intentionally not filled in** pending administrator supply:

- Project information and project description
- Project tasks
- Qualifications
- Benchmarks
- Required documents
- Approval process
- Code-generation gate
- Applicable constraints
- Technology stack and architecture (not selected; out of scope unless separately approved)
- Application code (not generated; out of scope unless separately approved)

Do not treat these placeholder items as resolved until the designated human approver supplies them and the code-generation gate is satisfied.

## 16. Technical Summary

| Attribute | Value |
| --- | --- |
| Language | Python 3.10+ |
| Dependencies | No third-party dependencies (Python standard library only) |
| Data format | JSON Lines (JSONL), one JSON object per line |
| Storage | Append-only file; immutable events with UUID4 IDs and UTC timestamps |
| Package structure | Single package `project_record` with record-store, alignment-review, agent-system, local-dashboard, and interactive-terminal modules |
| Entry points | `project-record` → `project_record.cli:main`; `alignment-cli` → `project_record.alignment_cli:main`; `agent-cli` → `project_record.agent_cli:main`; `agent-dashboard` → `project_record.dashboard:main`; `templets-terminal` → `project_record.terminal:dispatch_main` |
| Test framework | `unittest` (45 tests) |
| Schemas | 4 draft-07 JSON schemas (unapproved) |
| Documentation | 22 Markdown documents in `docs/` + `README.md` + `PRODUCT_DESCRIPTION.md` |

## 17. How to Run

**Prerequisites:** Python 3.10 or later. No third-party packages required.

```bash
# From the repository root:
cd /home/dux/Desktop/Templets

# Run the test suite
python3 -m unittest discover -s tests -v

# Capture a statement
python3 -m project_record.cli statement "Preserve original wording" \
  --source "Pasted text #1" --tag a --status supplied

# List all records
python3 -m project_record.cli list

# Review unresolved/proposed items
python3 -m project_record.cli review

# Run an alignment review without writing records
python3 -m project_record.alignment_cli evaluate docs/examples/alignment-input.example.json

# Inspect local resources and schedule sample tasks (no commands executed)
python3 -m project_record.agent_cli resources
python3 -m project_record.agent_cli schedule docs/examples/agent-tasks.example.json

# Start the read-only local loopback dashboard (http://127.0.0.1:8765)
python3 -m project_record.dashboard --port 8765
```

Use `--store /path/to/records.jsonl` before any subcommand to select a different history file.

## 18. Status and Limitations

- **Not an application product:** This is a documentation repository and record-management prototype. No production deployment, web service, database, authentication, or container setup exists.
- **No technology stack selected:** All architecture, configuration, and infrastructure details are pending administrator supply.
- **No code generation:** Application code generation is explicitly out of scope until the approval gate is defined and satisfied.
- **Approval boundaries:** Alignment findings are advisory; proposed rules remain pending review.
- **Test suite:** 45 standard-library `unittest` cases cover the record store, alignment prototype, local agent system, interactive terminal, and read-only dashboard.
