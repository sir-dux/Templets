from __future__ import annotations

import argparse
import json
from pathlib import Path

from .store import RecordStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Preserve and review project records."
    )
    parser.add_argument(
        "--store",
        default=".project-record.jsonl",
        help="JSONL record history (default: .project-record.jsonl)",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    statement = subcommands.add_parser("statement", help="Capture an original statement")
    statement.add_argument("text")
    statement.add_argument("--source", default="unknown")
    statement.add_argument("--date")
    statement.add_argument("--position", type=int)
    statement.add_argument("--tag", choices=["a", "b", "c", "d"])
    statement.add_argument("--tag-rationale", default="")
    statement.add_argument(
        "--status",
        choices=["supplied", "confirmed", "proposed", "assumed", "disputed", "unresolved"],
        default="supplied",
    )

    requirement = subcommands.add_parser("requirement", help="Create a requirement")
    requirement.add_argument("original")
    requirement.add_argument("--organized", required=True)
    requirement.add_argument("--interpretation", default="")
    requirement.add_argument("--source", default="unknown")
    requirement.add_argument("--status", choices=["confirmed", "proposed", "assumed", "disputed", "unresolved"], default="proposed")

    question = subcommands.add_parser("question", help="Create an unresolved question")
    question.add_argument("text")
    question.add_argument("--related", action="append", default=[], dest="related")
    question.add_argument("--reason", default="")

    decision = subcommands.add_parser("decision", help="Create a decision")
    decision.add_argument("text")
    decision.add_argument("--owner", default="unresolved")
    decision.add_argument("--rationale", default="")
    decision.add_argument("--linked", action="append", default=[], dest="linked")

    approve = subcommands.add_parser("approve", help="Record human approval")
    approve.add_argument("record_id")
    approve.add_argument("--approver", required=True)
    approve.add_argument("--method", required=True)
    approve.add_argument("--date")

    subcommands.add_parser("list", help="List current records")
    subcommands.add_parser("history", help="List append-only events")
    subcommands.add_parser("review", help="Show unresolved and proposed records")
    return parser


def print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = RecordStore(args.store)

    if args.command == "statement":
        print_json(
            store.create_statement(
                args.text,
                source=args.source,
                date=args.date,
                chronological_position=args.position,
                tag=args.tag,
                tag_rationale=args.tag_rationale,
                status=args.status,
            )
        )
    elif args.command == "requirement":
        print_json(
            store.create_requirement(
                args.original,
                organized_requirement=args.organized,
                interpretation=args.interpretation,
                source=args.source,
                status=args.status,
            )
        )
    elif args.command == "question":
        print_json(
            store.create_question(
                args.text,
                related_ids=args.related,
                reason=args.reason,
            )
        )
    elif args.command == "decision":
        print_json(
            store.create_decision(
                args.text,
                linked_requirements=args.linked,
                rationale=args.rationale,
                decision_owner=args.owner,
            )
        )
    elif args.command == "approve":
        print_json(
            store.approve_decision(
                args.record_id,
                approver=args.approver,
                method=args.method,
                date=args.date,
            )
        )
    elif args.command == "list":
        print_json(store.records())
    elif args.command == "history":
        print_json(store.read_events())
    elif args.command == "review":
        records = store.records()
        print_json(
            [
                record
                for record in records
                if record.get("status") in {"open", "proposed", "unresolved", "assumed", "disputed"}
            ]
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
