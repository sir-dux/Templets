# Modules

## Module documentation

This section describes the modules for the templets project.

### Module overview

The supplied source proposes a record-management framework. The Python package also contains
implemented record-store and alignment-review prototypes. Their presence does not establish
administrator approval for production use or release.

### Module list

The following module areas are listed as placeholders. Specific modules, their purposes, inputs, outputs, and dependencies are not supplied and are marked pending.

| Module area | Status | Notes |
| --- | --- | --- |
| Capture module | Proposed | Records source text, provenance, date, identifier, and chronological position. |
| Clarification module | Proposed | Records open questions and unresolved terms; it must not resolve unanswered items. |
| Organization module | Proposed | Applies the a-d tags and keeps source text separate from interpretations. |
| Validation module | Proposed | Displays records and changes for administrator review. |
| History module | Proposed | Appends changes and preserves traceability. |
| Approval module | Proposed | Records named approver, method, date, and review status. |
| Language module | Proposed | Checks clarity and restricted terms without rewriting source text. |
| Evidence module | Proposed | Links source material and supporting or conflicting evidence. |
| CLI module | Implemented prototype | Provides create, list, review, history, update, and approval commands. |
| Alignment review module | Implemented prototype — pending review | Checks supplied text and structured items, preserves source order, and prepares advisory review packets. |
| Alignment CLI module | Implemented prototype — pending review | Inspects rules, checks text, evaluates JSON input, and only persists records when explicitly requested. |
| Agent system module | Implemented prototype — pending review | Provides append-oriented session blocks, permission profiles, hard command denylist, resource budgeting, dependency-aware scheduling, local indexing, and controlled single-command execution. |
| Agent CLI module | Implemented prototype — pending review | Exposes `resources`, `profile`, `index`, `plan-task`, `schedule`, `schedule-demo`, `run`, and `context` commands. |
| Local dashboard module | Implemented prototype — pending review | Read-only loopback web interface (`127.0.0.1` or `localhost`) displaying resources, scheduled tasks, action-gate checks, rules, and local repository search. IPv6 loopback is not supported by the current server class. |
| Interactive terminal module | Implemented prototype — pending review | Interactive command interface with approval prompts, session blocks, resource checks, and a dispatcher for record, alignment, agent, and dashboard commands. |

### Inter-module relationships

Relationships between modules are not supplied and are marked pending.

### Constraints

- Do not define module structure without administrator supply.
- Mark all unsupplied module details as pending, unresolved, or not supplied.

## Related documentation

- Architecture: `docs/architecture.md`
- Technical specifications: `docs/specification.md`
- Configuration: `docs/configuration.md`
