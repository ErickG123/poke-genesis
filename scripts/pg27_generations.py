"""Validate, append, and export private PG-27 generation records."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.generations import GenerationLedger, validate_manifest

RUN_ID = re.compile(r"^run-pg27-[a-z0-9][a-z0-9-]{0,70}$")


def private_path(path: str | Path) -> Path:
    candidate = Path(path).expanduser()
    absolute = Path(candidate.absolute())
    private_root = (ROOT / ".local").resolve()
    for ancestor in (absolute, *absolute.parents):
        if ancestor.is_symlink() or bool(getattr(ancestor, "is_junction", lambda: False)()):
            raise ValueError("symlink/junction paths are not accepted for private generation records")
    resolved = absolute.resolve(strict=True)
    try:
        resolved.relative_to(private_root)
    except ValueError as exc:
        raise ValueError("PG-27 records must stay inside .local") from exc
    return resolved


def run_dir(run_id: str) -> Path:
    if not RUN_ID.fullmatch(run_id):
        raise ValueError("run id must match run-pg27-<lowercase-id>")
    candidate = ROOT / ".local" / "runs" / run_id
    return private_path(candidate)


def read_registry(ledger_dir: Path) -> dict[str, dict[str, Any]]:
    manifests = ledger_dir / "generations"
    if not manifests.is_dir():
        return {}
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in manifests.glob("*.json")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "create"):
        command = subparsers.add_parser(name)
        command.add_argument("--run-id", required=True)
        command.add_argument("--manifest", required=True, help="JSON manifest located under .local")
    export_parser = subparsers.add_parser("export")
    export_parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    try:
        directory = run_dir(args.run_id)
        ledger_dir = directory / "generation-ledger"
        if args.command in {"validate", "create"}:
            manifest_path = private_path(args.manifest)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            registry = read_registry(ledger_dir)
            checked = validate_manifest(manifest, known_generations=registry)
            if args.command == "validate":
                print(json.dumps({"valid": True, "generation_id": checked["generation_id"],
                                  "parent_count": len(checked["parent_ids"]), "inherited_claim_count": len(checked["inherited_claims"]) }))
                return 0
            ledger = GenerationLedger(ledger_dir)
            event = ledger.create_generation(checked)
            print(json.dumps({"created": True, "generation_id": checked["generation_id"],
                              "event_sequence": event["sequence"], "event_hash": event["event_hash"]}))
            return 0
        if not ledger_dir.is_dir():
            raise ValueError("generation ledger does not exist for this run")
        output = directory / "lineage-view.json"
        digest = GenerationLedger(ledger_dir).export_view(output)
        print(json.dumps({"exported": str(output), "sha256": digest}))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
