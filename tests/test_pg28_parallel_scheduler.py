from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

from pokegenesis.training_parallel import (
    ParallelTrainingScheduler,
    SchedulerController,
    SchedulerError,
    WorkerBudget,
    WorkerRequest,
    derive_seed,
    validate_worker_manifest,
    verify_hash_journal,
)

CODE_COMMIT = "a" * 40
CONFIG_SHA256 = "b" * 64


def request(worker_id: str, kind: str = "synthetic_probe", *, priority: int = 0,
            steps: int = 3, memory_bytes: int = 8 * 1024 * 1024) -> WorkerRequest:
    return WorkerRequest(worker_id, f"variant-{worker_id}", kind,
                         WorkerBudget(steps, 10, 1, memory_bytes, 1024 * 1024), priority)


def scheduler(root: Path, run_id: str, *, max_workers: int = 2,
              max_restarts: int = 0, delay: float = 0.01) -> ParallelTrainingScheduler:
    return ParallelTrainingScheduler(private_root=root, run_id=run_id, base_seed=28,
                                     code_commit=CODE_COMMIT, config_sha256=CONFIG_SHA256,
                                     dirty_tree_sha256="c" * 64,
                                     max_workers=max_workers, minimum_free_ram_bytes=0,
                                     minimum_free_disk_bytes=0, max_restarts=max_restarts,
                                     step_delay_seconds=delay, heartbeat_timeout_seconds=5)


class ParallelSchedulerTests(unittest.TestCase):
    def test_worker_requests_are_allowlisted_and_seeds_are_reproducible(self):
        self.assertEqual(derive_seed(12, "run-pg28-a", "worker-1"),
                         derive_seed(12, "run-pg28-a", "worker-1"))
        self.assertNotEqual(derive_seed(12, "run-pg28-a", "worker-1"),
                            derive_seed(12, "run-pg28-a", "worker-2"))
        with self.assertRaisesRegex(SchedulerError, "not registered"):
            request("agent", "ppo_training").validate()
        with self.assertRaisesRegex(SchedulerError, "max_steps"):
            WorkerRequest("worker", "variant", "synthetic_probe",
                          WorkerBudget(0, 1, 1, 1024, 1024)).validate()
        valid = request("worker-safe").manifest(run_id="run-pg28-validation", base_seed=28,
                                                 code_commit=CODE_COMMIT, config_sha256=CONFIG_SHA256,
                                                 dirty_tree_sha256="c" * 64, attempt=0)
        self.assertTrue(validate_worker_manifest(valid)["simulated"])
        with self.assertRaisesRegex(SchedulerError, "game-data-free"):
            validate_worker_manifest({**valid, "rom_sha256": "d" * 64})

    def test_spawn_workers_have_separate_namespaces_and_failure_restart_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = scheduler(root, "run-pg28-spawn-test", max_restarts=1).run([
                request("worker-charlie", "synthetic_crash_once"),
                request("worker-bravo", "synthetic_failure", priority=5),
                request("worker-alpha", priority=10),
            ])
            self.assertEqual(result["status"], "completed_with_failures")
            self.assertEqual(result["mp_start_method"], "spawn")
            self.assertTrue(result["simulated"])
            outcomes = {item["worker_id"]: item["status"] for item in result["worker_results"]}
            self.assertEqual(outcomes, {"worker-alpha": "completed", "worker-bravo": "failed",
                                        "worker-charlie": "completed"})
            self.assertEqual(result["priority_order"], ["worker-alpha", "worker-bravo", "worker-charlie"])
            self.assertTrue(result["journal_verification"]["valid"])
            self.assertGreaterEqual(len(result["worker_journal_verification"]), 4)
            run_dir = root / "run-pg28-spawn-test"
            events = [json.loads(line) for line in (run_dir / "events.jsonl").read_text().splitlines()]
            self.assertTrue(any(event["event_type"] == "worker_restart" for event in events))
            self.assertGreaterEqual(len({event["payload"]["pid"] for event in events
                                        if event["event_type"] == "worker_started"}), 4)
            for worker_id in outcomes:
                self.assertTrue((run_dir / "workers" / worker_id).is_dir())
            self.assertTrue(all(item["result"] is None or item["result"]["simulated"]
                                for item in result["worker_results"]))

    def test_pause_resume_and_cancel_are_recorded_cooperatively(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            timers: list[threading.Timer] = []
            paused = False
            cancelled = False

            def control(event: dict, controller: SchedulerController) -> None:
                nonlocal paused, cancelled
                if event.get("event_type") == "worker_heartbeat":
                    steps = event["payload"].get("steps_done")
                    if steps == 1 and not paused:
                        paused = True
                        controller.pause("worker-control")
                    elif steps == 3 and not cancelled:
                        cancelled = True
                        controller.cancel("worker-control")
                elif event.get("event_type") == "worker_paused":
                    timer = threading.Timer(0.08, controller.resume, args=("worker-control",))
                    timers.append(timer)
                    timer.start()

            result = scheduler(root, "run-pg28-control-test", max_workers=1, delay=0.04).run(
                [request("worker-control", steps=20)], on_event=control)
            for timer in timers:
                timer.join(timeout=1)
            self.assertEqual(result["worker_results"][0]["status"], "cancelled")
            events = [json.loads(line) for line in (root / "run-pg28-control-test" / "events.jsonl").read_text().splitlines()]
            event_types = {event["event_type"] for event in events}
            self.assertTrue({"worker_pause_requested", "worker_paused", "worker_resume_requested",
                             "worker_resumed", "worker_cancel_requested", "worker_cancelled"}.issubset(event_types))

    def test_resource_budget_failure_occurs_before_run_directory_creation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            impossible = request("worker-large", memory_bytes=2**60)
            with self.assertRaisesRegex(SchedulerError, "RAM"):
                scheduler(root, "run-pg28-no-room", max_workers=1).run([impossible])
            self.assertFalse((root / "run-pg28-no-room").exists())

    def test_journal_detects_modified_payload_and_run_id_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scheduler(root, "run-pg28-immutable", max_workers=1).run([request("worker-one")])
            journal = root / "run-pg28-immutable" / "events.jsonl"
            original = journal.read_text(encoding="utf-8")
            journal.write_text(original.replace('"event_type": "run_created"',
                                                 '"event_type": "run_corrupted"', 1), encoding="utf-8")
            with self.assertRaisesRegex(SchedulerError, "hash mismatch"):
                verify_hash_journal(journal)
            journal.write_text(original, encoding="utf-8")
            with self.assertRaises(FileExistsError):
                scheduler(root, "run-pg28-immutable", max_workers=1).run([request("worker-one")])
            self.assertTrue(verify_hash_journal(journal)["valid"])


if __name__ == "__main__":
    unittest.main()
