"""PG-06 tests use only synthetic frames, IDs and canary strings."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.isolation import (
    AccessDenied,
    AccessMode,
    AccessRole,
    IsolationContractError,
    Namespace,
    authorize_namespace,
    benchmark_eligibility,
    build_agent_payload,
    build_evaluator_payload,
    closed_episode_from_run,
    invalidate_run_for_leakage,
    load_default_hybrid_policy,
    open_namespace,
    run_agent_worker,
    run_evaluator_worker,
    validate_agent_payload,
)


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pixels = bytes(240 * 160 * 3)

    def payload(self, mode=AccessMode.VISION_ONLY, **kwargs):
        return build_agent_payload(
            mode,
            run_id="run-opaque001",
            episode_id="episode-opaque001",
            pixels_rgb8=self.pixels,
            action_history=[{"action_id": "action-000001", "button_mask": 16, "hold_frames": 3}],
            **kwargs,
        )

    def closed_episode(self, name="closed-run"):
        run = self.root / name
        run.mkdir(exist_ok=True)
        (run / "manifest.json").write_text(json.dumps({
            "status": "COMPLETED", "access_control": {
                "valid_for_benchmark": True, "session_mode": "agent", "access_mode": "VISION_ONLY",
                "reward_provenance": "none",
            },
            "run_id": f"run-{name}", "session_id": f"episode-{name}",
        }), encoding="utf-8")
        return run, closed_episode_from_run(run)

    def test_evaluator_capability_fails_closed_without_positive_eligibility(self):
        run = self.root / "unmarked-run"
        run.mkdir()
        (run / "manifest.json").write_text(json.dumps({
            "status": "COMPLETED", "session_mode": "agent",
            "run_id": "run-unmarked001", "session_id": "episode-unmarked001",
        }), encoding="utf-8")
        with self.assertRaises(AccessDenied):
            closed_episode_from_run(run)

    def test_vision_only_payload_is_closed_and_contains_only_pixels_history_and_declared_reward(self):
        reward = {"value": 0.25, "provenance": "intrinsic_visual", "method_id": "pixel-progress-v1"}
        payload = self.payload(reward=reward)
        serialized = json.dumps(payload)
        self.assertEqual(payload["access_mode"], "VISION_ONLY")
        self.assertEqual(set(payload), {
            "schema_version", "message_id", "run_id", "episode_id", "access_mode",
            "observation", "reward", "hybrid_fields", "hybrid_policy",
        })
        self.assertIsNone(payload["hybrid_policy"])
        self.assertEqual(set(payload["observation"]), {
            "pixel_format", "shape", "pixels_rgb8_base64", "action_history",
        })
        self.assertNotIn("rom", serialized.casefold())
        self.assertNotIn("oracle", serialized.casefold())
        self.assertNotIn("frame_index", serialized)

    def test_vision_only_rejects_privileged_reward_and_extra_action_metadata(self):
        with self.assertRaises(AccessDenied):
            self.payload(reward={"value": 1, "provenance": "privileged_oracle_reward", "method_id": "score-v1"})
        with self.assertRaises(AccessDenied):
            build_agent_payload(
                "VISION_ONLY", run_id="run-opaque001", episode_id="episode-opaque001",
                pixels_rgb8=self.pixels,
                action_history=[{"action_id": "action-1", "button_mask": 0, "hold_frames": 1,
                                 "filename": "CANARY_ROM_FILE.gba"}],
            )

    def test_modes_bind_reward_and_hybrid_fields_to_explicit_provenance(self):
        reward = {"value": 1, "provenance": "privileged_oracle_reward", "method_id": "reward-channel-v1"}
        oracle_reward = self.payload(AccessMode.VISION_ORACLE_REWARD, reward=reward)
        self.assertEqual(oracle_reward["reward"]["provenance"], "privileged_oracle_reward")
        with self.assertRaises(AccessDenied):
            self.payload(AccessMode.HYBRID, reward=reward)
        with self.assertRaises(IsolationContractError):
            self.payload(AccessMode.HYBRID, hybrid_fields={"player_hp": 7})
        hybrid = self.payload(
            AccessMode.HYBRID,
            hybrid_fields={"player_hp": 7},
            hybrid_allowlist={"player_hp"},
            hybrid_policy_version="hybrid-policy-v1",
            hybrid_policy_sha256="a" * 64,
        )
        self.assertEqual(hybrid["hybrid_fields"]["player_hp"]["value"], 7)
        self.assertEqual(hybrid["hybrid_fields"]["player_hp"]["provenance"], "privileged_allowlisted")
        policy = {
            "policy_version": "hybrid-policy-v1", "policy_sha256": "a" * 64,
            "allowed_fields": ("player_hp",),
        }
        with self.assertRaises(AccessDenied):
            run_agent_worker(hybrid)
        receipt = run_agent_worker(hybrid, hybrid_policy=policy)
        self.assertEqual(receipt["access_mode"], "HYBRID")
        with self.assertRaises(AccessDenied):
            self.payload(AccessMode.ORACLE_ANALYSIS)

    def test_default_hybrid_policy_is_versioned_hashed_and_deny_by_default(self):
        policy = load_default_hybrid_policy()
        self.assertEqual(policy["policy_version"], "hybrid-default-v1")
        self.assertEqual(policy["allowed_fields"], ())
        self.assertEqual(len(policy["policy_sha256"]), 64)

    def test_versioned_access_schemas_are_closed_and_agent_evaluator_contracts_are_disjoint(self):
        schemas = ROOT / "packages" / "contracts" / "schemas" / "v1"
        agent = json.loads((schemas / "agent-input.schema.json").read_text(encoding="utf-8"))
        evaluator = json.loads((schemas / "oracle-evaluation.schema.json").read_text(encoding="utf-8"))
        session = json.loads((schemas / "session-access.schema.json").read_text(encoding="utf-8"))
        hybrid = json.loads((schemas / "hybrid-policy.schema.json").read_text(encoding="utf-8"))
        self.assertFalse(agent["additionalProperties"])
        self.assertFalse(evaluator["additionalProperties"])
        self.assertNotIn("ORACLE_ANALYSIS", agent["properties"]["access_mode"]["enum"])
        self.assertEqual(evaluator["properties"]["oracle_result"]["properties"]["provenance"]["const"], "oracle_eval")
        self.assertEqual(session["properties"]["valid_for_benchmark"]["type"], "boolean")
        self.assertTrue(hybrid["additionalProperties"] is False)

    def test_oracle_payload_is_separate_and_requires_closed_episode(self):
        _run, closed = self.closed_episode()
        values = {
            "evaluation_id": "eval-opaque001", "contestant_artifact_sha256": "a" * 64,
            "evaluator_version": "evaluator-v1",
            "oracle_result": {"value": 0, "provenance": "oracle_eval", "source_id": "oracle-source-v1"},
        }
        with self.assertRaises(AccessDenied):
            build_evaluator_payload(**values, closed_episode=None)
        payload = build_evaluator_payload(**values, closed_episode=closed)
        with self.assertRaises(AccessDenied):
            validate_agent_payload(payload)
        self.assertEqual(payload["oracle_result"]["provenance"], "oracle_eval")
        with self.assertRaises(AccessDenied):
            run_evaluator_worker(payload, closed_episode=None)
        receipt = run_evaluator_worker(payload, closed_episode=closed)
        self.assertEqual(receipt["provenance"], "oracle_eval")
        self.assertEqual(receipt["evaluation_id"], payload["evaluation_id"])

    def test_schema_validator_rejects_injected_info_prompt_logs_and_oracle_canaries(self):
        for key in ("info", "prompt", "logs", "filename", "cache", "embedding", "tool_result", "oracle_score"):
            with self.subTest(key=key):
                payload = self.payload()
                payload[key] = f"SYNTHETIC_CANARY_{key}"
                with self.assertRaises(AccessDenied):
                    validate_agent_payload(payload)

    def test_worker_is_a_protocol_receiver_not_a_simulated_policy(self):
        payload = self.payload()
        receipt = run_agent_worker(payload)
        self.assertEqual(receipt, {
            "schema_version": "1.0.0", "status": "INPUT_ACCEPTED",
            "message_id": payload["message_id"], "access_mode": "VISION_ONLY",
        })
        self.assertEqual(set(receipt), {"schema_version", "status", "message_id", "access_mode"})

    def test_agent_subprocess_receives_only_projected_message_and_minimal_runtime_context(self):
        payload = self.payload()
        original_run = subprocess.run
        with patch("pokegenesis.isolation.subprocess.run", wraps=original_run) as process:
            run_agent_worker(payload)
        argv = process.call_args.args[0]
        options = process.call_args.kwargs
        self.assertEqual(argv[1:3], ["-I", "-S"])
        self.assertTrue(argv[3].endswith("pg06_agent_worker.py"))
        self.assertEqual(set(options["env"]), {"SYSTEMROOT", "WINDIR", "PYTHONIOENCODING", "PYTHONUTF8"})
        self.assertEqual(set(json.loads(options["input"].decode("utf-8"))), set(payload))
        self.assertNotIn(str(Path.cwd()), options["cwd"])

    def test_worker_rejects_leakage_and_invalidates_the_trusted_run_directory(self):
        run = self.root / "active-run"
        run.mkdir()
        payload = self.payload()
        (run / "manifest.json").write_text(json.dumps({
            "status": "RUNNING", "access_mode": "VISION_ONLY",
            "run_id": payload["run_id"], "session_id": payload["episode_id"],
        }), encoding="utf-8")
        payload["info"] = "SYNTHETIC_CANARY_ORACLE_SCORE"
        with self.assertRaises(AccessDenied):
            run_agent_worker(payload, audit_run_dir=run)
        manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        audit = (run / "isolation-events.jsonl").read_text(encoding="utf-8")
        self.assertEqual(manifest["status"], "INVALID_LEAKAGE")
        self.assertEqual(manifest["invalidation"]["channel"], "info")
        self.assertNotIn("SYNTHETIC_CANARY", audit)

    def test_leak_invalidation_revokes_previously_issued_evaluator_capability(self):
        run, closed = self.closed_episode("revoked-run")
        invalidate_run_for_leakage(run, channel="evaluator_result")
        with self.assertRaises(AccessDenied):
            authorize_namespace(
                AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "read", closed_episode=closed,
            )

    def test_namespace_roles_block_reference_and_oracle_and_evaluator_is_post_episode_only(self):
        _run, closed = self.closed_episode("namespace-gate")
        denied = (
            (AccessRole.AGENT, Namespace.REFERENCE_ATLAS, "read"),
            (AccessRole.AGENT, Namespace.ORACLE_EVAL, "read"),
            (AccessRole.AGENT, Namespace.ORACLE_EVAL, "write"),
            (AccessRole.RESEARCHER, Namespace.ORACLE_EVAL, "read"),
        )
        for role, namespace, operation in denied:
            with self.subTest(role=role, namespace=namespace, operation=operation), self.assertRaises(AccessDenied):
                authorize_namespace(role, namespace, operation, closed_episode=closed)
        with self.assertRaises(AccessDenied):
            authorize_namespace(AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "read")
        self.assertEqual(
            authorize_namespace(AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "read", closed_episode=closed),
            (AccessRole.EVALUATOR, Namespace.ORACLE_EVAL),
        )

    def test_namespace_databases_are_physically_separate_and_agent_writes_reject_privileged_provenance(self):
        _run, closed = self.closed_episode("namespace-store")
        with open_namespace(self.root / "namespaces", AccessRole.AGENT, Namespace.OBSERVED_ATLAS, "read") as observed:
            observed_db = observed._store.database_path
        with open_namespace(self.root / "namespaces", AccessRole.AGENT, Namespace.AGENT_KNOWLEDGE, "write") as knowledge:
            knowledge_db = knowledge._store.database_path
            self.assertNotEqual(observed_db, knowledge_db)
            event = {
                "event_id": "event-canary001", "event_type": "knowledge_created", "schema_version": "1.0.0",
                "timestamp_utc": "2026-12-12T00:00:00Z", "source": "synthetic_test",
                "provenance": {"namespace": "oracle_eval"}, "payload": {"canary": "SYNTHETIC_ORACLE_CANARY"},
            }
            with self.assertRaises(AccessDenied):
                knowledge.append_event(event)
        oracle_event = {
            "event_id": "event-oracle-canary001", "event_type": "oracle_fixture", "schema_version": "1.0.0",
            "timestamp_utc": "2026-12-12T00:00:00Z", "source": "synthetic_evaluator_fixture",
            "provenance": {"namespace": "oracle_eval", "kind": "synthetic_fixture"},
            "payload": {"value": "SYNTHETIC_ORACLE_FILE_CANARY"},
        }
        with open_namespace(
            self.root / "namespaces", AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "write", closed_episode=closed
        ) as oracle:
            oracle.append_event(oracle_event)
            oracle_db = oracle._store.database_path
        with self.assertRaises(AccessDenied):
            open_namespace(self.root / "namespaces", AccessRole.AGENT, Namespace.ORACLE_EVAL, "read")
        with open_namespace(
            self.root / "namespaces", AccessRole.EVALUATOR, Namespace.ORACLE_EVAL, "read", closed_episode=closed
        ) as oracle_reader:
            self.assertEqual(oracle_reader.get_event("event-oracle-canary001")["payload"]["value"],
                             "SYNTHETIC_ORACLE_FILE_CANARY")
        with open_namespace(self.root / "namespaces", AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "write") as reference:
            reference_db = reference._store.database_path
        with self.assertRaises(AccessDenied):
            open_namespace(self.root / "namespaces", AccessRole.AGENT, Namespace.REFERENCE_ATLAS, "read")
        self.assertEqual(len({observed_db, knowledge_db, oracle_db, reference_db}), 4)
        self.assertEqual(len(list((self.root / "namespaces").rglob("events.sqlite3"))), 4)

    def test_leakage_invalidation_is_terminal_audited_and_excludes_benchmark(self):
        run = self.root / "run"
        run.mkdir()
        (run / "manifest.json").write_text(json.dumps({"status": "COMPLETED", "access_mode": "VISION_ONLY"}),
                                           encoding="utf-8")
        result = invalidate_run_for_leakage(run, channel="prompt")
        manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        audit = (run / "isolation-events.jsonl").read_text(encoding="utf-8")
        self.assertEqual(result["status"], "INVALID_LEAKAGE")
        self.assertFalse(manifest["access_control"]["valid_for_benchmark"])
        self.assertEqual(benchmark_eligibility(manifest), (False, "leakage_detected"))
        self.assertIn("run_invalidated_leakage", audit)
        self.assertNotIn("SYNTHETIC_ORACLE_CANARY", audit)

    def test_legacy_or_missing_mode_run_is_not_benchmark_eligible(self):
        self.assertEqual(
            benchmark_eligibility({"status": "COMPLETED", "valid_for_benchmark": True}),
            (False, "missing_or_invalid_access_mode"),
        )
        self.assertEqual(
            benchmark_eligibility({"status": "RUNNING", "access_mode": "VISION_ONLY", "valid_for_benchmark": True}),
            (False, "episode_not_completed"),
        )

    def test_benchmark_gate_requires_real_completed_agent_run_and_consistent_reward_mode(self):
        manifest = {
            "status": "COMPLETED", "access_control": {
                "valid_for_benchmark": True, "session_mode": "agent",
                "access_mode": "VISION_ONLY", "reward_provenance": "none",
            }, "simulated": False,
        }
        self.assertEqual(benchmark_eligibility(manifest), (True, None))
        oracle = {**manifest, "access_control": {
            **manifest["access_control"], "access_mode": "VISION_ORACLE_REWARD", "reward_provenance": "none",
        }}
        self.assertEqual(benchmark_eligibility(oracle), (False, "reward_provenance_conflicts_with_mode"))
        synthetic = {**manifest, "simulated": True}
        self.assertEqual(benchmark_eligibility(synthetic), (False, "simulation_status_not_real"))


if __name__ == "__main__":
    unittest.main()
