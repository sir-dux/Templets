"""CLI for the proposed alignment and structured-review support module."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .alignment import (
    ASSESSMENT_WORKFLOW_STAGES,
    AUTHORIZATION_GATES,
    CONSEQUENTIAL_ACTION_CATEGORIES,
    DEFAULT_ALIGNMENT_RULES,
    PROJECT_ROLES,
    ReasoningItem,
    build_assessment_output,
    build_review_packet,
    evaluate_text,
    load_items_from_json,
    persist_review_packet,
    record_evidence_source,
    render_agent_context,
    render_governance_context,
)
from .store import RecordStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect alignment rules, check text, and prepare human review packets."
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("rules", help="Print ordered supplied alignment rules (JSON)")

    prompt = subcommands.add_parser(
        "prompt", help="Render plain-language AI assistant alignment context"
    )
    prompt.add_argument(
        "--input",
        help="Optional JSON file with items and af_definitions to summarize",
    )

    check_text = subcommands.add_parser(
        "check-text", help="Run non-mutating alignment checks on one text string"
    )
    check_text.add_argument("text")

    evaluate = subcommands.add_parser(
        "evaluate", help="Evaluate structured JSON items and output a review packet"
    )
    evaluate.add_argument("input_file", help="Path to JSON input file")
    evaluate.add_argument(
        "--persist-store",
        help="Optional JSONL RecordStore path to explicitly append unapproved review records",
    )

    subcommands.add_parser(
        "demo", help="Run an in-memory illustrative example without writing files"
    )

    roles = subcommands.add_parser(
        "roles", help="Print project governance roles and responsibilities"
    )

    gates = subcommands.add_parser(
        "gates", help="Print authorization gates and consequential action categories"
    )

    assess = subcommands.add_parser(
        "assess",
        help="Run a structured assessment workflow and output structured results",
    )
    assess.add_argument("input_file", help="Path to JSON input file with items")
    assess.add_argument(
        "--question",
        help="Assessment question being addressed",
    )
    assess.add_argument(
        "--scope",
        help="Scope of the assessment",
    )
    assess.add_argument(
        "--stage",
        default="define_question",
        help="Current assessment workflow stage",
    )

    evidence = subcommands.add_parser(
        "evidence",
        help="Record metadata for one evidence source",
    )
    evidence.add_argument("source_id", help="Source identifier")
    evidence.add_argument("source_type", help="Type of source")
    evidence.add_argument("--location", default=None)
    evidence.add_argument("--author", default=None)
    evidence.add_argument("--date", default=None)
    return parser


def _print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def _load_packet(path: str | Path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items, af_definitions = load_items_from_json(data)
    return build_review_packet(items, af_definitions=af_definitions)


def _demo_items() -> list[ReasoningItem]:
    return [
        ReasoningItem(
            item_id="demo-1",
            original_wording="Human administrators retain approval and release authority.",
            source="Illustrative sample #1",
            chronological_position=1,
            information_tag="a",
            governance_category="A",
            record_kind="source_material",
            status="supplied",
            interpretation="The assistant provides advisory review only.",
        ),
        ReasoningItem(
            item_id="demo-2",
            original_wording="What definitions apply to categories A through F?",
            source="Illustrative sample #2",
            chronological_position=2,
            information_tag="b",
            record_kind="question",
            status="open",
            notes="Remains unresolved until supplied by the administrator.",
        ),
    ]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "rules":
        _print_json([asdict(rule) for rule in DEFAULT_ALIGNMENT_RULES])
        return 0

    if args.command == "prompt":
        packet = _load_packet(args.input) if args.input else None
        print(render_agent_context(packet))
        return 0

    if args.command == "check-text":
        findings = evaluate_text(args.text)
        _print_json(
            {
                "approval_status": "pending_human_review",
                "gate_blocked": any(f.severity == "gate_blocked" for f in findings),
                "findings": [asdict(f) for f in findings],
            }
        )
        return 0

    if args.command == "evaluate":
        packet = _load_packet(args.input_file)
        if args.persist_store:
            store = RecordStore(args.persist_store)
            persist_review_packet(store, packet, source=args.input_file)
        _print_json(packet.to_dict())
        return 0

    if args.command == "demo":
        packet = build_review_packet(_demo_items())
        _print_json(packet.to_dict())
        return 0

    if args.command == "roles":
        _print_json(
            [asdict(role) for role in PROJECT_ROLES],
        )
        return 0

    if args.command == "gates":
        _print_json(
            {
                "authorization_gates": [asdict(gate) for gate in AUTHORIZATION_GATES],
                "consequential_action_categories": [
                    asdict(cat) for cat in CONSEQUENTIAL_ACTION_CATEGORIES
                ],
            }
        )
        return 0

    if args.command == "assess":
        data = json.loads(Path(args.input_file).read_text(encoding="utf-8"))
        items, af_definitions = load_items_from_json(data)
        try:
            output = build_assessment_output(
                items,
                assessment_question=args.question or "",
                scope=args.scope or "",
                workflow_stage=args.stage,
                af_definitions=af_definitions,
            )
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            return 2
        _print_json(output)
        return 0

    if args.command == "evidence":
        source = record_evidence_source(
            source_id=args.source_id,
            source_type=args.source_type,
            location=args.location,
            author=args.author,
            date=args.date,
        )
        _print_json(asdict(source))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
