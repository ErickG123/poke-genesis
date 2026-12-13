"""Validate the PG-30 draft and record a local readiness preflight only."""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.benchmarking import (
    ProtocolValidationError,
    build_readiness_report,
    load_protocol,
)

PROTOCOL = ROOT / "configs" / "benchmarks" / "PG-30-benchmark-v1.json"
RUN_ID_PATTERN = re.compile(r"^run-pg30-readiness-[A-Za-z0-9-]{1,64}$")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    preflight = subparsers.add_parser("preflight", help="audit documented benchmark readiness; never runs the benchmark")
    preflight.add_argument("--run-id", help="unique private run ID; defaults to a UTC timestamp and random suffix")
    args = parser.parse_args(argv)

    if args.command != "preflight":
        parser.error("unsupported command")
    run_id = args.run_id or f"run-pg30-readiness-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    if not RUN_ID_PATTERN.fullmatch(run_id):
        parser.error("run ID must match run-pg30-readiness-<safe-id>")

    try:
        protocol = load_protocol(PROTOCOL)
        report = build_readiness_report(ROOT, protocol)
        report["run_id"] = run_id
        output_dir = ROOT / ".local" / "runs" / run_id
        output_dir.mkdir(parents=True, exist_ok=False)
        output_path = output_dir / "readiness.json"
        serialized = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        with output_path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(serialized)
    except (OSError, ProtocolValidationError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "run_id": run_id,
                "status": report["status"],
                "eligible": report["eligible"],
                "benchmark_started": report["benchmark_started"],
                "training_started": report["training_started"],
                "blocker_count": len(report["blockers"]),
                "report_file": str(output_path),
            },
            ensure_ascii=False,
        )
    )
    return 3 if report["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
