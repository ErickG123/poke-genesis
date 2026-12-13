import unittest

from pokegenesis.progression import (
    ProgressionError,
    build_progression_plan,
    compare_observed_runs,
    observed_coverage,
)


class PG23ProgressionTests(unittest.TestCase):
    def tasks(self):
        return [
            {"target_id": "target-a", "kind": "explore", "priority": 0.8, "estimated_frames": 100,
             "estimated_wall_seconds": 10, "preconditions_reviewed": True, "preconditions": [], "observed_status": "unknown"},
            {"target_id": "target-b", "kind": "gym", "priority": 1, "estimated_frames": 20,
             "estimated_wall_seconds": 3, "preconditions_reviewed": False, "preconditions": [], "observed_status": "unknown"},
            {"target_id": "target-c", "kind": "capture", "priority": 0.7, "estimated_frames": 80,
             "estimated_wall_seconds": 8, "preconditions_reviewed": True,
             "preconditions": [{"precondition_id": "pre-x", "status": "unknown"}], "observed_status": "unknown"},
        ]

    def plan(self, **kwargs):
        return build_progression_plan(campaign_id="journey-1", targets=kwargs.pop("targets", self.tasks()),
            max_tasks=kwargs.pop("max_tasks", 3), max_frames=kwargs.pop("max_frames", 150),
            max_branches=kwargs.pop("max_branches", 3), max_wall_seconds=kwargs.pop("max_wall_seconds", 30), **kwargs)

    def test_scheduler_prioritizes_ready_tasks_and_blocks_unknown_preconditions(self):
        plan = self.plan()
        self.assertEqual([item["target_id"] for item in plan["tasks"]], ["target-a"])
        self.assertEqual({item["target_id"] for item in plan["deferred"]}, {"target-b", "target-c"})
        self.assertEqual(plan["deferred"][0]["schedule_status"], "blocked_unknown_or_unsatisfied_precondition")

    def test_budget_limits_frames_branches_tasks_and_wall(self):
        plan = self.plan(max_tasks=2, max_frames=50, max_branches=1, max_wall_seconds=5)
        self.assertEqual(plan["tasks"], [])
        by_target = {item["target_id"]: item["schedule_status"] for item in plan["deferred"]}
        self.assertEqual(by_target["target-a"], "budget_exhausted")

    def test_plan_never_claims_coverage_or_reference_lookup(self):
        plan = self.plan()
        self.assertIsNone(plan["coverage_denominator"])
        self.assertEqual(plan["denominator_status"], "unknown_unless_caller_supplies_verified_scope")
        self.assertFalse(plan["reference_atlas_query_enabled"])

    def test_complete_target_requires_real_reviewed_refs(self):
        targets = self.tasks()[:1]
        targets[0]["observed_status"] = "complete"
        with self.assertRaisesRegex(ProgressionError, "real reviewed evidence"):
            self.plan(targets=targets)

    def test_completed_target_is_skipped_only_after_evidence(self):
        targets = self.tasks()[:1]
        targets[0].update({"observed_status": "complete", "review_status": "reviewed", "simulated": False, "evidence_refs": ["ev-a"]})
        self.assertEqual(self.plan(targets=targets)["tasks"], [])

    def test_observed_blocked_target_is_never_scheduled(self):
        targets = self.tasks()[:1]
        targets[0]["observed_status"] = "blocked"
        self.assertEqual(self.plan(targets=targets)["tasks"], [])

    def test_unknown_denominator_stays_unknown_and_synthetic_never_counts(self):
        records = [
            {"target_id": "target-a", "namespace": "observed", "review_status": "reviewed", "simulated": False, "evidence_refs": ["ev-a"]},
            {"target_id": "target-b", "namespace": "observed", "review_status": "reviewed", "simulated": True, "evidence_refs": ["fixture"]},
        ]
        result = observed_coverage(records)
        self.assertEqual(result["numerator"], 1)
        self.assertIsNone(result["denominator"])
        self.assertIsNone(result["fraction"])

    def test_explicit_denominator_returns_scoped_fraction(self):
        records = [{"target_id": "target-a", "namespace": "observed", "review_status": "reviewed", "simulated": False, "evidence_refs": ["ev-a"]}]
        self.assertEqual(observed_coverage(records, ["target-a", "target-b"])["fraction"], 0.5)

    def test_denominator_must_be_a_list_not_a_string(self):
        with self.assertRaisesRegex(ProgressionError, "list of IDs"):
            observed_coverage([], "target-a")

    def test_snapshot_diff_reports_ids_without_merging_or_reference(self):
        before = {"namespace": "observed", "simulated": False, "version": "v1", "records": [{"target_id": "target-a", "x": 1}]}
        after = {"namespace": "observed", "simulated": False, "version": "v2", "records": [{"target_id": "target-a", "x": 2}, {"target_id": "target-c"}]}
        diff = compare_observed_runs(before, after)
        self.assertEqual(diff["added_ids"], ["target-c"])
        self.assertEqual(diff["changed_ids"], ["target-a"])
        self.assertFalse(diff["merged"])

    def test_reference_or_synthetic_snapshot_comparison_is_rejected(self):
        snapshot = {"namespace": "reference_atlas", "simulated": False, "version": "v1", "records": []}
        with self.assertRaisesRegex(ProgressionError, "only real observed"):
            compare_observed_runs(snapshot, snapshot)

    def test_malformed_snapshot_rows_are_rejected(self):
        snapshot = {"namespace": "observed", "simulated": False, "version": "v1", "records": ["target-a"]}
        with self.assertRaisesRegex(ProgressionError, "opaque target IDs"):
            compare_observed_runs(snapshot, snapshot)

    def test_campaign_task_ids_do_not_accept_area_names(self):
        targets = self.tasks()[:1]
        targets[0]["target_id"] = "Viridian Forest"
        with self.assertRaisesRegex(ProgressionError, "opaque"):
            self.plan(targets=targets)

    def test_target_container_must_be_an_array_of_objects(self):
        with self.assertRaisesRegex(ProgressionError, "JSON array"):
            self.plan(targets={"target_id": "target-a"})


if __name__ == "__main__":
    unittest.main()
