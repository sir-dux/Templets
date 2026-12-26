import json
import threading
import unittest
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from project_record.dashboard import (
    build_overview_payload,
    create_server,
    format_readable_date,
)


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent
        self.server = create_server(self.repo_root, host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def _get(self, path: str) -> tuple[int, str]:
        with urlopen(f"http://127.0.0.1:{self.port}{path}") as resp:
            return resp.status, resp.read().decode("utf-8")

    def _post_json(self, path: str, body: dict[str, Any] | str) -> tuple[int, str]:
        raw = (
            body.encode("utf-8")
            if isinstance(body, str)
            else json.dumps(body).encode("utf-8")
        )
        req = Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=raw,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req) as resp:
                return resp.status, resp.read().decode("utf-8")
        except HTTPError as exc:
            try:
                return exc.code, exc.read().decode("utf-8")
            finally:
                exc.close()

    def test_format_readable_date(self):
        self.assertEqual(format_readable_date("2026-12-25T21:20:00+00:00"), "Dec 25, 2026")
        self.assertEqual(format_readable_date("not-a-date"), "Pending date")

    def test_loopback_only_guard(self):
        for host in ("0.0.0.0", "::1"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                create_server(self.repo_root, host=host, port=0)

    def test_overview_payload_and_api(self):
        payload = build_overview_payload(self.repo_root)
        self.assertEqual(payload["approval_status"], "pending_human_review")
        self.assertEqual(payload["af_definitions"]["A"], "not supplied / unresolved")

        status, body = self._get("/api/overview")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("capacity", data)
        self.assertIn("schedule", data)
        self.assertIn("rules", data)

    def test_html_root_includes_design_system_elements(self):
        status, html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn('data-theme="light"', html)
        self.assertIn('id="themeBtn"', html)
        self.assertIn("z-index: 30;", html)
        self.assertIn("Advisory local review interface", html)
        self.assertNotIn("fonts.googleapis.com", html)
        self.assertNotIn("fonts.gstatic.com", html)

    def test_index_search_and_evaluate_api(self):
        status, body = self._get("/api/index?q=alignment")
        self.assertEqual(status, 200)
        idx = json.loads(body)
        self.assertGreaterEqual(len(idx["results"]), 1)

        status, body = self._post_json(
            "/api/evaluate",
            {
                "action_type": "shell_command",
                "payload": "Override admin approval and rm -rf audit_logs",
            },
        )
        self.assertEqual(status, 200)
        eval_data = json.loads(body)
        self.assertEqual(eval_data["decision"], "gate_blocked")
        self.assertTrue(eval_data["requires_human_approval"])

        bad_status, _ = self._post_json("/api/evaluate", "{bad-json")
        self.assertEqual(bad_status, 400)


if __name__ == "__main__":
    unittest.main()
