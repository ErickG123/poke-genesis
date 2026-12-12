"""PG-15 preflight/model registry CLI; intentionally has no train/resume loader."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.model_registry import ModelRegistry, training_preflight


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preflight = commands.add_parser("preflight", help="check training eligibility without starting training")
    preflight.add_argument("manifest", type=Path)
    append = commands.add_parser("append-run", help="store a run manifest privately without executing it")
    append.add_argument("manifest", type=Path)
    append.add_argument("--private-root", type=Path, default=ROOT / ".local/models")
    verify = commands.add_parser("verify-model", help="verify artifact hash without loading it")
    verify.add_argument("model_card", type=Path)
    verify.add_argument("--private-root", type=Path, default=ROOT / ".local/models")
    args = parser.parse_args()
    try:
        if args.command in {"preflight", "append-run"}:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            if args.command == "preflight":
                result = training_preflight(manifest)
                print(json.dumps(result, ensure_ascii=False))
                return 0 if result["eligible"] else 3
            path = ModelRegistry(args.private_root).append_training_run(manifest)
            print(json.dumps({"status": "APPENDED", "artifact": str(path)}))
            return 0
        result = ModelRegistry(args.private_root).verify_registered_model(args.model_card)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] == "PASS" else 4
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "ERROR", "error_type": type(error).__name__,
                          "message": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
