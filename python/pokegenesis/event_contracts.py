"""Versioned EventEnvelope and scientific record contracts (stdlib only)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any

SCHEMA_VERSION = "1.0.0"
EVENT_FIELDS = {
    "event_id", "sequence", "event_type", "schema_version", "timestamp_utc", "monotonic_ns",
    "run_id", "episode_id", "step_id", "frame_id", "branch_id", "correlation_id", "source",
    "severity", "provenance", "payload",
}
RECORD_FIELDS = {
    "record_type", "record_id", "version", "schema_version", "created_at_utc", "source", "run_id",
    "parent_id", "provenance", "payload",
}
RECORD_TYPES = {
    "run", "episode", "step", "frame", "observation", "hypothesis", "experiment",
    "artifact", "knowledge", "model",
}
SEVERITIES = {"debug", "info", "warning", "error", "critical"}
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class ContractError(ValueError):
    """A value does not satisfy its versioned contract."""


def _require_id(value: Any, field: str) -> None:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ContractError(f"{field} must be a non-empty opaque ID (1-200 safe characters)")


def _require_utc(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ContractError(f"{field} must be an ISO-8601 UTC timestamp ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise ContractError(f"{field} must be an ISO-8601 UTC timestamp") from error
    if parsed.utcoffset() is None:
        raise ContractError(f"{field} must be timezone-aware UTC")


def validate_event(envelope: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(envelope, Mapping):
        raise ContractError("event envelope must be an object")
    unknown = set(envelope) - EVENT_FIELDS
    if unknown:
        raise ContractError(f"event envelope has unsupported fields: {', '.join(sorted(unknown))}")
    result = dict(envelope)
    for field in ("event_id", "event_type", "source"):
        _require_id(result.get(field), field)
    if result.get("schema_version") != SCHEMA_VERSION:
        raise ContractError(f"schema_version must be {SCHEMA_VERSION}")
    _require_utc(result.get("timestamp_utc"), "timestamp_utc")
    monotonic = result.get("monotonic_ns")
    if monotonic is not None and (isinstance(monotonic, bool) or not isinstance(monotonic, int) or monotonic < 0):
        raise ContractError("monotonic_ns must be a non-negative integer or null")
    if "sequence" in result and (isinstance(result["sequence"], bool) or not isinstance(result["sequence"], int) or result["sequence"] < 1):
        raise ContractError("sequence is store-assigned and, if supplied, must be a positive integer")
    for field in ("run_id", "episode_id", "step_id", "frame_id", "branch_id", "correlation_id"):
        value = result.get(field)
        if value is not None:
            _require_id(value, field)
    severity = result.get("severity", "info")
    if severity not in SEVERITIES:
        raise ContractError("severity is unsupported")
    if not isinstance(result.get("provenance"), dict):
        raise ContractError("provenance must be an object")
    if not isinstance(result.get("payload"), dict):
        raise ContractError("payload must be an object")
    result["severity"] = severity
    for field in ("monotonic_ns", "run_id", "episode_id", "step_id", "frame_id", "branch_id", "correlation_id"):
        result.setdefault(field, None)
    result.pop("sequence", None)
    return result


def validate_record(record: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise ContractError("scientific record must be an object")
    result = dict(record)
    unknown = set(result) - RECORD_FIELDS
    if unknown:
        raise ContractError(f"scientific record has unsupported fields: {', '.join(sorted(unknown))}")
    record_type = result.get("record_type")
    if record_type not in RECORD_TYPES:
        raise ContractError("record_type is unsupported")
    _require_id(result.get("record_id"), "record_id")
    if result.get("schema_version") != SCHEMA_VERSION:
        raise ContractError(f"schema_version must be {SCHEMA_VERSION}")
    version = result.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ContractError("version must be a positive integer")
    _require_utc(result.get("created_at_utc"), "created_at_utc")
    _require_id(result.get("source"), "source")
    for field in ("run_id", "parent_id"):
        value = result.get(field)
        if value is not None:
            _require_id(value, field)
    if not isinstance(result.get("provenance"), dict) or not isinstance(result.get("payload"), dict):
        raise ContractError("provenance and payload must be objects")
    result.setdefault("run_id", None)
    result.setdefault("parent_id", None)
    payload = result["payload"]
    required_by_type = {
        "run": ("kind", "status", "mode"),
        "episode": ("reset_origin", "reason"),
        "step": ("step_index", "action_id", "button_mask", "hold_frames"),
        "frame": ("emulator_frame", "sha256", "shape", "pixel_format", "capture_policy", "dropped", "blob_ref"),
        "observation": ("observation_type", "source", "confidence", "evidence_refs"),
        "hypothesis": ("statement", "status", "provenance", "evidence_refs"),
        "experiment": ("protocol_hash", "budget", "stopping_rule", "result", "deviations"),
        "artifact": ("kind", "sha256", "size_bytes", "retention_class", "access_namespace"),
        "knowledge": ("namespace", "statement", "status", "evidence_refs"),
        "model": ("algorithm", "version", "training_run_ids", "checkpoint_hashes", "limits"),
    }
    missing = [field for field in required_by_type[record_type] if field not in payload]
    if missing:
        raise ContractError(f"{record_type} payload missing required fields: {', '.join(missing)}")
    if record_type == "run" and result.get("run_id") not in (None, result["record_id"]):
        raise ContractError("run record_id must equal run_id")
    if record_type != "run" and record_type in {"episode", "step", "frame", "observation", "artifact"} and not result.get("run_id"):
        raise ContractError(f"{record_type} requires run_id")
    if record_type == "step" and not result.get("parent_id"):
        raise ContractError("step requires parent_id (episode_id)")
    return result
