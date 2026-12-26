"""CLI for the proposed alignment and structured-review support module."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .alignment import (
    DEFAULT_ALIGNMENT_RULES,
    ReasoningItem,
    build_review_packet,
    evaluate_text,
    load_items_from_json,
    persist_review_packet,
    render_agent_context,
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

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
