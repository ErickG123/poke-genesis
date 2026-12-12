"""PG-15 registry tests use synthetic metadata/artifact bytes only."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.model_registry import (
    ModelRegistry,
    summarize_episodes,
    training_preflight,
)


# Hypothetical schema input only: this function tests the positive branch but
# does not correspond to a real dataset, task, environment, or training run.
def eligible_manifest() -> dict:
    return {
        "run_id": "run-valid-synthetic",
        "mode": "VISION_ONLY",
        "task": {"status": "verified_visual", "evidence_refs": ["frame-task-a", "frame-task-b"]},
        "dataset": {"status": "approved", "simulated": False, "dataset_id": "dataset-contract-fixture",
                    "split_manifest_sha256": "a" * 64, "splits_verified": True,
                    "license_status": "user_owned", "access": "private"},
        "reward": {"status": "approved", "provenance": "intrinsic_visual", "version": "reward-v1"},
        "environment": {"status": "validated", "simulated": False, "version": "env-contract-fixture"},
        "framework": {"name": "test-framework", "version": "1.0", "lockfile_status": "verified"},
        "code_commit": "test-commit", "config_sha256": "b" * 64,
        "dirty_tree_sha256": "c" * 64,
        "hardware": {"cpu": "synthetic", "ram_bytes": 1024, "gpu": "none"},
        "seeds": [11, 22, 33],
        "budget": {"total_steps": 1000, "wall_seconds": 120, "checkpoint_bytes": 1000000},
    }


class PG15ModelRegistryTests(unittest.TestCase):
    def test_preflight_fails_closed_without_real_task_dataset_reward_backend(self) -> None:
        result = training_preflight({"run_id": "run-blocked", "mode": "VISION_ONLY"})
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["eligible"])
        self.assertFalse(result["training_started"])
        self.assertIn("real_approved_dataset_missing", result["blockers"])
        self.assertIn("approved_reward_missing", result["blockers"])

    def test_preflight_requires_three_unique_seeds_finite_budget_and_vision_only(self) -> None:
        manifest = eligible_manifest()
        manifest["seeds"] = [1, 1, 2]
        manifest["budget"]["wall_seconds"] = 0
        manifest["mode"] = "HYBRID"
        result = training_preflight(manifest)
        self.assertIn("three_distinct_integer_seeds_required", result["blockers"])
        self.assertIn("finite_step_time_and_storage_budgets_required", result["blockers"])
        self.assertIn("agent_training_requires_vision_only", result["blockers"])
        self.assertFalse(result["training_started"])

    def test_only_fully_gated_manifest_becomes_eligible_and_does_not_start(self) -> None:
        result = training_preflight(eligible_manifest())
        self.assertEqual(result["status"], "ELIGIBLE_FOR_EXPLICIT_START")
        self.assertTrue(result["eligible"])
        self.assertFalse(result["training_started"])

    def test_blocked_run_registry_is_append_only_and_cannot_claim_completion(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            registry = ModelRegistry(directory)
            manifest = {"run_id": "run-blocked", "mode": "VISION_ONLY", "status": "BLOCKED",
                        "preflight": {"eligible": True, "status": "ELIGIBLE_FOR_EXPLICIT_START"}}
            path = registry.append_training_run(manifest)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["preflight"]["status"], "BLOCKED")
            self.assertTrue(path.is_relative_to(Path(directory).resolve()))
            with self.assertRaises(FileExistsError):
                registry.append_training_run(manifest)
            with self.assertRaisesRegex(ValueError, "no training executor"):
                registry.append_training_run({**manifest, "run_id": "run-fake-complete", "status": "COMPLETED"})

    def test_model_card_hash_registration_and_verification_never_deserializes_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "model.safetensors"
            artifact.write_bytes(b"synthetic-test-checkpoint-bytes-not-a-real-model")
            card = {"model_id": "model-test", "version": "v1", "algorithm": "test-only",
                    "framework": {"name": "none", "version": "none"},
                    "training_run_ids": [], "dataset_id": "dataset-synthetic",
                    "environment_id": "env-synthetic", "mode": "VISION_ONLY",
                    "status": "untrained", "metrics": None,
                    "limitations": ["synthetic bytes, no model training"]}
            registry = ModelRegistry(root)
            card_path = registry.register_model(card, artifact)
            verified = registry.verify_registered_model(card_path)
            self.assertEqual(verified["status"], "PASS")
            self.assertFalse(verified["artifact_loaded"])
            self.assertFalse(verified["deserialization_performed"])
            artifact.write_bytes(b"tampered synthetic bytes")
            self.assertEqual(registry.verify_registered_model(card_path)["status"], "FAIL")

    def test_pickle_format_and_outside_paths_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            pt_file = root / "unsafe.pt"
            pt_file.write_bytes(b"not loaded")
            registry = ModelRegistry(root)
            card = {"model_id": "model-1", "version": "v1", "algorithm": "none",
                    "framework": {}, "training_run_ids": [], "dataset_id": "dataset-1",
                    "environment_id": "env-1", "mode": "VISION_ONLY", "status": "untrained",
                    "metrics": None, "limitations": []}
            with self.assertRaisesRegex(ValueError, "safetensors or ONNX"):
                registry.register_model(card, pt_file)
            with self.assertRaisesRegex(ValueError, "cannot register trained/evaluated"):
                registry.register_model({**card, "status": "trained", "metrics": {"success_rate": 0.5}}, pt_file)
            safe_file = Path(outside) / "outside.onnx"
            safe_file.write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError, "under the private"):
                registry.register_model(card, safe_file)

    def test_episode_summary_keeps_unknown_success_and_provenance(self) -> None:
        rows = [{"episode_id": f"episode-synthetic-{index}", "seed": index,
                 "return": float(index), "length": 10 + index,
                 "success": None, "simulated": True} for index in range(3)]
        result = summarize_episodes(rows)
        self.assertEqual(result["episode_count"], 3)
        self.assertEqual(result["return_mean"], 1.0)
        self.assertIsNone(result["success_rate"])
        self.assertEqual(result["simulated"], True)
        self.assertFalse(result["mixed_simulation_provenance"])

    def test_episode_summary_rejects_duplicate_ids_and_mixed_provenance_is_explicit(self) -> None:
        row = {"episode_id": "episode-1", "seed": 1, "return": 0.0,
               "length": 1, "success": False, "simulated": True}
        with self.assertRaisesRegex(ValueError, "unique"):
            summarize_episodes([row, row])
        result = summarize_episodes([row, {**row, "episode_id": "episode-2", "seed": 2,
                                          "simulated": False}])
        self.assertIsNone(result["simulated"])
        self.assertTrue(result["mixed_simulation_provenance"])


if __name__ == "__main__":
    unittest.main()
