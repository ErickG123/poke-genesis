import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from pokegenesis.scientist import STAGES, ScientistError, ScientistRun


def budget(**updates):
    value = {"cycles": 2, "steps": 100, "frames": 1000, "branches": 4, "wall_seconds": 60.0, "journal_bytes": 200_000}
    value.update(updates)
    return value


class ScientistRunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def run_new(self, **kwargs):
        return ScientistRun.create(self.root, "test-run", budget(), simulated=True, **kwargs)

    def test_journal_is_hash_linked_and_resumable(self):
        run = self.run_new()
        run.transition("question")
        resumed = ScientistRun.resume(run.directory)
        self.assertEqual(resumed.card["state"], "question")
        self.assertEqual(len(resumed.events), 2)
        row = json.loads(resumed.journal.read_text().splitlines()[0])
        row["payload"]["tampered"] = True
        resumed.journal.write_text(json.dumps(row) + "\n" + "\n".join(resumed.journal.read_text().splitlines()[1:]) + "\n")
        with self.assertRaisesRegex(ScientistError, "hash chain"):
            ScientistRun.resume(run.directory)

    def test_stage_order_cannot_skip(self):
        run = self.run_new()
        with self.assertRaisesRegex(ScientistError, "must follow"):
            run.transition("hypothesize")
        self.assertEqual(run.card["state"], "observe")

    def test_run_card_state_tampering_is_rejected_on_resume(self):
        run = self.run_new()
        card_path = run.directory / "run-card.json"
        card = json.loads(card_path.read_text(encoding="utf-8"))
        card["state"] = "publish"
        card_path.write_text(json.dumps(card), encoding="utf-8")
        with self.assertRaisesRegex(ScientistError, "metadata does not match"):
            ScientistRun.resume(run.directory)

    def test_question_scheduler_is_deterministic_and_deduplicates(self):
        run = self.run_new()
        run.transition("question")
        options = [
            {"question": "What changes?", "expected_information_gain_bits": 0.2, "novelty": 0.5, "feasibility": 0.9, "estimated_cost": 1},
            {"question": "Can it move?", "expected_information_gain_bits": 1.0, "novelty": 0.4, "feasibility": 0.7, "estimated_cost": 3},
        ]
        self.assertEqual(run.select_question(options)["question"], "Can it move?")
        self.assertEqual(run.select_question(options)["question"], "What changes?")

    def test_null_information_is_unknown_and_sorts_after_estimate(self):
        run = self.run_new()
        run.transition("question")
        options = [
            {"question": "Unknown", "expected_information_gain_bits": None, "novelty": 1, "feasibility": 1, "estimated_cost": 1},
            {"question": "Known", "expected_information_gain_bits": 0, "novelty": 0, "feasibility": 0, "estimated_cost": 99},
        ]
        self.assertEqual(run.select_question(options)["question"], "Known")

    def test_synthetic_evidence_must_be_marked(self):
        run = self.run_new()
        with self.assertRaisesRegex(ScientistError, "test_fixture"):
            run.record_observation(evidence_refs=["x"], provenance="visual_observation", simulated=True)
        run.record_observation(evidence_refs=["fixture-1"], provenance="test_fixture", simulated=True)
        self.assertEqual(run.events[-1]["payload"]["evidence_status"], "synthetic")

    def test_real_run_requires_evidence_refs_and_cannot_use_fixture(self):
        run = ScientistRun.create(self.root, "real-run", budget(), simulated=False)
        with self.assertRaisesRegex(ScientistError, "evidence refs"):
            run.record_observation(evidence_refs=[], provenance="visual_observation", simulated=False)
        with self.assertRaisesRegex(ScientistError, "non-fixture"):
            run.record_observation(evidence_refs=["x"], provenance="test_fixture", simulated=False)

    def test_budget_exhaustion_stops_and_logs(self):
        run = ScientistRun.create(self.root, "budget-run", budget(steps=2), simulated=True)
        run.consume(steps=2, frames=3)
        with self.assertRaisesRegex(ScientistError, "budget exhausted"):
            run.consume(steps=1)
        self.assertEqual(run.card["state"], "stopped")
        self.assertEqual(run.events[-1]["event_type"], "budget_exhausted")

    def test_frame_branch_and_elapsed_wall_budgets_are_enforced(self):
        run = ScientistRun.create(self.root, "resource-run", budget(frames=5, branches=2, wall_seconds=30.0), simulated=True)
        run.consume(frames=5, branches=2)
        run._active_started -= 31
        with self.assertRaisesRegex(ScientistError, "wall_seconds"):
            run.consume()
        self.assertEqual(run.card["state"], "stopped")

    def test_cycle_limit_completes_without_starting_an_extra_cycle(self):
        run = ScientistRun.create(self.root, "cycle-run", budget(cycles=1), simulated=True)
        for state in STAGES[1:]:
            run.transition(state)
        run.transition("complete")
        self.assertEqual(run.card["usage"]["cycles"], 1)
        self.assertEqual(run.card["state"], "complete")

    def test_pause_resume_is_journaled(self):
        run = self.run_new()
        run.transition("paused")
        resumed = ScientistRun.resume(run.directory)
        resumed.resume_after_pause()
        self.assertEqual(resumed.card["state"], "observe")
        self.assertEqual(resumed.events[-1]["event_type"], "resumed")

    def test_execution_is_blocked_without_registered_worker(self):
        run = self.run_new()
        for state in STAGES[1:4]:
            run.transition(state)
        with self.assertRaisesRegex(ScientistError, "no PG-17 isolated executor"):
            run.transition("experiment", {"execution_requested": True})
        self.assertEqual(run.card["state"], "blocked")
        self.assertEqual(run.events[-1]["event_type"], "execution_blocked")

    def test_real_executor_report_requires_three_real_equal_budget_arms(self):
        arms = {name: {"branch_id": name, "simulated": False, "frames": 16,
                       "steps": 1 if name == "noop_control" else 16,
                       "final_frame_sha256": "a" * 64}
                for name in ("scientist_policy", "random_policy", "noop_control")}
        report = {"simulated": False, "run_id": "test-run",
                  "results": [{"base_snapshot_id": "snapshot-1", "arms": arms}]}
        report["experiment_manifest_sha256"] = hashlib.sha256(
            json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        ScientistRun._validate_paired_report(report, 16, steps_per_arm=16,
                                             run_id="test-run", snapshot_id="snapshot-1")
        report["simulated"] = True
        with self.assertRaisesRegex(ScientistError, "real PG-17"):
            ScientistRun._validate_paired_report(report, 16)
        report["simulated"] = False
        report["experiment_manifest_sha256"] = hashlib.sha256(
            json.dumps({key: value for key, value in report.items() if key != "experiment_manifest_sha256"},
                       sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        arms["random_policy"]["frames"] = 15
        report["experiment_manifest_sha256"] = hashlib.sha256(
            json.dumps({key: value for key, value in report.items() if key != "experiment_manifest_sha256"},
                       sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        with self.assertRaisesRegex(ScientistError, "match the declared frame/step budgets"):
            ScientistRun._validate_paired_report(report, 16, steps_per_arm=16,
                                                 run_id="test-run", snapshot_id="snapshot-1")

    def test_live_cycle_fails_closed_in_synthetic_mode(self):
        run = self.run_new()
        with self.assertRaisesRegex(ScientistError, "non-simulated"):
            run.execute_paired_investigation(evidence_refs=["fixture"],
                observation={"snapshot_id": "s", "snapshot_sha256": "a" * 64,
                             "frame_index": 1, "frame_sha256": "b" * 64},
                question_candidates=[], executor=lambda _: None)
        self.assertEqual(run.card["state"], "observe")

    def test_report_is_created_once_from_journal(self):
        run = self.run_new()
        for state in STAGES[1:8]:
            run.transition(state)
        report = run.publish_report()
        self.assertTrue(report.is_file())
        self.assertIn(run.events[-2]["event_hash"], report.read_text(encoding="utf-8"))
        with self.assertRaises(FileExistsError):
            run.publish_report()

    def test_duplicate_run_id_does_not_overwrite(self):
        self.run_new()
        with self.assertRaises(FileExistsError):
            ScientistRun.create(self.root, "test-run", budget(), simulated=True)


if __name__ == "__main__":
    unittest.main()
