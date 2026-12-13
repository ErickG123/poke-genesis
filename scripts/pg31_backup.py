"""Create, verify and restore explicit local PokéGenesis data backups."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.backups import (
    BackupError,
    create_backup,
    restore_backup,
    verify_backup,
)


def _project_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else ROOT / path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="archive one explicitly selected private directory")
    create.add_argument("--source", required=True, help="selected source directory under .local/")
    create.add_argument("--output", required=True, help="new ZIP path under .local/backups/")
    create.add_argument("--backup-id", required=True, help="stable 1-64 character backup ID")

    verify = subparsers.add_parser("verify", help="verify archive structure and every payload checksum")
    verify.add_argument("archive")

    restore = subparsers.add_parser("restore", help="restore into a new/empty directory under .local/backups/")
    restore.add_argument("archive")
    restore.add_argument("--destination", required=True, help="new or empty workspace under .local/backups/")

    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            summary = create_backup(ROOT, _project_path(args.source), _project_path(args.output), args.backup_id)
        elif args.command == "verify":
            summary = verify_backup(_project_path(args.archive))
        else:
            destination = _project_path(args.destination)
            backups_root = (ROOT / ".local" / "backups").resolve()
            if not destination.resolve(strict=False).is_relative_to(backups_root):
                raise BackupError("restore destination must be inside .local/backups/")
            summary = restore_backup(_project_path(args.archive), destination)
    except (BackupError, OSError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "status": "verified" if args.command == "verify" else "completed",
                "backup_id": summary.backup_id,
                "file_count": summary.file_count,
                "total_bytes": summary.total_bytes,
                "archive_sha256": summary.archive_sha256,
                "encrypted": False,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
