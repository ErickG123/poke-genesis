from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import RGBFrame
from pokegenesis.mgba_adapter import MGBALuaAdapter


class _Reader:
    def __init__(self, line: bytes) -> None:
        self.line = line

    def readline(self) -> bytes:
        return self.line

    def close(self) -> None:
        pass


class _Connection:
    def __init__(self, line: bytes) -> None:
        self.reader = _Reader(line)
        self.closed = False

    def settimeout(self, _seconds: float) -> None:
        pass

    def makefile(self, _mode: str) -> _Reader:
        return self.reader

    def close(self) -> None:
        self.closed = True


class _Listener:
    def __init__(self, connection: _Connection) -> None:
        self.connection = connection

    def accept(self):
        return self.connection, ("127.0.0.1", 50123)

    def close(self) -> None:
        pass


class MGBABridgeHandshakeTests(unittest.TestCase):
    def test_accepts_supported_protocol_version_and_records_frame(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter = MGBALuaAdapter(Path(temp))
            connection = _Connection(b"HELLO\t1\tAGB-BPRE\t321\n")
            adapter._listener = _Listener(connection)  # type: ignore[assignment]

            adapter.open()

            self.assertTrue(adapter._opened)
            self.assertEqual(adapter._current_frame, 321)

    def test_rejects_unsupported_protocol_version(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter = MGBALuaAdapter(Path(temp))
            connection = _Connection(b"HELLO\t2\tAGB-BPRE\t321\n")
            adapter._listener = _Listener(connection)  # type: ignore[assignment]

            with self.assertRaisesRegex(RuntimeError, "protocol '2' is not supported"):
                adapter.open()

            self.assertFalse(adapter._opened)
            self.assertTrue(connection.closed)

    def test_step_with_neutral_sends_atomic_sequence_and_keeps_action_range(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter = MGBALuaAdapter(Path(temp))
            adapter._request = Mock(return_value=["OK", "STEP_SEQUENCE", "14546", "14554"])
            frame = RGBFrame(14554, 240, 160, bytes(240 * 160 * 3))
            adapter._capture = Mock(return_value=frame)

            result = adapter.step_with_neutral(8, 8, 1657)

            adapter._request.assert_called_once_with("STEP_SEQUENCE 1657 8 8")
            self.assertIs(result, frame)
            self.assertEqual(adapter.last_step_range, (14546, 14554))

    def test_step_at_schedules_recorded_absolute_frame(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter = MGBALuaAdapter(Path(temp))
            adapter._request = Mock(return_value=["OK", "STEP_AT", "14847", "14849"])
            frame = RGBFrame(14849, 240, 160, bytes(240 * 160 * 3))
            adapter._capture = Mock(return_value=frame)

            result = adapter.step_at(0, 2, 14847)

            adapter._request.assert_called_once_with("STEP_AT 14847 0 2")
            self.assertIs(result, frame)
            self.assertEqual(adapter.last_step_range, (14847, 14849))

    def test_snapshot_exposes_the_frame_anchored_to_the_saved_state(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter = MGBALuaAdapter(Path(temp))
            adapter._state_path.write_bytes(b"private-state")
            adapter._request = Mock(return_value=["OK", "SAVE", "1234"])
            frame = RGBFrame(1234, 240, 160, bytes(240 * 160 * 3))
            adapter._capture = Mock(return_value=frame)

            state = adapter.snapshot()

            self.assertEqual(state, b"private-state")
            self.assertIs(adapter.last_snapshot_frame, frame)

    def test_bridge_template_marks_rollback_as_opt_in(self):
        with tempfile.TemporaryDirectory() as temp:
            normal = MGBALuaAdapter(Path(temp) / "normal")
            worker = MGBALuaAdapter(Path(temp) / "worker", rollback_between_calls=True)
            try:
                normal_script = normal.prepare().read_text(encoding="utf-8")
                worker_script = worker.prepare().read_text(encoding="utf-8")
                self.assertIn("ROLLBACK_BETWEEN_CALLS = false", normal_script)
                self.assertIn("ROLLBACK_BETWEEN_CALLS = true", worker_script)
                self.assertNotIn("__ROLLBACK_BETWEEN_CALLS__", worker_script)
            finally:
                normal.close()
                worker.close()


if __name__ == "__main__":
    unittest.main()
