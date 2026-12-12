from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.isolation import AccessRole
from pokegenesis.knowledge import KnowledgeError, KnowledgeGraph


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PG-18 VISION_ONLY local agent knowledge queries/exports")
    subparsers = parser.add_subparsers(dest="command", required=True)
    search = subparsers.add_parser("search")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--entity-type", action="append", dest="entity_types")
    search.add_argument("--variant")
    search.add_argument("--context")
    search.add_argument("--limit", type=int, default=100)
    timeline = subparsers.add_parser("timeline")
    timeline.add_argument("--variant")
    timeline.add_argument("--context")
    timeline.add_argument("--limit", type=int, default=1000)
    export = subparsers.add_parser("export-markdown")
    export.add_argument("--variant")
    export.add_argument("--context")
    export.add_argument("--filename", default="encyclopedia.md")
    subparsers.add_parser("integrity")
    args = parser.parse_args(argv)
    try:
        with KnowledgeGraph.open_private(AccessRole.AGENT) as graph:
            if args.command == "search":
                result = graph.search(args.query, entity_types=args.entity_types,
                                      variant_id=args.variant, context_id=args.context,
                                      limit=args.limit)
            elif args.command == "timeline":
                result = graph.timeline(variant_id=args.variant, context_id=args.context,
                                       limit=args.limit)
            elif args.command == "export-markdown":
                result = graph.export_markdown(variant_id=args.variant, context_id=args.context,
                                               filename=args.filename)
            else:
                result = graph.integrity_report()
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0 if not isinstance(result, dict) or result.get("status") != "FAIL" else 2
    except (KnowledgeError, ValueError, OSError) as error:
        print(json.dumps({"status": "ERROR", "error_type": type(error).__name__,
                          "message": str(error)}, ensure_ascii=False, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
