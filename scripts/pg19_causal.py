"""Local PG-19 candidate and preregistered-analysis CLI; does not run game experiments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.causal import (
    CausalError,
    create_experiment_plan,
    evaluate_experiment,
    propose_candidates,
)


def _read(path: Path):
    value = json.loads(path.read_text(encoding="utf-8"))
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    candidates = sub.add_parser("candidates", help="propose association-only hypotheses from eligible EventEnvelope rows")
    candidates.add_argument("events", type=Path)
    candidates.add_argument("--minimum-episodes", type=int, default=2)
    plan_parser = sub.add_parser("plan", help="create a hash-bound randomized plan; does not execute it")
    plan_parser.add_argument("hypothesis", type=Path)
    plan_parser.add_argument("--control", required=True)
    plan_parser.add_argument("--confounder", action="append", default=[])
    plan_parser.add_argument("--sample-size-per-arm", type=int, required=True)
    plan_parser.add_argument("--independent-replicates", type=int, required=True)
    plan_parser.add_argument("--max-steps", type=int, required=True)
    plan_parser.add_argument("--max-wall-seconds", type=float, required=True)
    plan_parser.add_argument("--assignment-seed", type=int, required=True)
    plan_parser.add_argument("--alpha", type=float, default=0.05)
    plan_parser.add_argument("--minimum-effect", type=float, default=0.1)
    plan_parser.add_argument("--maximum-missing-fraction", type=float, default=0.1)
    plan_parser.add_argument("--comparison-family-size", type=int, default=1)
    evaluate = sub.add_parser("evaluate", help="analyze observed outcomes against a preregistered plan")
    evaluate.add_argument("plan", type=Path)
    evaluate.add_argument("results", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "candidates":
            events = _read(args.events)
            if not isinstance(events, list):
                raise CausalError("event file must contain a JSON array")
            result = {"status": "proposed", "candidates": propose_candidates(events, minimum_episodes=args.minimum_episodes),
                      "causal_discovery_claimed": False}
        elif args.command == "plan":
            hypothesis = _read(args.hypothesis)
            if not isinstance(hypothesis, dict):
                raise CausalError("hypothesis must be a JSON object")
            result = create_experiment_plan(
                hypothesis, control=args.control, confounders=args.confounder,
                sample_size_per_arm=args.sample_size_per_arm,
                independent_replicates=args.independent_replicates,
                max_steps=args.max_steps, max_wall_seconds=args.max_wall_seconds,
                assignment_seed=args.assignment_seed, alpha=args.alpha,
                minimum_effect=args.minimum_effect,
                maximum_missing_fraction=args.maximum_missing_fraction,
                comparison_family_size=args.comparison_family_size,
            )
        else:
            plan, outcomes = _read(args.plan), _read(args.results)
            if not isinstance(plan, dict) or not isinstance(outcomes, dict):
                raise CausalError("plan and results must be JSON objects")
            result = evaluate_experiment(plan, outcomes)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, CausalError, TypeError) as error:
        print(json.dumps({"status": "ERROR", "error_type": type(error).__name__, "message": str(error)},
                         ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
