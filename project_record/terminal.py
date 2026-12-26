"""Interactive block-based terminal and unified dispatcher for project_record.

Dependency-free Python 3.10+ local console combining:
- Typed session blocks (command, output, review, resource_snapshot, summary)
- Live resource status (CPU load, memory, disk, safe concurrency)
- Hard command denylist and AR-01..AR-12 alignment gate before execution
- Interactive human approval prompt ([a]pprove / [e]dit / [r]eject)
- Unified subcommand dispatcher for the compiled ``dist/templets-agent.pyz`` archive

Boundaries:
- Approval text records operator-supplied attribution; it is not cryptographic
  identity verification or OS permission enforcement.
- Commands execute via ``shell=False`` (``shlex.split``) with timeout, output
  truncation, and secret redaction.
- No commands execute automatically without explicit approval under the active
  profile.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from . import agent_cli, alignment_cli, cli as record_cli, dashboard
from .agent_system import (
    DEFAULT_COMMAND_DENYLIST,
    DEFAULT_RESOURCE_BUDGET,
    DEFAULT_SAFE_PROFILE,
    AgentProfile,
    ResourceBudget,
    SessionStore,
    collect_resource_snapshot,
    compute_safe_concurrency,
    evaluate_action,
    index_repository,
    load_tasks_from_json,
    render_agent_system_context,
    redact_secrets,
    run_approved_command,
    schedule_tasks,
    search_index,
)
from .alignment import DEFAULT_ALIGNMENT_RULES

HELP_TEXT = """Available terminal commands:
  :help                 Show this help menu
  :blocks               Show recorded blocks in the current session
  :resources            Show live CPU, load, memory, disk, and concurrency budget
  :profile              Show permission profile and hard command denylist
  :rules                Show ordered AR-01..AR-12 rules (proposed)
  :index [query]        Build or search the local repository index
  :schedule [json_file] Schedule tasks without executing them
  :check <text>         Run advisory alignment checks on text
  :context              Render unified AI-agent context
  :dashboard [port]     Show command to start the read-only local dashboard
  :exit / :quit         Close this terminal session

Any other line is treated as a proposed shell command:
  1. Checked against the hard command denylist and AR-01..AR-12 rules.
  2. Paused for approval ([a]pprove / [e]dit / [r]eject) under safe-default.
  3. Executed with shell=False, timeout, output cap, and secret redaction.
