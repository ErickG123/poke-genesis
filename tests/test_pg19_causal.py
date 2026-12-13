from __future__ import annotations

import copy
import unittest

from pokegenesis.causal import (
    CausalError,
    create_experiment_plan,
    evaluate_experiment,
    propose_candidates,
    propose_hypothesis,
    rank_candidates,
)


def event(event_id: str, episode: str, role: str, value: str, *, simulated: bool = True,
          mode: str = "VISION_ONLY", provenance_kind: str = "visual_observation") -> dict:
    return {
        "event_id": event_id, "event_type": "observation", "schema_version": "1.0.0",
        "timestamp_utc": "2026-12-12T20:00:00Z", "monotonic_ns": None,
        "run_id": "run-test", "episode_id": episode, "step_id": None,
        "frame_id": f"frame-{episode}-{event_id}", "branch_id": None, "correlation_id": None,
        "source": "test-observer", "severity": "info",
        "provenance": {"kind": provenance_kind if provenance_kind == "oracle" else ("test_fixture" if simulated else provenance_kind), "mode": mode},
        "payload": {"pg19_role": role, "value": value, "context_id": "context-a",
                    "evidence_ref": f"evidence-{event_id}", "simulated": simulated,
                    "evidence_status": "synthetic" if simulated else "observed"},
    }


def hypothesis() -> dict:
    return propose_hypothesis(context="test context", intervention="left input",
                              outcome="avatar moved left", evidence_refs=["frame-a", "frame-b"],
                              source_event_ids=["event-a", "event-b"], simulated=True)


