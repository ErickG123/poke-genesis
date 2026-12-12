from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.demonstrations import (
    DemonstrationError,
    DemonstrationRegistry,
    evaluate_curriculum_promotion,
    grouped_splits,
    validate_skill_card,
)


def _load(path: str) -> dict:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise DemonstrationError("input JSON must contain an object")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PG-16 private demonstration and curriculum contracts")
    sub = parser.add_subparsers(dest="command", required=True)

    importer = sub.add_parser("import-session")
    importer.add_argument("session_dir")
    importer.add_argument("--task-id", required=True)
    importer.add_argument("--task-version", required=True)
    importer.add_argument("--context", required=True)
    importer.add_argument("--source-role", required=True,
                          choices=("human", "agent", "intervention", "oracle"))
    importer.add_argument("--operator-id", required=True)
    importer.add_argument("--review-status", default="pending",
                          choices=("pending", "approved", "rejected"))
    importer.add_argument("--reviewer-id")
    importer.add_argument("--evidence-ref", action="append", default=[])
    importer.add_argument("--private-root", default=str(ROOT / ".local" / "demonstrations"))

    split = sub.add_parser("split")
    split.add_argument("--private-root", default=str(ROOT / ".local" / "demonstrations"))
    split.add_argument("--seed", default="pg16-split-v1")

    promotion = sub.add_parser("promotion")
    promotion.add_argument("stage_json")
    promotion.add_argument("evaluation_json")

    skill = sub.add_parser("validate-skill")
    skill.add_argument("skill_json")

    args = parser.parse_args(argv)
    try:
        if args.command == "import-session":
            result = DemonstrationRegistry(root=args.private_root).import_session(
                args.session_dir, task_id=args.task_id, task_version=args.task_version,
                context=args.context, source_role=args.source_role, operator_id=args.operator_id,
                review_status=args.review_status, reviewer_id=args.reviewer_id,
                evidence_refs=args.evidence_ref)
        elif args.command == "split":
            registry = DemonstrationRegistry(root=args.private_root)
            root = registry.cards_root / "human"
            cards = []
            if root.exists():
                for path in sorted(root.glob("*.json")):
                    if path.is_symlink():
                        raise DemonstrationError("demonstration card cannot be a symlink")
                    card = json.loads(path.read_text(encoding="utf-8"))
                    if card.get("training_eligible") is True:
                        cards.append(card)
            result = grouped_splits(cards, seed=args.seed)
            if not cards:
                result["reason"] = "no_cards_currently_eligible_for_behavior_cloning"
        elif args.command == "promotion":
            result = evaluate_curriculum_promotion(_load(args.stage_json), _load(args.evaluation_json))
        else:
            result = validate_skill_card(_load(args.skill_json))
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        if args.command == "promotion" and not result["promotion_allowed"]:
            return 3
        if args.command == "split" and result.get("status") != "READY":
            return 3
        return 0
    except (DemonstrationError, OSError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "ERROR", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
