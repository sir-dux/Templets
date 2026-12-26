from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4


VALID_STATUSES = {
    "statement": {"supplied", "confirmed", "proposed", "assumed", "disputed", "unresolved"},
    "requirement": {"confirmed", "proposed", "assumed", "disputed", "unresolved"},
    "question": {"open", "answered", "deferred"},
    "decision": {"proposed", "approved", "rejected", "deferred"},
}

VALID_TAGS = {"a", "b", "c", "d"}


class RecordStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        event = {**event, "event_id": str(uuid4()), "event_timestamp": self._now()}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
        return event

    def read_events(self) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Invalid JSON in {self.path} at line {line_number}"
                    ) from exc
        return events

    def records(self) -> list[dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        next_position: dict[str, int] = {}
        for event in self.read_events():
            record_type = event.get("record_type")
            record_id = event.get("record_id")
            if record_type not in VALID_STATUSES or not isinstance(record_id, str):
                raise ValueError("Event has an invalid record type or identifier")

            if event["action"] == "create":
                records[record_id] = {
                    **event["record"],
                    "record_id": record_id,
                    "record_type": record_type,
                    "change_history": [],
                }
                next_position[record_id] = len(records)
            elif event["action"] == "update":
                if record_id not in records:
                    raise ValueError(f"Cannot update unknown record: {record_id}")
                history_entry = {
                    "event_id": event["event_id"],
                    "event_timestamp": event["event_timestamp"],
                    "reason": event.get("reason", ""),
                }
                records[record_id]["change_history"].append(history_entry)
                records[record_id].update(event["changes"])
            else:
                raise ValueError(f"Unsupported event action: {event['action']}")

        return sorted(
            records.values(),
            key=lambda record: record.get("chronological_position", 0),
        )

    def create_statement(
        self,
        original_wording: str,
        *,
        source: str = "unknown",
        date: str | None = None,
        chronological_position: int | None = None,
        tag: str | None = None,
        tag_rationale: str = "",
        status: str = "supplied",
        related_ids: Iterable[str] = (),
        evidence: Iterable[str] = (),
    ) -> dict[str, Any]:
        if not original_wording.strip():
            raise ValueError("Original wording cannot be empty")
        if tag is not None and tag not in VALID_TAGS:
            raise ValueError(f"Invalid tag: {tag}")
        if status not in VALID_STATUSES["statement"]:
            raise ValueError(f"Invalid statement status: {status}")

        record_id = str(uuid4())
        position = (
            chronological_position
            if chronological_position is not None
            else len(self.records()) + 1
        )
        record = {
            "identifier": record_id,
            "original_wording": original_wording,
            "source": source,
            "date": date,
            "chronological_position": position,
            "information_tag": tag,
            "tag_rationale": tag_rationale,
            "related_ids": list(related_ids),
            "evidence": list(evidence),
            "status": status,
        }
        self.append(
            {
                "action": "create",
                "record_type": "statement",
                "record_id": record_id,
                "record": record,
            }
        )
        return record

    def create_requirement(
        self,
        original_wording: str,
        *,
        organized_requirement: str,
        interpretation: str = "",
        source: str = "unknown",
        date: str | None = None,
        status: str = "proposed",
        rationale: str = "",
        related_ids: Iterable[str] = (),
        dependencies: Iterable[str] = (),
        conflicts: Iterable[str] = (),
        verification_method: str = "",
        evidence: Iterable[str] = (),
    ) -> dict[str, Any]:
        if not original_wording.strip():
            raise ValueError("Original wording cannot be empty")
        if status not in VALID_STATUSES["requirement"]:
            raise ValueError(f"Invalid requirement status: {status}")

        record_id = str(uuid4())
        record = {
            "identifier": record_id,
            "original_wording": original_wording,
            "source": source,
            "date": date,
            "chronological_position": len(self.records()) + 1,
            "organized_requirement": organized_requirement,
            "interpretation": interpretation,
            "status": status,
            "rationale": rationale,
            "related_ids": list(related_ids),
            "dependencies": list(dependencies),
            "conflicts": list(conflicts),
            "verification_method": verification_method,
            "evidence": list(evidence),
            "approval_status": "unapproved",
            "approval_record": None,
        }
        self.append(
            {
                "action": "create",
                "record_type": "requirement",
                "record_id": record_id,
                "record": record,
            }
        )
        return record

    def create_question(
        self,
        question_text: str,
        *,
        related_ids: Iterable[str] = (),
        reason: str = "",
        status: str = "open",
    ) -> dict[str, Any]:
        if not question_text.strip():
            raise ValueError("Question text cannot be empty")
        if status not in VALID_STATUSES["question"]:
            raise ValueError(f"Invalid question status: {status}")

        record_id = str(uuid4())
        record = {
            "identifier": record_id,
            "question_text": question_text,
            "related_ids": list(related_ids),
            "reason": reason,
            "answer": None,
            "answer_source": None,
            "answer_date": None,
            "status": status,
            "chronological_position": len(self.records()) + 1,
        }
        self.append(
            {
                "action": "create",
                "record_type": "question",
                "record_id": record_id,
                "record": record,
            }
        )
        return record

    def create_decision(
        self,
        decision_statement: str,
        *,
        linked_requirements: Iterable[str] = (),
        rationale: str = "",
        alternatives: Iterable[str] = (),
        risks: Iterable[str] = (),
        dependencies: Iterable[str] = (),
        decision_owner: str = "unresolved",
        status: str = "proposed",
    ) -> dict[str, Any]:
        if not decision_statement.strip():
            raise ValueError("Decision statement cannot be empty")
        if status != "proposed":
            raise ValueError("Decision records must start as proposed")

        record_id = str(uuid4())
        record = {
            "identifier": record_id,
            "decision_statement": decision_statement,
            "status": status,
            "linked_requirements": list(linked_requirements),
            "rationale": rationale,
            "alternatives": list(alternatives),
            "risks": list(risks),
            "dependencies": list(dependencies),
            "decision_owner": decision_owner,
            "authorized_approver": None,
            "approval_method": None,
            "approval_date": None,
            "chronological_position": len(self.records()) + 1,
        }
        self.append(
            {
                "action": "create",
                "record_type": "decision",
                "record_id": record_id,
                "record": record,
            }
        )
        return record

    def update_record(
        self, record_id: str, changes: dict[str, Any], *, reason: str = ""
    ) -> dict[str, Any]:
        records = {record["identifier"]: record for record in self.records()}
        if record_id not in records:
            raise ValueError(f"Unknown record: {record_id}")
        record = records[record_id]
        protected_fields = {
            "identifier",
            "record_id",
            "record_type",
            "original_wording",
            "approval_status",
            "approval_record",
            "authorized_approver",
            "approval_method",
            "approval_date",
        }
        protected_changes = protected_fields.intersection(changes)
        if protected_changes:
            fields = ", ".join(sorted(protected_changes))
            raise ValueError(f"Protected record fields cannot be updated: {fields}")

        if "status" in changes:
            new_status = changes["status"]
            if (
                not isinstance(new_status, str)
                or new_status not in VALID_STATUSES[record["record_type"]]
            ):
                raise ValueError(
                    f"Invalid {record['record_type']} status: {new_status}"
                )
            if (
                record["record_type"] == "decision"
                and changes["status"] == "approved"
            ):
                raise ValueError(
                    "Decision approval must be recorded through approve_decision"
                )

        return self._append_update(record_id, record, changes, reason)

    def _append_update(
        self,
        record_id: str,
        record: dict[str, Any],
        changes: dict[str, Any],
        reason: str,
    ) -> dict[str, Any]:
        event = self.append(
            {
                "action": "update",
                "record_type": record["record_type"],
                "record_id": record_id,
                "changes": changes,
                "reason": reason,
            }
        )
        updated = record.copy()
        updated.update(changes)
        updated.setdefault("change_history", []).append(
            {
                "event_id": event["event_id"],
                "event_timestamp": event["event_timestamp"],
                "reason": reason,
            }
        )
        return updated

    def approve_decision(
        self,
        record_id: str,
        *,
        approver: str,
        method: str,
        date: str | None = None,
    ) -> dict[str, Any]:
        if not approver.strip() or not method.strip():
            raise ValueError("Approver and approval method are required")
        records = {record["identifier"]: record for record in self.records()}
        if record_id not in records:
            raise ValueError(f"Unknown record: {record_id}")
        record = records[record_id]
        if record["record_type"] != "decision":
            raise ValueError("Only decision records can be approved")

        return self._append_update(
            record_id,
            record,
            {
                "status": "approved",
                "authorized_approver": approver,
                "approval_method": method,
                "approval_date": date or self._now(),
            },
            reason="Human approval recorded",
        )
