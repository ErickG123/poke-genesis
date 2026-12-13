"""Append-only local event journal, versioned records, and evidence blobs."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import threading
import uuid
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Self

from .event_contracts import (
    SCHEMA_VERSION,
    ContractError,
    validate_event,
    validate_record,
)

ZERO_HASH = "0" * 64
DEFAULT_MIN_FREE_BYTES = 64 * 1024 * 1024
DEFAULT_MAX_BLOB_BYTES = 64 * 1024 * 1024
EVENT_COLUMNS = (
    "event_id", "sequence", "event_type", "schema_version", "timestamp_utc", "monotonic_ns",
    "run_id", "episode_id", "step_id", "frame_id", "branch_id", "correlation_id", "source",
    "severity", "provenance_json", "payload_json", "payload_sha256", "previous_hash", "event_sha256",
)
_PRIVATE_KEYS = ("path", "directory", "_dir", "rom_sha", "rom_id", "snapshot", "savestate", "pixels", "blob_ref")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class EventStoreError(RuntimeError):
    """Base error for event store failures."""


class IdempotencyConflict(EventStoreError):
    """A stable ID was reused for content different from its original row."""


class StorageBudgetExceeded(EventStoreError):
    """A write was rejected before it could exceed the configured free-space budget."""


class BlobIntegrityError(EventStoreError):
    """A content-addressed blob is missing or does not match its recorded hash."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _hash_json(value: Any) -> str:
    return sha256_bytes(canonical_json(value).encode("utf-8"))


def _to_utc_z(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("source timestamp has no timezone")
    return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def redact_private(value: Any, *, key: str = "") -> Any:
    """Return a public export value with private path/ROM/blob fields removed."""
    if any(part in key.casefold() for part in _PRIVATE_KEYS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): redact_private(v, key=str(k)) for k, v in value.items()
                if not any(part in str(k).casefold() for part in _PRIVATE_KEYS)}
    if isinstance(value, list):
        return [redact_private(item) for item in value]
    if isinstance(value, str) and re.search(r"(?i)(?:[a-z]:[\\/]|\\\\[^\\]+\\|/(?:users|home)/)", value):
        return "[REDACTED_PATH]"
    return value


