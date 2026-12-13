"""Manage private PG-24 split commitments and software-only fixture manifests."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pokegenesis.variants import (
    VariantError,
    build_variant_manifest,
    preregister_splits,
    validate_split_manifest,
)


def write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    fixture = sub.add_parser("fixture")
    fixture.add_argument("variant_id")
    fixture.add_argument("output", type=Path)
    split = sub.add_parser("split")
    split.add_argument("secret_file", type=Path, help="private local key file; contents are never printed")
    split.add_argument("output", type=Path)
    split.add_argument("variant_ids", nargs="+")
    check = sub.add_parser("check-split")
    check.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "fixture":
            value = build_variant_manifest(variant_id=args.variant_id, simulated=True, backend="software_fixture")
            write_new(args.output, value)
            status = value["status"]
        elif args.command == "split":
            value = preregister_splits(args.variant_ids, args.secret_file.read_bytes())
            write_new(args.output, value)
            status = "private_split_preregistered"
        else:
            value = json.loads(args.manifest.read_text(encoding="utf-8"))
            validate_split_manifest(value)
            status = "valid_commitment"
        print(json.dumps({"status": status, "path": str(args.output if args.command != "check-split" else args.manifest), "simulated": value.get("simulated") if isinstance(value, dict) else None}, ensure_ascii=False))
        return 0
    except (VariantError, OSError, ValueError) as error:
        print(json.dumps({"status": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
