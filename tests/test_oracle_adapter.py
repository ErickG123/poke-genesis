"""Synthetic-only tests for PG-08 oracle profile and isolation contracts."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.isolation import (
    AccessDenied,
    AccessMode,
    AccessRole,
    Namespace,
    build_agent_payload,
    closed_episode_from_run,
    open_namespace,
    validate_agent_payload,
)
from pokegenesis.oracle_adapter import (
    MemoryReadError,
    OracleAdapter,
    OracleUnavailable,
    RomIdentity,
    load_profiles,
    parse_profile,
    persist_capture,
    resolve_profile,
)


class SyntheticMemory:
    def __init__(self, values: dict[tuple[int, int], bytes] | None = None) -> None:
        self.values = values or {}
        self.calls: list[tuple[int, int]] = []

    def read(self, address: int, length: int) -> bytes:
        self.calls.append((address, length))
        return self.values[(address, length)]


class ChangingMemory(SyntheticMemory):
    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def read(self, address: int, length: int) -> bytes:
        self.calls.append((address, length))
        self.count += 1
        return bytes([self.count]) * length


class OracleAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rom_sha256 = "a" * 64
        self.identity = RomIdentity(self.rom_sha256, "TEST", "synthetic-revision", "known")
        self.run_dir = self.root / "run"
        self.run_dir.mkdir()
        (self.run_dir / "manifest.json").write_text(json.dumps({
            "status": "COMPLETED",
            "run_id": "run-synthetic-oracle",
            "session_id": "episode-synthetic-oracle",
            "access_control": {"valid_for_benchmark": True, "session_mode": "agent"},
        }), encoding="utf-8")
        self.closed = closed_episode_from_run(self.run_dir)
        self.profile = parse_profile({
            "schema_version": "1.0.0",
            "profile_id": "synthetic-profile-v1",
            "status": "verified",
            "rom_sha256": self.rom_sha256,
            "game_code": "TEST",
            "revision": "synthetic-revision",
            "memory_domain": {"name": "synthetic-buffer", "start": 100, "end": 120},
            "fields": [{
                "field_id": "synthetic_word",
                "address": 104,
                "width": 2,
                "endianness": "little",
                "signed": False,
                "minimum": 0,
                "maximum": 65535,
                "evidence_refs": ["synthetic:test-fixture-a", "synthetic:test-fixture-b"],
            }],
            "profile_evidence": ["synthetic:profile-fixture-a", "synthetic:profile-fixture-b"],
        })

    def test_production_profile_index_is_empty_and_unknown_identity_fails_closed(self) -> None:
        self.assertEqual(load_profiles(), ())
        unknown = RomIdentity("b" * 64, "BPRE", "unknown", "unknown")
        self.assertIsNone(resolve_profile(unknown, (self.profile,)))
        with self.assertRaises(OracleUnavailable):
            OracleAdapter(unknown, self.closed, (self.profile,))
        with self.assertRaises(OracleUnavailable):
            OracleAdapter(self.identity, self.closed)

    def test_exact_sha_game_code_and_revision_are_all_required(self) -> None:
        self.assertEqual(resolve_profile(self.identity, (self.profile,)), self.profile)
        self.assertIsNone(resolve_profile(RomIdentity("b" * 64, "TEST", "synthetic-revision", "known"), (self.profile,)))
        self.assertIsNone(resolve_profile(RomIdentity(self.rom_sha256, "BPRE", "synthetic-revision", "known"), (self.profile,)))
        self.assertIsNone(resolve_profile(RomIdentity(self.rom_sha256, "TEST", "other", "known"), (self.profile,)))

    def test_profile_rejects_out_of_domain_and_inadequately_evidenced_fields(self) -> None:
        raw = {
            "schema_version": "1.0.0", "profile_id": "bad-profile", "status": "verified",
            "rom_sha256": self.rom_sha256, "game_code": "TEST", "revision": "synthetic-revision",
            "memory_domain": {"name": "ram", "start": 100, "end": 105},
            "fields": [{"field_id": "value", "address": 104, "width": 2, "endianness": "little",
                        "signed": False, "minimum": 0, "maximum": 65535,
                        "evidence_refs": ["synthetic:one", "synthetic:two"]}],
            "profile_evidence": ["synthetic:profile-one", "synthetic:profile-two"],
        }
        with self.assertRaises(OracleUnavailable):
            parse_profile(raw)
        raw["memory_domain"]["end"] = 120
        raw["fields"][0]["evidence_refs"] = ["synthetic:only-one"]
        with self.assertRaises(OracleUnavailable):
            parse_profile(raw)

    def test_capture_reads_twice_decodes_endianness_and_returns_privileged_post_episode_record(self) -> None:
        adapter = OracleAdapter(self.identity, self.closed, (self.profile,))
        memory = SyntheticMemory({(104, 2): b"\x34\x12"})
        capture = adapter.capture(memory)
        self.assertEqual(memory.calls, [(104, 2), (104, 2)])
        self.assertEqual(capture["fields"], {"synthetic_word": 0x1234})
        self.assertEqual(capture["provenance"], "privileged_oracle")
        self.assertEqual(capture["namespace"], "oracle_eval")
        self.assertEqual(capture["access_mode"], "ORACLE_ANALYSIS")
        self.assertFalse(hasattr(adapter, "write"))

    def test_inconsistent_or_invalid_reads_discard_capture(self) -> None:
        adapter = OracleAdapter(self.identity, self.closed, (self.profile,))
        with self.assertRaises(MemoryReadError):
            adapter.capture(ChangingMemory())
        with self.assertRaises(MemoryReadError):
            adapter.capture(SyntheticMemory({(104, 2): b"\x01"}))
        out_of_range = parse_profile({
            "schema_version": "1.0.0", "profile_id": "range-profile", "status": "verified",
            "rom_sha256": self.rom_sha256, "game_code": "TEST", "revision": "synthetic-revision",
            "memory_domain": {"name": "ram", "start": 100, "end": 120},
            "fields": [{"field_id": "bounded", "address": 104, "width": 1, "endianness": "little",
                        "signed": False, "minimum": 0, "maximum": 10,
                        "evidence_refs": ["synthetic:a", "synthetic:b"]}],
            "profile_evidence": ["synthetic:c", "synthetic:d"],
        })
        adapter = OracleAdapter(self.identity, self.closed, (out_of_range,))
        with self.assertRaises(MemoryReadError):
            adapter.capture(SyntheticMemory({(104, 1): b"\x0b"}))

    def test_capture_requires_unchanged_closed_episode_and_persists_only_in_oracle_namespace(self) -> None:
        adapter = OracleAdapter(self.identity, self.closed, (self.profile,))
        capture = adapter.capture(SyntheticMemory({(104, 2): b"\x01\x00"}))
        persisted = persist_capture(capture, private_root=self.root / "private", closed_episode=self.closed)
        self.assertTrue(persisted["accepted"])
        self.assertEqual(persisted["namespace"], Namespace.ORACLE_EVAL.value)
        with open_namespace(self.root / "private", AccessRole.EVALUATOR, Namespace.ORACLE_EVAL,
                            "read", closed_episode=self.closed) as oracle:
            self.assertIsNotNone(oracle.get_record(capture["capture_id"]))
        with self.assertRaises(AccessDenied):
            open_namespace(self.root / "private", AccessRole.AGENT, Namespace.ORACLE_EVAL,
                           "read", closed_episode=self.closed)
        with self.assertRaises(AccessDenied):
            persist_capture(capture, private_root=self.root / "private", closed_episode=None)  # type: ignore[arg-type]

    def test_oracle_fields_are_rejected_from_agent_payload(self) -> None:
        capture = OracleAdapter(self.identity, self.closed, (self.profile,)).capture(
            SyntheticMemory({(104, 2): b"\x99\x00"})
        )
        payload = build_agent_payload(AccessMode.VISION_ONLY, run_id="run-agent-synthetic",
                                      episode_id="episode-agent-synthetic", pixels_rgb8=bytes(240 * 160 * 3),
                                      action_history=[])
        with self.assertRaises(AccessDenied):
            validate_agent_payload({**payload, "oracle_capture": capture})

    def test_closed_episode_manifest_change_revokes_oracle_capture(self) -> None:
        adapter = OracleAdapter(self.identity, self.closed, (self.profile,))
        manifest = json.loads((self.run_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest["status"] = "INVALID_LEAKAGE"
        (self.run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(AccessDenied):
            adapter.capture(SyntheticMemory({(104, 2): b"\x01\x00"}))


if __name__ == "__main__":
    unittest.main()
