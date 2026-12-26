# Setup instructions

## Setup overview

This section provides setup instructions for the templets project.

### Setup status

The prototype setup is available in the Python codebase. Project deployment, production
configuration, and a selected stack for a larger application remain pending.

### Setup areas

The following setup areas are listed as placeholders. Specific setup steps are not supplied and are marked pending.

| Setup area | Status | Notes |
| --- | --- | --- |
| Prerequisites | Pending | Not supplied; required software and versions are not defined. |
| Repository setup | Pending | Not supplied; how to obtain and initialize the repository is not defined. |
| Installation | Pending | Not supplied; installation commands and dependency installation are not defined. |
| Configuration | Pending | Not supplied; how to create and review configuration is not defined. |
| Verification | Pending | Not supplied; how to verify a successful setup is not defined. |
| First run | Pending | Not supplied; how to start the system for the first time is not defined. |

### Prototype setup

Requirements:

- Python 3.10 or later
- No third-party package is required for the prototype

Run the tests and a capture command from the repository root:

```bash
python3 -m unittest discover -s tests -v
python3 -m project_record.cli statement "Preserve original wording" \
  --source "Pasted text #1" --tag a --status supplied
python3 -m project_record.cli list
python3 -m project_record.cli review
python3 -m project_record.alignment_cli evaluate docs/examples/alignment-input.example.json
python3 -m project_record.agent_cli resources
python3 -m project_record.dashboard --port 8765
```

Use `--store path/to/records.jsonl` before a subcommand to select a record store.

### Constraints

- Do not provide runnable installation commands without a selected stack.
- Mark all unsupplied setup details as pending, unresolved, or not supplied.

## Related documentation

- Architecture: `docs/architecture.md`
- Requirements: `docs/requirements.md`
- Configuration: `docs/configuration.md`
