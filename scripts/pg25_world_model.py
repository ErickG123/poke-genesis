"""Fit/evaluate local discrete world models; predictions are never observations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.world_model import (
    WorldModelError,
    evaluate_holdout,
    fit_transition_model,
    predict_next,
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
    fit_cmd = sub.add_parser("fit")
    fit_cmd.add_argument("model_id")
    fit_cmd.add_argument("training_rows", type=Path)
    fit_cmd.add_argument("output", type=Path)
    fit_cmd.add_argument("--heldout-episode", action="append", required=True)
    fit_cmd.add_argument("--heldout-variant", action="append", required=True)
    fit_cmd.add_argument("--synthetic-test-mode", action="store_true")
    predict_cmd = sub.add_parser("predict")
    predict_cmd.add_argument("model", type=Path)
    predict_cmd.add_argument("state_id")
    predict_cmd.add_argument("action_id")
    predict_cmd.add_argument("context_id")
    predict_cmd.add_argument("output", type=Path)
    predict_cmd.add_argument("--method", choices=("conditional", "persistence", "nearest_neighbor"), default="conditional")
    eval_cmd = sub.add_parser("evaluate")
    eval_cmd.add_argument("model", type=Path)
    eval_cmd.add_argument("test_rows", type=Path)
    eval_cmd.add_argument("output", type=Path)
    eval_cmd.add_argument("--synthetic-test-mode", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "fit":
            model = fit_transition_model(model_id=args.model_id, training_rows=read(args.training_rows),
                heldout_episode_ids=args.heldout_episode, heldout_variant_ids=args.heldout_variant,
                synthetic_test_mode=args.synthetic_test_mode)
            write_new(args.output, model)
            response = {"status": model["status"], "model_id": model["model_id"], "simulated": model["simulated"], "model_sha256": model["model_sha256"], "output": str(args.output)}
        elif args.command == "predict":
            prediction = predict_next(read(args.model), state_id=args.state_id, action_id=args.action_id, context_id=args.context_id, method=args.method)
            write_new(args.output, prediction)
            response = {"status": prediction["status"], "evidence_status": prediction["evidence_status"], "recorded_as_observation": False, "output": str(args.output)}
        else:
            report = evaluate_holdout(read(args.model), read(args.test_rows), synthetic_test_mode=args.synthetic_test_mode)
            write_new(args.output, report)
            response = {"status": report["status"], "simulated": report["simulated"], "n_test_records": report["n_test_records"], "output": str(args.output)}
        print(json.dumps(response, ensure_ascii=False))
        return 0
    except (WorldModelError, OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
