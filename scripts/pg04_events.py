"""PG-04 event store CLI; the default store and exports stay under `.local/`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.event_logging import configure_json_logging  # noqa: E402
from pokegenesis.event_store import EventStore  # noqa: E402


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT / ".local" / "event-store"),
                        help="private event store root (default: .local/event-store)")
    sub = parser.add_subparsers(dest="command", required=True)
    ingest = sub.add_parser("ingest-session", help="import a PG-03 session idempotently")
    ingest.add_argument("session_dir")
    query = sub.add_parser("query", help="query events or versioned records")
    query.add_argument("--event-id")
    query.add_argument("--record-id")
    query.add_argument("--version", type=int, help="specific immutable record revision (requires --record-id)")
    query.add_argument("--run-id")
    query.add_argument("--event-type")
    query.add_argument("--limit", type=int, default=1000)
    export = sub.add_parser("export", help="write a redacted local run export")
    export.add_argument("run_id")
    export.add_argument("destination")
    export.add_argument("--format", choices=("jsonl", "csv", "markdown"), default="jsonl")
    verify = sub.add_parser("integrity", help="check database, chain, records and blobs")
    verify.add_argument("--skip-blobs", action="store_true")
    sub.add_parser("stats", help="show deterministic event and record counts")
    args = parser.parse_args()
    logger = configure_json_logging()
    try:
        with EventStore(args.root) as store:
            if args.command == "ingest-session":
                result = store.ingest_pg03_session(args.session_dir)
                logger.info("pg03_session_ingested", extra={"source": "pg04_cli", "run_id": result["run_id"],
                           "episode_id": result["episode_id"], "correlation_id": result["episode_id"]})
                print(_json({"status": "INGESTED", **result}))
                return 0
            if args.command == "query":
                if args.version is not None and not args.record_id:
                    parser.error("--version requires --record-id")
                if args.event_id:
                    result = store.get_event(args.event_id)
                elif args.record_id:
                    result = store.get_record(args.record_id, args.version)
                else:
                    result = store.query_events(run_id=args.run_id, event_type=args.event_type, limit=args.limit)
                print(_json(result))
                return 0
            if args.command == "export":
                result = store.export_run(args.run_id, args.destination, format=args.format)
                print(_json({"status": "EXPORTED", **result}))
                return 0
            if args.command == "integrity":
                result = store.verify_integrity(include_blobs=not args.skip_blobs)
                print(_json(result))
                return 0 if result["status"] == "PASS" else 4
            if args.command == "stats":
                print(_json({"schema_version": "1.0.0", "events": store.event_count(),
                             "record_counts": store.record_counts(), "journal_mode": "DELETE",
                             "sqlite_version": store._connection.execute("select sqlite_version()").fetchone()[0]}))
                return 0
    except Exception as error:
        logger.exception("pg04_command_failed", extra={"source": "pg04_cli", "correlation_id": None})
        print(_json({"status": "ERROR", "error_type": type(error).__name__, "message": str(error)}), file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
