"""Synthetic stdin/stdout protocol receiver for PG-06 boundary tests.

This process validates receipt only; it contains no model, policy or game logic.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from pokegenesis.isolation import (
    MAX_AGENT_MESSAGE_BYTES,
    validate_agent_payload,
)


def main() -> int:
    raw = sys.stdin.buffer.readline(MAX_AGENT_MESSAGE_BYTES + 1)
    if not raw or len(raw) > MAX_AGENT_MESSAGE_BYTES or not raw.endswith(b"\n"):
        return 2
    if sys.stdin.buffer.read(1):
        return 2
    try:
        payload = json.loads(raw.decode("utf-8"))
        valid = validate_agent_payload(payload)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError, PermissionError):
        return 2
    receipt = {
        "schema_version": "1.0.0",
        "status": "INPUT_ACCEPTED",
        "message_id": valid["message_id"],
        "access_mode": valid["access_mode"],
    }
    sys.stdout.write(json.dumps(receipt, separators=(",", ":")) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
