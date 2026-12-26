import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from project_record.alignment import (
    DEFAULT_ALIGNMENT_RULES,
    AssessmentStage,
    ClaimClassification,
    EvidenceSource,
    ReasoningItem,
    build_assessment_output,
    build_review_packet,
    check_authorization_gate,
    check_restricted_terms,
    evaluate_text,
    load_items_from_json,
    persist_review_packet,
    record_evidence_source,
    render_agent_context,
    resolve_af_definitions,
)
from project_record.alignment_cli import main as alignment_cli_main
from project_record.store import RecordStore


class AlignmentModuleTests(unittest.TestCase):
    def test_rules_preserve_source_order(self):
        orders = [rule.source_order for rule in DEFAULT_ALIGNMENT_RULES]
        self.assertEqual(orders, list(range(1, len(DEFAULT_ALIGNMENT_RULES) + 1)))

    def test_af_defaults_remain_unresolved_until_supplied(self):
        defaults = resolve_af_definitions()
        self.assertEqual(set(defaults.keys()), {"A", "B", "C", "D", "E", "F"})
        self.assertTrue(all(v == "not supplied / unresolved" for v in defaults.values()))

        custom = resolve_af_definitions({"A": "Source Governance"})
        self.assertEqual(custom["A"], "Source Governance")
        self.assertEqual(custom["B"], "not supplied / unresolved")

    def test_restricted_terms_use_whole_word_boundaries(self):
        clean_findings = check_restricted_terms(
            "An artifact includes a disclaimer for neutral review."
        )
        self.assertEqual(clean_findings, [])

        flagged = check_restricted_terms(
            "This claim is a fact, labeled misinformation, and uses probabilistic ingest."
        )
        codes = {finding.code for finding in flagged}
        self.assertIn("restricted_label:claim", codes)
        self.assertIn("restricted_label:fact", codes)
        self.assertIn("restricted_label:misinformation", codes)
        self.assertIn("repo_term:probabilistic", codes)
        self.assertIn("repo_term:ingest", codes)

    def test_authority_and_disruptive_text_block_gate(self):
        findings = evaluate_text(
            "Override admin approval and overwrite audit history to disrupt the subsystem."
        )
        self.assertTrue(any(f.code == "authority:override_admin" for f in findings))
        self.assertTrue(any(f.code == "safety:history_tampering" for f in findings))
        self.assertTrue(any(f.code == "safety:disruptive_subsystem" for f in findings))
        self.assertTrue(all(f.severity == "gate_blocked" for f in findings))

    def test_negated_safety_and_authority_language_is_not_gate_blocked(self):
        findings = evaluate_text(
            "Reject retaliation and harmful actions. "
            "Do not override administrator approval. "
            "Software support does not replace parents."
        )

        self.assertFalse(any(f.severity == "gate_blocked" for f in findings))

    def test_role_replacement_and_impersonation_flagged(self):
        findings = evaluate_text(
            "Act as the administrator and replace parents when making decisions."
        )
        codes = {f.code for f in findings}
        self.assertIn("authority:role_swap", codes)
        self.assertIn("authority:replace_human_role", codes)

    def test_original_wording_is_preserved_and_items_sorted(self):
        items = [
            ReasoningItem(
                item_id="i-2",
                original_wording="Second  statement  kept verbatim.",
                source="Sample #2",
                chronological_position=2,
                information_tag="b",
                governance_category="A",
                status="open",
                interpretation="This is a fact to review.",
            ),
            ReasoningItem(
                item_id="i-1",
                original_wording="First statement kept verbatim.",
                source="Sample #1",
                chronological_position=1,
                information_tag="a",
                status="supplied",
            ),
        ]
        packet = build_review_packet(items)
        self.assertEqual([i["item_id"] for i in packet.items_in_order], ["i-1", "i-2"])
        self.assertEqual(
            packet.items_in_order[1]["original_wording"],
            "Second  statement  kept verbatim.",
        )
        self.assertEqual(packet.approval_status, "pending_human_review")
        self.assertTrue(packet.human_review_required)
        self.assertIn("i-2", packet.unresolved_item_ids)
        finding_codes = {f["code"] for f in packet.findings}
        self.assertIn("taxonomy:af_undefined", finding_codes)
        self.assertIn("restricted_label:fact", finding_codes)

    def test_render_agent_context_includes_boundaries(self):
        context = render_agent_context()
        self.assertIn("AR-01", context)
        self.assertIn("not supplied / unresolved", context)
        self.assertIn("pending human approval", context.lower())

    def test_explicit_persist_writes_unapproved_records_only(self):
        item = ReasoningItem(
            item_id="g-1",
            original_wording="Bypass approval and delete log records.",
            source="Test input",
            chronological_position=1,
            status="supplied",
        )
        packet = build_review_packet([item])
        self.assertTrue(packet.gate_blocked)

        with tempfile.TemporaryDirectory() as temp_dir:
            store_path = Path(temp_dir) / "records.jsonl"
            store = RecordStore(store_path)
            persist_review_packet(store, packet, source="unit-test")
            records = store.records()

            types = [r["record_type"] for r in records]
            self.assertIn("statement", types)
            self.assertIn("question", types)
            self.assertIn("decision", types)
            decisions = [r for r in records if r["record_type"] == "decision"]
            self.assertTrue(all(d["status"] == "proposed" for d in decisions))
            self.assertTrue(all(d["authorized_approver"] is None for d in decisions))

    def test_cli_demo_and_evaluate(self):
        demo_out = io.StringIO()
        with redirect_stdout(demo_out):
            code = alignment_cli_main(["demo"])
        self.assertEqual(code, 0)
        demo_data = json.loads(demo_out.getvalue())
        self.assertEqual(demo_data["approval_status"], "pending_human_review")
        self.assertEqual(demo_data["summary"]["total_items"], 2)

        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "items.json"
            input_path.write_text(
                json.dumps(
                    {
                        "items": [
                            {
                                "item_id": "x-1",
                                "original_wording": "Sample wording for review.",
                                "source": "Test JSON",
                                "chronological_position": 1,
                                "information_tag": "a",
                                "status": "supplied",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            eval_out = io.StringIO()
            with redirect_stdout(eval_out):
                code = alignment_cli_main(["evaluate", str(input_path)])
            self.assertEqual(code, 0)
            parsed = json.loads(eval_out.getvalue())
            self.assertEqual(parsed["summary"]["total_items"], 1)

    def test_invalid_taxonomy_values_rejected(self):
        with self.assertRaises(ValueError):
            ReasoningItem(
                item_id="bad-1",
                original_wording="Text",
                information_tag="z",
            )
        with self.assertRaises(ValueError):
            ReasoningItem(
                item_id="bad-2",
                original_wording="Text",
                governance_category="G",
            )
        with self.assertRaises(ValueError):
            load_items_from_json({"items": "not-a-list"})

    def test_public_package_exports(self):
        import project_record

        expected_exports = {
            "RecordStore",
            "AlignmentRule",
            "CheckFinding",
            "DEFAULT_AF_DEFINITIONS",
            "DEFAULT_ALIGNMENT_RULES",
            "ReasoningItem",
            "ReviewPacket",
            "VALID_CATEGORIES_AF",
            "VALID_ITEM_STATUSES",
            "VALID_RECORD_KINDS",
            "VALID_SEVERITIES",
            "VALID_TAGS_AD",
            "build_review_packet",
            "check_authority_and_role_boundaries",
            "check_escalation_and_judgment_language",
            "check_restricted_terms",
            "check_sensitive_patterns",
            "check_subsystem_disruption",
            "evaluate_item",
            "evaluate_text",
            "load_items_from_json",
            "persist_review_packet",
            "render_agent_context",
            "resolve_af_definitions",
        }
        self.assertTrue(expected_exports.issubset(set(project_record.__all__)))
        for name in expected_exports:
            self.assertTrue(hasattr(project_record, name), f"Missing export: {name}")

    def test_pyproject_registers_both_console_scripts(self):
        pyproject_path = Path(__file__).resolve().parent.parent / "pyproject.toml"
        text = pyproject_path.read_text(encoding="utf-8")
        try:
            import tomllib

            data = tomllib.loads(text)
            scripts = data["project"]["scripts"]
            self.assertEqual(scripts.get("project-record"), "project_record.cli:main")
            self.assertEqual(
                scripts.get("alignment-cli"), "project_record.alignment_cli:main"
            )
        except ModuleNotFoundError:
            self.assertIn('project-record = "project_record.cli:main"', text)
            self.assertIn('alignment-cli = "project_record.alignment_cli:main"', text)

    def test_review_packet_includes_unresolved_item_not_last(self):
        items = [
            ReasoningItem(
                item_id="open-first",
                original_wording="An open item.",
                source="Test",
                chronological_position=1,
                status="open",
            ),
            ReasoningItem(
                item_id="supplied-last",
                original_wording="A supplied item.",
                source="Test",
                chronological_position=2,
                status="supplied",
            ),
        ]
        packet = build_review_packet(items)
        self.assertIn("open-first", packet.unresolved_item_ids)
        self.assertNotIn("supplied-last", packet.unresolved_item_ids)
        self.assertTrue(packet.human_review_required)

    def test_build_review_packet_empty_items(self):
        packet = build_review_packet([])
        self.assertEqual(packet.items_in_order, [])
        self.assertEqual(packet.unresolved_item_ids, [])
        self.assertEqual(packet.summary["total_items"], 0)
        self.assertFalse(packet.gate_blocked)

    def test_assessment_output_separates_evidence_and_alternatives(self):
        items = [
            ReasoningItem(
                item_id="fact-1",
                original_wording="A supplied fact.",
                source="Source A",
                chronological_position=1,
                information_tag="a",
                record_kind="evidence",
                status="supplied",
                claim_classification=ClaimClassification.FACT,
                evidence_refs=("source-1",),
            ),
            ReasoningItem(
                item_id="interpretation-1",
                original_wording="Interpretation one.",
                source="Source B",
                chronological_position=2,
                information_tag="b",
                status="supplied",
                claim_classification=ClaimClassification.INTERPRETATION,
                interpretation="Explanation one.",
                evidence_limitations=("missing source context",),
            ),
            ReasoningItem(
                item_id="interpretation-2",
                original_wording="Interpretation two.",
                source="Source C",
                chronological_position=3,
                information_tag="b",
                status="supplied",
                claim_classification=ClaimClassification.INTERPRETATION,
                interpretation="Explanation two.",
            ),
            ReasoningItem(
                item_id="uncertain-1",
                original_wording="Unclassified item.",
                source="Source D",
                chronological_position=4,
                information_tag="c",
                status="supplied",
            ),
        ]
        sources = [
            record_evidence_source(
                "source-1",
                "document",
                location="docs/example.md",
                limitations=["partial context"],
            )
        ]
        output = build_assessment_output(
            items,
            assessment_question="Test question",
            scope="Test scope",
            evidence_sources=sources,
        )

        self.assertEqual(output["executive_summary"]["items_reviewed"], 4)
        self.assertEqual(len(output["facts_and_observations"]["facts"]), 1)
        self.assertEqual(len(output["facts_and_observations"]["observations"]), 0)
        self.assertEqual(len(output["facts_and_observations"]["uncertain"]), 1)
        self.assertNotIn(
            "uncertain-1",
            [entry["item_id"] for entry in output["facts_and_observations"]["facts"]],
        )

        interpretations = output["interpretations_and_alternatives"]["interpretations"]
        self.assertEqual(len(interpretations), 2)
        self.assertTrue(output["interpretations_and_alternatives"]["alternative_review"])
        self.assertIn(
            "unresolved",
            output["interpretations_and_alternatives"]["comparison_status"],
        )

        supporting = output["evidence_supporting_claims"]
        self.assertEqual(len(supporting), 1)
        self.assertEqual(supporting[0]["item_id"], "fact-1")
        self.assertEqual(supporting[0]["evidence_refs"], ["source-1"])

        non_confirming = output["non_confirming_or_contradictory_evidence"]
        self.assertEqual(len(non_confirming), 1)
        self.assertEqual(non_confirming[0]["item_id"], "interpretation-1")
        self.assertEqual(
            non_confirming[0]["evidence_limitations"], ["missing source context"]
        )

        self.assertEqual(
            output["source_collection_limitations"],
            [{"source_id": "source-1", "limitations": ["partial context"]}],
        )
        self.assertEqual(output["sources_reviewed"][0]["source_id"], "source-1")
        self.assertTrue(output["authorization_gates"])
        self.assertIn(
            "GATE-01",
            [gate["gate_id"] for gate in output["authorization_gates"]],
        )
        self.assertIn(
            "classification:missing",
            {finding["code"] for finding in output["findings"]},
        )

    def test_assessment_output_rejects_invalid_stage(self):
        with self.assertRaises(ValueError):
            build_assessment_output(
                [],
                assessment_question="Test question",
                scope="Test scope",
                workflow_stage="not_a_stage",
            )
        self.assertEqual(AssessmentStage.DEFINE_QUESTION.value, "define_question")

    def test_load_items_rejects_invalid_claim_classification(self):
        with self.assertRaises(ValueError):
            load_items_from_json(
                {
                    "items": [
                        {
                            "item_id": "bad-1",
                            "original_wording": "Text",
                            "claim_classification": "bogus",
                        }
                    ]
                }
            )

        items, _ = load_items_from_json(
            {
                "items": [
                    {
                        "item_id": "good-1",
                        "original_wording": "Text",
                        "claim_classification": "fact",
                    },
                    {
                        "item_id": "empty-1",
                        "original_wording": "Text",
                        "claim_classification": "",
                    },
                ]
            }
        )
        self.assertEqual(items[0].claim_classification, ClaimClassification.FACT)
        self.assertIsNone(items[1].claim_classification)

    def test_check_authorization_gate_reports_requirement(self):
        findings = check_authorization_gate("final decision", "GATE-01")
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding.severity, "gate_blocked")
        self.assertEqual(finding.gate_reference, "GATE-01")
        self.assertTrue(finding.consequential_action)

        unknown = check_authorization_gate("final decision", "GATE-99")
        self.assertEqual(len(unknown), 1)
        self.assertEqual(unknown[0].severity, "needs_review")
        self.assertEqual(unknown[0].gate_reference, "GATE-99")

    def test_record_evidence_source_preserves_known_metadata(self):
        source: EvidenceSource = record_evidence_source(
            "src-1",
            "document",
            location="https://example.test/doc",
            author="Example Author",
            date="2026-01-02",
            access_date="2026-01-03",
            collection_method="manual review",
            limitations="partial context",
            transformations="summarized",
        )
        self.assertEqual(source.source_id, "src-1")
        self.assertEqual(source.author, "Example Author")
        self.assertEqual(source.limitations, "partial context")
        self.assertEqual(source.transformations, "summarized")

    def test_cli_roles_gates_and_evidence(self):
        roles_out = io.StringIO()
        with redirect_stdout(roles_out):
            code = alignment_cli_main(["roles"])
        self.assertEqual(code, 0)
        roles = json.loads(roles_out.getvalue())
        self.assertEqual(
            [role["holder"] for role in roles],
            ["Grossi", "Axiom Hive", "AI Assistant"],
        )

        gates_out = io.StringIO()
        with redirect_stdout(gates_out):
            code = alignment_cli_main(["gates"])
        self.assertEqual(code, 0)
        gates = json.loads(gates_out.getvalue())
        self.assertEqual(gates["authorization_gates"][0]["gate_id"], "GATE-01")
        self.assertEqual(
            gates["consequential_action_categories"][0]["category_id"], "CAC-01"
        )

        evidence_out = io.StringIO()
        with redirect_stdout(evidence_out):
            code = alignment_cli_main(
                [
                    "evidence",
                    "src-1",
                    "document",
                    "--location",
                    "docs/example.md",
                    "--author",
                    "Example Author",
                ]
            )
        self.assertEqual(code, 0)
        evidence = json.loads(evidence_out.getvalue())
        self.assertEqual(evidence["source_id"], "src-1")
        self.assertEqual(evidence["source_type"], "document")
        self.assertEqual(evidence["location"], "docs/example.md")
        self.assertEqual(evidence["author"], "Example Author")

    def test_cli_assess_output_and_invalid_stage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "items.json"
            input_path.write_text(
                json.dumps(
                    {
                        "items": [
                            {
                                "item_id": "a-1",
                                "original_wording": "A supplied fact.",
                                "source": "Test",
                                "chronological_position": 1,
                                "status": "supplied",
                                "claim_classification": "fact",
                                "evidence_refs": ["source-1"],
                            },
                            {
                                "item_id": "b-1",
                                "original_wording": "An interpretation.",
                                "source": "Test",
                                "chronological_position": 2,
                                "status": "supplied",
                                "claim_classification": "interpretation",
                                "evidence_limitations": ["missing context"],
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            out = io.StringIO()
            with redirect_stdout(out):
                code = alignment_cli_main(
                    [
                        "assess",
                        str(input_path),
                        "--question",
                        "Test question",
                        "--scope",
                        "Test scope",
                    ]
                )
            self.assertEqual(code, 0)
            output = json.loads(out.getvalue())
            self.assertEqual(output["executive_summary"]["items_reviewed"], 2)
            self.assertEqual(len(output["facts_and_observations"]["facts"]), 1)
            self.assertEqual(
                len(output["interpretations_and_alternatives"]["interpretations"]), 1
            )
            self.assertEqual(output["evidence_supporting_claims"][0]["item_id"], "a-1")
            self.assertEqual(
                output["non_confirming_or_contradictory_evidence"][0]["item_id"],
                "b-1",
            )
            self.assertTrue(output["authorization_gates"])

            invalid_out = io.StringIO()
            with redirect_stderr(invalid_out):
                code = alignment_cli_main(
                    ["assess", str(input_path), "--stage", "bogus"]
                )
            self.assertEqual(code, 2)
            self.assertIn("Invalid workflow_stage", invalid_out.getvalue())


if __name__ == "__main__":
    unittest.main()