class EventStore:
    """One-connection, serialized SQLite writer with a local SHA-256 blob tree."""

    DATABASE_NAME = "events.sqlite3"
    STORE_SCHEMA_VERSION = 2

    def __init__(
        self,
        root: str | Path,
        *,
        minimum_free_bytes: int = DEFAULT_MIN_FREE_BYTES,
        maximum_blob_bytes: int = DEFAULT_MAX_BLOB_BYTES,
        free_space_provider: Callable[[Path], Any] | None = None,
        busy_timeout_seconds: float = 5.0,
    ) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.database_path = self.root / self.DATABASE_NAME
        self.blob_root = self.root / "blobs" / "sha256"
        self.blob_root.mkdir(parents=True, exist_ok=True)
        if minimum_free_bytes < 0 or maximum_blob_bytes <= 0:
            raise ValueError("storage budgets must be non-negative and blob cap positive")
        self.minimum_free_bytes = minimum_free_bytes
        self.maximum_blob_bytes = maximum_blob_bytes
        self.free_space_provider = free_space_provider or shutil.disk_usage
        self._lock = threading.RLock()
        self._closed = False
        self._connection = sqlite3.connect(
            self.database_path, timeout=busy_timeout_seconds, isolation_level=None, check_same_thread=False
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys=ON")
        journal_mode = self._connection.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
        if str(journal_mode).casefold() != "delete":
            self._connection.close()
            raise EventStoreError(f"expected rollback journal DELETE, got {journal_mode!r}")
        self._connection.execute("PRAGMA synchronous=EXTRA")
        self._connection.execute(f"PRAGMA busy_timeout={int(busy_timeout_seconds * 1000)}")
        self._migrate()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._connection.close()
                self._closed = True

    def _ensure_open(self) -> None:
        if self._closed:
            raise EventStoreError("event store is closed")

    def _migrate(self) -> None:
        version = int(self._connection.execute("PRAGMA user_version").fetchone()[0])
        if version > self.STORE_SCHEMA_VERSION:
            raise EventStoreError(f"database schema {version} is newer than supported {self.STORE_SCHEMA_VERSION}")
        migration_root = Path(__file__).resolve().parents[2] / "packages" / "contracts" / "migrations"
        migrations = {1: "001_initial.sql", 2: "002_knowledge_graph.sql"}
        try:
            while version < self.STORE_SCHEMA_VERSION:
                target_version = version + 1
                if target_version not in migrations:
                    raise EventStoreError(f"no migration path from database schema {version}")
                sql = (migration_root / migrations[target_version]).read_text(encoding="utf-8")
                self._connection.executescript(
                    "BEGIN IMMEDIATE;\n" + sql
                    + f"\nPRAGMA user_version={target_version};\nCOMMIT;"
                )
                version = target_version
        except sqlite3.DatabaseError:
            if self._connection.in_transaction:
                self._connection.rollback()
            raise

    def _check_free_space(self, required_bytes: int = 0) -> None:
        usage = self.free_space_provider(self.root)
        available = int(usage.free)
        needed = self.minimum_free_bytes + max(0, required_bytes)
        if available < needed:
            raise StorageBudgetExceeded(
                f"write refused: free bytes {available} below configured reserve {needed}"
            )

    def _transaction(self, cursor: sqlite3.Cursor):
        class Transaction:
            def __enter__(inner_self):
                self._ensure_open()
                self._lock.acquire()
                try:
                    self._connection.execute("BEGIN IMMEDIATE")
                except BaseException:
                    self._lock.release()
                    raise
                return cursor

            def __exit__(inner_self, error_type, error, traceback):
                try:
                    if error_type is None:
                        self._connection.commit()
                    else:
                        self._connection.rollback()
                finally:
                    self._lock.release()
                return False
        return Transaction()

    def store_record(self, record: Mapping[str, Any]) -> dict[str, Any]:
        return self._store_record(record)

    def store_knowledge_record(
        self, record: Mapping[str, Any], *, entity_type: str, variant_id: str,
        context_id: str, edges: Iterable[Mapping[str, Any]] = (),
    ) -> dict[str, Any]:
        """Atomically append a knowledge record and its normalized node/edge indexes."""
        if entity_type not in {
            "observation", "claim", "hypothesis", "evidence_link", "experiment",
            "rule_revision", "prediction", "contradiction", "skill", "concept", "belief",
        }:
            raise ContractError("unsupported knowledge entity type")
        for field_name, value in (("variant_id", variant_id), ("context_id", context_id)):
            if not isinstance(value, str) or not _ID.fullmatch(value):
                raise ContractError(f"{field_name} must be an opaque ID")
        return self._store_record(record, knowledge_index={
            "entity_type": entity_type, "variant_id": variant_id,
            "context_id": context_id, "edges": list(edges),
        })

    def _store_record(self, record: Mapping[str, Any], *,
                      knowledge_index: Mapping[str, Any] | None = None) -> dict[str, Any]:
        normalized = validate_record(record)
        if knowledge_index is not None and normalized["record_type"] != "knowledge":
            raise ContractError("normalized knowledge entities must use record_type=knowledge")
        self._check_free_space(16_384)
        with self._transaction(self._connection.cursor()) as cursor:
            result = self._insert_record(cursor, normalized)
            if knowledge_index is not None:
                self._index_knowledge_record(cursor, normalized, knowledge_index,
                                             append_edges=not result["idempotent"])
            parent_event = {
                "event_id": "event-record-" + sha256_bytes(
                    f"{normalized['record_type']}:{normalized['record_id']}:{normalized['version']}".encode()
                )[:48],
                "event_type": "record_version_created", "schema_version": SCHEMA_VERSION,
                "timestamp_utc": normalized["created_at_utc"], "monotonic_ns": None,
                "run_id": normalized.get("record_id") if normalized["record_type"] == "run" else normalized.get("run_id"),
                "episode_id": normalized.get("record_id") if normalized["record_type"] == "episode" else None,
                "step_id": normalized.get("record_id") if normalized["record_type"] == "step" else None,
                "frame_id": normalized.get("record_id") if normalized["record_type"] == "frame" else None,
                "correlation_id": normalized["record_id"], "source": normalized["source"],
                "severity": "info", "provenance": normalized["provenance"],
                "payload": {"record_id": normalized["record_id"], "record_type": normalized["record_type"],
                            "version": normalized["version"], "record_sha256": _hash_json(normalized)},
            }
            event_result = self._insert_event(cursor, validate_event(parent_event))
            result["event_sequence"] = event_result["sequence"]
            return result

    def _index_knowledge_record(self, cursor: sqlite3.Cursor, record: Mapping[str, Any],
                                metadata: Mapping[str, Any], *, append_edges: bool) -> None:
        record_id = record["record_id"]
        entity_type = metadata["entity_type"]
        variant_id = metadata["variant_id"]
        context_id = metadata["context_id"]
        payload = record["payload"]
        if (payload.get("entity_type") != entity_type or payload.get("variant_id") != variant_id
                or payload.get("context_id") != context_id
                or payload.get("namespace") != "agent_knowledge"):
            raise ContractError("knowledge record payload disagrees with its normalized index")
        node = cursor.execute("SELECT entity_type,variant_id,context_id FROM knowledge_nodes WHERE node_id=?",
                              (record_id,)).fetchone()
        if node is None:
            if record["version"] != 1:
                raise ContractError("first indexed knowledge node version must be 1")
            cursor.execute(
                "INSERT INTO knowledge_nodes(node_id,entity_type,variant_id,context_id,created_at_utc) "
                "VALUES(?,?,?,?,?)", (record_id, entity_type, variant_id, context_id,
                                       record["created_at_utc"]),
            )
        elif (node["entity_type"], node["variant_id"], node["context_id"]) != (
                entity_type, variant_id, context_id):
            raise ContractError("knowledge node type, variant and context are immutable")
        if self._connection.execute(
                "SELECT 1 FROM record_versions WHERE record_id=? AND version=?",
                (record_id, record["version"])).fetchone() is None:
            raise ContractError("knowledge node version is missing from the record journal")
        edges = metadata["edges"] if append_edges else ()
        for ordinal, edge in enumerate(edges):
            if not isinstance(edge, Mapping):
                raise ContractError("knowledge edge must be an object")
            required = {"source_id", "source_version", "target_ref", "relation"}
            if not required.issubset(edge) or set(edge) - required - {"context_id"}:
                raise ContractError("knowledge edge fields do not match the closed contract")
            source_id = edge["source_id"]
            source_version = edge["source_version"]
            target_ref = edge["target_ref"]
            relation = edge["relation"]
            for field_name, value in (("source_id", source_id), ("target_ref", target_ref)):
                if not isinstance(value, str) or not _ID.fullmatch(value):
                    raise ContractError(f"knowledge edge {field_name} must be an opaque ID")
            if isinstance(source_version, bool) or not isinstance(source_version, int) or source_version < 1:
                raise ContractError("knowledge edge source_version must be positive")
            if relation not in {"supports", "refutes", "inconclusive", "relates_to", "contradicts",
                                "revises", "derived_from", "predicts", "observed_in", "alias_of",
                                "split_from", "merged_from"}:
                raise ContractError("knowledge edge relation is not allowlisted")
            context = edge.get("context_id", context_id)
            if not isinstance(context, str) or not _ID.fullmatch(context):
                raise ContractError("knowledge edge context_id must be an opaque ID")
            target_node = cursor.execute("SELECT node_id FROM knowledge_nodes WHERE node_id=?",
                                         (target_ref,)).fetchone()
            edge_id = f"edge-{record_id}-v{record['version']}-{ordinal}"
            cursor.execute(
                "INSERT INTO knowledge_edges(edge_id,link_record_id,link_version,ordinal,source_id,"
                "source_version,target_ref,target_node_id,relation,context_id,created_at_utc) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (edge_id, record_id, record["version"], ordinal, source_id, source_version,
                 target_ref, target_node["node_id"] if target_node else None, relation, context,
                 record["created_at_utc"]),
            )

    def _insert_record(self, cursor: sqlite3.Cursor, record: dict[str, Any]) -> dict[str, Any]:
        record_id = record["record_id"]
        record_type = record["record_type"]
        identity = cursor.execute("SELECT record_type FROM record_ids WHERE record_id=?", (record_id,)).fetchone()
        if identity is not None and identity["record_type"] != record_type:
            raise IdempotencyConflict(f"record_id {record_id!r} already belongs to {identity['record_type']!r}")
        run_id = record.get("run_id")
        parent_id = record.get("parent_id")
        if record_type == "run":
            if run_id is not None or parent_id is not None:
                raise ContractError("run records cannot refer to a parent run")
        else:
            if run_id:
                self._require_record_type(cursor, run_id, "run")
            if record_type == "episode" and not run_id:
                raise ContractError("episode must reference a run")
            if record_type == "step":
                if not parent_id:
                    raise ContractError("step must reference an episode")
                self._require_record_type(cursor, parent_id, "episode")
                parent = self._latest_record_cursor(cursor, parent_id)
                if parent.get("run_id") != run_id:
                    raise ContractError("step run_id does not match its episode")
        if identity is None:
            cursor.execute(
                "INSERT INTO record_ids(record_id,record_type,created_at_utc) VALUES(?,?,?)",
                (record_id, record_type, record["created_at_utc"]),
            )
        payload_json = canonical_json(record["payload"])
        provenance_json = canonical_json(record["provenance"])
        payload_hash = sha256_bytes(payload_json.encode("utf-8"))
        record_hash = _hash_json(record)
        existing = cursor.execute(
            "SELECT record_sha256 FROM record_versions WHERE record_id=? AND version=?",
            (record_id, record["version"]),
        ).fetchone()
        if existing is not None:
            if existing["record_sha256"] != record_hash:
                raise IdempotencyConflict(f"record {record_id!r} version {record['version']} has different content")
            return {"record_id": record_id, "record_type": record_type, "version": record["version"], "idempotent": True}
        last = cursor.execute(
            "SELECT COALESCE(MAX(version),0) FROM record_versions WHERE record_id=?", (record_id,)
        ).fetchone()[0]
        if record["version"] != last + 1:
            raise EventStoreError(f"record version must be next append-only version {last + 1}")
        cursor.execute(
            "INSERT INTO record_versions(record_id,version,schema_version,created_at_utc,source,run_id,parent_id,"
            "provenance_json,payload_json,payload_sha256,record_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (record_id, record["version"], record["schema_version"], record["created_at_utc"], record["source"],
             run_id, parent_id, provenance_json, payload_json, payload_hash, record_hash),
        )
        return {"record_id": record_id, "record_type": record_type, "version": record["version"], "idempotent": False}

    def _require_record_type(self, cursor: sqlite3.Cursor, record_id: str, expected_type: str) -> None:
        row = cursor.execute("SELECT record_type FROM record_ids WHERE record_id=?", (record_id,)).fetchone()
        if row is None:
            raise ContractError(f"referenced {expected_type} {record_id!r} does not exist")
        if row["record_type"] != expected_type:
            raise ContractError(f"reference {record_id!r} must point to {expected_type}, got {row['record_type']}")

    def _latest_record_cursor(self, cursor: sqlite3.Cursor, record_id: str) -> dict[str, Any]:
        row = cursor.execute(
            "SELECT i.record_type,v.* FROM record_ids i JOIN record_versions v USING(record_id) "
            "WHERE i.record_id=? ORDER BY v.version DESC LIMIT 1", (record_id,)
        ).fetchone()
        if row is None:
            raise KeyError(record_id)
        return {
            "record_type": row["record_type"], "record_id": row["record_id"], "version": row["version"],
            "schema_version": row["schema_version"], "created_at_utc": row["created_at_utc"],
            "source": row["source"], "run_id": row["run_id"], "parent_id": row["parent_id"],
            "provenance": json.loads(row["provenance_json"]), "payload": json.loads(row["payload_json"]),
        }

    def get_record(self, record_id: str, version: int | None = None) -> dict[str, Any] | None:
        with self._lock:
            self._ensure_open()
            if version is None:
                try:
                    return self._latest_record_cursor(self._connection.cursor(), record_id)
                except KeyError:
                    return None
            cursor = self._connection.cursor()
            row = cursor.execute(
                "SELECT i.record_type,v.* FROM record_ids i JOIN record_versions v USING(record_id) "
                "WHERE i.record_id=? AND v.version=?", (record_id, version)
            ).fetchone()
            if row is None:
                return None
            return self._latest_record_cursor_for_row(row)

    def query_records(
        self, *, search: str | None = None, record_type: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        """Return bounded latest record versions, optionally filtered by text/type."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        if record_type is not None and record_type not in {
            "run", "episode", "step", "frame", "observation", "hypothesis", "experiment",
            "artifact", "knowledge", "model",
        }:
            raise ValueError("record_type is unsupported")
        if search is not None and (not isinstance(search, str) or len(search) > 200):
            raise ValueError("search must be text of at most 200 characters")
        clauses: list[str] = []
        parameters: list[Any] = []
        if record_type is not None:
            clauses.append("i.record_type=?")
            parameters.append(record_type)
        if search:
            escaped = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            clauses.append("(i.record_id LIKE ? ESCAPE '!' OR v.payload_json LIKE ? ESCAPE '!')")
            parameters.extend((f"%{escaped}%", f"%{escaped}%"))
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        query = (
            "SELECT i.record_type,v.* FROM record_ids i JOIN record_versions v USING(record_id) "
            "JOIN (SELECT record_id,MAX(version) AS latest_version FROM record_versions GROUP BY record_id) latest "
            "ON latest.record_id=v.record_id AND latest.latest_version=v.version"
            + where + " ORDER BY v.created_at_utc DESC,i.record_id LIMIT ?"
        )
        parameters.append(limit)
        with self._lock:
            self._ensure_open()
            rows = self._connection.execute(query, parameters).fetchall()
            return [self._latest_record_cursor_for_row(row) for row in rows]

    def query_knowledge_nodes(
        self, *, entity_type: str | None = None, variant_id: str | None = None,
        context_id: str | None = None, search: str | None = None, limit: int = 100,
        include_history: bool = False,
    ) -> list[dict[str, Any]]:
        """Bounded, parameterized query over the normalized allowlisted node index."""
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise TypeError("knowledge query limit must be an integer")
        if not 1 <= limit <= 1000:
            raise ValueError("knowledge query limit must be between 1 and 1000")
        allowed_types = {"observation", "claim", "hypothesis", "evidence_link", "experiment",
                         "rule_revision", "prediction", "contradiction", "skill", "concept", "belief"}
        if entity_type is not None and entity_type not in allowed_types:
            raise ValueError("knowledge entity_type is not allowlisted")
        if not isinstance(include_history, bool):
            raise TypeError("include_history must be an explicit boolean")
        clauses: list[str] = []
        parameters: list[Any] = []
        for column, value in (("n.variant_id", variant_id), ("n.context_id", context_id)):
            if value is not None:
                if not isinstance(value, str):
                    raise TypeError(f"{column.split('.')[1]} must be an opaque ID")
                if not _ID.fullmatch(value):
                    raise ValueError(f"{column.split('.')[1]} must be an opaque ID")
                clauses.append(f"{column}=?")
                parameters.append(value)
        if entity_type is not None:
            clauses.append("n.entity_type=?")
            parameters.append(entity_type)
        if search is not None:
            if not isinstance(search, str) or len(search) > 200:
                raise ValueError("knowledge search must be text of at most 200 characters")
            escaped = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            clauses.append("v.payload_json LIKE ? ESCAPE '!'")
            parameters.append(f"%{escaped}%")
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        history_join = "" if include_history else (
            "JOIN (SELECT record_id,MAX(version) AS latest_version FROM record_versions GROUP BY record_id) latest "
            "ON latest.record_id=v.record_id AND latest.latest_version=v.version "
        )
        query = (
            "SELECT i.record_type,v.* FROM knowledge_nodes n "
            "JOIN record_ids i ON i.record_id=n.node_id "
            "JOIN record_versions v ON v.record_id=n.node_id "
            + history_join
            + where + " ORDER BY v.created_at_utc,n.node_id LIMIT ?"
        )
        parameters.append(limit)
        with self._lock:
            self._ensure_open()
            rows = self._connection.execute(query, parameters).fetchall()
            return [self._latest_record_cursor_for_row(row) for row in rows]

    def query_knowledge_edges(
        self, *, source_id: str | None = None, relation: str | None = None,
        target_ref: str | None = None, limit: int = 1000,
    ) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10_000:
            raise ValueError("knowledge edge limit must be between 1 and 10000")
        allowed_relations = {"supports", "refutes", "inconclusive", "relates_to", "contradicts",
                             "revises", "derived_from", "predicts", "observed_in", "alias_of",
                             "split_from", "merged_from"}
        if relation is not None and relation not in allowed_relations:
            raise ValueError("knowledge edge relation is not allowlisted")
        clauses: list[str] = []
        parameters: list[Any] = []
        for column, value in (("source_id", source_id), ("target_ref", target_ref)):
            if value is not None:
                if not isinstance(value, str) or not _ID.fullmatch(value):
                    raise ValueError(f"{column} must be an opaque ID")
                clauses.append(f"{column}=?")
                parameters.append(value)
        if relation is not None:
            clauses.append("relation=?")
            parameters.append(relation)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._lock:
            self._ensure_open()
            rows = self._connection.execute(
                "SELECT edge_id,link_record_id,link_version,ordinal,source_id,source_version,target_ref,"
                "target_node_id,relation,context_id,created_at_utc FROM knowledge_edges"
                + where + " ORDER BY created_at_utc,edge_id LIMIT ?", (*parameters, limit)
            ).fetchall()
            return [dict(row) for row in rows]

    def verify_knowledge_indexes(self) -> dict[str, Any]:
        with self._lock:
            self._ensure_open()
            nodes = self._connection.execute(
                "SELECT n.node_id,n.entity_type,n.variant_id,n.context_id,v.payload_json,i.record_type "
                "FROM knowledge_nodes n LEFT JOIN record_ids i ON i.record_id=n.node_id "
                "LEFT JOIN record_versions v ON v.record_id=n.node_id "
                "AND v.version=(SELECT MAX(v2.version) FROM record_versions v2 WHERE v2.record_id=n.node_id)"
            ).fetchall()
            foreign_keys = [dict(row) for row in self._connection.execute("PRAGMA foreign_key_check")]
        errors: list[str] = []
        for row in nodes:
            payload = json.loads(row["payload_json"]) if row["payload_json"] is not None else {}
            if (row["record_type"] != "knowledge" or payload.get("entity_type") != row["entity_type"]
                    or payload.get("variant_id") != row["variant_id"]
                    or payload.get("context_id") != row["context_id"]
                    or payload.get("namespace") != "agent_knowledge"):
                errors.append(f"knowledge_node_record_mismatch:{row['node_id']}")
        with self._lock:
            edge_rows = self._connection.execute(
                "SELECT e.edge_id,i.record_type FROM knowledge_edges e "
                "LEFT JOIN record_ids i ON i.record_id=e.link_record_id"
            ).fetchall()
        for row in edge_rows:
            if row["record_type"] != "knowledge":
                errors.append(f"knowledge_edge_link_record_mismatch:{row['edge_id']}")
        if foreign_keys:
            errors.extend(f"foreign_key:{row['table']}:{row['rowid']}:{row['parent']}" for row in foreign_keys)
        return {"status": "PASS" if not errors else "FAIL", "node_count": len(nodes),
                "edge_count": len(edge_rows),
                "errors": errors}

    @staticmethod
    def _latest_record_cursor_for_row(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "record_type": row["record_type"], "record_id": row["record_id"], "version": row["version"],
            "schema_version": row["schema_version"], "created_at_utc": row["created_at_utc"],
            "source": row["source"], "run_id": row["run_id"], "parent_id": row["parent_id"],
            "provenance": json.loads(row["provenance_json"]), "payload": json.loads(row["payload_json"]),
        }

    def append_event(self, envelope: Mapping[str, Any]) -> dict[str, Any]:
        return self.append_events([envelope])[0]

    def append_events(self, envelopes: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
        normalized = [validate_event(item) for item in envelopes]
        estimate = sum(len(canonical_json(item).encode("utf-8")) + 4096 for item in normalized)
        self._check_free_space(estimate)
        results: list[dict[str, Any]] = []
        with self._transaction(self._connection.cursor()) as cursor:
            for event in normalized:
                results.append(self._insert_event(cursor, event))
        return results

    def _insert_event(self, cursor: sqlite3.Cursor, event: dict[str, Any]) -> dict[str, Any]:
        input_hash = _hash_json(event)
        previous = cursor.execute(
            "SELECT sequence,input_sha256,event_sha256 FROM events WHERE event_id=?", (event["event_id"],)
        ).fetchone()
        if previous is not None:
            if previous["input_sha256"] != input_hash:
                raise IdempotencyConflict(f"event_id {event['event_id']!r} has different content")
            return {"event_id": event["event_id"], "sequence": previous["sequence"],
                    "event_sha256": previous["event_sha256"], "idempotent": True}
        for field, expected in (("run_id", "run"), ("episode_id", "episode"),
                                ("step_id", "step"), ("frame_id", "frame")):
            value = event.get(field)
            if value is not None:
                self._require_record_type(cursor, value, expected)
        sequence = cursor.execute("SELECT COALESCE(MAX(sequence),0)+1 FROM events").fetchone()[0]
        prior = cursor.execute("SELECT event_sha256 FROM events ORDER BY sequence DESC LIMIT 1").fetchone()
        previous_hash = prior["event_sha256"] if prior else ZERO_HASH
        payload_json = canonical_json(event["payload"])
        provenance_json = canonical_json(event["provenance"])
        payload_hash = sha256_bytes(payload_json.encode("utf-8"))
        hashed_envelope = {**event, "sequence": sequence, "previous_hash": previous_hash}
        event_hash = _hash_json(hashed_envelope)
        cursor.execute(
            "INSERT INTO events(event_id,sequence,event_type,schema_version,timestamp_utc,monotonic_ns,run_id,"
            "episode_id,step_id,frame_id,branch_id,correlation_id,source,severity,provenance_json,payload_json,"
            "payload_sha256,input_sha256,previous_hash,event_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (event["event_id"], sequence, event["event_type"], event["schema_version"], event["timestamp_utc"],
             event.get("monotonic_ns"), event.get("run_id"), event.get("episode_id"), event.get("step_id"),
             event.get("frame_id"), event.get("branch_id"), event.get("correlation_id"), event["source"],
             event["severity"], provenance_json, payload_json, payload_hash, input_hash, previous_hash, event_hash),
        )
        return {"event_id": event["event_id"], "sequence": sequence, "event_sha256": event_hash, "idempotent": False}

    @staticmethod
    def _event_dict(row: sqlite3.Row) -> dict[str, Any]:
        result = {field: row[field] for field in EVENT_COLUMNS}
        result["provenance"] = json.loads(result.pop("provenance_json"))
        result["payload"] = json.loads(result.pop("payload_json"))
        result["previous_hash"] = row["previous_hash"]
        result["event_sha256"] = row["event_sha256"]
        return result

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        with self._lock:
            self._ensure_open()
            row = self._connection.execute("SELECT * FROM events WHERE event_id=?", (event_id,)).fetchone()
            return self._event_dict(row) if row else None

    def query_events(
        self, *, run_id: str | None = None, event_type: str | None = None, limit: int = 1000
    ) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100_000:
            raise ValueError("limit must be between 1 and 100000")
        clauses: list[str] = []
        params: list[Any] = []
        if run_id is not None:
            clauses.append("run_id=?")
            params.append(run_id)
        if event_type is not None:
            clauses.append("event_type=?")
            params.append(event_type)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._lock:
            self._ensure_open()
            rows = self._connection.execute(
                "SELECT * FROM events" + where + " ORDER BY sequence LIMIT ?", (*params, limit)
            ).fetchall()
            return [self._event_dict(row) for row in rows]

    def record_counts(self) -> dict[str, int]:
        with self._lock:
            self._ensure_open()
            return {row[0]: row[1] for row in self._connection.execute(
                "SELECT record_type,COUNT(*) FROM record_ids GROUP BY record_type ORDER BY record_type"
            )}

    def event_count(self, *, run_id: str | None = None) -> int:
        with self._lock:
            self._ensure_open()
            if run_id is None:
                return int(self._connection.execute("SELECT COUNT(*) FROM events").fetchone()[0])
            return int(self._connection.execute("SELECT COUNT(*) FROM events WHERE run_id=?", (run_id,)).fetchone()[0])

    def store_blob(
        self,
        data: bytes,
        *,
        media_type: str,
        retention_class: str,
        access_namespace: str,
        source: str,
        provenance: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(data, bytes):
            raise TypeError("blob data must be bytes")
        if len(data) > self.maximum_blob_bytes:
            raise StorageBudgetExceeded(f"blob size {len(data)} exceeds cap {self.maximum_blob_bytes}")
        for name, value in (("media_type", media_type), ("retention_class", retention_class),
                            ("access_namespace", access_namespace), ("source", source)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        digest = sha256_bytes(data)
        relpath = Path("blobs") / "sha256" / digest[:2] / digest
        destination = self.root / relpath
        self._check_free_space(len(data))
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if destination.stat().st_size != len(data) or sha256_bytes(destination.read_bytes()) != digest:
                raise BlobIntegrityError(f"existing blob {digest} is corrupt")
        else:
            temporary = destination.with_name(f".{digest}.{uuid.uuid4().hex}.tmp")
            try:
                with temporary.open("xb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, destination)
            finally:
                if temporary.exists():
                    temporary.unlink()
        meta = {
            "sha256": digest, "relative_path": relpath.as_posix(), "size_bytes": len(data),
            "media_type": media_type, "retention_class": retention_class,
            "access_namespace": access_namespace, "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source": source, "provenance_json": canonical_json(dict(provenance or {})),
        }
        with self._transaction(self._connection.cursor()) as cursor:
            current = cursor.execute("SELECT * FROM blobs WHERE sha256=?", (digest,)).fetchone()
            if current is not None:
                if current["size_bytes"] != len(data) or current["relative_path"] != relpath.as_posix():
                    raise IdempotencyConflict(f"blob metadata conflict for {digest}")
            else:
                cursor.execute(
                    "INSERT INTO blobs(sha256,relative_path,size_bytes,media_type,retention_class,access_namespace,"
                    "created_at_utc,source,provenance_json) VALUES(?,?,?,?,?,?,?,?,?)",
                    (meta["sha256"], meta["relative_path"], meta["size_bytes"], meta["media_type"],
                     meta["retention_class"], meta["access_namespace"], meta["created_at_utc"],
                     meta["source"], meta["provenance_json"]),
                )
        return {key: value for key, value in meta.items() if key != "provenance_json"} | {"idempotent": current is not None}

    def read_blob(self, digest: str) -> bytes:
        with self._lock:
            self._ensure_open()
            row = self._connection.execute("SELECT * FROM blobs WHERE sha256=?", (digest,)).fetchone()
        if row is None:
            raise KeyError(digest)
        path = (self.root / row["relative_path"]).resolve()
        if not path.is_relative_to(self.blob_root.resolve()):
            raise BlobIntegrityError("blob path escapes its private content-addressed root")
        try:
            data = path.read_bytes()
        except OSError as error:
            raise BlobIntegrityError(f"blob {digest} is missing: {error}") from error
        if len(data) != row["size_bytes"] or sha256_bytes(data) != digest:
            raise BlobIntegrityError(f"blob {digest} failed size/hash verification")
        return data

    def register_artifact(
        self, record_id: str, *, run_id: str, blob_sha256: str, kind: str,
        retention_class: str, access_namespace: str, source: str,
        provenance: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            blob = self._connection.execute("SELECT * FROM blobs WHERE sha256=?", (blob_sha256,)).fetchone()
        if blob is None:
            raise KeyError(blob_sha256)
        record = {
            "record_type": "artifact", "record_id": record_id, "version": 1,
            "schema_version": SCHEMA_VERSION, "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source": source, "run_id": run_id, "parent_id": None,
            "provenance": dict(provenance or {}),
            "payload": {"kind": kind, "sha256": blob_sha256, "size_bytes": blob["size_bytes"],
                        "retention_class": retention_class, "access_namespace": access_namespace,
                        "media_type": blob["media_type"]},
        }
        existing = self.get_record(record_id)
        if existing is not None:
            comparable = ("record_type", "record_id", "version", "schema_version", "source", "run_id", "parent_id", "provenance", "payload")
            if any(existing.get(field) != record.get(field) for field in comparable):
                raise IdempotencyConflict(f"artifact record {record_id!r} has different content")
            record_event_id = "event-record-" + sha256_bytes(f"artifact:{record_id}:1".encode())[:48]
            artifact_event_id = "event-artifact-" + sha256_bytes(record_id.encode("utf-8"))[:48]
            record_event = self.get_event(record_event_id)
            artifact_event = self.get_event(artifact_event_id)
            if record_event is None or artifact_event is None:
                raise EventStoreError(f"artifact {record_id!r} is missing its registration events")
            return {"record_id": record_id, "version": 1, "idempotent": True,
                    "event_sequence": record_event["sequence"],
                    "artifact_event": {"event_id": artifact_event_id, "sequence": artifact_event["sequence"],
                                       "event_sha256": artifact_event["event_sha256"], "idempotent": True}}
        normalized = validate_record(record)
        artifact_event = {
            "event_id": "event-artifact-" + sha256_bytes(record_id.encode("utf-8"))[:48],
            "event_type": "artifact_registered", "schema_version": SCHEMA_VERSION,
            "timestamp_utc": record["created_at_utc"], "monotonic_ns": None, "run_id": run_id,
            "correlation_id": record_id, "source": source, "severity": "info",
            "provenance": dict(provenance or {}),
            "payload": {"artifact_id": record_id, "sha256": blob_sha256, "size_bytes": blob["size_bytes"],
                        "retention_class": retention_class, "access_namespace": access_namespace},
        }
        with self._transaction(self._connection.cursor()) as cursor:
            record_result = self._insert_record(cursor, normalized)
            version_event = {
                "event_id": "event-record-" + sha256_bytes(f"artifact:{record_id}:1".encode())[:48],
                "event_type": "record_version_created", "schema_version": SCHEMA_VERSION,
                "timestamp_utc": record["created_at_utc"], "monotonic_ns": None, "run_id": run_id,
                "correlation_id": record_id, "source": source, "severity": "info",
                "provenance": dict(provenance or {}),
                "payload": {"record_id": record_id, "record_type": "artifact", "version": 1,
                            "record_sha256": _hash_json(normalized)},
            }
            record_result["event_sequence"] = self._insert_event(cursor, validate_event(version_event))["sequence"]
            record_result["artifact_event"] = self._insert_event(cursor, validate_event(artifact_event))
        result = record_result
        return result

    def ingest_pg03_session(self, session_dir: str | Path) -> dict[str, Any]:
        source_dir = Path(session_dir).resolve()
        manifest_path = source_dir / "manifest.json"
        events_path = source_dir / "events.jsonl"
        manifest_bytes = manifest_path.read_bytes()
        events_bytes = events_path.read_bytes()
        manifest = json.loads(manifest_bytes.decode("utf-8"))
        if manifest.get("schema_version") != "1.0.0" or not manifest.get("session_id"):
            raise ValueError("unsupported PG-03 session manifest")
        run_id = manifest.get("run_dir") or source_dir.parent.name
        session_id = manifest["session_id"]
        try:
            run_id = str(run_id)
            session_id = str(session_id)
        except BaseException as error:
            raise ValueError("invalid PG-03 identifiers") from error
        raw_lines = events_bytes.splitlines(keepends=True)
        source_rows: list[dict[str, Any]] = []
        for index, line in enumerate(raw_lines, start=1):
            if not line.endswith(b"\n"):
                raise ValueError(f"PG-03 event trace has a truncated line {index}; refusing partial ingestion")
            try:
                source_rows.append(json.loads(line.decode("utf-8")))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError(f"invalid PG-03 event at line {index}: {error}") from error
        provenance = {
            "ingest_kind": "pg03_session", "source_session_id": session_id,
            "source_manifest_sha256": sha256_bytes(manifest_bytes),
            "source_events_sha256": sha256_bytes(events_bytes),
        }
        created = _to_utc_z(manifest.get("created_at") or source_rows[0]["timestamp_utc"])
        run_record = {
            "record_type": "run", "record_id": run_id, "version": 1,
            "schema_version": SCHEMA_VERSION, "created_at_utc": created,
            "source": "pg03_session_ingest", "run_id": None, "parent_id": None,
            "provenance": provenance,
            "payload": {"kind": manifest.get("kind", "session"), "status": manifest.get("status", "unknown"),
                        "mode": manifest.get("mode", "unknown"), "rom_id": manifest.get("rom_id"),
                        "rom_sha256": manifest.get("rom_sha256"), "emulator_build": manifest.get("emulator_build"),
                        "simulated": manifest.get("simulated"), "session_id": session_id},
        }
        episode_record = {
            "record_type": "episode", "record_id": session_id, "version": 1,
            "schema_version": SCHEMA_VERSION, "created_at_utc": created,
            "source": "pg03_session_ingest", "run_id": run_id, "parent_id": None,
            "provenance": provenance,
            "payload": {"reset_origin": "initial.snapshot", "reason": manifest.get("status", "unknown"),
                        "start_frame": manifest.get("initial_frame"),
                        "initial_frame_sha256": manifest.get("initial_frame_sha256"),
                        "simulated": manifest.get("simulated")},
        }
        actions = [row for row in source_rows if row.get("event_type") == "action_completed"]
        frames: dict[tuple[int, str], dict[str, Any]] = {}
        for source_row in source_rows:
            frame_index = source_row.get("initial_frame", source_row.get("emulator_frame", source_row.get("next_frame")))
            frame_hash = source_row.get("initial_frame_sha256", source_row.get("frame_sha256"))
            if isinstance(frame_index, int) and isinstance(frame_hash, str):
                frame_id = f"frame-{run_id}-{frame_index}"
                frames[(frame_index, frame_hash)] = {
                    "record_type": "frame", "record_id": frame_id, "version": 1,
                    "schema_version": SCHEMA_VERSION, "created_at_utc": _to_utc_z(source_row.get("timestamp_utc", created)),
                    "source": "pg03_session_ingest", "run_id": run_id, "parent_id": None,
                    "provenance": provenance,
                    "payload": {"emulator_frame": frame_index, "sha256": frame_hash, "shape": [160, 240, 3],
                                "pixel_format": "RGB8", "capture_policy": "event_hash_only", "dropped": False,
                                "blob_ref": None, "simulated": bool(source_row.get("simulated", manifest.get("simulated", False)))},
                }
        step_records: list[dict[str, Any]] = []
        frame_by_index: dict[int, str] = {}
        for (frame_index, _frame_hash), frame_record in frames.items():
            frame_by_index[frame_index] = frame_record["record_id"]
        for step_index, action in enumerate(actions, start=1):
            action_id = action.get("action_id")
            if not isinstance(action_id, str):
                raise TypeError(f"PG-03 action {step_index} has no action_id")
            step_records.append({
                "record_type": "step", "record_id": action_id, "version": 1,
                "schema_version": SCHEMA_VERSION, "created_at_utc": _to_utc_z(action.get("timestamp_utc", created)),
                "source": "pg03_session_ingest", "run_id": run_id, "parent_id": session_id,
                "provenance": provenance,
                "payload": {"step_index": step_index, "action_id": action_id,
                            "button_mask": action["button_mask"], "hold_frames": action["hold_frames"],
                            "release_frames": action.get("release_frames", 0),
                            "frame_pre_id": frame_by_index.get(action.get("previous_frame")),
                            "frame_post_id": frame_by_index.get(action.get("next_frame")),
                            "frame_sha256": action.get("frame_sha256"), "simulated": bool(action.get("simulated", False))},
            })
        envelopes: list[dict[str, Any]] = []
        for source_row in source_rows:
            event_type = source_row.get("event_type")
            event_id = source_row.get("event_id")
            if not isinstance(event_id, str) or not isinstance(event_type, str):
                raise TypeError("PG-03 event row lacks event_id/event_type")
            frame_index = source_row.get("initial_frame", source_row.get("emulator_frame", source_row.get("next_frame")))
            frame_hash = source_row.get("initial_frame_sha256", source_row.get("frame_sha256"))
            frame_id = frame_by_index.get(frame_index) if isinstance(frame_index, int) else None
            if frame_id is None and isinstance(frame_index, int) and isinstance(frame_hash, str):
                frame_id = f"frame-{run_id}-{frame_index}"
            payload = {key: value for key, value in source_row.items() if key not in {
                "event_id", "event_type", "schema_version", "timestamp_utc", "monotonic_ns", "source",
            }}
            envelope = {
                "event_id": event_id, "event_type": event_type,
                "schema_version": source_row.get("schema_version", SCHEMA_VERSION),
                "timestamp_utc": _to_utc_z(source_row.get("timestamp_utc", source_row.get("created_at", created))),
                "monotonic_ns": source_row.get("monotonic_ns"), "run_id": run_id,
                "episode_id": session_id,
                "step_id": source_row.get("action_id") if event_type == "action_completed" else None,
                "frame_id": frame_id, "correlation_id": session_id,
                "source": source_row.get("source", "pg03_session_ingest"),
                "severity": "error" if event_type in {"session_failed", "step_failed"} else "info",
                "provenance": {**provenance, "simulated": bool(source_row.get("simulated", manifest.get("simulated", False)))},
                "payload": payload,
            }
            envelopes.append(validate_event(envelope))
        self._check_free_space(sum(len(canonical_json(item)) + 8192 for item in envelopes) + 65_536)
        with self._transaction(self._connection.cursor()) as cursor:
            run_result = self._insert_record(cursor, validate_record(run_record))
            episode_result = self._insert_record(cursor, validate_record(episode_record))
            for frame_record in frames.values():
                self._insert_record(cursor, validate_record(frame_record))
            for step_record in step_records:
                self._insert_record(cursor, validate_record(step_record))
            event_results = [self._insert_event(cursor, event) for event in envelopes]
        return {
            "run_id": run_id, "episode_id": session_id, "events_imported": len(event_results),
            "steps_imported": len(step_records), "frames_indexed": len(frames),
            "simulated": bool(manifest.get("simulated", False)),
            "idempotent": all(result["idempotent"] for result in [run_result, episode_result, *event_results]),
            "source_manifest_sha256": provenance["source_manifest_sha256"],
            "source_events_sha256": provenance["source_events_sha256"],
        }

    def verify_integrity(self, *, include_blobs: bool = True) -> dict[str, Any]:
        with self._lock:
            self._ensure_open()
            database_result = str(self._connection.execute("PRAGMA integrity_check").fetchone()[0])
            event_rows = self._connection.execute("SELECT * FROM events ORDER BY sequence").fetchall()
            record_rows = self._connection.execute(
                "SELECT i.record_type,v.* FROM record_ids i JOIN record_versions v USING(record_id) "
                "ORDER BY v.record_id,v.version"
            ).fetchall()
            blob_rows = self._connection.execute("SELECT * FROM blobs ORDER BY sha256").fetchall()
            ids_without_versions = self._connection.execute(
                "SELECT i.record_id FROM record_ids i LEFT JOIN record_versions v USING(record_id) "
                "WHERE v.record_id IS NULL"
            ).fetchall()
            foreign_key_rows = self._connection.execute("PRAGMA foreign_key_check").fetchall()
        errors: list[str] = []
        if database_result != "ok":
            errors.append(f"sqlite_integrity:{database_result}")
        errors.extend(f"foreign_key:{row['table']}:{row['rowid']}:{row['parent']}"
                      for row in foreign_key_rows)
        prior_hash = ZERO_HASH
        expected_sequence = 1
        for row in event_rows:
            event = self._event_dict(row)
            if row["sequence"] != expected_sequence:
                errors.append(f"event_sequence_gap:{row['event_id']}:{row['sequence']}")
            expected_sequence = row["sequence"] + 1
            payload_hash = sha256_bytes(canonical_json(event["payload"]).encode("utf-8"))
            if payload_hash != row["payload_sha256"]:
                errors.append(f"event_payload_hash:{row['event_id']}")
            if row["input_sha256"] != _hash_json(validate_event({key: value for key, value in event.items()
                                                                 if key not in {"sequence", "previous_hash", "event_sha256", "payload_sha256"}})):
                errors.append(f"event_input_hash:{row['event_id']}")
            if row["previous_hash"] != prior_hash:
                errors.append(f"event_chain_parent:{row['event_id']}")
            canonical = {key: event[key] for key in (
                "event_id", "event_type", "schema_version", "timestamp_utc", "monotonic_ns", "run_id",
                "episode_id", "step_id", "frame_id", "branch_id", "correlation_id", "source", "severity",
                "provenance", "payload")}
            actual_hash = _hash_json({**canonical, "sequence": row["sequence"], "previous_hash": prior_hash})
            if actual_hash != row["event_sha256"]:
                errors.append(f"event_hash:{row['event_id']}")
            prior_hash = row["event_sha256"]
        for row in record_rows:
            record = self._latest_record_cursor_for_row(row)
            if sha256_bytes(canonical_json(record["payload"]).encode("utf-8")) != row["payload_sha256"]:
                errors.append(f"record_payload_hash:{row['record_id']}:{row['version']}")
            if _hash_json(record) != row["record_sha256"]:
                errors.append(f"record_hash:{row['record_id']}:{row['version']}")
        for row in ids_without_versions:
            errors.append(f"record_without_version:{row['record_id']}")
        indexed_paths = set()
        for row in blob_rows:
            indexed_paths.add(row["relative_path"].replace("\\", "/"))
            if include_blobs:
                try:
                    self.read_blob(row["sha256"])
                except (BlobIntegrityError, KeyError) as error:
                    errors.append(f"blob_integrity:{row['sha256']}:{error}")
        physical = {path.relative_to(self.root).as_posix() for path in self.blob_root.rglob("*") if path.is_file() and not path.name.endswith(".tmp")}
        for path in sorted(physical - indexed_paths):
            errors.append(f"orphan_blob:{path}")
        knowledge_indexes = self.verify_knowledge_indexes()
        if knowledge_indexes["status"] != "PASS":
            errors.extend(knowledge_indexes["errors"])
        return {
            "status": "PASS" if not errors else "FAIL", "database_integrity": database_result,
            "events_checked": len(event_rows), "record_versions_checked": len(record_rows),
            "blobs_checked": len(blob_rows) if include_blobs else 0,
            "knowledge_indexes": knowledge_indexes, "errors": errors,
        }

    def export_run(self, run_id: str, destination: str | Path, *, format: str = "jsonl") -> dict[str, Any]:
        if format not in {"jsonl", "csv", "markdown"}:
            raise ValueError("format must be jsonl, csv, or markdown")
        destination = Path(destination).resolve()
        if not destination.is_relative_to(self.root):
            raise ValueError("exports must remain under the private event store root")
        total_events = self.event_count(run_id=run_id)
        if total_events > 100_000:
            raise ValueError("run exceeds the 100000-event export limit; query/export in bounded batches")
        events = [redact_private(row) for row in self.query_events(run_id=run_id, limit=100_000)]
        generated = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if format == "jsonl":
            lines = [canonical_json(event) for event in events]
            content = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
        elif format == "csv":
            import io
            buffer = io.StringIO(newline="")
            writer = csv.DictWriter(buffer, fieldnames=EVENT_COLUMNS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            for event in events:
                row = {key: event.get(key) for key in EVENT_COLUMNS}
                row["provenance_json"] = canonical_json(event["provenance"])
                row["payload_json"] = canonical_json(event["payload"])
                writer.writerow(row)
            content = buffer.getvalue().encode("utf-8")
        else:
            counts: dict[str, int] = {}
            for event in events:
                counts[event["event_type"]] = counts.get(event["event_type"], 0) + 1
            content = ("# Event store export\n\n" +
                       f"- Run ID: `{run_id}`\n- Events: {len(events)}\n- Generated UTC: {generated}\n\n" +
                       "## Event counts\n\n| Type | Count |\n|---|---:|\n" +
                       "".join(f"| {name} | {count} |\n" for name, count in sorted(counts.items()))).encode("utf-8")
        temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary.exists():
                temporary.unlink()
        manifest = {
            "schema_version": SCHEMA_VERSION, "run_id": run_id, "format": format,
            "generated_at_utc": generated, "event_count": len(events),
            "sha256": sha256_bytes(content), "file": destination.name,
            "redactions": ["absolute paths", "ROM ids/hashes", "snapshots/savestates", "raw pixels/blob refs"],
            "reconstructible": format in {"jsonl", "csv"},
        }
        manifest_path = destination.with_suffix(destination.suffix + ".manifest.json")
        manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        manifest_path.write_bytes(manifest_bytes)
        return {**manifest, "path": str(destination), "manifest_path": str(manifest_path)}
