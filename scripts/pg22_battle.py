"""Prepare/review private PG-22 battle protocols; never launches a battle."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.battle_science import (
    BattleScienceError,
    agent_battle_view,
    build_battle_plan,
    summarize_battle_trials,
)


def write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("plan_id")
    prepare.add_argument("--context", action="append", required=True, dest="contexts")
    prepare.add_argument("--option", action="append", required=True, help="visible opaque option mapping: context=opt-id", dest="options")
    prepare.add_argument("--trials-per-option", type=int, required=True)
    prepare.add_argument("--frames", type=int, required=True)
    prepare.add_argument("--seed", type=int, required=True)
    prepare.add_argument("--root", type=Path, default=Path(".local/campaigns/PG-22"))
    review = sub.add_parser("review")
    review.add_argument("plan", type=Path)
    review.add_argument("records", type=Path)
    review.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            option_map = {context: [] for context in args.contexts}
            for pair in args.options:
                context, option = pair.split("=", 1)
                option_map.setdefault(context, []).append(option)
            plan = build_battle_plan(plan_id=args.plan_id, contexts=args.contexts, visible_options=option_map,
                                    trials_per_option=args.trials_per_option, frame_budget=args.frames, seed=args.seed)
            directory = (args.root / args.plan_id).resolve()
            directory.mkdir(parents=True, exist_ok=False)
            write_new(directory / "battle-plan-private.json", plan)
            write_new(directory / "agent-battle-task.json", agent_battle_view(plan))
            print(json.dumps({"plan_id": args.plan_id, "status": "preregistered_not_executed", "directory": str(directory), "protocol_sha256": plan["protocol_sha256"]}))
            return 0
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        records = json.loads(args.records.read_text(encoding="utf-8"))
        report = summarize_battle_trials(plan, records)
        write_new(args.output, report)
        print(json.dumps({"plan_id": report["plan_id"], "status": report["status"], "accepted_trials": report["accepted_trials"], "report": str(args.output)}))
        return 0
    except (BattleScienceError, OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
