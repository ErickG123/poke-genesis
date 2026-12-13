"""Audit tracked paths and ignore rules without reading private payload contents."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_SUFFIXES = (".gba", ".gb", ".gbc", ".rom", ".sav", ".srm", ".bios", ".dmp", ".dump")
STATE_SUFFIX = re.compile(r"\.state(?:$|[.\d_-])", re.IGNORECASE)
EXPECTED_IGNORED_PATHS = (
    ".local/pg31-audit-probe.json",
    "pg31-audit-probe.gba",
    "pg31-audit-probe.sav",
    "pg31-audit-probe.state1",
    "pg31-audit-probe.bios",
    "pg31-audit-probe.dmp",
    ".env",
)


def is_private_path(path: str) -> bool:
    normalized = path.replace("\\", "/").strip("/")
    name = PurePosixPath(normalized).name.casefold()
    parts = {part.casefold() for part in PurePosixPath(normalized).parts}
    if ".local" in parts or name in {".env", ".env.example"}:
        return name != ".env.example"
    if name.startswith(".env."):
        return True
    return name.endswith(PRIVATE_SUFFIXES) or bool(STATE_SUFFIX.search(name)) or (name.startswith("bios") and name.endswith(".bin"))


def _git(root: Path, *args: str) -> bytes:
    completed = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, check=False
    )
    if completed.returncode:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(detail or f"git {args[0]} exited {completed.returncode}")
    return completed.stdout


def audit_repository(root: Path = ROOT) -> dict[str, Any]:
    tracked = [item.decode("utf-8", errors="replace") for item in _git(root, "ls-files", "-z").split(b"\0") if item]
    history = [item for item in _git(root, "log", "--all", "--name-only", "--format=").decode("utf-8", errors="replace").splitlines() if item]
    shallow = _git(root, "rev-parse", "--is-shallow-repository").decode("ascii").strip() == "true"
    if shallow:
        raise RuntimeError("full history is required; checkout is shallow")

    violations = sorted({path for path in tracked + history if is_private_path(path)})
    ignore_checks: dict[str, bool] = {}
    for candidate in EXPECTED_IGNORED_PATHS:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", "--", candidate],
            cwd=root,
            capture_output=True,
            check=False,
        )
        ignore_checks[candidate] = result.returncode == 0
    missing_rules = [path for path, ignored in ignore_checks.items() if not ignored]
    return {
        "status": "PASS" if not violations and not missing_rules else "FAIL",
        "tracked_path_count": len(tracked),
        "history_path_occurrence_count": len(history),
        "history_shallow": False,
        "private_path_violation_count": len(violations),
        "private_path_violations": violations,
        "ignore_probe_count": len(ignore_checks),
        "missing_ignore_rule_count": len(missing_rules),
        "missing_ignore_rules": missing_rules,
        "contents_read": False,
    }


def main() -> int:
    try:
        report = audit_repository()
    except (OSError, RuntimeError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
