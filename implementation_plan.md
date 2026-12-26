# Alignment Prototype: Current Status and Follow-up

## Status

The alignment prototype, package exports, `alignment-cli` entry point, README
section, repository-index entries, and focused integration tests are present in
the current worktree. This plan records implementation and review follow-up; it
does not approve the proposed alignment rules or authorize a release.

The record store and alignment tools remain dependency-free Python prototypes.
They do not authenticate users, grant permissions, or replace human review.

## Completed integration

- Export the alignment models, defaults, validation constants, and public review
  functions from `project_record`.
- Register both `project-record` and `alignment-cli` console commands.
- Document commands and the explicit `--persist-store` behavior in the README
  and alignment guide.
- Index the alignment guide and command in `docs/repo-index.md`.
- Add tests for package exports and console-script metadata.

## Follow-up corrections

1. Keep approval metadata and approved decision status behind
   `RecordStore.approve_decision`; reject approval attempts on other record
   types or direct creation in an approved state.
2. Avoid gate-blocking explicitly negated safeguard wording while retaining
   checks for positive role-override and disruptive requests.
3. Correct approval requirements in the reference schemas and state clearly
   that they do not validate current `RecordStore` output.
4. Bring the product description, module list, repository layout, and operating
   guidelines into line with the current implementation while preserving
   unresolved administrator decisions.
5. Mark the earlier `.kilo` plan as superseded without removing its historical
   content. Ignore generated Python bytecode and the default local record file.

## Human review boundaries

- AR-01 through AR-12 remain proposed until reviewed by the designated human
  administrator.
- A-F category definitions and their relationship to a-d tags remain unresolved
  unless explicitly supplied and approved.
- Package integration and successful tests do not constitute approval to release
  or use the prototype in production.

## Validation

## Gap Analysis: Alignment Modules vs Technical Specifications

The alignment modules were reviewed against the four specifications. The following gaps were identified:

### Specification 1: Project Ownership, Responsibility, and Governance

| Requirement | Current State | Gap |
|---|---|---|
| Three named roles: System Administrator (Grossi), Governance Architecture (Axiom Hive), AI Assistant | Not defined as data structures; mentioned only in narrative text in `render_agent_context` | No `RoleDefinition` type or `PROJECT_ROLES` constant exists |
| REQ-AUTH-01 to REQ-AUTH-07 (final decisions with administrator, AI advisory only) | Partially covered by AR-01 and `gate_blocked` findings | No explicit mapping to requirement IDs; no formal authority-checking function |
| Governance and technical controls defined by Axiom Hive | Not present | No `GovernanceArchitecture` or control-definition concept |

### Specification 2: Human Authority and AI Agent Operations

| Requirement | Current State | Gap |
|---|---|---|
| Authorization gates (§5.1) | `gate_blocked` severity exists but no formal gate mechanism | No `AuthorizationGate` type; no `check_authorization_gate()` function |
| Consequential action categories (§5.2) | `recommendation` record_kind flagged for human review | No `ConsequentialActionCategory` type; no formal classification |
| Workflow boundaries (§6) | Check functions exist but no boundary enforcement | No formal workflow boundary object |
| Human supervision and intervention (§7) | `render_agent_context` provides context text | No supervision status tracking or intervention mechanism |
| Logging and traceability (§8) | `persist_review_packet` writes to RecordStore | No formal log record structure per spec §8 |

### Specification 3: Evidence-Based Dynamic Assessment

| Requirement | Current State | Gap |
|---|---|---|
| 11-stage assessment workflow (§5) | `build_review_packet` orders and evaluates items | No `AssessmentStage` enum; no workflow stage tracking |
| Evidence source management (§6.1) | `ReasoningItem.evidence_refs` holds string IDs | No `EvidenceSource` type; no source record management |
| Competing hypotheses (§7) | Not supported | No `check_alternative_explanations()` function |
| Claim separation (§8) | `original_wording` vs `interpretation` separation exists | No `ClaimClassification` enum; no full claim/evidence/output structure per §8 |
| Agent boundaries (§10) | Check functions flag violations | No formal boundary enforcement or scope-checking object |

### Specification 4: Information Structuring Framework

| Requirement | Current State | Gap |
|---|---|---|
| a-d tagging | `VALID_TAGS_AD` enforced ✓ | Compliant |
| Language guidelines | `check_restricted_terms` covers repo terms ✓ | Compliant |
| Processing sequence (§processing_sequence) | `build_review_packet` sorts by chronological_position | No explicit 5-step processing sequence enforcement |
| Chronology preservation | Sorted by `chronological_position` ✓ | Compliant |


Run the complete standard-library test suite and the documented CLI checks after
changes. Parse every JSON schema and `pyproject.toml`, check relative Markdown
links, and inspect the final diff. Report only checks that were actually run.


## Implementation Order

1. **Add type definitions to `project_record/alignment.py`** — `RoleDefinition`, `ConsequentialActionCategory`, `AuthorizationGate`, `EvidenceSource`, `AssessmentStage`, `ClaimClassification`, `PROJECT_ROLES`, `CONSEQUENTIAL_ACTION_CATEGORIES`, `AUTHORIZATION_GATES`, `ASSESSMENT_WORKFLOW_STAGES`
2. **Extend existing dataclasses** — `ReasoningItem`, `CheckFinding`, `ReviewPacket` with new fields
3. **Add new check functions** — `check_authorization_gate`, `check_evidence_separation`, `check_alternative_explanations`
4. **Add output and source functions** — `build_assessment_output`, `record_evidence_source`, `render_governance_context`
5. **Modify existing functions** — `evaluate_item`, `build_review_packet`, `render_agent_context`, `load_items_from_json`
6. **Add CLI subcommands** — `roles`, `gates`, `assess`, `evidence` in `alignment_cli.py`
7. **Update `__init__.py`** — Export all new types and functions
8. **Update `README.md` and `docs/repo-index.md`** — Governance roles and assessment workflow documentation
9. **Validate** — Run full test suite, verify imports, verify CLI entry points

## Testing Approach

- Run `python3 -m unittest discover -s tests -v` — expect all existing tests to continue passing
- Verify all new functions and classes import correctly from `project_record`
- Verify CLI subcommands resolve: `rules`, `prompt`, `check-text`, `evaluate`, `demo`, plus new `roles`, `gates`, `assess`, `evidence`
- Verify JSON schema conformance: new dataclass `asdict()` output is serializable
- No new test files required for this phase; existing test structure preserved

## Dependencies

No new dependencies. All modules remain dependency-free Python 3.10+ standard library:
`json`, `re`, `dataclasses`, `typing`, `argparse`, `pathlib`, `enum`, `uuid`

No changes to `pyproject.toml` dependencies section (currently empty).
