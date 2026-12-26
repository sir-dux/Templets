# templets

Repository documentation for the templets project.

## Purpose

This repository holds standard repository and project documentation, including system architecture, modules, technical specifications, configuration settings, requirements, dependencies, setup instructions, code examples, implementation patterns, a repository index (`docs/repo-index.md`), role-based guidance, and project-management processes.

## Status

This repository contains documentation and a dependency-free Python record-management
prototype. It does not establish approved project goals, benchmarks, security controls,
or a code-generation approval. Those items remain unresolved until administrator review.

## Python prototype

The `project_record` package provides append-oriented JSON Lines storage for statements,
requirements, questions, and decisions. It preserves original statement text and records
changes as separate events.

Run a capture command:

```bash
python3 -m project_record.cli statement "Preserve the original wording" \
  --source "Pasted text #1" --tag a --status supplied
```

Record an unresolved question or proposed decision:

```bash
python3 -m project_record.cli question "Who has approval authority?" \
  --reason "The administrator and approver are unresolved"

python3 -m project_record.cli decision "Approve implementation after review" \
  --owner unresolved --rationale "Requires the administrator review gate"
```

Approval requires named approver and approval-method details:

```bash
python3 -m project_record.cli approve DECISION_ID \
  --approver "Named administrator" \
  --method "Documented review"
```

View current records or unresolved review items:

```bash
python3 -m project_record.cli list
python3 -m project_record.cli review
```

### Alignment review

The `project_record` package also provides an alignment and structured-review support
module (`project_record/alignment.py`) with a command-line wrapper
(`project_record/alignment_cli.py`). It helps organize supplied items in source order,
keep original wording separate from interpretation and evidence, apply structural and
language checks, and produce a review packet for human authorization.

Run alignment commands:

```bash
python3 -m project_record.alignment_cli rules
python3 -m project_record.alignment_cli prompt
python3 -m project_record.alignment_cli check-text "Provide constructive educational feedback."
python3 -m project_record.alignment_cli demo
python3 -m project_record.alignment_cli evaluate docs/examples/alignment-input.example.json
# Optional explicit append of unapproved records:
python3 -m project_record.alignment_cli evaluate docs/examples/alignment-input.example.json \
  --persist-store path/to/records.jsonl
```

By default, `evaluate` and `demo` do not write any records. Passing
`--persist-store path/to/records.jsonl` explicitly appends unapproved `statement`,
`question`, and `proposed` `decision` entries to that file.

The alignment module and `alignment-cli` command are advisory software tools: pattern
checks cannot establish identity, intent, permissions, or approval, and software does
not replace parents, guardians, teachers, educators, administrators, or other human
decision-makers. Proposed rules (`AR-01` through `AR-12`) and `A`–`F` category
definitions remain pending administrator review.

See [docs/alignment-engine.md](docs/alignment-engine.md) for the alignment engine
overview and [docs/ai-operating-guidelines.md](docs/ai-operating-guidelines.md) for
AI operating guidelines.

Local agent system and dashboard:

```bash
python3 -m project_record.agent_cli resources
python3 -m project_record.agent_cli schedule docs/examples/agent-tasks.example.json
python3 -m project_record.dashboard --port 8765
python3 -m project_record.terminal
```

See [docs/agent-system.md](docs/agent-system.md) for resource automation and
execution gates and the interactive terminal, and [docs/dashboard.md](docs/dashboard.md)
for the read-only local dashboard (`http://127.0.0.1:8765`).

Use `--store path/to/records.jsonl` before a subcommand to select another history file.
Run tests with:

```bash
python3 -m unittest discover -s tests -v
```

## Setup instructions

Setup instructions are provided in [docs/setup.md](docs/setup.md).

## Roles

Role-based guidance is provided for:

- Users: [docs/users.md](docs/users.md)
- Customers: [docs/customers.md](docs/customers.md)
- Engineers: [docs/engineers.md](docs/engineers.md)
- Administrators: [docs/administrators.md](docs/administrators.md)

## Documentation index

- Repository layout: [docs/repository-layout.md](docs/repository-layout.md)
- Requirements: [docs/requirements.md](docs/requirements.md)
- Architecture: [docs/architecture.md](docs/architecture.md)
- Modules: [docs/modules.md](docs/modules.md)
- Technical specification: [docs/specification.md](docs/specification.md)
- Configuration: [docs/configuration.md](docs/configuration.md)
- Repository index: [docs/repo-index.md](docs/repo-index.md)
- AI operating guidelines: [docs/ai-operating-guidelines.md](docs/ai-operating-guidelines.md)
- Supplied source record: [docs/source-pasted-text-1.md](docs/source-pasted-text-1.md)

## Unresolved project details (not supplied)

The following project details are pending administrator supply and are intentionally not filled in:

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

## License

To be supplied by the administrator.