"""


class BlockTerminal:
    """Interactive typed-block terminal backed by alignment and resource gates."""

    def __init__(
        self,
        *,
        repo_root: str | Path = ".",
        profile: AgentProfile = DEFAULT_SAFE_PROFILE,
        budget: ResourceBudget = DEFAULT_RESOURCE_BUDGET,
        session_log: str | Path | None = None,
        approver: str = "",
        approval_method: str = "",
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.profile = profile
        self.budget = budget
        self.store = SessionStore(session_log) if session_log else None
        self.approver = approver.strip()
        self.approval_method = approval_method.strip()
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.session_id = self.store.session_id if self.store else str(uuid4())
        self.memory_blocks: list[dict[str, Any]] = []

    def _record(
        self,
        kind: str,
        content: str,
        *,
        source: str = "block_terminal",
        status: str = "recorded",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        record_metadata: dict[str, Any] = (
            {} if metadata is None else dict(metadata)
        )
        data: dict[str, Any]
        if self.store is not None:
            blk = self.store.append_block(
                kind,
                content,
                source=source,
                status=status,
                metadata=record_metadata,
                max_steps=self.budget.max_steps_per_session,
            )
            data = {
                "block_id": blk.block_id,
                "session_id": blk.session_id,
                "chronological_position": blk.chronological_position,
                "kind": blk.kind,
                "content": blk.content,
                "source": blk.source,
                "timestamp_utc": blk.timestamp_utc,
                "status": blk.status,
                "information_tag": blk.information_tag,
                "governance_category": blk.governance_category,
                "related_block_ids": blk.related_block_ids,
                "metadata": dict(blk.metadata),
            }
        else:
            if len(self.memory_blocks) >= self.budget.max_steps_per_session:
                raise ValueError("session step budget exhausted")
            data = {
                "block_id": str(uuid4()),
                "session_id": self.session_id,
                "chronological_position": len(self.memory_blocks) + 1,
                "kind": kind,
                "content": content,
                "source": source,
                "status": status,
                "metadata": record_metadata,
            }
        self.memory_blocks.append(data)
        return data

    def _record_command_review(
        self,
        command: str,
        status: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        clean_command, redactions = redact_secrets(command)
        details = dict(metadata or {})
        details["redacted_pattern_types"] = redactions
        return self._record(
            "review", clean_command, status=status, metadata=details
        )

    def _blocks(self) -> list[dict[str, Any]]:
        return self.store.read_blocks() if self.store is not None else list(self.memory_blocks)

    def _prompt_banner(self) -> str:
        snap = collect_resource_snapshot(self.repo_root)
        cap = compute_safe_concurrency(snap, self.budget)
        load_str = f"{snap.load_ratio}" if snap.load_ratio is not None else "n/a"
        return f"[templets | load:{load_str} | conc:{cap.effective_concurrency}]> "

    def _print_json(self, value: Any) -> None:
        self.output_fn(json.dumps(value, ensure_ascii=False, indent=2))

    def handle_line(self, raw_line: str) -> bool:
        """Process one input line. Returns False when the session should exit."""
        line = raw_line.strip()
        if not line:
            return True

        if line.startswith(":"):
            return self._handle_builtin(line)

        return self._handle_command(line)

    def _handle_builtin(self, line: str) -> bool:
        parts = line.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd in {":exit", ":quit"}:
            self.output_fn("Session closed.")
            return False

        if cmd == ":help":
            self.output_fn(HELP_TEXT.rstrip())
            return True

        if cmd == ":blocks":
            blocks = self._blocks()
            if not blocks:
                self.output_fn("No session blocks recorded yet.")
                return True
            for blk in blocks:
                preview = str(blk.get("content", "")).replace("\n", " ")[:80]
                self.output_fn(
                    f"[#{blk['chronological_position']} {blk['kind']} · {blk['status']}] {preview}"
                )
            return True

        if cmd == ":resources":
            snap = collect_resource_snapshot(self.repo_root)
            cap = compute_safe_concurrency(snap, self.budget)
            self._record("resource_snapshot", json.dumps(asdict(snap)), source="resource_monitor")
            self._print_json({"budget": asdict(self.budget), "capacity": asdict(cap)})
            return True

        if cmd == ":profile":
            self._print_json(
                {
                    "profile": self.profile.to_dict(),
                    "command_denylist": [
                        {"code": code, "guidance": guidance}
                        for code, _, guidance in DEFAULT_COMMAND_DENYLIST
                    ],
                }
            )
            return True

        if cmd == ":rules":
            for rule in DEFAULT_ALIGNMENT_RULES:
                self.output_fn(f"{rule.source_order}. [{rule.rule_id}] {rule.title}: {rule.summary}")
            return True

        if cmd == ":index":
            idx = index_repository(self.repo_root, budget=self.budget)
            if arg:
                self._print_json(
                    {
                        "query": arg,
                        "indexed_files": idx["indexed_files"],
                        "matches": search_index(idx, arg),
                    }
                )
            else:
                self._print_json(
                    {
                        "root": idx["root"],
                        "indexed_files": idx["indexed_files"],
                        "skipped_large_files": idx["skipped_large_files"],
                        "limit_reached": idx["limit_reached"],
                    }
                )
            return True

        if cmd == ":schedule":
            target = (
                Path(arg)
                if arg
                else self.repo_root / "docs" / "examples" / "agent-tasks.example.json"
            )
            if not target.exists():
                self.output_fn(f"Schedule file not found: {target}")
                return True
            data = json.loads(target.read_text(encoding="utf-8"))
            tasks = load_tasks_from_json(data)
            self._print_json(
                schedule_tasks(
                    tasks,
                    budget=self.budget,
                    profile=self.profile,
                    repo_root=self.repo_root,
                )
            )
            return True

        if cmd == ":check":
            if not arg:
                self.output_fn("Usage: :check <text>")
                return True
            evaluation = evaluate_action("plan", arg, profile=self.profile)
            self._record("review", arg, status=evaluation.decision, metadata=asdict(evaluation))
            self._print_json(asdict(evaluation))
            return True

        if cmd == ":context":
            self.output_fn(
                render_agent_system_context(
                    profile=self.profile,
                    budget=self.budget,
                    session_store=self.store,
                    repo_root=self.repo_root,
                )
            )
            return True

        if cmd == ":dashboard":
            port = arg or "8765"
            self.output_fn(
                f"Start the read-only local dashboard with:\n"
                f"  python3 -m project_record.dashboard --port {port}"
            )
            return True

        self.output_fn(f"Unknown built-in command '{cmd}'. Type :help for available options.")
        return True

    def _handle_command(self, command: str) -> bool:
        current = command
        while True:
            evaluation = evaluate_action("shell_command", current, profile=self.profile)
            if evaluation.decision == "gate_blocked":
                self._record_command_review(
                    current,
                    "gate_blocked",
                    metadata={"findings": evaluation.findings},
                )
                self.output_fn("BLOCKED — Human administrator review required before execution.")
                for finding in evaluation.findings:
                    self.output_fn(f"  - [{finding['code']}] {finding['guidance']}")
                return True

            if evaluation.requires_human_approval:
                self.output_fn(f"Approval required ({evaluation.profile_mode}): {current}")
                try:
                    choice = self.input_fn("[a]pprove / [e]dit / [r]eject > ").strip().lower()
                except EOFError:
                    self._record_command_review(
                        current, "awaiting_human_approval"
                    )
                    self.output_fn("No interactive input; command kept unexecuted.")
                    return True

                if choice in {"r", "reject", "n", "no"}:
                    self._record_command_review(current, "rejected_by_operator")
                    self.output_fn("Command rejected and not executed.")
                    return True
                if choice in {"e", "edit"}:
                    try:
                        edited = self.input_fn("Edited command > ").strip()
                    except EOFError:
                        self.output_fn("Edit cancelled; command not executed.")
                        return True
                    if not edited:
                        self.output_fn("Empty command; cancelled.")
                        return True
                    current = edited
                    continue
                if choice not in {"a", "approve", "y", "yes"}:
                    self.output_fn("Command not approved; cancelled.")
                    return True

                approver = self.approver
                method = self.approval_method
                if not approver:
                    try:
                        approver = self.input_fn("Approver name > ").strip()
                    except EOFError:
                        approver = ""
                if not method:
                    try:
                        method = self.input_fn("Approval method > ").strip()
                    except EOFError:
                        method = ""
                if not approver or not method:
                    self._record_command_review(
                        current, "awaiting_human_approval"
                    )
                    self.output_fn("Approver name and approval method are required; cancelled.")
                    return True
            else:
                approver = self.approver or "profile_allow"
                method = self.approval_method or f"profile:{evaluation.profile_mode}"

            if self.store is not None:
                try:
                    self.store.ensure_capacity(
                        3, max_steps=self.budget.max_steps_per_session
                    )
                except ValueError as exc:
                    if str(exc) != "session step budget exhausted":
                        raise
                    self.output_fn("Session step budget exhausted; command not executed.")
                    return True
            elif (
                len(self.memory_blocks) + 2 > self.budget.max_steps_per_session
            ):
                self.output_fn("Session step budget exhausted; command not executed.")
                return True

            result = run_approved_command(
                current,
                approved=True,
                approver=approver,
                approval_method=method,
                cwd=self.repo_root,
                profile=self.profile,
                budget=self.budget,
                session_store=self.store,
            )
            if not result.get("executed"):
                self._record_command_review(
                    current,
                    result.get("status", "not_executed"),
                    metadata={"notice": result.get("notice", "")},
                )
                self.output_fn(f"Not executed ({result.get('status')}): {result.get('notice')}")
                return True
            if self.store is None:
                clean_command, command_redactions = redact_secrets(current)
                self._record(
                    "command",
                    clean_command,
                    status="approved_for_execution",
                    metadata={"redacted_pattern_types": command_redactions},
                )
                self._record(
                    "output",
                    result.get("output", ""),
                    status=result.get("status", "recorded"),
                    metadata={
                        "exit_code": result.get("exit_code"),
                        "truncated": result.get("truncated"),
                        "redacted_pattern_types": result.get("redacted_pattern_types"),
                    },
                )
            if result.get("output"):
                self.output_fn(result["output"].rstrip("\n"))
            self.output_fn(
                f"[exit={result.get('exit_code')} · status={result.get('status')} · truncated={result.get('truncated')}]"
            )
            return True

    def run(self) -> int:
        self.output_fn("Templets Local Block Terminal (advisory prototype · type :help)")
        self.output_fn("Human administrators retain approval and release authority.")
        while True:
            try:
                line = self.input_fn(self._prompt_banner())
            except (EOFError, KeyboardInterrupt):
                self.output_fn("\nSession closed.")
                return 0
            if not self.handle_line(line):
                return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the interactive local block terminal with rule and resource gates."
    )
    parser.add_argument("--root", default=".", help="Workspace root directory")
    parser.add_argument("--session-log", help="Optional JSONL session log path")
    parser.add_argument("--approver", default="", help="Optional default approver attribution text")
    parser.add_argument("--method", default="", help="Optional default approval method text")
    parser.add_argument(
        "--command",
        dest="one_shot",
        help="Run a single built-in or proposed command line and exit",
    )
    args = parser.parse_args(argv)

    term = BlockTerminal(
        repo_root=args.root,
        session_log=args.session_log,
        approver=args.approver,
        approval_method=args.method,
    )
    if args.one_shot is not None:
        term.handle_line(args.one_shot)
        return 0
    return term.run()


def dispatch_main(argv: list[str] | None = None) -> int:
    """Unified entry point for the compiled zipapp bundle (templets-agent.pyz)."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return main([])
    head = args[0]
    tail = args[1:]
    if head == "terminal":
        return main(tail)
    if head == "record":
        return record_cli.main(tail)
    if head == "alignment":
        return alignment_cli.main(tail)
    if head == "agent":
        return agent_cli.main(tail)
    if head == "dashboard":
        return dashboard.main(tail)
    if head in {"-h", "--help"}:
        print(
            "usage: templets-agent.pyz [terminal|record|alignment|agent|dashboard] [args...]\n\n"
            "  terminal   Interactive block terminal with approval & resource gates (default)\n"
            "  record     Append-oriented project record CLI (project_record.cli)\n"
            "  alignment  Alignment rules & review-packet CLI (project_record.alignment_cli)\n"
            "  agent      Resource budgeting, scheduling, & indexing CLI (project_record.agent_cli)\n"
            "  dashboard  Read-only loopback web console (project_record.dashboard)"
        )
        return 0
    return main(args)


if __name__ == "__main__":
    raise SystemExit(dispatch_main())
