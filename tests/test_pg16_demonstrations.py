from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.demonstrations import (
    DemonstrationError,
    DemonstrationRegistry,
    NearestNeighborBehaviorCloning,
    action_mask_to_index,
    evaluate_curriculum_promotion,
    grouped_splits,
    validate_skill_card,
)
from pokegenesis.emulator import SyntheticEmulatorAdapter
from pokegenesis.sessions import SessionManager, SessionMode


class DemonstrationContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def _synthetic_manual_session(self, path: Path) -> None:
        adapter = SyntheticEmulatorAdapter()
        adapter.open()
        manager = SessionManager(adapter, path, mode=SessionMode.MANUAL,
                                 authority="manual-terminal")
        try:
            manager.start()
            manager.act(1, 2)
            manager.stop("fixture_complete")
        finally:
            adapter.close()

    def test_import_preserves_provenance_and_blocks_synthetic_training(self):
        session = self.root / "session"
        self._synthetic_manual_session(session)
        registry = DemonstrationRegistry(root=self.root / "private")
        card = registry.import_session(session, task_id="task-room-exit",
                                       task_version="v1", context="synthetic fixture",
                                       source_role="human", operator_id="operator-local",
                                       review_status="approved", reviewer_id="reviewer-local")
        self.assertEqual(card["source_role"], "human")
        self.assertEqual(card["action_count"], 1)
        self.assertTrue(card["simulated"])
        self.assertFalse(card["training_eligible"])
        self.assertIsNone(card["source_session_path"])
        self.assertFalse(any("pixels" in action for action in card["actions"]))
        stored = list((self.root / "private" / "cards" / "human").glob("*.json"))
        self.assertEqual(len(stored), 1)
        self.assertEqual(json.loads(stored[0].read_text(encoding="utf-8"))["demo_id"], card["demo_id"])

    def test_session_role_mismatch_is_rejected(self):
        session = self.root / "session"
        self._synthetic_manual_session(session)
        registry = DemonstrationRegistry(root=self.root / "private")
        with self.assertRaisesRegex(DemonstrationError, "does not match"):
            registry.import_session(session, task_id="task", task_version="v1",
                                    context="fixture", source_role="agent",
                                    operator_id="operator")

    def test_grouped_splits_are_deterministic_and_session_task_disjoint(self):
        cards = [
            {"demo_id": f"demo-{index}", "session_id": f"session-{index // 2}",
             "task_id": f"task-{index // 2}"}
            for index in range(8)
        ]
        first = grouped_splits(cards, seed="fixed-seed")
        second = grouped_splits(cards, seed="fixed-seed")
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "READY")
        locations = {}
        for split, ids in first["splits"].items():
            for demo_id in ids:
                locations[demo_id] = split
        self.assertEqual(set(first["splits"]), {"train", "validation", "test"})
        self.assertTrue(all(first["splits"].values()))
        for index in range(8):
            self.assertEqual(locations[f"demo-{index}"], locations[f"demo-{index ^ 1}"])
        self.assertEqual(set(locations), {card["demo_id"] for card in cards})
        self.assertEqual(len(first["split_manifest_sha256"]), 64)

    def test_split_preflight_blocks_insufficient_groups(self):
        result = grouped_splits([{"demo_id": "demo-1", "session_id": "session-1",
                                  "task_id": "task-1"}])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIsNone(result["split_manifest_sha256"])

    def test_synthetic_curriculum_evaluation_cannot_promote(self):
        result = evaluate_curriculum_promotion(
            {"stage_id": "stage-1", "task_id": "task-1",
             "minimum_success_rate": 0.8, "budget_steps": 100},
            {"simulated": True, "independent": True, "evidence_refs": ["fixture"],
             "episodes": [{"success": True, "steps": 5}],
             "independent_checks": [{"kind": "visual_terminal", "passed": True}]})
        self.assertFalse(result["promotion_allowed"])
        self.assertIn("evaluation_not_real", result["blockers"])

    def test_behavior_cloning_refuses_synthetic_data_and_unfitted_prediction(self):
        policy = NearestNeighborBehaviorCloning()
        frame = np.zeros((160, 240, 3), dtype=np.uint8)
        feature = policy._feature(frame)
        self.assertEqual(feature.shape, (16 * 24 * 3,))
        self.assertTrue(np.isfinite(feature).all())
        with self.assertRaisesRegex(DemonstrationError, "not fitted"):
            policy.predict(frame)
        with self.assertRaisesRegex(DemonstrationError, "synthetic"):
            policy.fit([frame], [0], demo_ids=["demo-fixture"], split="train",
                       split_manifest_sha256="a" * 64, source_role="human", simulated=True)

    def test_curriculum_requires_non_reward_check_and_explicit_outcome(self):
        result = evaluate_curriculum_promotion(
            {"stage_id": "stage-1", "task_id": "task-1",
             "minimum_success_rate": 0.8, "budget_steps": 100},
            {"simulated": False, "independent": True, "evidence_refs": ["eval-run"],
             "episodes": [{"success": None, "steps": 5}],
             "independent_checks": [{"kind": "return", "passed": True}]})
        self.assertFalse(result["promotion_allowed"])
        self.assertIsNone(result["success_rate"])
        self.assertIn("explicit_boolean_success_labels_required", result["blockers"])
        self.assertIn("independent_non_reward_checks_not_passed", result["blockers"])

    def test_skill_contract_distinguishes_learned_provenance(self):
        base = {"skill_id": "skill-open-door", "origin": "scripted",
                "preconditions": ["door_visible"], "postconditions": ["room_transition_observed"],
                "timeout_frames": 120, "fallback": ["stop_and_request_review"],
                "failure_modes": ["transition_not_observed"], "validation_refs": []}
        self.assertEqual(validate_skill_card(base)["origin"], "scripted")
        learned = {**base, "origin": "learned"}
        with self.assertRaisesRegex(DemonstrationError, "model_id"):
            validate_skill_card(learned)

    def test_manual_button_masks_map_only_to_discrete_single_button_actions(self):
        self.assertEqual(action_mask_to_index(0), 0)
        self.assertEqual(action_mask_to_index(1), 1)
        with self.assertRaisesRegex(DemonstrationError, "one discrete"):
            action_mask_to_index(3)


if __name__ == "__main__":
    unittest.main()
