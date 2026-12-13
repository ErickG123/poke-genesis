import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pg21_live_campaign import _strategy_actions
from pokegenesis.campaign import (
    CampaignError,
    agent_view,
    build_campaign,
    evaluate_campaign,
)


class PG21CampaignTests(unittest.TestCase):
    def test_live_strategy_actions_have_equal_preregisterable_frame_budgets(self):
        actions = _strategy_actions(seed=20261214, hold_frames=32)
        self.assertEqual(set(actions), {"active", "passive", "random"})
        self.assertEqual({len(rows) for rows in actions.values()}, {4})
        self.assertEqual({sum(frames for _mask, frames in rows) for rows in actions.values()}, {128})
        self.assertEqual(actions["active"], [(64, 32), (16, 32), (128, 32), (32, 32)])
        self.assertEqual(actions["passive"], [(0, 32)] * 4)
        self.assertEqual(actions["random"], _strategy_actions(seed=20261214, hold_frames=32)["random"])

    def plan(self):
        return build_campaign(campaign_id="campaign-test", context_ids=["ctx-a1", "ctx-b2"], replicates=2,
                              frames_per_branch=300, branches_per_strategy=1, seed=42)

    def test_plan_is_balanced_across_strategies_and_contexts(self):
        plan = self.plan()
        self.assertEqual(plan["total_branch_assignments"], 12)
        for context in plan["contexts"]:
            self.assertEqual(sum(row["context_id"] == context for row in plan["assignments"]), 6)
        self.assertTrue(all(row["frame_budget"] == 300 for row in plan["assignments"]))
        self.assertEqual(len({row["branch_id"] for row in plan["assignments"]}), 12)

    def test_agent_view_excludes_private_questions_and_evaluation(self):
        view = agent_view(self.plan())
        self.assertNotIn("questions_private", view)
        self.assertNotIn("evaluation_blinding", view)
        self.assertIn("agent_task", view)

    def test_protocol_hash_tamper_is_detected(self):
        plan = self.plan()
        plan["assignments"][0]["frame_budget"] += 1
        with self.assertRaisesRegex(CampaignError, "hash does not match"):
            agent_view(plan)

    def test_human_readable_area_names_are_rejected(self):
        with self.assertRaisesRegex(CampaignError, "opaque ctx-"):
            build_campaign(campaign_id="campaign-test", context_ids=["Pallet Town grass"], replicates=1,
                           frames_per_branch=100, branches_per_strategy=1, seed=3)

    def test_empty_results_block_and_do_not_claim_absence(self):
        result = evaluate_campaign(self.plan(), [])
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["mechanic_conclusion"])
        self.assertIn("event absence is not evidence", result["limitations"][1])

    def test_synthetic_result_cannot_be_counted_as_gameplay(self):
        plan = self.plan()
        assignment = plan["assignments"][0]
        result = evaluate_campaign(plan, [{"assignment_id": assignment["assignment_id"], "branch_id": assignment["branch_id"],
            "mode": "VISION_ONLY", "simulated": True, "closed": True, "protocol_sha256": plan["protocol_sha256"],
            "evidence_refs": ["fixture"], "frames_consumed": 300, "commands_sent": 1,
            "effective_steps": 1, "effective_steps_provenance": "human_review"}])
        self.assertEqual(result["accepted_assignments"], 0)
        self.assertEqual(result["rejected"][0]["reason"], "missing_or_inconsistent_real_evidence")

    def test_real_result_requires_exact_budget_and_closed_branch(self):
        plan = self.plan()
        assignment = plan["assignments"][0]
        result_row = {"assignment_id": assignment["assignment_id"], "branch_id": assignment["branch_id"],
            "mode": "VISION_ONLY", "simulated": False, "closed": True, "protocol_sha256": plan["protocol_sha256"],
            "evidence_refs": ["ev-1"], "frames_consumed": 300, "commands_sent": 20,
            "effective_steps": 5, "effective_steps_provenance": "human_review"}
        result = evaluate_campaign(plan, [result_row])
        self.assertEqual(result["accepted_assignments"], 1)
        result_row["frames_consumed"] = 299
        self.assertEqual(evaluate_campaign(plan, [result_row])["accepted_assignments"], 0)

    def test_duplicate_assignment_result_is_reported_not_counted_twice(self):
        plan = self.plan()
        assignment = plan["assignments"][0]
        row = {"assignment_id": assignment["assignment_id"], "branch_id": assignment["branch_id"],
            "mode": "VISION_ONLY", "simulated": False, "closed": True, "protocol_sha256": plan["protocol_sha256"],
            "evidence_refs": ["ev-1"], "frames_consumed": 300, "commands_sent": 20,
            "effective_steps": 5, "effective_steps_provenance": "human_review"}
        result = evaluate_campaign(plan, [row, copy.deepcopy(row)])
        self.assertEqual(result["accepted_assignments"], 1)
        self.assertEqual(result["rejected"][0]["reason"], "unknown_or_duplicate_assignment")

    def test_unknown_effective_steps_remain_null_and_are_accepted_as_manifest_only(self):
        plan = self.plan()
        assignment = plan["assignments"][0]
        row = {"assignment_id": assignment["assignment_id"], "branch_id": assignment["branch_id"],
            "mode": "VISION_ONLY", "simulated": False, "closed": True,
            "protocol_sha256": plan["protocol_sha256"], "evidence_refs": ["ev-unknown"],
            "frames_consumed": 300, "commands_sent": 20, "effective_steps": None,
            "effective_steps_provenance": "unknown"}
        result = evaluate_campaign(plan, [row])
        self.assertEqual(result["accepted_assignments"], 1)
        self.assertIsNone(result["assignments"][0]["effective_steps"])
        self.assertEqual(result["assignments"][0]["effective_steps_provenance"], "unknown")

    def test_run_requires_explicit_vision_only_and_real_intent(self):
        plan = self.plan()
        plan["simulated"] = True
        import hashlib
        import json
        body = {key: value for key, value in plan.items() if key != "protocol_sha256"}
        plan["protocol_sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        with self.assertRaisesRegex(CampaignError, "real VISION_ONLY intent"):
            evaluate_campaign(plan, [])


if __name__ == "__main__":
    unittest.main()
