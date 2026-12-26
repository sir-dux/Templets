# Plan: Focused alignment-prototype gaps

## Goal

Complete the focused follow-up on the uncommitted alignment prototype: fix the unresolved-items regression, finish the Spec 3 assessment output structure, add focused tests, and update affected documentation. Keep the prototype advisory-only; no release, approval, or new runtime authorization/audit/recovery systems.

## Confirmed scope

- Grossi (ROLE-01, System Administrator) holds final design and decision-making authority and approves project outputs.
- Axiom Hive (ROLE-02, Governance Architecture) defines and maintains governance and technical controls.
- The AI Assistant (ROLE-03) provides analytical, research, coding, and documentation support only; no independent authority.
- A-F definitions and the relationship between A-F and a-d tags remain unresolved. Do not invent them.
- No new dependencies; Python 3.10+ standard library only.
- Preserve the current uncommitted work. Do not commit unless explicitly asked.

## Current state

- `project_record/alignment.py` already adds `RoleDefinition`, `ConsequentialActionCategory`, `AuthorizationGate`, `EvidenceSource`, `PROJECT_ROLES`, consequential-action categories, authorization gates, assessment stages, `check_authorization_gate`, `check_evidence_separation`, `check_alternative_explanations`, extra `ReviewPacket` fields, `build_assessment_output`, evidence-source recording, and governance-context rendering.
- `project_record/alignment_cli.py` adds `roles`, `gates`, `assess`, and `evidence` subcommands.
- `project_record/__init__.py` exports the new types and functions.
- Known regression: `build_review_packet` collects unresolved IDs from only the loop's final item; with empty items it raises `NameError`. The existing test does not catch it because the open item is last.
- `build_assessment_output` leaves `evidence_supporting_claims` and `non_confirming_or_contradictory_evidence` empty, does not run the alternative-explanation check, places unclassified items under `facts`, lacks an executive summary/source limitations section, and does not validate `workflow_stage`.
- No new tests cover the new functions/CLI, and README/alignment docs/module docs/product-description counts are not updated.

## Ordered tasks

1. Fix `build_review_packet` in `project_record/alignment.py`: collect unresolved IDs inside the item loop (or via a comprehension) and handle empty input without `NameError`. Keep duplicate-position findings intact.
2. Complete `build_assessment_output`:
   - Include `evidence_refs`, `evidence_limitations`, `related_ids`, and `claim_classification` in item entries.
   - Populate `evidence_supporting_claims` from items with evidence references and `non_confirming_or_contradictory_evidence` from recorded limitations/non-confirming references; do not invent evidence.
   - Add an executive summary and source collection limitations without asserting findings.
   - Do not place unclassified items in `facts`; use an explicit uncertain/unclassified section or bucket.
   - Run and include `check_alternative_explanations`.
   - Validate `workflow_stage` against `ASSESSMENT_WORKFLOW_STAGES`; use a clear `ValueError` for an invalid non-empty stage.
   - Include supplied `authorization_gates` and `evidence_sources`; remain JSON-serializable and side-effect free.
3. Update `load_items_from_json` to reject invalid non-empty `claim_classification` values with `ValueError`; preserve empty/None as unclassified.
4. Add focused tests for the regression (open item first, supplied last), empty input, evidence mapping, alternatives, invalid classification, and invalid stage. Add CLI tests for `roles`, `gates`, `assess`, and `evidence`, including default no-persistence behavior.
5. Update docs: README alignment commands, `docs/alignment-engine.md` quick start/boundaries, `docs/modules.md` alignment CLI row, and `PRODUCT_DESCRIPTION.md` counts/module list/technical summary after actual runs. Update `implementation_plan.md` status and follow-ups #4/#5, and record the regression. Preserve unresolved administrator decisions.
6. Cleanup: untrack generated `__pycache__/*.pyc` if tracked (verify `.gitignore` covers them), ensure no default local record file is staged, and do not delete historical plan content.

## Data flow

JSON input -> `load_items_from_json` -> `build_assessment_output` or `build_review_packet` -> printed JSON. Persistence happens only with explicit `--persist-store`, appending unapproved statements/questions and a proposed review decision. No implicit writes.

## Failure modes

- Empty items: valid output/packet with zero items and no crash.
- Unresolved item not last: included in unresolved IDs.
- Missing evidence: advisory/needs-review finding, not fabricated evidence.
- Invalid classification: explicit error or explicit uncertain marker; no silent data loss.
- Invalid stage: clear error/flag, not silently accepted.
- Gate-blocked content: remains blocked; output must not claim approval occurred.
- JSON parse errors: clear failure without partial writes.

## Rollout/migration

Additive API/CLI changes with the bug fix. `ReviewPacket` new fields have defaults; assessment-output additions are additive. No data migration is required. Preserve backward-compatible existing output where practical, and update docs/tests to match.

## Out of scope

Full Spec 2 enforcement/logging schemas/error recovery, release approval, A-F definitions, a-d/A-F mapping, actual human approval workflow, new dependencies, and application-code generation.

## Validation

- `python3 -m unittest discover -s tests -v` — all tests pass.
- CLI smoke: `rules`, `prompt`, `check-text`, `evaluate`, `demo`, `roles`, `gates`, `assess`, `evidence`.
- Parse all JSON schemas and generated outputs; check whitespace (`git diff --check`); inspect final diff.
- Confirm no `__pycache__`/record file is staged, no approval/release language was introduced, A-F remain unresolved, and no new dependencies were added.
- Report only checks actually run.

## Open risks

- Test counts in `PRODUCT_DESCRIPTION.md` must be updated only after the actual test run.
- Confirm whether the implementation agent should commit; default is no commit unless explicitly requested.
