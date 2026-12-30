from __future__ import annotations

import contextlib
import http.server
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import tempfile
import threading
import unittest
import urllib.parse

import boxfor
from boxfor.cli import _sanitize_public_result, main as cli_main
from boxfor.mcp_server import BoxforMcpServer, SERVER_VERSION


class _MockDropHandler(http.server.BaseHTTPRequestHandler):
    received_requests: list[dict] = []

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        parsed = urllib.parse.urlparse(self.path)
        qs = dict(urllib.parse.parse_qsl(parsed.query))
        members: list[str] = []
        if self.headers.get("Content-Type") == "application/gzip":
            with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as tf:
                members = tf.getnames()

        type(self).received_requests.append(
            {
                "path": parsed.path,
                "query": qs,
                "headers": dict(self.headers),
                "members": members,
            }
        )
        slug = qs.get("slug") or "auto-fastapi-demo"
        resp = {
            "ok": True,
            "box_id": qs.get("box_id") or "ins_test12345",
            "slug": slug,
            "app_url": f"https://{slug}.boxfor.ai",
            "claim_url": "https://boxfor.ai/claim/SECRET_CLAIM_JWT",
            "public_keep_url": f"https://boxfor.ai/keep/{slug}",
            "api_key": "bl_live_SECRET_API_KEY_999",
            "mcp_url": "https://boxfor.ai/mcp?token=bl_live_SECRET_API_KEY_999",
            "expiresAt": "2026-12-30T16:00:00Z",
            "remaining_hours": 72,
            "port_responding": True,
            "deployment_state": "live",
            "detected_stack": "fastapi",
        }
        raw = json.dumps(resp).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, fmt: str, *args: object) -> None:
        return


class BoxforSdkAndCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _MockDropHandler.received_requests = []
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockDropHandler)
        cls.port = cls.httpd.server_address[1]
        cls.endpoint = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self) -> None:
        _MockDropHandler.received_requests.clear()

    def test_version_alignment(self) -> None:
        self.assertEqual(boxfor.__version__, "1.3.6")
        self.assertEqual(SERVER_VERSION, "1.3.6")

    def test_expose_saves_0600_claim_and_hides_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            (app_dir / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n", encoding="utf-8")
            (app_dir / ".env").write_text("OPENAI_API_KEY=sk-secret\n", encoding="utf-8")
            # Pre-create loose 0644 claim file to prove chmod 0600 tightens existing files
            claim_file = app_dir / ".boxfor-claim.json"
            claim_file.write_text("{}", encoding="utf-8")
            os.chmod(claim_file, 0o644)

            out_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf):
                res = boxfor.expose(
                    app_dir,
                    port=8000,
                    cmd="uvicorn main:app --host 0.0.0.0 --port 8000",
                    slug="bench-app",
                    endpoint=self.endpoint,
                )

            self.assertEqual(out_buf.getvalue(), "")
            self.assertEqual(res["url"], "https://bench-app.boxfor.ai")
            self.assertEqual(res["slug"], "bench-app")
            self.assertEqual(res["box_id"], "ins_test12345")
            self.assertEqual(res["expires_at"], "2026-12-30T16:00:00Z")
            self.assertNotIn("api_key", res)
            self.assertNotIn("claim_url", res)

            mode = stat.S_IMODE(claim_file.stat().st_mode)
            self.assertEqual(mode, 0o600)
            saved = json.loads(claim_file.read_text(encoding="utf-8"))
            self.assertEqual(saved["api_key"], "bl_live_SECRET_API_KEY_999")
            self.assertEqual(saved["claim_url"], "https://boxfor.ai/claim/SECRET_CLAIM_JWT")

            req = _MockDropHandler.received_requests[-1]
            self.assertIn("main.py", req["members"])
            self.assertNotIn(".env", req["members"])
            self.assertNotIn(".boxfor-claim.json", req["members"])
            self.assertEqual(req["query"]["port"], "8000")
            self.assertEqual(req["query"]["slug"], "bench-app")

            # Verify in-place update uses saved credentials
            res2 = boxfor.expose(app_dir, port=8000, update=True, endpoint=self.endpoint)
            self.assertEqual(res2["box_id"], "ins_test12345")
            req2 = _MockDropHandler.received_requests[-1]
            self.assertEqual(req2["headers"].get("Authorization"), "Bearer bl_live_SECRET_API_KEY_999")
            self.assertEqual(req2["query"]["box_id"], "ins_test12345")

    def test_cli_expose_and_ship_redact_secrets_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            (app_dir / "app.py").write_text("print('ok')\n", encoding="utf-8")
            claim_path = app_dir / ".boxfor-claim.json"

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(
                    [
                        "expose",
                        str(app_dir),
                        "--slug",
                        "cli-expose",
                        "--port",
                        "8080",
                        "--url",
                        self.endpoint,
                        "--claim-file",
                        str(claim_path),
                    ]
                )
            self.assertEqual(rc, 0)
            stdout_txt = buf.getvalue()
            self.assertIn("https://cli-expose.boxfor.ai", stdout_txt)
            self.assertNotIn("SECRET_API_KEY", stdout_txt)
            self.assertNotIn("SECRET_CLAIM_JWT", stdout_txt)
            self.assertEqual(stat.S_IMODE(claim_path.stat().st_mode), 0o600)

            json_buf = io.StringIO()
            with contextlib.redirect_stdout(json_buf):
                rc_json = cli_main(
                    [
                        "ship",
                        str(app_dir),
                        "--slug",
                        "cli-ship",
                        "--url",
                        self.endpoint,
                        "--claim-file",
                        str(claim_path),
                        "--json",
                    ]
                )
            self.assertEqual(rc_json, 0)
            parsed_json = json.loads(json_buf.getvalue())
            self.assertEqual(parsed_json["app_url"], "https://cli-ship.boxfor.ai")
            self.assertNotIn("api_key", parsed_json)
            self.assertNotIn("claim_url", parsed_json)

    def test_mcp_initialize(self) -> None:
        srv = BoxforMcpServer(endpoint=self.endpoint)
        resp = srv.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
        self.assertIsNotNone(resp)
        assert resp is not None
        self.assertEqual(resp["result"]["serverInfo"]["version"], "1.3.6")

    def test_alert_flag_email_and_webhook(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            (app_dir / "app.py").write_text("print('ok')\n", encoding="utf-8")
            claim_path = app_dir / ".boxfor-claim.json"

            with contextlib.redirect_stdout(io.StringIO()):
                rc = cli_main(
                    [
                        "deploy",
                        str(app_dir),
                        "--slug",
                        "alert-mail",
                        "--alert",
                        "ops@boxfor.ai",
                        "--url",
                        self.endpoint,
                        "--claim-file",
                        str(claim_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(_MockDropHandler.received_requests[-1]["query"]["notify_email"], "ops@boxfor.ai")

            with contextlib.redirect_stdout(io.StringIO()):
                rc2 = cli_main(
                    [
                        "deploy",
                        str(app_dir),
                        "--slug",
                        "alert-wh",
                        "--alert",
                        "https://ntfy.sh/boxfor-alerts",
                        "--url",
                        self.endpoint,
                        "--claim-file",
                        str(claim_path),
                    ]
                )
            self.assertEqual(rc2, 0)
            self.assertEqual(_MockDropHandler.received_requests[-1]["query"]["alert_webhook"], "https://ntfy.sh/boxfor-alerts")

    def test_strict_allowlist_and_repair_fields(self) -> None:
        pub = _sanitize_public_result(
            {
                "ok": False,
                "deployment_state": "needs_repair",
                "box_id": "ins_rep_py",
                "slug": "rep-py",
                "app_url": "https://rep-py.boxfor.ai",
                "public_keep_url": "https://boxfor.ai/keep/rep-py",
                "api_key": "synthetic-account-marker-0123456789",
                "token": "synthetic-account-marker-0123456789",
                "claim_url": "https://boxfor.ai/synthetic-private-claim-marker",
                "save_app_url": "https://boxfor.ai/synthetic-private-claim-marker",
                "mcp_url": "https://boxfor.ai/mcp?token=synthetic-account-marker-0123456789",
                "message_for_user": "synthetic-account-marker-0123456789 https://boxfor.ai/synthetic-private-claim-marker",
                "failed_stage": "entrypoint",
                "repair_instruction": "Specify --cmd 'uvicorn main:app --host 0.0.0.0 --port 8000'.",
                "agent_line": "Service paused; check https://boxfor.ai/synthetic-private-claim-marker",
            },
            Path("/tmp/.boxfor-claim.json"),
        )
        dumped = json.dumps(pub)
        self.assertFalse(pub["ok"])
        self.assertEqual(pub["failed_stage"], "entrypoint")
        self.assertIn("Specify --cmd", str(pub["repair_instruction"]))
        self.assertNotIn("synthetic-account-marker-0123456789", dumped)
        self.assertNotIn("synthetic-private-claim-marker", dumped)
        self.assertNotIn("token", pub)
        self.assertNotIn("mcp_url", pub)
        self.assertNotIn("message_for_user", pub)


if __name__ == "__main__":
    unittest.main()
