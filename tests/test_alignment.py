import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from project_record.alignment import (
    DEFAULT_ALIGNMENT_RULES,
    ReasoningItem,
    build_review_packet,
    check_restricted_terms,
    evaluate_text,
    load_items_from_json,
    persist_review_packet,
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

        negated = check_restricted_terms(
            "Do not label items misinformation, and keep summaries clear."
        )
        self.assertEqual(negated, [])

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


if __name__ == "__main__":
    unittest.main()
