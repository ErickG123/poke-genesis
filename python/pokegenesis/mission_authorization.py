"""Atomic, one-shot authorization files for review-gated PG-26 missions."""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "pg26-execution-authorization-v1"
ALLOWED_DECISIONS = frozenset({
    "title_screen_confirmed",
    "tutorial_a_next_confirmed",
    "tutorial_b_back_confirmed",
    "tutorial_start_menu_confirmed",
    "dialogue_continue_arrow_confirmed",
})
_EVIDENCE_REF = re.compile(r"pg26-(?:title|tutorial|dialogue)-before-[0-9a-f]{16}\Z")


class MissionAuthorizationError(ValueError):
    """An authorization is malformed, stale, or already published."""


def build_authorization(*, decision: str, evidence_ref: str) -> dict[str, str]:
    if decision not in ALLOWED_DECISIONS:
        raise MissionAuthorizationError("decision is not allowed for a PG-26 live mission")
    if not isinstance(evidence_ref, str) or not _EVIDENCE_REF.fullmatch(evidence_ref):
        raise MissionAuthorizationError("evidence_ref must identify a PG-26 title/tutorial preflight frame")
    return {
        "schema_version": SCHEMA_VERSION,
        "decision": decision,
        "evidence_ref": evidence_ref,
        "authorized_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def publish_authorization(run_dir: Path, *, decision: str, evidence_ref: str) -> Path:
    """Publish a complete authorization atomically without replacing an existing one.

    The temporary file is created in the destination directory; an atomic hard-link
    makes the fully flushed JSON visible as ``execute.request`` in one operation.
    """
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise MissionAuthorizationError("mission run directory does not exist")
    authorization = build_authorization(decision=decision, evidence_ref=evidence_ref)
    destination = run_dir / "execute.request"
    temporary_path: Path | None = None
    try:
        fd, name = tempfile.mkstemp(prefix=".execute.request-", suffix=".tmp", dir=run_dir)
        temporary_path = Path(name)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(authorization, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary_path, destination)
        except FileExistsError as exc:
            raise MissionAuthorizationError("execute.request already exists; authorization is one-shot") from exc
        return destination
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def validate_authorization(
    value: Mapping[str, Any], *, decision: str, evidence_ref: str,
) -> dict[str, str]:
    if not isinstance(value, Mapping) or set(value) != {
        "schema_version", "decision", "evidence_ref", "authorized_at_utc",
    }:
        raise MissionAuthorizationError("authorization fields do not match the required schema")
    if value.get("schema_version") != SCHEMA_VERSION:
        raise MissionAuthorizationError("unsupported authorization schema")
    if value.get("decision") != decision or value.get("evidence_ref") != evidence_ref:
        raise MissionAuthorizationError("decision or evidence_ref does not match the latest preflight")
    timestamp = value.get("authorized_at_utc")
    if not isinstance(timestamp, str):
        raise MissionAuthorizationError("authorization timestamp is missing")
    try:
        parsed = datetime.fromisoformat(timestamp)
    except ValueError as exc:
        raise MissionAuthorizationError("authorization timestamp is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise MissionAuthorizationError("authorization timestamp must include a timezone")
    return {key: str(value[key]) for key in value}
