> **Superseded historical plan.** This plan records an earlier repository snapshot and
> proposed workflow. Its inventory and status statements are not current; see
> [`implementation_plan.md`](../../implementation_plan.md) for the current integration
> status. Preserve this note and the historical content below for lineage.

# Plan: Document AI operating guidelines and align templets docs to the 8-section specification

## Goal

1. Document the AI operating guidelines the administrator provided.
2. Align existing templets documentation to the 8-section specification (all 8 sections represented and their required content satisfied).
3. Keep technology stack, architecture, and application-code generation marked **pending/not supplied** (spec section 4.2, out of scope unless separately approved).
4. Apply terminology: refer to the assistant as **"Artificial Intelligence Assistant"**, and note that Artificial Intelligence is software when making self-referential statements.

## Current state (verified)

- Root: `README.md`, `PRODUCT_DESCRIPTION.md` (362 lines), `pyproject.toml`, `project_record/` (prototype: `__init__.py`, `store.py`, `cli.py`), `tests/test_store.py`, `schema/` (2 JSON schemas), `docs/` (16 files).
- `project_record` is a dependency-free append-only JSONL prototype; `python3 -m unittest discover -s tests -v` → 4/4 pass. It is documented, not modified by this plan (application-code generation/modification out of scope unless approved).
- `docs/repository-layout.md` and `docs/source-pasted-text-1.md` **already exist**, so those README links resolve. `docs/glossary.md` **also exists** and is redundant with `repo-index.md` (which already has term definitions + a documentation index).
- markdownlint violations exist in `PRODUCT_DESCRIPTION.md` and `README.md` (MD060 table column style/alignment, MD012 multiple blank lines, MD022 blanks around headings, MD031/MD032 blanks around fences/lists, MD040 fenced-code language).

## Decisions (resolved)

- **Section 5 "Glossary" is satisfied by `repo-index.md`** (administrator: "change glossary to index"). Do not create a separate `glossary.md`. Consolidate: merge any unique glossary content into `repo-index.md`, then remove/archive `docs/glossary.md`, and update `README.md` and `PRODUCT_DESCRIPTION.md` to reference `repo-index.md` as the index/glossary (or drop the separate glossary entry).
- **Broken links**: `repository-layout.md` and `source-pasted-text-1.md` exist, so only the stale `glossary.md` link needs repointing to `repo-index.md`.
- **Spec JSON schemas**: add the latest specification's documentation-structure JSON schema (and the information-structuring-framework schema) to `schema/` as reference/enforcement schemas, satisfying section 8. Keep the existing 2 record schemas. All marked not-approved.
- **Lint**: fix all markdownlint violations in `PRODUCT_DESCRIPTION.md` and `README.md` (and new/edited docs) before completion.
- **`project_record` prototype**: document as-is; do not modify application code. The 4/4 test result is the functional baseline.
- **Terminology**: apply "Artificial Intelligence Assistant" and "Artificial Intelligence is software" phrasing across `README.md`, `PRODUCT_DESCRIPTION.md`, and role docs where self-referential.

## Ordered tasks (operator review + approval checkpoint before each)

1. **Create `docs/ai-operating-guidelines.md`** documenting the AI operating guidelines: administrator is primary decision-maker; follow safety/compliance without overstepping or destructive action unless authorized; explain understanding and initial approach before starting; prioritize work supporting the main goal; ask focused questions when unclear; communicate clearly/neutrally/accessibly; document original plan and requirements; keep work aligned; review outcomes for hidden bias; track progress; recognize community contributions; identify next steps. Add a README link. *Approval checkpoint.*
2. **Consolidate glossary→index**: ensure `repo-index.md` holds the term definitions and documentation index; merge any unique content from `docs/glossary.md` (verify, do not silently delete); remove or archive `docs/glossary.md`; update `README.md` and `PRODUCT_DESCRIPTION.md` to reference `repo-index.md` as the index/glossary. *Approval checkpoint.*
3. **Fix markdownlint violations** in `PRODUCT_DESCRIPTION.md` and `README.md`: MD060 (table pipe spacing/alignment), MD012 (one blank line max), MD022 (blank lines around headings), MD031/MD032 (blank lines around fences/lists), MD040 (fenced-code language). Verify readability unchanged. *Approval checkpoint.*
4. **Add spec JSON schemas** to `schema/` (documentation-structure and information-structuring-framework), valid JSON, marked reference/enforcement not approved; update the schema/docs references. *Approval checkpoint.*
5. **Apply terminology updates** ("Artificial Intelligence Assistant"; note AI is software) across `README.md`, `PRODUCT_DESCRIPTION.md`, and role docs where self-referential. *Approval checkpoint.*
6. **Verify 8-section alignment**: confirm each of the 8 spec sections and their required content is represented; confirm stack/architecture/code-generation remain pending/not supplied; confirm no application code added. *Approval checkpoint.*
7. **Final validation**: markdownlint clean on edited/new docs; JSON schemas valid; `python3 -m unittest discover -s tests -v` → 4/4; no guessed stack/architecture/codegen; glossary consolidated to `repo-index.md`. Operator approval before completion.

## Validation

- markdownlint clean on `PRODUCT_DESCRIPTION.md` and `README.md` (and all edited/new docs).
- All JSON schema files parse as valid JSON.
- `python3 -m unittest discover -s tests -v` → 4/4 pass.
- All 8 spec sections present with required content; no separate `glossary.md` (consolidated to `repo-index.md`).
- No technology stack or architecture selected; no application code generated.

## Open decisions / risks

- Keep the existing 2 record schemas or replace with spec schemas: recommendation is keep all and add the spec schemas as reference (non-destructive).
- Unique content in `docs/glossary.md` must be merged into `repo-index.md` before removal (verify first; do not delete content silently).
- Lint fixes may reflow tables/code fences; confirm readability and content unchanged.
- Any administrator-confirmed project-specific values (stack, benchmarks, qualifications, approver, code-generation gate) remain pending and must not be guessed.
