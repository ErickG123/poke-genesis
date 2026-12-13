"""Create or inspect a private PG-20 scientist journal; no game execution."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.scientist import ScientistError, ScientistRun


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create", help="create a new private run")
    create.add_argument("run_id")
    create.add_argument("--root", type=Path, default=Path(".local/scientist/runs"))
    create.add_argument("--simulated", action="store_true", help="mark the run as synthetic software testing")
    status = sub.add_parser("status", help="verify and display an existing journal")
    status.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "create":
            run = ScientistRun.create(args.root, args.run_id,
                {"cycles": 10, "steps": 1000, "frames": 30000, "branches": 10, "wall_seconds": 1800.0, "journal_bytes": 10_000_000},
                simulated=args.simulated)
        else:
            run = ScientistRun.resume(args.directory)
        print(json.dumps({"run_id": run.card["run_id"], "state": run.card["state"], "simulated": run.card["simulated"], "events": len(run.events), "journal_sha256": run.card["last_hash"], "directory": str(run.directory)}, ensure_ascii=False))
        return 0
    except (ScientistError, OSError, ValueError) as error:
        print(json.dumps({"status": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
