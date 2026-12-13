"""Publish a one-shot PG-26 authorization after visually reviewing its preflight frame."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.mission_authorization import (
    ALLOWED_DECISIONS,
    MissionAuthorizationError,
    publish_authorization,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--decision", required=True, choices=sorted(ALLOWED_DECISIONS))
    parser.add_argument("--evidence-ref", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"run-pg26-live-title-menu-[A-Za-z0-9_-]+", args.run_id):
        parser.error("--run-id must be a safe run-pg26-live-title-menu-* identifier")
    local_dir = ROOT / ".local"
    raw_runs_root = local_dir / "runs"
    candidate = raw_runs_root / args.run_id
    for path in (local_dir, raw_runs_root, candidate):
        is_junction = getattr(path, "is_junction", None)
        if path.is_symlink() or (is_junction and is_junction()):
            parser.error("mission run path must not contain a symlink or junction")
    try:
        runs_root = raw_runs_root.resolve(strict=True)
    except OSError:
        parser.error(".local/runs directory does not exist")
    try:
        run_dir = candidate.resolve(strict=True)
    except OSError:
        parser.error("mission run directory does not exist")
    if run_dir.parent != runs_root:
        parser.error("mission run directory must be directly inside .local/runs")
    try:
        target = publish_authorization(run_dir, decision=args.decision, evidence_ref=args.evidence_ref)
    except MissionAuthorizationError as exc:
        parser.error(str(exc))
    print(json.dumps({"status": "AUTHORIZATION_PUBLISHED", "run_id": args.run_id,
                      "decision": args.decision, "evidence_ref": args.evidence_ref,
                      "request_file": str(target)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
