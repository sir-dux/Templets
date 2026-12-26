# Alignment Reasoning Prototype

**Status:** Proposed prototype — pending administrator review and approval.  
**Dependencies:** None (Python 3.10+ standard library only).

This guide explains the added prototype modules:

- [`project_record/alignment.py`](../project_record/alignment.py) — Ordered rule registry, data models, non-mutating alignment checks, review-packet builder, AI-agent context renderer, and explicit `RecordStore` persistence helper.
- [`project_record/alignment_cli.py`](../project_record/alignment_cli.py) — Command-line wrapper to inspect rules, render agent context, check text, and evaluate structured JSON input.
- [`tests/test_alignment.py`](../tests/test_alignment.py) — Unit tests for the prototype.
- [`docs/examples/alignment-input.example.json`](examples/alignment-input.example.json) — Illustrative JSON input using placeholder A–F definitions.

Existing files (`project_record/store.py`, `project_record/cli.py`, `tests/test_store.py`, `README.md`, and `docs/source-pasted-text-1.md`) were left unchanged.

## Plain-Language Terms

- **Review packet:** A structured JSON summary that keeps supplied items in source order, lists open or unresolved items, attaches constructive findings, and notes required human review steps.
- **Gate-blocked finding:** A finding raised when text requests role-swapping, permission overrides, human-role replacement, disruptive actions, or overwriting of record history. It signals that human administrator review is required before proceeding.
- **Advisory finding:** A suggestion for clearer, neutral, beginner-accessible wording in new summaries without altering original source wording.

## Quick Start

```bash
# View ordered rules (AR-01 through AR-12)
python3 -m project_record.alignment_cli rules

# Render plain-language context for an AI agent
python3 -m project_record.alignment_cli prompt

# Check a single text string without modifying any file
python3 -m project_record.alignment_cli check-text "Provide constructive educational feedback."

# Run the in-memory illustrative demo (writes no files)
python3 -m project_record.alignment_cli demo

# Evaluate structured JSON input
python3 -m project_record.alignment_cli evaluate docs/examples/alignment-input.example.json

# Run all unit tests
python3 -m unittest discover -s tests -v
```

To explicitly append unapproved review records (`statement`, `question`, and `proposed` `decision` entries) to a separate JSONL file, pass `--persist-store path/to/records.jsonl` to `evaluate`.

## Practical Boundaries and Limitations

- **Not authentication or authorization:** This code checks text patterns and structures JSON output. It does not verify who submitted a request, grant permissions, or approve releases.
- **Pattern checks are limited:** Keyword and regex checks assist review, but human administrators remain responsible for interpreting context, tone, ethics, and operational impact.
- **A–F definitions remain unresolved:** Unless supplied explicitly through `af_definitions`, categories `A` through `F` default to `"not supplied / unresolved"` and remain separate from `a`–`d` tags.

## Administrative Tasks Requiring Action

1. Review whether `AR-01` through `AR-12` match the wording and order you want approved.
2. Supply exact definitions for categories `A`–`F` and clarify their relationship to `a`–`d` tags.
3. Confirm who serves as the designated human approver, how approvals are verified, and where review logs are stored.
4. Decide whether to wire `alignment_cli` into `pyproject.toml` console scripts and `README.md` after administrator review.
