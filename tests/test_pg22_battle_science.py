import copy
import unittest

from pokegenesis.battle_science import (
    BattleScienceError,
    agent_battle_view,
    build_battle_plan,
    summarize_battle_trials,
    validate_trial,
)


class PG22BattleScienceTests(unittest.TestCase):
    def plan(self):
        return build_battle_plan(plan_id="battle-plan", contexts=["ctx-one"],
            visible_options={"ctx-one": ["opt-a", "opt-b"]}, trials_per_option=2, frame_budget=600, seed=11)

    def record(self, plan, index=0, **changes):
        trial = plan["trials"][index]
        row = {"trial_id": trial["trial_id"], "run_id": f"run-{index}", "context_id": trial["context_id"],
            "visible_option_id": trial["visible_option_id"], "mode": "VISION_ONLY", "simulated": True,
            "provenance": "test_fixture",
            "closed": True, "frames_consumed": 600, "observation": "damage_change_observed",
            "initial_hp_bar_ratio": 0.8, "hp_bar_ratio": 0.5, "visible_level": None,
            "turn_index": 1, "adversary_observed_id": "unknown", "visible_status": None,
            "observed_text": None, "evidence_refs": [f"frame-{index}"]}
        row.update(changes)
        return row

    def test_plan_randomizes_opaque_visible_options_without_mechanics(self):
        plan = self.plan()
        self.assertEqual(len(plan["trials"]), 4)
        self.assertTrue(all(item["journey_required"] and item["rewind_allowed"] is False for item in plan["trials"]))
        self.assertIsNone(summarize_battle_trials(plan, [])["effectiveness_relation"])

    def test_agent_view_omits_outcome_contract(self):
        view = agent_battle_view(self.plan())
        self.assertNotIn("outcome_contract", view)
        self.assertNotIn("claim_policy", view)
        self.assertIn("Do not rewind", view["task"])

    def test_protocol_tampering_is_rejected(self):
        plan = self.plan()
        plan["trials"][0]["frame_budget"] += 1
        with self.assertRaisesRegex(BattleScienceError, "hash does not match"):
            validate_trial(plan, self.record(plan))

    def test_privileged_exact_hp_and_type_fields_are_rejected(self):
        plan = self.plan()
        for key in ("oracle_hp", "exact_hp", "type_effectiveness", "hidden_state"):
            with self.subTest(key=key), self.assertRaisesRegex(BattleScienceError, "privileged or exact"):
                validate_trial(plan, self.record(plan, **{key: 20}))

    def test_visual_hp_stays_ratio_and_unknown_is_allowed(self):
        plan = self.plan()
        self.assertIsNone(validate_trial(plan, self.record(plan, hp_bar_ratio=None), synthetic_test_mode=True)["hp_bar_ratio"])
        with self.assertRaisesRegex(BattleScienceError, "visual ratio"):
            validate_trial(plan, self.record(plan, hp_bar_ratio=20), synthetic_test_mode=True)

    def test_synthetic_results_are_rejected(self):
        plan = self.plan()
        result = summarize_battle_trials(plan, [self.record(plan, simulated=True)])
        self.assertEqual(result["accepted_trials"], 0)
        self.assertEqual(result["status"], "blocked")

    def test_unregistered_or_unclosed_or_budget_mismatch_rejected(self):
        plan = self.plan()
        for changes in ({"trial_id": "unknown"}, {"closed": False}, {"frames_consumed": 599}):
            with self.subTest(changes=changes), self.assertRaises(BattleScienceError):
                validate_trial(plan, self.record(plan, **changes))

    def test_summary_is_descriptive_and_never_causal(self):
        plan = self.plan()
        rows = [self.record(plan, 0), self.record(plan, 1)]
        result = summarize_battle_trials(plan, rows, synthetic_test_mode=True)
        self.assertEqual(result["accepted_trials"], 2)
        self.assertTrue(result["simulated"])
        self.assertFalse(result["causal_claim"])
        self.assertIsNone(result["effectiveness_relation"])
        self.assertIsNone(result["exact_hp"])

    def test_duplicate_trial_is_not_counted_twice(self):
        plan = self.plan()
        row = self.record(plan)
        result = summarize_battle_trials(plan, [row, copy.deepcopy(row)], synthetic_test_mode=True)
        self.assertEqual(result["accepted_trials"], 1)
        self.assertEqual(result["rejected"][0]["reason"], "duplicate_trial")

    def test_repeated_trials_in_one_run_do_not_count_as_independent_replication(self):
        plan = self.plan()
        row_a = self.record(plan, 0, run_id="same-run")
        row_b = self.record(plan, 2, run_id="same-run")
        summary = summarize_battle_trials(plan, [row_a, row_b], synthetic_test_mode=True)
        option = row_a["visible_option_id"]
        self.assertFalse(summary["by_visible_option"][option]["replication_ready"])


if __name__ == "__main__":
    unittest.main()
