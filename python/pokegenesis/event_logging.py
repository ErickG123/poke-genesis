"""JSON structured logs with a stable context envelope and path redaction."""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from .event_contracts import SCHEMA_VERSION

_CONTEXT_FIELDS = (
    "run_id", "episode_id", "step_id", "frame_id", "branch_id", "correlation_id",
)


def _scrub(value: Any, key: str = "") -> Any:
    if any(part in key.casefold() for part in ("path", "rom_sha", "rom_id", "snapshot", "savestate", "pixels", "blob_ref")):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(name): _scrub(item, str(name)) for name, item in value.items()
                if not any(part in str(name).casefold() for part in ("path", "rom_sha", "rom_id", "snapshot", "savestate", "pixels", "blob_ref"))}
    if isinstance(value, list):
        return [_scrub(item) for item in value]
    if isinstance(value, str) and re.search(r"(?i)(?:[a-z]:[\\/]|\\\\[^\\]+\\)", value):
        return "[REDACTED_PATH]"
    return value


class JsonLogFormatter(logging.Formatter):
    """Format one parseable JSON object per Python log record."""

    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        entry = {
            "event_id": "event-log-" + uuid.uuid4().hex,
            "event_type": "application_log",
            "schema_version": SCHEMA_VERSION,
            "timestamp_utc": datetime.fromtimestamp(record.created, timezone.utc).isoformat().replace("+00:00", "Z"),
            "monotonic_ns": None,
            "severity": record.levelname.casefold(),
            "source": getattr(record, "source", record.name),
            "provenance": {"kind": "application_log", "logger": record.name},
            "payload": {"message": message},
        }
        for name in _CONTEXT_FIELDS:
            entry[name] = getattr(record, name, None)
        if record.exc_info:
            error = record.exc_info[1]
            entry["payload"]["error"] = {"type": type(error).__name__, "message": str(error)}
        return json.dumps(_scrub(entry), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def configure_json_logging(*, level: int = logging.INFO, logger_name: str = "pokegenesis") -> logging.Logger:
    logger = logging.getLogger(logger_name)
    logger.setLevel(level)
    logger.propagate = False
    if not any(isinstance(handler.formatter, JsonLogFormatter) for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
    return logger
