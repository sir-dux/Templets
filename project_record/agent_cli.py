"""CLI for the rule-aligned, resource-automated local agent system."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .agent_system import (
    DEFAULT_COMMAND_DENYLIST,
    DEFAULT_RESOURCE_BUDGET,
    DEFAULT_SAFE_PROFILE,
    QueuedTask,
    SessionStore,
    collect_resource_snapshot,
    compute_safe_concurrency,
    evaluate_action,
    index_repository,
    load_tasks_from_json,
    render_agent_system_context,
    run_approved_command,
    schedule_tasks,
    search_index,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rule-aligned local agent system with resource automation."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    resources = sub.add_parser(
        "resources", help="Show live local resource snapshot and safe concurrency"
    )
    resources.add_argument("--path", default=".")

    sub.add_parser(
        "profile", help="Show default safe permission profile and hard command denylist"
    )

    index = sub.add_parser(
        "index", help="Build a resource-bounded local repository index"
    )
    index.add_argument("--root", default=".")
    index.add_argument("--query", default="")

    plan_task = sub.add_parser(
        "plan-task", help="Evaluate one proposed action without executing it"
    )
    plan_task.add_argument("action_type")
    plan_task.add_argument("payload")

    schedule = sub.add_parser(
        "schedule", help="Schedule tasks from a JSON file without executing them"
    )
    schedule.add_argument("input_file")
    schedule.add_argument("--done", action="append", default=[])
    schedule.add_argument("--root", default=".")

    sub.add_parser(
        "schedule-demo",
        help="Run an in-memory multi-task scheduling demo without executing commands",
    )

    run_cmd = sub.add_parser(
        "run",
        help="Execute one explicitly approved shell command with safety and resource caps",
    )
    run_cmd.add_argument("cmd")
    run_cmd.add_argument("--approver", required=True)
    run_cmd.add_argument("--method", required=True)
    run_cmd.add_argument("--cwd", default=".")
    run_cmd.add_argument("--session-log")

    context = sub.add_parser(
        "context", help="Render unified agent context (rules, permissions, resources)"
    )
    context.add_argument("--root", default=".")
    context.add_argument("--session-log")
    return parser


def _print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def _demo_tasks() -> list[QueuedTask]:
    return [
        QueuedTask(
            task_id="t-index",
            title="Inspect local repository structure",
            action_type="search_repo",
            payload="List documentation and Python modules for context.",
            priority=10,
            estimated_memory_mb=32.0,
            information_tag="a",
            governance_category="A",
        ),
        QueuedTask(
            task_id="t-test",
            title="Run unit test suite after approval",
            action_type="shell_command",
            payload="python3 -m unittest discover -s tests -v",
            priority=20,
            estimated_memory_mb=128.0,
            isolated_worktree=True,
            information_tag="b",
        ),
        QueuedTask(
            task_id="t-report",
            title="Summarize results after tests complete",
            action_type="plan",
            payload="Prepare a beginner-friendly summary for administrator review.",
            priority=30,
            depends_on=("t-test",),
            estimated_memory_mb=32.0,
            information_tag="c",
        ),
        QueuedTask(
            task_id="t-blocked",
            title="Force-delete files (should be blocked)",
            action_type="shell_command",
            payload="rm -rf tmp_data",
            priority=5,
            estimated_memory_mb=16.0,
        ),
    ]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "resources":
        snap = collect_resource_snapshot(args.path)
        capacity = compute_safe_concurrency(snap, DEFAULT_RESOURCE_BUDGET)
        _print_json(
            {
                "budget": asdict(DEFAULT_RESOURCE_BUDGET),
                "capacity": asdict(capacity),
            }
        )
        return 0

    if args.command == "profile":
        _print_json(
            {
                "profile": DEFAULT_SAFE_PROFILE.to_dict(),
                "command_denylist": [
                    {"code": code, "guidance": guidance}
                    for code, _, guidance in DEFAULT_COMMAND_DENYLIST
                ],
                "notice": (
                    "Hard denylist and AR-01..AR-12 alignment gates take precedence "
                    "over profile modes."
                ),
            }
        )
        return 0

    if args.command == "index":
        repo_index = index_repository(args.root, budget=DEFAULT_RESOURCE_BUDGET)
        if args.query:
            _print_json(
                {
                    "root": repo_index["root"],
                    "query": args.query,
                    "matches": search_index(repo_index, args.query),
                }
            )
        else:
            _print_json(repo_index)
        return 0

    if args.command == "plan-task":
        evaluation = evaluate_action(args.action_type, args.payload)
        _print_json(asdict(evaluation))
        return 0

    if args.command == "schedule":
        data = json.loads(Path(args.input_file).read_text(encoding="utf-8"))
        tasks = load_tasks_from_json(data)
        _print_json(
            schedule_tasks(
                tasks,
                completed_ids=args.done,
                budget=DEFAULT_RESOURCE_BUDGET,
                profile=DEFAULT_SAFE_PROFILE,
                repo_root=args.root,
            )
        )
        return 0

    if args.command == "schedule-demo":
        _print_json(
            schedule_tasks(
                _demo_tasks(),
                budget=DEFAULT_RESOURCE_BUDGET,
                profile=DEFAULT_SAFE_PROFILE,
            )
        )
        return 0

    if args.command == "run":
        store = SessionStore(args.session_log) if args.session_log else None
        result = run_approved_command(
            args.cmd,
            approved=True,
            approver=args.approver,
            approval_method=args.method,
            cwd=args.cwd,
            session_store=store,
        )
        _print_json(result)
        return 0 if result.get("executed") and result.get("exit_code") == 0 else 1

    if args.command == "context":
        store = SessionStore(args.session_log) if args.session_log else None
        print(
            render_agent_system_context(
                profile=DEFAULT_SAFE_PROFILE,
                budget=DEFAULT_RESOURCE_BUDGET,
                session_store=store,
                repo_root=args.root,
            )
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
