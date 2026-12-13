from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

from pokegenesis.backups import (
    BackupError,
    _within,
    create_backup,
    restore_backup,
    verify_backup,
)


class LocalBackupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="pg31-synthetic-")
        self.root = Path(self.temp.name)
        self.source = self.root / ".local" / "runs" / "run-synthetic"
        self.source.mkdir(parents=True)
        (self.source / "manifest.json").write_text('{"synthetic":true}\n', encoding="utf-8")
        (self.source / "nested").mkdir()
        (self.source / "nested" / "events.jsonl").write_text('{"kind":"synthetic"}\n', encoding="utf-8")
        self.backup = self.root / ".local" / "backups" / "backup-synthetic.zip"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_backup_verify_restore_round_trip_in_new_workspace(self) -> None:
        created = create_backup(self.root, self.source, self.backup, "backup-synthetic")
        self.assertEqual(created.file_count, 2)
        self.assertEqual(
            created.total_bytes,
            sum(path.stat().st_size for path in self.source.rglob("*") if path.is_file()),
        )

        verified = verify_backup(self.backup)
        self.assertEqual(created.archive_sha256, verified.archive_sha256)
        destination = self.root / ".local" / "backups" / "restore-synthetic"
        restored = restore_backup(self.backup, destination)
        self.assertEqual(restored.backup_id, "backup-synthetic")
        for original in self.source.rglob("*"):
            if original.is_file():
                relative = original.relative_to(self.source)
                self.assertEqual((destination / relative).read_bytes(), original.read_bytes())

    def test_restore_never_overwrites_nonempty_destination(self) -> None:
        create_backup(self.root, self.source, self.backup, "backup-synthetic")
        destination = self.root / ".local" / "backups" / "existing"
        destination.mkdir(parents=True)
        sentinel = destination / "keep.txt"
        sentinel.write_text("preserve", encoding="utf-8")
        with self.assertRaisesRegex(BackupError, "must be empty"):
            restore_backup(self.backup, destination)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "preserve")

    def test_existing_archive_is_never_replaced(self) -> None:
        create_backup(self.root, self.source, self.backup, "backup-synthetic")
        before = hashlib.sha256(self.backup.read_bytes()).hexdigest()
        with self.assertRaises(FileExistsError):
            create_backup(self.root, self.source, self.backup, "backup-synthetic")
        self.assertEqual(hashlib.sha256(self.backup.read_bytes()).hexdigest(), before)

    def test_source_must_be_explicit_private_subdirectory(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "data.json").write_text("synthetic", encoding="utf-8")
        with self.assertRaisesRegex(BackupError, "inside .local"):
            create_backup(self.root, outside, self.backup, "backup-synthetic")
        with self.assertRaisesRegex(BackupError, "inside .local/backups"):
            create_backup(self.root, self.source, self.root / "export.zip", "backup-synthetic")

    def test_backup_accepts_windows_short_path_alias_for_private_source(self) -> None:
        if os.name != "nt":
            self.skipTest("Windows short-path aliases are specific to Windows")
        import ctypes

        buffer = ctypes.create_unicode_buffer(32768)
        length = ctypes.windll.kernel32.GetShortPathNameW(
            str(self.root / ".local"), buffer, len(buffer)
        )
        if not length:
            self.skipTest("Windows short-path alias is unavailable")
        short_local = Path(buffer.value)
        if str(short_local).casefold() == str(self.root / ".local").casefold():
            self.skipTest("filesystem did not provide a distinct short-path alias")
        short_source = short_local / "runs" / "run-synthetic"
        self.assertTrue(_within(short_source, self.root / ".local"))
        created = create_backup(self.root, short_source, self.backup, "backup-short-path")
        self.assertEqual(created.file_count, 2)

    def test_protected_game_files_are_rejected(self) -> None:
        protected = self.source / "fixture.sav"
        protected.write_bytes(b"synthetic-save")
        with self.assertRaisesRegex(BackupError, "protected game file"):
            create_backup(self.root, self.source, self.backup, "backup-synthetic")
        self.assertFalse(self.backup.exists())

    def test_symlink_inside_source_is_rejected(self) -> None:
        link = self.source / "linked.txt"
        link.write_text("synthetic target", encoding="utf-8")
        original_is_symlink = Path.is_symlink

        def synthetic_symlink(path: Path) -> bool:
            same_path = path.resolve(strict=False) == link.resolve(strict=False)
            return same_path or original_is_symlink(path)

        with (
            patch.object(Path, "is_symlink", synthetic_symlink),
            self.assertRaisesRegex(BackupError, "symlink"),
        ):
            create_backup(self.root, self.source, self.backup, "backup-synthetic")

    def test_changed_payload_fails_checksum_verification(self) -> None:
        create_backup(self.root, self.source, self.backup, "backup-synthetic")
        changed = self.root / "changed.zip"
        with zipfile.ZipFile(self.backup, "r") as original, zipfile.ZipFile(
            changed, "w", compression=zipfile.ZIP_STORED
        ) as output:
            for info in original.infolist():
                content = original.read(info.filename)
                if info.filename == "payload/manifest.json":
                    content = b"x" * len(content)
                output.writestr(info.filename, content)
        with self.assertRaisesRegex(BackupError, "integrity check failed"):
            verify_backup(changed)

    def test_path_traversal_and_duplicate_members_are_rejected(self) -> None:
        traversal = self.root / "traversal.zip"
        manifest = {
            "schema_version": "1.0.0",
            "backup_id": "backup-synthetic",
            "source_scope": "explicit_private_directory",
            "encrypted": False,
            "entries": [{"path": "../escape.txt", "size_bytes": 1, "sha256": hashlib.sha256(b"x").hexdigest()}],
        }
        with zipfile.ZipFile(traversal, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("payload/../escape.txt", b"x")
        with self.assertRaisesRegex(BackupError, "unsafe archive"):
            verify_backup(traversal)

        duplicate = self.root / "duplicate.zip"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(duplicate, "w", compression=zipfile.ZIP_STORED) as archive:
                archive.writestr("manifest.json", json.dumps(manifest | {"entries": []}))
                archive.writestr("payload/a.txt", b"a")
                archive.writestr("payload/a.txt", b"b")
        with self.assertRaisesRegex(BackupError, "duplicate archive"):
            verify_backup(duplicate)

    def test_manifest_member_set_must_match_payload(self) -> None:
        create_backup(self.root, self.source, self.backup, "backup-synthetic")
        extra = self.root / "extra.zip"
        with zipfile.ZipFile(self.backup, "r") as original, zipfile.ZipFile(
            extra, "w", compression=zipfile.ZIP_STORED
        ) as output:
            for info in original.infolist():
                output.writestr(info.filename, original.read(info.filename))
            output.writestr("payload/unlisted.txt", b"synthetic")
        with self.assertRaisesRegex(BackupError, "do not match manifest"):
            verify_backup(extra)

    def test_manifest_path_collision_is_rejected_before_restore(self) -> None:
        collision = self.root / "collision.zip"
        data = [b"file", b"child"]
        manifest = {
            "schema_version": "1.0.0",
            "backup_id": "backup-synthetic",
            "created_at_utc": "2026-12-13T00:00:00Z",
            "source_scope": "explicit_private_directory",
            "encrypted": False,
            "entries": [
                {"path": "a", "size_bytes": len(data[0]), "sha256": hashlib.sha256(data[0]).hexdigest()},
                {"path": "a/b", "size_bytes": len(data[1]), "sha256": hashlib.sha256(data[1]).hexdigest()},
            ],
        }
        with zipfile.ZipFile(collision, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("payload/a", data[0])
            archive.writestr("payload/a/b", data[1])
        destination = self.root / ".local" / "backups" / "collision-restore"
        with self.assertRaisesRegex(BackupError, "file/directory path collision"):
            restore_backup(collision, destination)
        self.assertFalse(destination.exists())

    def test_manifest_schema_is_versioned_and_strict(self) -> None:
        schema_path = Path(__file__).resolve().parents[1] / "packages/contracts/schemas/v1/pg31-backup-manifest.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0.0")
        self.assertFalse(schema["additionalProperties"])
        self.assertFalse(schema["properties"]["entries"]["items"]["additionalProperties"])


if __name__ == "__main__":
    unittest.main()
