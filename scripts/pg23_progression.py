"""Plan and summarize private PG-23 progression campaigns; does not drive gameplay."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.progression import (
    ProgressionError,
    build_progression_plan,
    compare_observed_runs,
    observed_coverage,
)


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan_cmd = sub.add_parser("plan")
    plan_cmd.add_argument("campaign_id")
    plan_cmd.add_argument("targets", type=Path)
    plan_cmd.add_argument("output", type=Path)
    for name, default in (("max-tasks", 10), ("max-frames", 30000), ("max-branches", 10), ("max-wall-seconds", 1800.0)):
        plan_cmd.add_argument(f"--{name}", type=float if "seconds" in name else int, default=default)
    coverage_cmd = sub.add_parser("coverage")
    coverage_cmd.add_argument("records", type=Path)
    coverage_cmd.add_argument("output", type=Path)
    coverage_cmd.add_argument("--expected-scope", type=Path)
    compare_cmd = sub.add_parser("compare")
    compare_cmd.add_argument("before", type=Path)
    compare_cmd.add_argument("after", type=Path)
    compare_cmd.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "plan":
            value = build_progression_plan(campaign_id=args.campaign_id, targets=read(args.targets),
                max_tasks=args.max_tasks, max_frames=args.max_frames, max_branches=args.max_branches,
                max_wall_seconds=args.max_wall_seconds)
        elif args.command == "coverage":
            scope = read(args.expected_scope) if args.expected_scope else None
            value = observed_coverage(read(args.records), scope)
        else:
            value = compare_observed_runs(read(args.before), read(args.after))
        write_new(args.output, value)
        print(json.dumps({"status": "planned_not_executed" if args.command == "plan" else "report_created", "output": str(args.output), "coverage_denominator": value.get("denominator") if args.command == "coverage" else None}, ensure_ascii=False))
        return 0
    except (ProgressionError, OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
