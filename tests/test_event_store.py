from __future__ import annotations

import hashlib
import json
import logging
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.event_contracts import (
    SCHEMA_VERSION,
    ContractError,
    validate_event,
)
from pokegenesis.event_logging import JsonLogFormatter
from pokegenesis.event_store import (
    EventStore,
    IdempotencyConflict,
    StorageBudgetExceeded,
)


class EventStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "store"
        self.store = EventStore(self.root, minimum_free_bytes=0)
        self.addCleanup(self.store.close)

    @staticmethod
    def run_record(record_id="run-test001", version=1):
        return {
            "record_type": "run", "record_id": record_id, "version": version,
            "schema_version": SCHEMA_VERSION, "created_at_utc": "2026-12-12T12:00:00Z",
            "source": "test_fixture", "provenance": {"fixture": "synthetic"},
            "payload": {"kind": "unit_test", "status": "COMPLETED", "mode": "SYNTHETIC"},
        }

    @staticmethod
    def event(event_id="event-test001", **updates):
        value = {
            "event_id": event_id, "event_type": "synthetic_test_event", "schema_version": SCHEMA_VERSION,
            "timestamp_utc": "2026-12-12T12:00:00Z", "monotonic_ns": 1,
            "source": "test_fixture", "provenance": {"fixture": "synthetic"},
            "payload": {"simulated": True},
        }
        value.update(updates)
        return value

    def test_schemas_are_versioned_json_and_python_contracts_reject_bad_fields(self):
        envelope_schema = json.loads((ROOT / "packages/contracts/schemas/v1/event-envelope.schema.json").read_text())
        record_schema = json.loads((ROOT / "packages/contracts/schemas/v1/scientific-record.schema.json").read_text())
        self.assertEqual(envelope_schema["properties"]["schema_version"]["const"], SCHEMA_VERSION)
        self.assertEqual(len(record_schema["oneOf"]), 10)
        self.assertEqual(validate_event(self.event())["severity"], "info")
        with self.assertRaisesRegex(ContractError, "timestamp_utc"):
            validate_event(self.event(timestamp_utc="2026-12-12T12:00:00"))
        with self.assertRaisesRegex(ContractError, "unsupported fields"):
            validate_event(self.event(secret_path="C:\\private\\rom.gba"))

    def test_migration_reopens_idempotently_and_database_integrity_passes(self):
        self.store.store_record(self.run_record())
        self.store.close()
        reopened = EventStore(self.root, minimum_free_bytes=0)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.get_record("run-test001")["payload"]["kind"], "unit_test")
        self.assertEqual(reopened._connection.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(reopened._connection.execute("PRAGMA journal_mode").fetchone()[0], "delete")
        self.assertEqual(reopened.verify_integrity()["status"], "PASS")

    def test_knowledge_query_distinguishes_invalid_types_from_out_of_range_values(self):
        with self.assertRaisesRegex(TypeError, "limit must be an integer"):
            self.store.query_knowledge_nodes(limit="100")
        with self.assertRaisesRegex(ValueError, "between 1 and 1000"):
            self.store.query_knowledge_nodes(limit=1001)
        with self.assertRaisesRegex(TypeError, "explicit boolean"):
            self.store.query_knowledge_nodes(include_history="true")
        with self.assertRaisesRegex(TypeError, "opaque ID"):
            self.store.query_knowledge_nodes(variant_id=123)

    def test_event_is_idempotent_ordered_hashed_and_immutable(self):
        self.store.store_record(self.run_record())
        first = self.event(run_id="run-test001")
        result = self.store.append_event(first)
        duplicate = self.store.append_event(first)
        second = self.store.append_event(self.event("event-test002", run_id="run-test001"))
        # Storing the run record emits record_version_created as sequence 1.
        self.assertEqual(result["sequence"], 2)
        self.assertTrue(duplicate["idempotent"])
        self.assertEqual(second["sequence"], 3)
        with self.assertRaises(IdempotencyConflict):
            self.store.append_event(self.event(run_id="run-test001", payload={"simulated": False}))
        with self.assertRaisesRegex(Exception, "append-only"):
            self.store._connection.execute("UPDATE events SET source='changed' WHERE event_id='event-test001'")
        with self.assertRaisesRegex(Exception, "append-only"):
            self.store._connection.execute("DELETE FROM events WHERE event_id='event-test001'")
        self.assertEqual(self.store.verify_integrity()["status"], "PASS")

    def test_record_search_is_bounded_filters_latest_versions_and_escapes_wildcards(self):
        for record_id, map_id in (("knowledge-search-map001", "MAP_PALLET_TOWN"),
                                  ("knowledge-search-map002", "MAP_ROUTE1")):
            self.store.store_record({
                "record_type": "knowledge", "record_id": record_id, "version": 1,
                "schema_version": SCHEMA_VERSION, "created_at_utc": "2026-12-12T12:00:00Z",
                "source": "synthetic_test", "provenance": {"fixture": "synthetic"},
                "payload": {"namespace": "reference_atlas", "statement": map_id,
                            "status": "VERIFIED", "evidence_refs": []},
            })
        found = self.store.query_records(search="pallet", record_type="knowledge", limit=1)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["record_id"], "knowledge-search-map001")
        self.assertEqual(self.store.query_records(search="MAP_%", record_type="knowledge"), [])
        with self.assertRaises(ValueError):
            self.store.query_records(limit=1001)

    def test_batch_failure_rolls_back_and_reopens_cleanly(self):
        self.store.store_record(self.run_record())
        with self.assertRaisesRegex(ContractError, "does not exist"):
            self.store.append_events([
                self.event("event-valid", run_id="run-test001"),
                self.event("event-orphan", run_id="run-missing"),
            ])
        self.assertEqual(self.store.event_count(), 1)  # run record event remains; failed batch is atomic
        self.store.close()
        reopened = EventStore(self.root, minimum_free_bytes=0)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.event_count(), 1)
        self.assertEqual(reopened.verify_integrity()["status"], "PASS")

    def test_concurrent_threads_and_connections_get_unique_monotonic_sequences(self):
        self.store.store_record(self.run_record())
        second_connection = EventStore(self.root, minimum_free_bytes=0)
        self.addCleanup(second_connection.close)
        start = threading.Barrier(12)

        def write(index: int):
            start.wait()
            store = self.store if index % 2 == 0 else second_connection
            return store.append_event(self.event(f"event-concurrent-{index:03d}", run_id="run-test001"))

        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(write, range(12)))
        self.assertEqual(len({item["sequence"] for item in results}), 12)
        self.assertEqual(sorted(item["sequence"] for item in results), list(range(2, 14)))
        self.assertEqual(self.store.event_count(), 13)
        self.assertEqual(self.store.verify_integrity()["status"], "PASS")

    def test_concurrent_duplicate_event_id_is_idempotent(self):
        self.store.store_record(self.run_record())
        event = self.event(run_id="run-test001")
        gate = threading.Barrier(5)

        def write(_index: int):
            gate.wait()
            return self.store.append_event(event)

        with ThreadPoolExecutor(max_workers=5) as pool:
            results = list(pool.map(write, range(5)))
        self.assertEqual(self.store.event_count(), 2)  # record event plus one deduplicated test event
        self.assertEqual(sum(not result["idempotent"] for result in results), 1)
        self.assertEqual(len({result["sequence"] for result in results}), 1)

    def test_record_versions_are_append_only_and_queryable(self):
        first = {
            "record_type": "hypothesis", "record_id": "hypothesis-test001", "version": 1,
            "schema_version": SCHEMA_VERSION, "created_at_utc": "2026-12-12T12:00:00Z",
            "source": "test_fixture", "provenance": {"fixture": "synthetic"},
            "payload": {"statement": "synthetic claim", "status": "proposed",
                        "provenance": {"kind": "fixture"}, "evidence_refs": []},
        }
        self.store.store_record(first)
        second = {**first, "version": 2, "payload": {**first["payload"], "status": "inconclusive"}}
        self.store.store_record(second)
        self.assertEqual(self.store.get_record("hypothesis-test001", 1)["payload"]["status"], "proposed")
        self.assertEqual(self.store.get_record("hypothesis-test001")["version"], 2)
        with self.assertRaises(IdempotencyConflict):
            self.store.store_record({**second, "payload": {**second["payload"], "status": "supported"}})
        self.assertEqual(self.store.verify_integrity()["status"], "PASS")

    def test_low_space_is_rejected_before_event_or_blob_write(self):
        constrained = EventStore(
            Path(self.temp.name) / "constrained", minimum_free_bytes=1024,
            free_space_provider=lambda _path: SimpleNamespace(free=10),
        )
        self.addCleanup(constrained.close)
        with self.assertRaises(StorageBudgetExceeded):
            constrained.store_blob(b"synthetic blob", media_type="application/octet-stream",
                                   retention_class="test", access_namespace="test", source="test_fixture")
        with self.assertRaises(StorageBudgetExceeded):
            constrained.append_event(self.event())
        self.assertEqual(constrained.event_count(), 0)
        self.assertEqual(constrained._connection.execute("SELECT COUNT(*) FROM blobs").fetchone()[0], 0)

    def test_blobs_are_content_addressed_deduplicated_and_verified(self):
        data = b"synthetic-evidence-only"
        first = self.store.store_blob(data, media_type="application/octet-stream", retention_class="test",
                                      access_namespace="synthetic", source="test_fixture")
        again = self.store.store_blob(data, media_type="application/octet-stream", retention_class="test",
                                      access_namespace="synthetic", source="test_fixture")
        self.assertEqual(first["sha256"], hashlib.sha256(data).hexdigest())
        self.assertFalse(first["idempotent"])
        self.assertTrue(again["idempotent"])
        self.assertEqual(self.store.read_blob(first["sha256"]), data)
        self.assertEqual(self.store.verify_integrity()["status"], "PASS")

    def test_artifact_registration_is_indexed_and_logged(self):
        self.store.store_record(self.run_record())
        blob = self.store.store_blob(b"synthetic artifact", media_type="application/octet-stream",
                                     retention_class="test", access_namespace="synthetic", source="test_fixture")
        result = self.store.register_artifact(
            "artifact-test001", run_id="run-test001", blob_sha256=blob["sha256"], kind="fixture",
            retention_class="test", access_namespace="synthetic", source="test_fixture",
            provenance={"fixture": "synthetic"},
        )
        duplicate = self.store.register_artifact(
            "artifact-test001", run_id="run-test001", blob_sha256=blob["sha256"], kind="fixture",
            retention_class="test", access_namespace="synthetic", source="test_fixture",
            provenance={"fixture": "synthetic"},
        )
        self.assertEqual(self.store.get_record("artifact-test001")["payload"]["sha256"], blob["sha256"])
        self.assertEqual(self.store.get_event(result["artifact_event"]["event_id"])["event_type"], "artifact_registered")
        self.assertTrue(duplicate["idempotent"])
        self.assertEqual(self.store.event_count(run_id="run-test001"), 3)
        self.assertEqual(self.store.verify_integrity()["status"], "PASS")

    def test_structured_logger_emits_context_and_redacts_private_paths(self):
        record = logging.LogRecord("test", logging.WARNING, "C:\\private\\file.py", 7,
                                  "failed at C:\\Users\\someone\\rom.gba", (), None)
        record.source = "pg04_test"
        record.run_id = "run-test001"
        record.episode_id = "episode-test001"
        record.step_id = "step-test001"
        record.frame_id = None
        record.branch_id = None
        record.correlation_id = "corr-test001"
        line = JsonLogFormatter().format(record)
        entry = json.loads(line)
        validate_event(entry)
        self.assertEqual(entry["severity"], "warning")
        self.assertEqual(entry["run_id"], "run-test001")
        self.assertEqual(entry["correlation_id"], "corr-test001")
        self.assertNotIn("someone", line)
        self.assertIn("[REDACTED_PATH]", line)
        self.assertEqual(entry["payload"]["message"], "[REDACTED_PATH]")

    def test_blob_corruption_and_orphans_are_reported_not_removed(self):
        result = self.store.store_blob(b"synthetic", media_type="application/octet-stream",
                                       retention_class="test", access_namespace="synthetic", source="test_fixture")
        path = self.root / result["relative_path"]
        path.write_bytes(b"changed")
        report = self.store.verify_integrity()
        self.assertEqual(report["status"], "FAIL")
        self.assertTrue(any(error.startswith("blob_integrity:") for error in report["errors"]))
        self.assertTrue(path.exists())

    def test_event_hash_corruption_is_detected(self):
        self.store.append_event(self.event())
        self.store._connection.execute("DROP TRIGGER events_no_update")
        self.store._connection.execute("UPDATE events SET payload_json='{}' WHERE event_id='event-test001'")
        report = self.store.verify_integrity()
        self.assertEqual(report["status"], "FAIL")
        self.assertTrue(any(error.startswith("event_payload_hash:") for error in report["errors"]))

    def test_redacted_jsonl_csv_and_markdown_exports_are_local_and_reproducible(self):
        self.store.store_record(self.run_record())
        self.store.append_event(self.event(run_id="run-test001", payload={
            "simulated": True, "safe": "keep", "rom_sha256": "private-hash",
            "snapshot_path": "C:\\Users\\someone\\snapshot.state", "pixels": "private-pixels",
        }))
        for format in ("jsonl", "csv", "markdown"):
            destination = self.root / "exports" / f"run.{format}"
            result = self.store.export_run("run-test001", destination, format=format)
            self.assertEqual(result["event_count"], 2)
            self.assertTrue(Path(result["manifest_path"]).is_file())
            text = destination.read_text(encoding="utf-8")
            self.assertNotIn("private-hash", text)
            self.assertNotIn("someone", text)
            self.assertNotIn("private-pixels", text)
        exported = [json.loads(line) for line in (self.root / "exports/run.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(exported), 2)
        custom_event = next(item for item in exported if item["event_type"] == "synthetic_test_event")
        self.assertEqual(custom_event["payload"]["safe"], "keep")
        with self.assertRaisesRegex(ValueError, "under the private event store root"):
            self.store.export_run("run-test001", Path(self.temp.name) / "public.jsonl")

    def test_export_limit_is_explicit_instead_of_silently_truncating(self):
        with (
            patch.object(self.store, "event_count", return_value=100_001),
            self.assertRaisesRegex(ValueError, "100000-event export limit"),
        ):
            self.store.export_run("run-large001", self.root / "exports/too-large.jsonl")

    def test_synthetic_pg03_session_ingests_records_events_idempotently_and_redacted(self):
        source = Path(self.temp.name) / "synthetic-session"
        source.mkdir()
        session_id = "session-synthetic001"
        manifest = {
            "schema_version": "1.0.0", "session_id": session_id, "run_dir": "run-synthetic001",
            "created_at": "2026-12-12T12:00:00+00:00", "status": "COMPLETED", "kind": "manual_session",
            "mode": "manual", "simulated": True, "initial_frame": 10,
            "initial_frame_sha256": "a" * 64,
        }
        (source / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        rows = [
            {"event_id": "event-syntheticstart", "event_type": "session_started", "schema_version": "1.0.0",
             "timestamp_utc": "2026-12-12T12:00:00+00:00", "monotonic_ns": 100,
             "session_id": session_id, "source": "session_manager", "mode": "manual", "state": "RUNNING",
             "initial_frame": 10, "initial_frame_sha256": "a" * 64, "simulated": True},
            {"event_id": "event-syntheticaction", "event_type": "action_completed", "schema_version": "1.0.0",
             "timestamp_utc": "2026-12-12T12:00:01+00:00", "monotonic_ns": 200,
             "session_id": session_id, "source": "session_manager", "mode": "manual", "action_id": "action-synthetic001",
             "button_mask": 8, "hold_frames": 2, "previous_frame": 10, "next_frame": 12,
             "emulator_frame": 12, "frame_sha256": "b" * 64, "simulated": True},
        ]
        (source / "events.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        result = self.store.ingest_pg03_session(source)
        again = self.store.ingest_pg03_session(source)
        self.assertEqual(result["events_imported"], 2)
        self.assertEqual(result["steps_imported"], 1)
        self.assertFalse(result["idempotent"])
        self.assertTrue(again["idempotent"])
        self.assertEqual(self.store.event_count(run_id="run-synthetic001"), 2)
        self.assertEqual(self.store.get_record("action-synthetic001")["record_type"], "step")
        report = self.store.verify_integrity()
        self.assertEqual(report["status"], "PASS", report["errors"])

    def test_truncated_pg03_trace_is_rejected_without_partial_ingestion(self):
        source = Path(self.temp.name) / "truncated-session"
        source.mkdir()
        (source / "manifest.json").write_text(json.dumps({"schema_version": "1.0.0", "session_id": "session-truncated001"}), encoding="utf-8")
        (source / "events.jsonl").write_bytes(b'{"event_id":"event-partial"}')
        with self.assertRaisesRegex(ValueError, "truncated line"):
            self.store.ingest_pg03_session(source)
        self.assertEqual(self.store.event_count(), 0)
        self.assertEqual(self.store.record_counts(), {})


if __name__ == "__main__":
    unittest.main()
