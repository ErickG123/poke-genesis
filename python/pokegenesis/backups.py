"""Local selective backups with integrity checks and non-overwriting restore."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

SCHEMA_VERSION = "1.0.0"
MAX_ARCHIVE_BYTES = 20 * 1024 * 1024 * 1024
MAX_FILE_BYTES = 4 * 1024 * 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
BLOCKED_SUFFIXES = (".gba", ".gb", ".gbc", ".rom", ".sav", ".srm", ".bios", ".dmp", ".dump")


class BackupError(ValueError):
    """Raised when a backup or restore violates the local data contract."""


@dataclass(frozen=True)
class BackupSummary:
    backup_id: str
    file_count: int
    total_bytes: int
    archive_sha256: str | None = None


def _sha256_chunks(stream: Any) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    while chunk := stream.read(CHUNK_SIZE):
        digest.update(chunk)
        size += len(chunk)
    return digest.hexdigest(), size


def _resolved(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _lexical_absolute(path: Path, base: Path | None = None) -> Path:
    candidate = path.expanduser()
    if not candidate.is_absolute():
        candidate = (base or Path.cwd()) / candidate
    return Path(os.path.abspath(candidate))


def _is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def _within(path: Path, parent: Path) -> bool:
    try:
        # Windows may surface a long path in one input and its 8.3 alias in another.
        # Resolve both for containment; symlink checks remain a separate fail-closed step.
        path.resolve(strict=False).relative_to(parent.resolve(strict=False))
        return True
    except ValueError:
        return False


def _require_no_symlink_chain(path: Path, stop: Path) -> None:
    current = path
    resolved_stop = stop.resolve(strict=False)
    while True:
        if _is_link_or_junction(current):
            raise BackupError(f"symlinks and reparse points are not accepted: {current.name}")
        if current.resolve(strict=False) == resolved_stop:
            break
        if current.parent == current:
            raise BackupError("path is outside the permitted root")
        current = current.parent
    if stop.is_symlink():
        raise BackupError("permitted root cannot be a symlink")


def _validate_backup_id(backup_id: str) -> str:
    if not RUN_ID_RE.fullmatch(backup_id):
        raise BackupError("backup_id must contain 1-64 ASCII letters, digits, dot, underscore or hyphen")
    return backup_id


def _validate_relative_member(member: str) -> str:
    if any(part in {"", ".", ".."} for part in member.split("/")):
        raise BackupError(f"unsafe archive member path: {member!r}")
    path = PurePosixPath(member)
    if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
        raise BackupError(f"unsafe archive member path: {member!r}")
    if "\\" in member or ":" in member:
        raise BackupError(f"unsafe archive member path: {member!r}")
    if path.parts[0] != "payload" or len(path.parts) < 2:
        raise BackupError(f"archive member is outside payload: {member!r}")
    relative = PurePosixPath(*path.parts[1:]).as_posix()
    for part in PurePosixPath(relative).parts:
        stem = part.rstrip(" .").split(".", 1)[0].upper()
        if part != part.rstrip(" .") or any(char in part for char in '<>"|?*'):
            raise BackupError(f"unsafe Windows path component: {part!r}")
        if stem in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
            raise BackupError(f"reserved Windows path component: {part!r}")
    _reject_protected_path(relative)
    return relative


def _reject_protected_path(relative: str) -> None:
    path = PurePosixPath(relative)
    name = path.name.casefold()
    if name.endswith(BLOCKED_SUFFIXES) or re.search(r"\.state(?:\d+|\.[^.]+)?$", name):
        raise BackupError(f"protected game file type is excluded from backup: {path.name}")
    if name.startswith("bios") and name.endswith(".bin"):
        raise BackupError(f"protected game file type is excluded from backup: {path.name}")


def _source_files(source: Path, private_root: Path, backups_root: Path) -> tuple[Path, list[Path]]:
    project_root = private_root.parent
    private_lexical = _lexical_absolute(private_root)
    source_lexical = _lexical_absolute(source, project_root)
    if not _within(source_lexical, private_lexical) or source_lexical == private_lexical:
        raise BackupError("source must be a selected subdirectory inside .local/")
    _require_no_symlink_chain(source_lexical, private_lexical)
    source_path = _resolved(source_lexical)
    private_path = _resolved(private_lexical)
    backups_path = _resolved(backups_root)
    if not _within(source_path, private_path) or source_path == private_path:
        raise BackupError("source must be a selected subdirectory inside .local/")
    _require_no_symlink_chain(source_path, private_path)
    if not source_path.is_dir():
        raise BackupError("source must be an existing directory")
    if _within(source_path, backups_path) or _within(backups_path, source_path):
        raise BackupError("source and .local/backups must not overlap")

    files: list[Path] = []
    total_size = 0
    for current, dirs, names in os.walk(source_path, topdown=True, followlinks=False):
        current_path = Path(current)
        dirs.sort()
        names.sort()
        for directory in dirs:
            candidate = current_path / directory
            if candidate.is_symlink():
                raise BackupError(f"symlink directories are not accepted: {candidate.name}")
        for filename in names:
            candidate = current_path / filename
            relative_name = candidate.relative_to(source_path).as_posix()
            _validate_relative_member(f"payload/{relative_name}")
            info = candidate.lstat()
            if not stat.S_ISREG(info.st_mode):
                raise BackupError(f"only regular files are accepted: {candidate.name}")
            _require_no_symlink_chain(candidate, private_path)
            if info.st_size > MAX_FILE_BYTES:
                raise BackupError(f"file exceeds the per-file limit: {candidate.name}")
            total_size += info.st_size
            if total_size > MAX_ARCHIVE_BYTES:
                raise BackupError("selected source exceeds the archive size limit")
            files.append(candidate)
    if not files:
        raise BackupError("selected source contains no regular files")
    return source_path, files


def create_backup(project_root: Path, source: Path, output: Path, backup_id: str) -> BackupSummary:
    backup_id = _validate_backup_id(backup_id)
    root = _resolved(project_root)
    private_root = root / ".local"
    backups_root = private_root / "backups"
    source_path, files = _source_files(source, private_root, backups_root)
    backups_lexical = _lexical_absolute(backups_root)
    output_lexical = _lexical_absolute(output, root)
    if not _within(output_lexical, backups_lexical) or output_lexical == backups_lexical:
        raise BackupError("output must be inside .local/backups/")
    _require_no_symlink_chain(output_lexical.parent, backups_lexical)
    if _is_link_or_junction(output_lexical):
        raise BackupError("output file cannot be a symlink or junction")
    output_path = _resolved(output_lexical)
    if not _within(output_path, _resolved(backups_root)):
        raise BackupError("output resolves outside .local/backups/")
    if output_path.suffix.casefold() != ".zip":
        raise BackupError("output must use the .zip extension")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\.zip", output_path.name, flags=re.IGNORECASE):
        raise BackupError("output filename must use a safe 1-64 character backup ID")
    if _within(output_path, source_path):
        raise BackupError("output must not be inside the selected source")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    manifest_entries: list[dict[str, Any]] = []
    total_bytes = 0
    # Exclusive creation ensures a repeated backup ID/path never replaces evidence.
    # A failed partial archive is intentionally left for inspection; it is never silently deleted.
    with output_path.open("xb") as raw_archive, zipfile.ZipFile(
        raw_archive, mode="w", compression=zipfile.ZIP_STORED, allowZip64=True
    ) as archive:
        for source_file in files:
            relative = source_file.relative_to(source_path).as_posix()
            member = f"payload/{relative}"
            digest = hashlib.sha256()
            size = 0
            with source_file.open("rb") as source_stream, archive.open(member, mode="w") as target_stream:
                while chunk := source_stream.read(CHUNK_SIZE):
                    target_stream.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
            if size > MAX_FILE_BYTES:
                raise BackupError(f"file changed beyond the per-file limit: {source_file.name}")
            total_bytes += size
            manifest_entries.append({"path": relative, "size_bytes": size, "sha256": digest.hexdigest()})
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "backup_id": backup_id,
            "created_at_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "source_scope": "explicit_private_directory",
            "encrypted": False,
            "entries": manifest_entries,
        }
        archive.writestr(
            "manifest.json",
            json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8"),
        )
    archive_digest, _ = _hash_file(output_path)
    return BackupSummary(backup_id, len(files), total_bytes, archive_digest)


def _hash_file(path: Path) -> tuple[str, int]:
    with path.open("rb") as stream:
        return _sha256_chunks(stream)


def inspect_backup(archive_path: Path) -> tuple[dict[str, Any], list[tuple[zipfile.ZipInfo, str]], BackupSummary]:
    archive_lexical = _lexical_absolute(archive_path)
    _require_no_symlink_chain(archive_lexical, Path(archive_lexical.anchor))
    archive_path = _resolved(archive_lexical)
    if _is_link_or_junction(archive_path) or not archive_path.is_file():
        raise BackupError("archive must be an existing regular file")
    archive_size = archive_path.stat().st_size
    if archive_size > MAX_ARCHIVE_BYTES:
        raise BackupError("archive exceeds the maximum size")
    try:
        archive_context = zipfile.ZipFile(archive_path, mode="r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise BackupError("invalid or unreadable ZIP archive") from exc
    with archive_context as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(names) != len(set(names)):
            raise BackupError("duplicate archive member names are rejected")
        payload_name_keys: set[str] = set()
        if "manifest.json" not in names:
            raise BackupError("manifest.json is required")
        payload_infos: dict[str, zipfile.ZipInfo] = {}
        total_uncompressed = 0
        for info in infos:
            if info.flag_bits & 0x1:
                raise BackupError("encrypted ZIP entries are not supported")
            if info.filename == "manifest.json":
                if info.is_dir():
                    raise BackupError("manifest.json must be a regular file")
                if info.file_size > MAX_MANIFEST_BYTES or info.compress_type != zipfile.ZIP_STORED:
                    raise BackupError("manifest size or compression is not accepted")
                continue
            relative = _validate_relative_member(info.filename)
            key = relative.casefold()
            if key in payload_name_keys:
                raise BackupError("case-insensitive path collisions are rejected for Windows restore")
            payload_name_keys.add(key)
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode) or info.is_dir():
                raise BackupError("directory entries and symlinks are not accepted; directory layout is derived")
            if info.compress_type != zipfile.ZIP_STORED:
                raise BackupError("compressed members are rejected to bound restore resource use")
            if info.file_size > MAX_FILE_BYTES:
                raise BackupError("archive member exceeds the per-file size limit")
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_ARCHIVE_BYTES:
                raise BackupError("archive exceeds the total uncompressed size limit")
            payload_infos[relative] = info
        try:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, zipfile.BadZipFile, RuntimeError) as exc:
            raise BackupError("manifest.json is invalid") from exc
        if not isinstance(manifest, dict) or manifest.get("schema_version") != SCHEMA_VERSION:
            raise BackupError("unsupported backup manifest schema")
        if set(manifest) != {"schema_version", "backup_id", "created_at_utc", "source_scope", "encrypted", "entries"}:
            raise BackupError("manifest fields do not match the versioned contract")
        created_at = manifest.get("created_at_utc")
        if not isinstance(created_at, str):
            raise BackupError("manifest created_at_utc must be an ISO-8601 timestamp")
        try:
            parsed_created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise BackupError("manifest created_at_utc must be an ISO-8601 timestamp") from exc
        if parsed_created_at.tzinfo is None:
            raise BackupError("manifest created_at_utc must include a timezone")
        try:
            backup_id = _validate_backup_id(manifest["backup_id"])
            entries = manifest["entries"]
        except (KeyError, TypeError) as exc:
            raise BackupError("manifest is missing required fields") from exc
        if manifest.get("source_scope") != "explicit_private_directory" or manifest.get("encrypted") is not False:
            raise BackupError("manifest source scope or encryption declaration is invalid")
        if not isinstance(entries, list) or not entries:
            raise BackupError("manifest entries must be a non-empty list")
        expected: dict[str, dict[str, Any]] = {}
        for entry in entries:
            if not isinstance(entry, dict):
                raise BackupError("manifest entry must be an object")
            if set(entry) != {"path", "size_bytes", "sha256"}:
                raise BackupError("manifest entry fields do not match the versioned contract")
            relative = _validate_relative_member(f"payload/{entry.get('path', '')}")
            if relative in expected:
                raise BackupError("duplicate manifest paths are rejected")
            size = entry.get("size_bytes")
            digest = entry.get("sha256")
            if not isinstance(size, int) or isinstance(size, bool) or size < 0 or size > MAX_FILE_BYTES:
                raise BackupError(f"invalid size for manifest path {relative!r}")
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise BackupError(f"invalid SHA-256 for manifest path {relative!r}")
            expected[relative] = entry
        if len({path.casefold() for path in expected}) != len(expected):
            raise BackupError("case-insensitive manifest path collisions are rejected")
        for relative in expected:
            parents = PurePosixPath(relative).parents
            if any(parent.as_posix() in expected for parent in parents if parent.as_posix() != "."):
                raise BackupError("manifest contains a file/directory path collision")
        if set(expected) != set(payload_infos):
            raise BackupError("archive members do not match manifest entries")

        verified: list[tuple[zipfile.ZipInfo, str]] = []
        for relative in sorted(expected):
            info = payload_infos[relative]
            entry = expected[relative]
            try:
                with archive.open(info, mode="r") as stream:
                    digest, size = _sha256_chunks(stream)
            except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
                raise BackupError(f"archive payload is unreadable: {relative}") from exc
            if size != entry["size_bytes"] or digest != entry["sha256"]:
                raise BackupError(f"content integrity check failed: {relative}")
            verified.append((info, relative))
        total = sum(entry["size_bytes"] for entry in expected.values())
        if total != total_uncompressed:
            raise BackupError("manifest total does not match archive member sizes")
        return manifest, verified, BackupSummary(backup_id, len(verified), total, _hash_file(archive_path)[0])


def verify_backup(archive_path: Path) -> BackupSummary:
    _, _, summary = inspect_backup(archive_path)
    return summary


def restore_backup(archive_path: Path, destination: Path) -> BackupSummary:
    manifest, verified, summary = inspect_backup(archive_path)
    destination_lexical = _lexical_absolute(destination)
    _require_no_symlink_chain(destination_lexical, Path(destination_lexical.anchor))
    destination_path = _resolved(destination_lexical)
    if destination_path.exists():
        if _is_link_or_junction(destination_lexical) or not destination_path.is_dir():
            raise BackupError("restore destination must be a new or empty directory")
        if any(destination_path.iterdir()):
            raise BackupError("restore destination must be empty; existing files will never be overwritten")
    destination_path.mkdir(parents=True, exist_ok=True)
    archive_path = _resolved(archive_path)
    # A failed partial restore is intentionally preserved; no cleanup removes evidence or user data.
    with zipfile.ZipFile(archive_path, mode="r") as archive:
        for info, relative in verified:
            target = destination_path.joinpath(*PurePosixPath(relative).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            _require_no_symlink_chain(target.parent, destination_path)
            if target.exists() or _is_link_or_junction(target):
                raise BackupError(f"restore would overwrite an existing path: {relative}")
            with archive.open(info, mode="r") as source_stream, target.open("xb") as target_stream:
                digest = hashlib.sha256()
                size = 0
                while chunk := source_stream.read(CHUNK_SIZE):
                    target_stream.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
            entry = next(item for item in manifest["entries"] if item["path"] == relative)
            if size != entry["size_bytes"] or digest.hexdigest() != entry["sha256"]:
                raise BackupError(f"archive changed during restore: {relative}")
    return summary
