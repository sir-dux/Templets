import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from project_record.agent_system import ResourceBudget
from project_record.terminal import BlockTerminal, dispatch_main
from scripts.build_bundle import build_bundle


class TerminalTests(unittest.TestCase):
    def _make_terminal(
        self,
        inputs: list[str],
        *,
        root: str | Path = ".",
        session_log: str | Path | None = None,
        budget: ResourceBudget = ResourceBudget(),
    ):
        answers = iter(inputs)
        outputs: list[str] = []

        def fake_input(_prompt: str) -> str:
            return next(answers)

        term = BlockTerminal(
            repo_root=root,
            budget=budget,
            session_log=session_log,
            input_fn=fake_input,
            output_fn=outputs.append,
        )
        return term, outputs

    def test_builtin_commands_work_without_executing_shell(self):
        term, outputs = self._make_terminal([])
        self.assertTrue(term.handle_line(":help"))
        self.assertTrue(term.handle_line(":rules"))
        self.assertTrue(term.handle_line(":resources"))
        self.assertTrue(term.handle_line(":profile"))
        self.assertTrue(term.handle_line(":index alignment"))
        self.assertTrue(term.handle_line(":context"))
        self.assertTrue(term.handle_line(":blocks"))
        self.assertFalse(term.handle_line(":exit"))
        joined = "\n".join(outputs)
        self.assertIn("AR-01", joined)
        self.assertIn("Available terminal commands:", joined)
        self.assertIn("resource_snapshot", joined)

    def test_gate_blocked_command_is_refused_and_logged(self):
        term, outputs = self._make_terminal([])
        term.handle_line("rm -rf important_data")
        joined = "\n".join(outputs)
        self.assertIn("BLOCKED", joined)
        self.assertEqual(term.memory_blocks[-1]["status"], "gate_blocked")

    def test_reject_and_approve_flow_records_blocks(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "session.jsonl"
            term_reject, out_reject = self._make_terminal(["r"], root=temp_dir, session_log=log_path)
            term_reject.handle_line("python3 -c \"print('nope')\"")
            self.assertIn("rejected", "\n".join(out_reject).lower())

            term_approve, out_approve = self._make_terminal(
                ["a", "Administrator", "Interactive review"],
                root=temp_dir,
                session_log=log_path,
            )
            term_approve.handle_line("python3 -c \"print('hello-terminal')\"")
            self.assertIn("hello-terminal", "\n".join(out_approve))
            self.assertIn("exit=0", "\n".join(out_approve))

    def test_edit_flow_rechecks_edited_command_against_denylist(self):
        term, outputs = self._make_terminal(["e", "rm -rf dangerous_dir"])
        term.handle_line("python3 -c \"print('safe')\"")
        self.assertIn("BLOCKED", "\n".join(outputs))

    def test_deferred_command_is_not_logged_as_executed(self):
        term, outputs = self._make_terminal(
            ["a", "Administrator", "Interactive review"],
            budget=ResourceBudget(min_free_disk_mb=1_000_000_000.0),
        )
        term.handle_line("python3 -c \"print('should-not-run')\"")
        self.assertEqual(term.memory_blocks[-1]["kind"], "review")
        self.assertEqual(term.memory_blocks[-1]["status"], "deferred_resource_budget")
        self.assertIn("Not executed", "\n".join(outputs))

    def test_session_budget_prevents_command_execution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            marker = Path(temp_dir) / "executed"
            term, outputs = self._make_terminal(
                ["a", "Administrator", "Interactive review"],
                root=temp_dir,
                budget=ResourceBudget(max_steps_per_session=1),
            )
            term.handle_line(
                f"python3 -c \"from pathlib import Path; Path('{marker}').touch()\""
            )
            self.assertFalse(marker.exists())
            self.assertIn("step budget exhausted", "\n".join(outputs))

    def test_memory_session_redacts_secrets_from_command_blocks(self):
        term, _ = self._make_terminal(["a", "Administrator", "Interactive review"])
        secret = "token=SecretValueShouldNotPersist"
        term.handle_line(f"python3 -c \"print('safe')\" {secret}")
        self.assertNotIn(secret, json.dumps(term.memory_blocks))

    def test_dispatch_main_help_and_build_bundle(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = dispatch_main(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("templets-agent.pyz", buf.getvalue())

        with tempfile.TemporaryDirectory() as temp_dir:
            out_archive = Path(temp_dir) / "templets-agent.pyz"
            info = build_bundle(output_path=out_archive)
            self.assertEqual(info["status"], "compiled")
            self.assertTrue(out_archive.exists())
            self.assertIn("project_record/terminal.py", info["included_sources"])
            self.assertIn("project_record/agent_system.py", info["included_sources"])
            self.assertIn("project_record/alignment.py", info["included_sources"])
            self.assertIn("project_record/dashboard.py", info["included_sources"])
            self.assertIn("project_record/store.py", info["included_sources"])


if __name__ == "__main__":
    unittest.main()
