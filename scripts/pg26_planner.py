"""Local PG-26 planner. It creates plans/requests; it never executes actions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.hybrid import HybridPlanningError, ollama_skill_prior, plan_skills


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan_cmd = sub.add_parser("plan")
    plan_cmd.add_argument("input", type=Path, help="JSON with observed_facts, goal_facts, skills and optional limits")
    plan_cmd.add_argument("output", type=Path)
    prior_cmd = sub.add_parser("prior")
    prior_cmd.add_argument("input", type=Path, help="synthetic/local JSON context for Ollama candidate selector")
    prior_cmd.add_argument("output", type=Path)
    prior_cmd.add_argument("--model", default="qwen2.5:3b")
    prior_cmd.add_argument("--timeout", type=float, default=20.0)
    args = parser.parse_args()
    try:
        data = read_json(args.input)
        if args.command == "plan":
            plan = plan_skills(observed_facts=data["observed_facts"], goal_facts=data["goal_facts"],
                               skills=data["skills"], unknown_facts=data.get("unknown_facts", []),
                               **data.get("limits", {}))
            write_new(args.output, plan)
            print(json.dumps({"status": plan["status"], "skill_ids": plan["skill_ids"], "simulated": plan["simulated"]}))
        else:
            prior = ollama_skill_prior(model=args.model, candidate_skill_ids=data["candidate_skill_ids"],
                                       goal_ids=data["goal_ids"], observed_fact_ids=data["observed_fact_ids"],
                                       ocr_text=data.get("ocr_text", ""), timeout_seconds=args.timeout)
            write_new(args.output, prior)
            print(json.dumps({"origin": prior["origin"], "decision": prior["decision"], "error": prior["error"], "simulated": prior["simulated"]}))
        return 0
    except (HybridPlanningError, OSError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
