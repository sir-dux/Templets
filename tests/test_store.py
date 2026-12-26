import tempfile
import unittest
from pathlib import Path

from project_record.store import RecordStore


class RecordStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store_path = Path(self.temp_dir.name) / "records.jsonl"
        self.store = RecordStore(self.store_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_statement_preserves_original_text_and_history(self):
        statement = self.store.create_statement(
            "Keep  the original text.",
            source="Pasted text #1",
            tag="a",
            status="supplied",
        )

        updated = self.store.update_record(
            statement["identifier"],
            {"status": "confirmed"},
            reason="Administrator corrected review status",
        )

        self.assertEqual(updated["original_wording"], "Keep  the original text.")
        self.assertEqual(updated["status"], "confirmed")
        self.assertEqual(len(updated["change_history"]), 1)
        self.assertEqual(len(self.store.read_events()), 2)

    def test_invalid_tag_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid tag"):
            self.store.create_statement("A statement", tag="z")

    def test_decision_requires_approval_details(self):
        decision = self.store.create_decision("Approve the implementation")

        with self.assertRaisesRegex(ValueError, "required"):
            self.store.approve_decision(
                decision["identifier"], approver="", method=""
            )

    def test_decision_approval_is_recorded(self):
        decision = self.store.create_decision("Approve the implementation")
        approved = self.store.approve_decision(
            decision["identifier"],
            approver="Administrator",
            method="Recorded review",
            date="2026-12-25",
        )

        self.assertEqual(approved["status"], "approved")
        self.assertEqual(approved["authorized_approver"], "Administrator")
        self.assertEqual(approved["approval_method"], "Recorded review")
        self.assertEqual(approved["approval_date"], "2026-12-25")


if __name__ == "__main__":
    unittest.main()
