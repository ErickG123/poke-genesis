"""Fail-closed, post-episode, read-only oracle adapter.

This module contains contract plumbing only. The repository intentionally ships no
production address profile because the local ROM revision has not been identified.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from .isolation import (
    AccessDenied,
    AccessRole,
    ClosedEpisode,
    Namespace,
    open_namespace,
)

SCHEMA_VERSION = "1.0.0"
MAX_PROFILE_BYTES = 256 * 1024
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_PROFILE_FIELDS = {
    "schema_version", "profile_id", "status", "rom_sha256", "game_code", "revision",
    "memory_domain", "fields", "profile_evidence",
}
_DOMAIN_FIELDS = {"name", "start", "end"}
_MEMORY_FIELDS = {
    "field_id", "address", "width", "endianness", "signed", "minimum", "maximum", "evidence_refs",
}


class OracleUnavailable(RuntimeError):
    """No exact supported profile or trustworthy memory read is available."""


class MemoryReadError(RuntimeError):
    """A memory read failed, exceeded bounds, or was inconsistent."""


class ReadOnlyMemory(Protocol):
    """Minimal evaluator port. Implementations expose no write operation here."""

    def read(self, address: int, length: int) -> bytes:
        """Read exactly `length` bytes from an absolute bus address."""


@dataclass(frozen=True, slots=True)
class RomIdentity:
    sha256: str
    game_code: str
    revision: str
    identity_status: str


@dataclass(frozen=True, slots=True)
class MemoryField:
    field_id: str
    address: int
    width: int
    endianness: str
    signed: bool
    minimum: int
    maximum: int
    evidence_refs: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OracleProfile:
    profile_id: str
    rom_sha256: str
    game_code: str
    revision: str
    memory_domain: str
    domain_start: int
    domain_end: int
    fields: tuple[MemoryField, ...]
    profile_evidence: tuple[str, ...]


def _require_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
        raise OracleUnavailable(f"{label} is invalid")
    return value


def parse_profile(raw: Mapping[str, Any]) -> OracleProfile:
    """Validate a closed exact-revision profile before it can be used."""
    if not isinstance(raw, Mapping) or set(raw) != _PROFILE_FIELDS:
        raise OracleUnavailable("oracle profile fields do not match the closed contract")
    if raw["schema_version"] != SCHEMA_VERSION or raw["status"] != "verified":
        raise OracleUnavailable("oracle profile is not verified for this schema")
    profile_id = _require_id(raw["profile_id"], "profile_id")
    rom_sha256 = raw["rom_sha256"]
    if not isinstance(rom_sha256, str) or not _SHA256.fullmatch(rom_sha256):
        raise OracleUnavailable("profile ROM SHA-256 is invalid")
    game_code = raw["game_code"]
    revision = raw["revision"]
    if not isinstance(game_code, str) or not re.fullmatch(r"[A-Z0-9]{4}", game_code):
        raise OracleUnavailable("profile game code is invalid")
    if not isinstance(revision, str) or not revision.strip() or len(revision) > 100:
        raise OracleUnavailable("profile revision is invalid")
    domain = raw["memory_domain"]
    if not isinstance(domain, Mapping) or set(domain) != _DOMAIN_FIELDS:
        raise OracleUnavailable("profile memory domain is invalid")
    start, end = domain["start"], domain["end"]
    if (isinstance(start, bool) or not isinstance(start, int) or isinstance(end, bool)
            or not isinstance(end, int) or start < 0 or end <= start):
        raise OracleUnavailable("profile memory bounds are invalid")
    if not isinstance(domain["name"], str) or not domain["name"].strip() or len(domain["name"]) > 80:
        raise OracleUnavailable("profile memory domain name is invalid")
    if not isinstance(raw["profile_evidence"], list) or len(raw["profile_evidence"]) < 2:
        raise OracleUnavailable("profile requires at least two validation evidence references")
    profile_evidence = _evidence_refs(raw["profile_evidence"], "profile evidence")
    field_rows = raw["fields"]
    if not isinstance(field_rows, list) or not field_rows or len(field_rows) > 100:
        raise OracleUnavailable("profile requires a bounded non-empty field list")
    fields: list[MemoryField] = []
    field_ids: set[str] = set()
    for row in field_rows:
        if not isinstance(row, Mapping) or set(row) != _MEMORY_FIELDS:
            raise OracleUnavailable("oracle field does not match the closed contract")
        field_id = row["field_id"]
        if not isinstance(field_id, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", field_id):
            raise OracleUnavailable("oracle field ID is invalid")
        if field_id in field_ids:
            raise OracleUnavailable("oracle field IDs must be unique")
        field_ids.add(field_id)
        address, width = row["address"], row["width"]
        if (isinstance(address, bool) or not isinstance(address, int) or address < start
                or isinstance(width, bool) or not isinstance(width, int) or width not in {1, 2, 4}
                or address + width > end):
            raise OracleUnavailable("oracle field is outside the declared memory domain")
        if (not isinstance(row["endianness"], str) or row["endianness"] not in {"little", "big"}
                or not isinstance(row["signed"], bool)):
            raise OracleUnavailable("oracle field encoding is invalid")
        minimum, maximum = row["minimum"], row["maximum"]
        if (isinstance(minimum, bool) or not isinstance(minimum, int) or isinstance(maximum, bool)
                or not isinstance(maximum, int) or minimum > maximum):
            raise OracleUnavailable("oracle field value range is invalid")
        bound_min = -(1 << (8 * width - 1)) if row["signed"] else 0
        bound_max = (1 << (8 * width - (1 if row["signed"] else 0))) - 1
        if minimum < bound_min or maximum > bound_max:
            raise OracleUnavailable("oracle field range exceeds its encoded width")
        refs = _evidence_refs(row["evidence_refs"], "field evidence")
        fields.append(MemoryField(field_id, address, width, row["endianness"], row["signed"],
                                  minimum, maximum, refs))
    return OracleProfile(profile_id, rom_sha256, game_code, revision, domain["name"], start, end,
                         tuple(fields), profile_evidence)


def _evidence_refs(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) < 2 or any(
        not isinstance(item, str) or not item.strip() or len(item) > 500 for item in value
    ):
        raise OracleUnavailable(f"{label} must contain at least two non-empty references")
    return tuple(value)


def load_profiles(path: str | Path | None = None) -> tuple[OracleProfile, ...]:
    """Load source-controlled profiles; no private oracle store is inspected."""
    if path is None:
        path = Path(__file__).resolve().parents[2] / "configs" / "oracle-profiles" / "index.json"
    file_path = Path(path)
    raw_bytes = file_path.read_bytes()
    if len(raw_bytes) > MAX_PROFILE_BYTES:
        raise OracleUnavailable("oracle profile index exceeds size limit")
    try:
        document = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise OracleUnavailable("oracle profile index is invalid JSON") from error
    if (not isinstance(document, dict) or set(document) != {"schema_version", "profiles", "default_policy", "reason"}
            or document["schema_version"] != SCHEMA_VERSION or document["default_policy"] != "deny"
            or not isinstance(document["reason"], str) or len(document["reason"]) > 500):
        raise OracleUnavailable("oracle profile index does not match the closed contract")
    profiles = document["profiles"]
    if not isinstance(profiles, list) or len(profiles) > 100:
        raise OracleUnavailable("oracle profile index must be a bounded array")
    parsed = tuple(parse_profile(item) for item in profiles)
    if len({item.profile_id for item in parsed}) != len(parsed) or len({item.rom_sha256 for item in parsed}) != len(parsed):
        raise OracleUnavailable("oracle profile IDs and exact ROM hashes must be unique")
    return parsed


def resolve_profile(identity: RomIdentity, profiles: Sequence[OracleProfile] | None = None) -> OracleProfile | None:
    """Return only an exact, positively identified ROM profile; unknown fails closed."""
    if (not isinstance(identity, RomIdentity) or identity.identity_status != "known"
            or not isinstance(identity.sha256, str) or not _SHA256.fullmatch(identity.sha256)
            or not isinstance(identity.game_code, str) or not re.fullmatch(r"[A-Z0-9]{4}", identity.game_code)
            or not isinstance(identity.revision, str) or not identity.revision.strip()):
        return None
    candidates = load_profiles() if profiles is None else tuple(profiles)
    matches = [profile for profile in candidates if profile.rom_sha256 == identity.sha256]
    if len(matches) != 1:
        return None
    profile = matches[0]
    if (profile.game_code, profile.revision) != (identity.game_code, identity.revision):
        return None
    return profile


class OracleAdapter:
    """Read-only, evaluator-only capture; no gameplay or agent-facing methods."""

    def __init__(self, identity: RomIdentity, closed_episode: ClosedEpisode,
                 profiles: Sequence[OracleProfile] | None = None) -> None:
        if not isinstance(closed_episode, ClosedEpisode):
            raise AccessDenied("oracle capture requires a host-verified closed episode")
        closed_episode.verify()
        profile = resolve_profile(identity, profiles)
        if profile is None:
            raise OracleUnavailable("no verified oracle profile matches this exact ROM identity")
        self._identity = identity
        self._episode = closed_episode
        self._profile = profile

    @property
    def profile_id(self) -> str:
        return self._profile.profile_id

    def capture(self, memory: ReadOnlyMemory) -> dict[str, Any]:
        """Double-read all configured values and return one atomic privileged record."""
        self._episode.verify()
        values: dict[str, int] = {}
        for field in self._profile.fields:
            if field.address < self._profile.domain_start or field.address + field.width > self._profile.domain_end:
                raise MemoryReadError("profile field escaped its declared memory bounds")
            first = _read_exact(memory, field.address, field.width)
            second = _read_exact(memory, field.address, field.width)
            if first != second:
                raise MemoryReadError("oracle field changed during the consistency window")
            value = int.from_bytes(first, field.endianness, signed=field.signed)
            if not field.minimum <= value <= field.maximum:
                raise MemoryReadError("oracle field value is outside its validated range")
            values[field.field_id] = value
        self._episode.verify()
        return {
            "schema_version": SCHEMA_VERSION,
            "capture_id": f"oracle-capture-{uuid.uuid4().hex}",
            "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "run_id": self._episode.run_id,
            "episode_id": self._episode.episode_id,
            "profile_id": self._profile.profile_id,
            "rom_sha256": self._identity.sha256,
            "access_mode": "ORACLE_ANALYSIS",
            "namespace": Namespace.ORACLE_EVAL.value,
            "provenance": "privileged_oracle",
            "consistency_policy": "double_read_equal",
            "fields": values,
            "evidence_refs": {
                "profile": list(self._profile.profile_evidence),
                "fields": {field.field_id: list(field.evidence_refs) for field in self._profile.fields},
            },
        }


def _read_exact(memory: ReadOnlyMemory, address: int, length: int) -> bytes:
    try:
        result = memory.read(address, length)
    except Exception as error:  # backend details may contain private process/path data
        raise MemoryReadError("oracle memory read failed") from error
    if not isinstance(result, bytes) or len(result) != length:
        raise MemoryReadError("oracle memory read returned an invalid byte range")
    return result


def persist_capture(capture: Mapping[str, Any], *, private_root: str | Path,
                    closed_episode: ClosedEpisode) -> dict[str, Any]:
    """Append one privileged capture only to oracle_eval after episode verification."""
    if not isinstance(closed_episode, ClosedEpisode):
        raise AccessDenied("oracle persistence requires a host-verified closed episode")
    closed_episode.verify()
    required_capture_fields = {
        "schema_version", "capture_id", "created_at_utc", "run_id", "episode_id", "profile_id",
        "rom_sha256", "access_mode", "namespace", "provenance", "consistency_policy", "fields", "evidence_refs",
    }
    if not isinstance(capture, Mapping):
        raise AccessDenied("oracle capture does not match the closed evaluator episode")
    field_values = capture.get("fields")
    evidence = capture.get("evidence_refs")
    valid_evidence = (
        isinstance(evidence, Mapping) and set(evidence) == {"profile", "fields"}
        and isinstance(evidence.get("profile"), list) and len(evidence["profile"]) >= 2
        and all(isinstance(ref, str) and ref.strip() for ref in evidence["profile"])
        and isinstance(evidence.get("fields"), Mapping) and isinstance(field_values, Mapping)
        and set(evidence["fields"]) == set(field_values)
        and all(isinstance(refs, list) and len(refs) >= 2
                and all(isinstance(ref, str) and ref.strip() for ref in refs)
                for refs in evidence["fields"].values())
    )
    if (not isinstance(capture, Mapping) or set(capture) != required_capture_fields
            or capture.get("schema_version") != SCHEMA_VERSION
            or capture.get("access_mode") != "ORACLE_ANALYSIS"
            or capture.get("consistency_policy") != "double_read_equal"
            or not isinstance(field_values, Mapping) or not field_values or not valid_evidence
            or any(not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key)
                   or isinstance(value, bool) or not isinstance(value, int)
                   for key, value in field_values.items())
            or capture.get("namespace") != Namespace.ORACLE_EVAL.value
            or capture.get("provenance") != "privileged_oracle"
            or capture.get("run_id") != closed_episode.run_id
            or capture.get("episode_id") != closed_episode.episode_id):
        raise AccessDenied("oracle capture does not match the closed evaluator episode")
    encoded = json.dumps(capture, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    if len(encoded) > 64 * 1024:
        raise OracleUnavailable("oracle capture exceeds the bounded record size")
    record = {
        "schema_version": SCHEMA_VERSION,
        "record_type": "knowledge",
        "record_id": _require_id(capture.get("capture_id"), "capture_id"),
        "version": 1,
        "created_at_utc": capture["created_at_utc"],
        "source": "pg08_oracle_adapter",
        "run_id": closed_episode.run_id,
        "parent_id": closed_episode.episode_id,
        "provenance": {"kind": "privileged_oracle", "namespace": Namespace.ORACLE_EVAL.value,
                       "profile_id": capture["profile_id"], "rom_sha256": capture["rom_sha256"]},
        "payload": {
            "namespace": Namespace.ORACLE_EVAL.value,
            "statement": "Privileged evaluator capture stored after a verified closed episode.",
            "status": "VERIFIED",
            "evidence_refs": [*capture["evidence_refs"]["profile"],
                              *(ref for refs in capture["evidence_refs"]["fields"].values() for ref in refs)],
            "oracle_capture": dict(capture),
        },
    }
    with open_namespace(private_root, AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "read",
                        closed_episode=closed_episode) as oracle_read:
        has_run = oracle_read.get_record(closed_episode.run_id) is not None
        has_episode = oracle_read.get_record(closed_episode.episode_id) is not None
    with open_namespace(private_root, AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "write",
                        closed_episode=closed_episode) as oracle:
        timestamp = capture["created_at_utc"]
        if not has_run:
            oracle.store_record({
            "record_type": "run", "record_id": closed_episode.run_id, "version": 1,
            "schema_version": SCHEMA_VERSION, "created_at_utc": timestamp,
            "source": "pg08_oracle_adapter", "provenance": {"kind": "verified_closed_episode"},
            "payload": {"kind": "oracle_evaluation", "status": "COMPLETED", "mode": "ORACLE_ANALYSIS"},
            })
        if not has_episode:
            oracle.store_record({
            "record_type": "episode", "record_id": closed_episode.episode_id, "version": 1,
            "schema_version": SCHEMA_VERSION, "created_at_utc": timestamp,
            "source": "pg08_oracle_adapter", "run_id": closed_episode.run_id,
            "provenance": {"kind": "verified_closed_episode"},
            "payload": {"reset_origin": "unknown", "reason": "closed_episode_verified"},
            })
        result = oracle.store_record(record)
    return {"accepted": True, "namespace": Namespace.ORACLE_EVAL.value,
            "record_id": result.get("record_id", record["record_id"]),
            "record_sha256": hashlib.sha256(encoded).hexdigest()}
