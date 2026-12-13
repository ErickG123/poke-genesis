"""Prepare and validate private PG-21 campaigns; this does not execute gameplay."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.campaign import (
    CampaignError,
    agent_view,
    build_campaign,
    evaluate_campaign,
)


def _write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("campaign_id")
    prepare.add_argument("--context", action="append", required=True, dest="contexts", help="opaque ctx- ID")
    prepare.add_argument("--replicates", type=int, required=True)
    prepare.add_argument("--frames", type=int, required=True)
    prepare.add_argument("--branches-per-strategy", type=int, default=1)
    prepare.add_argument("--seed", type=int, required=True)
    prepare.add_argument("--root", type=Path, default=Path(".local/campaigns/PG-21"))
    review = sub.add_parser("review")
    review.add_argument("plan", type=Path)
    review.add_argument("results", type=Path)
    review.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            plan = build_campaign(campaign_id=args.campaign_id, context_ids=args.contexts, replicates=args.replicates,
                                  frames_per_branch=args.frames, branches_per_strategy=args.branches_per_strategy, seed=args.seed)
            directory = (args.root / args.campaign_id).resolve()
            directory.mkdir(parents=True, exist_ok=False)
            _write_new(directory / "campaign-plan-private.json", plan)
            _write_new(directory / "agent-task.json", agent_view(plan))
            print(json.dumps({"campaign_id": args.campaign_id, "status": "preregistered_not_executed", "directory": str(directory), "protocol_sha256": plan["protocol_sha256"]}))
            return 0
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        results = json.loads(args.results.read_text(encoding="utf-8"))
        report = evaluate_campaign(plan, results)
        _write_new(args.output, report)
        print(json.dumps({"campaign_id": report["campaign_id"], "status": report["status"], "accepted_assignments": report["accepted_assignments"], "report": str(args.output)}))
        return 0
    except (CampaignError, OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
