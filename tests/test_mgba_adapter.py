from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.mgba_adapter import MGBALuaAdapter  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
