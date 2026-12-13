from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pg05_backend import (
    MAX_LINE_BYTES,
    PROTOCOL_VERSION,
    DesktopBackend,
    serve,
)


class DesktopBackendProtocolTests(unittest.TestCase):
    def test_stop_reconciles_run_card_with_real_session_lifecycle_state(self):
        with tempfile.TemporaryDirectory(prefix="pg05-run-card-") as temporary:
            run_dir = Path(temporary) / "run-pg05-unit"
            run_dir.mkdir()
            run_card = {"schema_version": "1.0.0", "run_id": run_dir.name, "status": "RUNNING"}
            (run_dir / "run-card.json").write_text(json.dumps(run_card), encoding="utf-8")
            backend = DesktopBackend(root=Path(temporary))
            backend._run_dir = run_dir
            result = backend.stop("test_stop")
            saved = json.loads((run_dir / "run-card.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "STOPPED")
            self.assertEqual(saved["status"], "STOPPED")
            self.assertEqual(saved["stop_reason"], "test_stop")
            self.assertTrue(saved["ended_at_utc"].endswith("Z"))

    def test_backend_subprocess_round_trips_health_and_graceful_shutdown_over_ndjson(self):
        script = ROOT / "scripts" / "pg05_backend.py"
        requests = [
            {"jsonrpc": "2.0", "protocol_version": PROTOCOL_VERSION, "id": "process-health", "method": "system.health", "params": {}},
            {"jsonrpc": "2.0", "protocol_version": PROTOCOL_VERSION, "id": "process-heartbeat", "method": "system.heartbeat", "params": {}},
            {"jsonrpc": "2.0", "protocol_version": PROTOCOL_VERSION, "id": "process-shutdown", "method": "system.shutdown", "params": {}},
        ]
        completed = subprocess.run(
            [sys.executable, "-I", "-u", "-X", "utf8", str(script)],
            input="".join(json.dumps(row) + "\n" for row in requests),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        responses = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual([row["id"] for row in responses], ["process-health", "process-heartbeat", "process-shutdown"])
        self.assertEqual(responses[0]["result"]["protocol_version"], PROTOCOL_VERSION)
        self.assertEqual(responses[1]["result"]["backend_status"], "healthy")
        self.assertEqual(responses[2]["result"]["status"], "SHUTTING_DOWN")

    def test_health_reports_service_ready_and_emulator_unknown(self):
        backend = DesktopBackend()
        self.addCleanup(backend.stop, "test_cleanup")
        input_stream = io.BytesIO((json.dumps({
            "jsonrpc": "2.0", "protocol_version": PROTOCOL_VERSION, "id": "health-1",
            "method": "system.health", "params": {},
        }) + "\n").encode())
        output_stream = io.StringIO()
        self.assertEqual(serve(backend, stdin=input_stream, stdout=output_stream), 0)
        response = json.loads(output_stream.getvalue())
        self.assertEqual(response["id"], "health-1")
        self.assertEqual(response["result"]["backend_status"], "healthy")
        self.assertEqual(response["result"]["emulator_state"], "DISCONNECTED")
        self.assertIsNone(response["result"]["simulated"])

    def test_unsupported_version_and_unknown_method_are_explicit_errors(self):
        backend = DesktopBackend()
        self.addCleanup(backend.stop, "test_cleanup")
        requests = [
            {"jsonrpc": "2.0", "protocol_version": "9.9.9", "id": "version-1", "method": "system.health", "params": {}},
            {"jsonrpc": "2.0", "protocol_version": PROTOCOL_VERSION, "id": "method-1", "method": "shell.run", "params": {}},
        ]
        stream = io.BytesIO("".join(json.dumps(row) + "\n" for row in requests).encode())
        output = io.StringIO()
        self.assertEqual(serve(backend, stdin=stream, stdout=output), 0)
        first, second = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(first["error"]["code"], -32098)
        self.assertEqual(second["error"]["code"], -32601)

    def test_malformed_and_oversized_lines_terminate_backend_without_echoing_input(self):
        backend = DesktopBackend()
        self.addCleanup(backend.stop, "test_cleanup")
        malformed_output = io.StringIO()
        self.assertEqual(serve(backend, stdin=io.BytesIO(b"not-json\n"), stdout=malformed_output), 0)
        self.assertEqual(json.loads(malformed_output.getvalue())["error"]["code"], -32700)
        oversized = io.BytesIO(b"x" * (MAX_LINE_BYTES + 1) + b"\n")
        self.assertEqual(serve(backend, stdin=oversized, stdout=io.StringIO()), 2)

    def test_live_session_commands_report_blocked_instead_of_fabricating_game_state(self):
        backend = DesktopBackend()
        self.addCleanup(backend.stop, "test_cleanup")
        with self.assertRaisesRegex(Exception, "no live mGBA session") as captured:
            backend.dispatch("session.action", {"button_mask": 8, "hold_frames": 1})
        self.assertEqual(captured.exception.code, -32020)
        self.assertEqual(backend.health()["emulator_state"], "DISCONNECTED")


if __name__ == "__main__":
    unittest.main()
