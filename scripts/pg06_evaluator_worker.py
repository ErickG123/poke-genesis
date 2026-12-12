"""Synthetic post-episode evaluator protocol receiver; no oracle or scoring implementation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from pokegenesis.isolation import validate_evaluator_payload


def main() -> int:
    raw = sys.stdin.buffer.readline(64 * 1024 + 1)
    if not raw or len(raw) > 64 * 1024 or not raw.endswith(b"\n"):
        return 2
    if sys.stdin.buffer.read(1):
        return 2
    try:
        payload = json.loads(raw.decode("utf-8"))
        valid = validate_evaluator_payload(payload)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError, PermissionError):
        return 2
    receipt = {
        "schema_version": "1.0.0",
        "status": "INPUT_ACCEPTED",
        "evaluation_id": valid["evaluation_id"],
        "provenance": "oracle_eval",
    }
    sys.stdout.write(json.dumps(receipt, separators=(",", ":")) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