class PG19CausalTests(unittest.TestCase):
    def test_recurring_observed_pairs_propose_association_not_causality(self) -> None:
        events = []
        for index in range(2):
            events.extend([
                event(f"action-{index}", f"episode-{index}", "action", "press-left"),
                event(f"outcome-{index}", f"episode-{index}", "outcome", "position-shift"),
            ])
        rows = propose_candidates(events, synthetic_test_mode=True)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "proposed")
        self.assertEqual(rows[0]["evidence_kind"], "association_candidate")
        self.assertFalse(rows[0]["causal_claim"])
        self.assertTrue(rows[0]["simulated"])
        self.assertEqual(rows[0]["association_summary"]["joint_episodes"], 2)
        self.assertIsNone(rows[0]["association_summary"]["surprise_estimate"])

    def test_one_episode_does_not_pass_minimum_recurrence(self) -> None:
        rows = propose_candidates([
            event("action", "episode-1", "action", "press-left"),
            event("outcome", "episode-1", "outcome", "position-shift"),
        ], synthetic_test_mode=True)
        self.assertEqual(rows, [])

    def test_candidate_reports_observed_contrast_without_calling_it_controlled(self) -> None:
        events = []
        for index, action in enumerate(("press-left", "press-left", "noop")):
            events.extend([
                event(f"a-{index}", f"episode-{index}", "action", action),
                event(f"o-{index}", f"episode-{index}", "outcome", "position-shift"),
            ])
        rows = propose_candidates(events, synthetic_test_mode=True)
        left_candidate = next(row for row in rows if row["intervention"] == "press-left")
        self.assertEqual(left_candidate["association_summary"]["joint_episodes"], 2)
        self.assertEqual(left_candidate["association_summary"]["outcome_without_intervention_episodes"], 1)

    def test_candidate_generation_rejects_simulated_and_privileged_sources(self) -> None:
        with self.assertRaisesRegex(CausalError, "synthetic"):
            propose_candidates([event("a", "episode-1", "action", "x", simulated=True)])
        with self.assertRaisesRegex(CausalError, "privileged"):
            propose_candidates([event("o", "episode-1", "outcome", "y", provenance_kind="oracle")])

    def test_candidate_generation_requires_vision_only(self) -> None:
        with self.assertRaisesRegex(CausalError, "VISION_ONLY"):
            propose_candidates([event("a", "episode-1", "action", "x", mode="HYBRID")])

    def test_synthetic_fixture_cannot_masquerade_as_observed(self) -> None:
        row = event("a", "episode-1", "action", "x")
        row["payload"]["evidence_status"] = "observed"
        with self.assertRaisesRegex(CausalError, "test_fixture"):
            propose_candidates([row], synthetic_test_mode=True)

    def test_rank_is_stable_and_keeps_information_unknown(self) -> None:
        first = hypothesis()
        second = {**hypothesis(), "hypothesis_id": "hyp-second"}
        criteria = {
            first["hypothesis_id"]: {"uncertainty": .8, "novelty": .7, "feasibility": .9,
                                     "estimated_cost": 5, "expected_information_gain_bits": None},
            "hyp-second": {"uncertainty": .2, "novelty": .3, "feasibility": .8,
                           "estimated_cost": 2, "expected_information_gain_bits": 1.2},
        }
        ranked = rank_candidates([first, second], criteria)
        self.assertEqual(ranked[0]["hypothesis_id"], "hyp-second")
        self.assertIsNone(ranked[1]["ranking"]["expected_information_gain_bits"])
        self.assertIn("not calibrated", ranked[1]["ranking"]["method"])

    def test_plan_is_balanced_preregistered_and_seed_deterministic(self) -> None:
        row = hypothesis()
        kwargs = {"control": "no input", "confounders": ["camera scroll", "camera scroll"],
                  "sample_size_per_arm": 20, "independent_replicates": 2, "max_steps": 500,
                  "max_wall_seconds": 90, "assignment_seed": 42}
        left = create_experiment_plan(row, **kwargs)
        right = create_experiment_plan(row, **kwargs)
        self.assertEqual(left, right)
        self.assertEqual(left["assignment_order"].count("treatment"), 20)
        self.assertEqual(left["assignment_order"].count("control"), 20)
        self.assertEqual(len(left["assignments_by_replicate"]), 2)
        self.assertEqual(left["assignments_by_replicate"][0]["assignment_order"].count("treatment"), 10)
        self.assertFalse(left["execution_started"])
        self.assertEqual(left["confounders"], ["camera scroll"])

    def test_plan_rejects_unlimited_budget_and_non_proposed_claim(self) -> None:
        with self.assertRaises(CausalError):
            create_experiment_plan(hypothesis(), control="none", confounders=[],
                                   sample_size_per_arm=5, independent_replicates=2, max_steps=10,
                                   max_wall_seconds=float("inf"), assignment_seed=1)
        invalid = {**hypothesis(), "causal_claim": True}
        with self.assertRaisesRegex(CausalError, "non-causal"):
            create_experiment_plan(invalid, control="none", confounders=[],
                                   sample_size_per_arm=5, independent_replicates=2, max_steps=10,
                                   max_wall_seconds=10, assignment_seed=1)
        with self.assertRaisesRegex(CausalError, "divide evenly"):
            create_experiment_plan(hypothesis(), control="none", confounders=[],
                                   sample_size_per_arm=5, independent_replicates=2, max_steps=10,
                                   max_wall_seconds=10, assignment_seed=1)

    def test_plan_requires_explicit_simulation_and_valid_direction(self) -> None:
        missing_flag = {key: value for key, value in hypothesis().items() if key != "simulated"}
        with self.assertRaisesRegex(CausalError, "simulated"):
            create_experiment_plan(missing_flag, control="none", confounders=[],
                                   sample_size_per_arm=10, independent_replicates=2, max_steps=10,
                                   max_wall_seconds=10, assignment_seed=1)
        invalid_direction = {**hypothesis(), "predicted_direction": "maybe"}
        with self.assertRaisesRegex(CausalError, "predicted_direction"):
            create_experiment_plan(invalid_direction, control="none", confounders=[],
                                   sample_size_per_arm=10, independent_replicates=2, max_steps=10,
                                   max_wall_seconds=10, assignment_seed=1)

    def test_strong_replicated_synthetic_effect_is_marked_simulated(self) -> None:
        plan = create_experiment_plan(hypothesis(), control="no input", confounders=["camera"],
                                      sample_size_per_arm=40, independent_replicates=2,
                                      max_steps=1000, max_wall_seconds=120, assignment_seed=2,
                                      minimum_effect=.1)
        result = evaluate_experiment(plan, {
            "treatment": {"successes": 36, "failures": 4, "missing": 0},
            "control": {"successes": 12, "failures": 28, "missing": 0},
            "independent_replicates": 2, "preregistered": True,
            "confounders_controlled": True, "separate_sessions": True,
            "assignment_adherence": True, "protocol_sha256": plan["protocol_sha256"],
            "simulated": True,
        })
        self.assertEqual(result["status"], "supported")
        self.assertTrue(result["simulated"])
        self.assertGreater(result["newcombe_wilson_interval"][0], .1)

    def test_unknown_direction_supports_a_replicated_effect_in_either_direction(self) -> None:
        plan = create_experiment_plan(hypothesis(), control="no input", confounders=["camera"],
                                      sample_size_per_arm=100, independent_replicates=2,
                                      max_steps=1000, max_wall_seconds=120, assignment_seed=3,
                                      minimum_effect=.2)
        result = evaluate_experiment(plan, {
            "treatment": {"successes": 10, "failures": 90, "missing": 0},
            "control": {"successes": 70, "failures": 30, "missing": 0},
            "independent_replicates": 2, "preregistered": True,
            "confounders_controlled": True, "separate_sessions": True,
            "assignment_adherence": True, "protocol_sha256": plan["protocol_sha256"],
            "simulated": True,
        })
        self.assertEqual(result["status"], "supported")
        self.assertLess(result["newcombe_wilson_interval"][1], -.2)

    def test_replicated_interval_inside_equivalence_band_refutes_unknown_difference(self) -> None:
        plan = create_experiment_plan(hypothesis(), control="no input", confounders=["camera"],
                                      sample_size_per_arm=100, independent_replicates=2,
                                      max_steps=1000, max_wall_seconds=120, assignment_seed=3,
                                      minimum_effect=.2)
        result = evaluate_experiment(plan, {
            "treatment": {"successes": 50, "failures": 50, "missing": 0},
            "control": {"successes": 50, "failures": 50, "missing": 0},
            "independent_replicates": 2, "preregistered": True,
            "confounders_controlled": True, "separate_sessions": True,
            "assignment_adherence": True, "protocol_sha256": plan["protocol_sha256"],
            "simulated": True,
        })
        self.assertEqual(result["status"], "refuted")
        self.assertGreater(result["newcombe_wilson_interval"][0], -.2)
        self.assertLess(result["newcombe_wilson_interval"][1], .2)

    def test_underpowered_missing_or_unreplicated_results_are_inconclusive(self) -> None:
        plan = create_experiment_plan(hypothesis(), control="no input", confounders=[],
                                      sample_size_per_arm=40, independent_replicates=2,
                                      max_steps=1000, max_wall_seconds=120, assignment_seed=2)
        result = evaluate_experiment(plan, {
            "treatment": {"successes": 2, "failures": 3, "missing": 3},
            "control": {"successes": 1, "failures": 4, "missing": 3},
            "independent_replicates": 1, "preregistered": False,
            "confounders_controlled": False, "separate_sessions": False,
            "assignment_adherence": False, "protocol_sha256": plan["protocol_sha256"],
        })
        self.assertEqual(result["status"], "inconclusive")
        self.assertFalse(result["design_ready"])
        self.assertFalse(result["data_ready"])
        self.assertEqual(result["missing_fraction"], .375)

    def test_unreferenced_real_results_cannot_support_a_claim(self) -> None:
        plan = create_experiment_plan(hypothesis(), control="no input", confounders=[],
                                      sample_size_per_arm=40, independent_replicates=2,
                                      max_steps=1000, max_wall_seconds=120, assignment_seed=2)
        result = evaluate_experiment(plan, {
            "treatment": {"successes": 36, "failures": 4, "missing": 0},
            "control": {"successes": 12, "failures": 28, "missing": 0},
            "independent_replicates": 2, "preregistered": True,
            "confounders_controlled": True, "separate_sessions": True,
            "assignment_adherence": True, "protocol_sha256": plan["protocol_sha256"],
            "simulated": False, "mode": "VISION_ONLY", "run_ids": [], "evidence_refs": [],
        })
        self.assertEqual(result["status"], "inconclusive")
        self.assertFalse(result["design_ready"])

    def test_protocol_tampering_is_detected(self) -> None:
        plan = create_experiment_plan(hypothesis(), control="no input", confounders=[],
                                      sample_size_per_arm=10, independent_replicates=2,
                                      max_steps=100, max_wall_seconds=20, assignment_seed=2)
        mutated = copy.deepcopy(plan)
        mutated["control"] = "different control"
        with self.assertRaisesRegex(CausalError, "hash"):
            evaluate_experiment(mutated, {})


if __name__ == "__main__":
    unittest.main()
