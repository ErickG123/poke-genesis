from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import (
    EmulatorCapabilities,
    RGBFrame,
    SyntheticEmulatorAdapter,
)
from pokegenesis.event_store import EventStore
from pokegenesis.multiverse import (
    BranchBudget,
    BranchBudgetExceeded,
    BranchManager,
    ModeViolation,
    MultiverseError,
    SnapshotStore,
    run_paired_ab,
)


class RealUnattestedAdapter:
    """Non-simulated test double without private-runtime attestation."""

    @property
    def capabilities(self):
        return EmulatorCapabilities(True, True, True, True, simulated=False)

    def open(self):
        self.opened = True

    def restore(self, snapshot):
        self.snapshot_bytes = snapshot

    def get_frame(self):
        return RGBFrame(0, 240, 160, bytes(240 * 160 * 3), simulated=False)

    def snapshot(self):
        return b"real-looking-unattested"

    def step(self, input_mask, n_frames=1):
        return self.get_frame()

    def close(self):
        self.opened = False

    def health(self):
        return {"status": "healthy", "simulated": False}


class RestoreFailureAdapter(SyntheticEmulatorAdapter):
    def restore(self, snapshot):
        raise RuntimeError("fixture restore failure")


class CloseFailureAdapter(SyntheticEmulatorAdapter):
    def close(self):
        raise RuntimeError("fixture close failure")


class Pg17MultiverseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.event_store = EventStore(self.root / "events", minimum_free_bytes=0,
                                      maximum_blob_bytes=4 * 1024 * 1024)
        self.addCleanup(self.event_store.close)
        self.snapshot_store = SnapshotStore(self.event_store, root=self.root / "snapshot-metadata")

    def _snapshot(self, *, run_id="run-pg17-fixture", frame_steps=0,
                  lifecycle_mode="LAB", environment_id="environment-fixture"):
        adapter = SyntheticEmulatorAdapter()
        adapter.open()
        if frame_steps:
            adapter.step(0, frame_steps)
        frame = adapter.get_frame()
        raw = adapter.snapshot()
        handle = self.snapshot_store.save(
            raw, run_id=run_id, access_mode="VISION_ONLY", simulated=True,
            lifecycle_mode=lifecycle_mode, environment_id=environment_id,
            rom_sha256=None, emulator_build="synthetic-emulator-v1",
            config_sha256=hashlib.sha256(b"config-fixture").hexdigest(),
            frame_index=frame.frame_index,
            frame_sha256=hashlib.sha256(frame.pixels).hexdigest(),
            origin_run_id="run-origin-fixture",
        )
        adapter.close()
        return handle

    def _manager(self, *, mode="LAB", run_id="run-pg17-fixture", budget=None,
                 protected_adapters=()):
        return BranchManager(
            self.event_store, self.snapshot_store, mode=mode, access_mode="VISION_ONLY",
            simulated=True,
            budget=budget or BranchBudget(max_active_branches=2, max_total_branches=20,
                                          max_steps_per_branch=5, max_frames_per_branch=30,
                                          max_total_frames=100, max_wall_seconds_per_branch=30),
            run_id=run_id, protected_adapters=protected_adapters, root=self.root / f"branches-{mode}-{run_id}",
        )

    def test_snapshot_blob_manifest_and_append_only_event_round_trip(self):
        handle = self._snapshot()
        blob, manifest = self.snapshot_store.load(handle.snapshot_id)
        self.assertEqual(hashlib.sha256(blob).hexdigest(), handle.snapshot_sha256)
        self.assertEqual(manifest["snapshot_type"], "emulator_snapshot")
        self.assertFalse(manifest["game_save"])
        self.assertFalse(manifest["neural_checkpoint"])
        self.assertEqual(manifest["snapshot_sha256"], handle.snapshot_sha256)
        self.assertNotIn(blob.decode("ascii"), json.dumps(manifest))
        self.assertEqual(self.event_store.verify_integrity()["status"], "PASS")

    def test_snapshot_manifest_tampering_is_detected(self):
        handle = self._snapshot()
        path = Path(handle.manifest_path)
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["frame_index"] = manifest["frame_index"] + 1
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(MultiverseError, "checksum"):
            self.snapshot_store.load(handle.snapshot_id)

    def test_branch_fork_step_restore_commit_preserves_protected_main_adapter(self):
        main = SyntheticEmulatorAdapter()
        main.open()
        original_frame = main.get_frame()
        base = self._snapshot()
        manager = self._manager(protected_adapters=(main,))
        external_resets = []
        branch_id = manager.fork(
            base.snapshot_id, adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
            reset_external_state=lambda: external_resets.append("reset"),
        )
        first = manager.step(branch_id, 1, 3, action_id="action-forward")
        self.assertEqual(first["frame_index"] - first["previous_frame_index"], 3)
        branch_snapshot = manager.snapshot(branch_id)
        restored = manager.restore(branch_id, base.snapshot_id)
        self.assertEqual(restored["frame_index"], 0)
        self.assertEqual(len(external_resets), 2)
        final = manager.commit(branch_id)
        self.assertEqual(manager.manifest(branch_id)["status"], "COMMITTED")
        self.assertTrue(manager.manifest(branch_id)["main_trajectory_mutated"] is False)
        self.assertNotEqual(branch_snapshot.snapshot_id, final.snapshot_id)
        self.assertEqual(main.get_frame().pixels, original_frame.pixels)
        self.assertEqual(manager.manifest(branch_id)["steps"], 1)
        manager.close()
        main.close()

    def test_branch_tree_preserves_ancestry_across_manager_restart(self):
        base = self._snapshot(run_id="run-pg17-parent")
        budget = BranchBudget(max_active_branches=1, max_total_branches=8,
                              max_steps_per_branch=4, max_frames_per_branch=20,
                              max_total_frames=60, max_wall_seconds_per_branch=30)
        root = self.root / "persistent-branch-tree"
        parent_manager = BranchManager(
            self.event_store, self.snapshot_store, mode="LAB", access_mode="VISION_ONLY",
            simulated=True, budget=budget, run_id="run-pg17-parent", root=root)
        parent_id = parent_manager.fork(
            base.snapshot_id, adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
            reset_external_state=lambda: None)
        parent_snapshot = parent_manager.snapshot(parent_id)
        parent_manager.commit(parent_id)
        parent_manager.close()

        child_manager = BranchManager(
            self.event_store, self.snapshot_store, mode="LAB", access_mode="VISION_ONLY",
            simulated=True, budget=budget, run_id="run-pg17-child", root=root)
        child_id = child_manager.fork(
            parent_snapshot.snapshot_id,
            adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
            reset_external_state=lambda: None)
        child = child_manager.manifest(child_id)
        self.assertEqual(child["parent_branch_id"], parent_id)
        self.assertEqual(child["ancestor_branch_ids"], [parent_id])
        tree = child_manager.branch_tree(persist=True)
        self.assertTrue(tree["complete"])
        self.assertTrue(Path(tree["tree_manifest_path"]).is_file())
        self.assertEqual(tree["branch_count"], 2)
        child_manager.discard(child_id, reason="ancestry fixture complete")
        child_manager.close()

    def test_journey_forbids_fork_and_restore(self):
        base = self._snapshot()
        manager = self._manager(mode="JOURNEY", run_id="run-pg17-journey-fixture")
        with self.assertRaises(ModeViolation):
            manager.fork(base.snapshot_id,
                         adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
                         reset_external_state=lambda: None)
        manager.close()

    def test_per_branch_step_budget_fails_and_logs_without_deleting(self):
        base = self._snapshot()
        manager = self._manager(budget=BranchBudget(
            max_active_branches=1, max_total_branches=5, max_steps_per_branch=1,
            max_frames_per_branch=20, max_total_frames=100, max_wall_seconds_per_branch=30))
        branch_id = manager.fork(base.snapshot_id,
                                 adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
                                 reset_external_state=lambda: None)
        manager.step(branch_id, 0, 1)
        with self.assertRaises(BranchBudgetExceeded):
            manager.step(branch_id, 0, 1)
        self.assertEqual(manager.manifest(branch_id)["status"], "FAILED")
        events = self.event_store.query_events(run_id=manager.run_id)
        self.assertTrue(any(row["event_type"] == "branch_budget_exceeded" for row in events))
        _, retained_base = manager.snapshot_store.load(base.snapshot_id)
        self.assertEqual(retained_base["snapshot_id"], base.snapshot_id)
        manager.close()

    def test_active_branch_and_total_branch_caps_are_enforced(self):
        base = self._snapshot()
        manager = self._manager(budget=BranchBudget(
            max_active_branches=1, max_total_branches=1, max_steps_per_branch=2,
            max_frames_per_branch=20, max_total_frames=100, max_wall_seconds_per_branch=30))
        branch = manager.fork(base.snapshot_id,
                              adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
                              reset_external_state=lambda: None)
        with self.assertRaises(BranchBudgetExceeded):
            manager.fork(base.snapshot_id,
                         adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
                         reset_external_state=lambda: None)
        manager.discard(branch, reason="fixture finished")
        with self.assertRaises(BranchBudgetExceeded):
            manager.fork(base.snapshot_id,
                         adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
                         reset_external_state=lambda: None)
        self.assertEqual(manager.manifest(branch)["status"], "DISCARDED")
        manager.close()

    def test_reused_protected_adapter_is_rejected_without_closing_main(self):
        base = self._snapshot()
        main = SyntheticEmulatorAdapter()
        main.open()
        manager = self._manager(protected_adapters=(main,))
        with self.assertRaisesRegex(MultiverseError, "reused"):
            manager.fork(base.snapshot_id, adapter_factory=lambda _path, _meta: main,
                         reset_external_state=lambda: None)
        self.assertEqual(main.health()["status"], "healthy")
        main.close()
        manager.close()

    def test_reused_branch_adapter_is_rejected_without_closing_existing_branch(self):
        base = self._snapshot()
        adapter = SyntheticEmulatorAdapter()
        manager = self._manager()
        first = manager.fork(base.snapshot_id, adapter_factory=lambda _path, _meta: adapter,
                             reset_external_state=lambda: None)
        with self.assertRaisesRegex(MultiverseError, "reused"):
            manager.fork(base.snapshot_id, adapter_factory=lambda _path, _meta: adapter,
                         reset_external_state=lambda: None)
        self.assertEqual(adapter.health()["status"], "healthy")
        manager.discard(first, reason="fixture cleanup")
        manager.close()

    def test_real_adapter_without_private_runtime_attestation_is_blocked(self):
        adapter = RealUnattestedAdapter()
        run_id = "run-pg17-real-fixture"
        base_adapter = SyntheticEmulatorAdapter()
        base_adapter.open()
        frame = base_adapter.get_frame()
        real_snapshot = self.snapshot_store.save(
            b"real-state-fixture", run_id=run_id, access_mode="VISION_ONLY",
            simulated=False, lifecycle_mode="LAB", environment_id="environment-fixture",
            rom_sha256="a" * 64, emulator_build="mGBA-unverified-fixture",
            config_sha256=hashlib.sha256(b"real-config").hexdigest(),
            frame_index=frame.frame_index, frame_sha256=hashlib.sha256(frame.pixels).hexdigest(),
        )
        manager = BranchManager(
            self.event_store, self.snapshot_store, mode="LAB", access_mode="VISION_ONLY",
            simulated=False,
            budget=BranchBudget(max_active_branches=1, max_total_branches=2,
                                max_steps_per_branch=2, max_frames_per_branch=20,
                                max_total_frames=30, max_wall_seconds_per_branch=30),
            run_id=run_id, root=self.root / "real-branches",
        )
        with self.assertRaisesRegex(MultiverseError, "attest"):
            manager.fork(real_snapshot.snapshot_id,
                         adapter_factory=lambda _path, _meta: adapter,
                         reset_external_state=lambda: None)
        self.assertFalse(adapter.opened)
        base_adapter.close()
        manager.close()

    def test_restore_exception_fails_branch_and_is_logged(self):
        base = self._snapshot()
        manager = self._manager(run_id="run-pg17-restore-failure")
        with self.assertRaisesRegex(RuntimeError, "fixture restore failure"):
            manager.fork(base.snapshot_id,
                         adapter_factory=lambda _path, _meta: RestoreFailureAdapter(),
                         reset_external_state=lambda: None)
        failures = self.event_store.query_events(run_id=manager.run_id,
                                                  event_type="branch_fork_failed")
        self.assertEqual(len(failures), 1)
        tree = manager.branch_tree()
        self.assertTrue(any(node["status"] == "FAILED" for node in tree["nodes"]))
        manager.close()

    def test_manager_close_records_partial_even_when_worker_close_fails(self):
        base = self._snapshot()
        manager = self._manager(run_id="run-pg17-close-failure")
        manager.fork(base.snapshot_id,
                     adapter_factory=lambda _path, _meta: CloseFailureAdapter(),
                     reset_external_state=lambda: None)
        manager.close()
        run_record = self.event_store.get_record(manager.run_id)
        self.assertEqual(run_record["payload"]["status"], "PARTIAL")
        events = self.event_store.query_events(run_id=manager.run_id,
                                                event_type="branch_interruption_close_failed")
        self.assertEqual(len(events), 1)

    def test_paired_ab_randomizes_arms_and_marks_snapshot_dependence(self):
        first = self._snapshot()
        second = self._snapshot(frame_steps=1)
        manager = self._manager(budget=BranchBudget(
            max_active_branches=1, max_total_branches=6, max_steps_per_branch=2,
            max_frames_per_branch=10, max_total_frames=30, max_wall_seconds_per_branch=30))
        report = run_paired_ab(
            manager, [first.snapshot_id, second.snapshot_id],
            conditions={"candidate-a": [(16, 2)], "candidate-b": [(32, 2)]},
            action_randomization_seed=123,
            adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
            external_state_reset_factory=lambda _label: (lambda: None),
        )
        self.assertTrue(report["simulated"])
        self.assertEqual(report["paired_run_count"], 2)
        self.assertEqual(report["distinct_base_snapshot_count"], 2)
        self.assertEqual(report["independent_snapshot_pair_count"], 2)
        for pair in report["results"]:
            self.assertEqual(set(pair["arms"]), {"candidate-a", "candidate-b", "noop_control"})
            self.assertTrue(pair["all_arms_same_frame_budget"])
            self.assertEqual(len(pair["randomized_arm_order"]), 3)
            self.assertTrue(all(arm["simulated"] for arm in pair["arms"].values()))
        record = self.event_store.get_record(report["experiment_id"])
        self.assertEqual(record["record_type"], "experiment")
        self.assertIsNone(record["payload"]["result"]["scientific_result"])
        stored_report = json.loads((self.snapshot_store.root / "experiments" /
                                    f'{report["experiment_id"]}.json').read_text(encoding="utf-8"))
        self.assertEqual(stored_report["experiment_manifest_sha256"],
                         report["experiment_manifest_sha256"])
        self.assertEqual(self.event_store.verify_integrity()["status"], "PASS")
        manager.close()

    def test_paired_ab_repeated_same_snapshot_is_not_counted_independent(self):
        base = self._snapshot()
        manager = self._manager(budget=BranchBudget(
            max_active_branches=1, max_total_branches=6, max_steps_per_branch=2,
            max_frames_per_branch=10, max_total_frames=30, max_wall_seconds_per_branch=30))
        report = run_paired_ab(
            manager, [base.snapshot_id, base.snapshot_id],
            conditions={"arm-a": [(16, 1)], "arm-b": [(32, 1)]},
            action_randomization_seed=44,
            adapter_factory=lambda _path, _meta: SyntheticEmulatorAdapter(),
            external_state_reset_factory=lambda _label: (lambda: None),
        )
        self.assertEqual(report["paired_run_count"], 2)
        self.assertEqual(report["distinct_base_snapshot_count"], 1)
        self.assertEqual(report["independent_snapshot_pair_count"], 1)
        self.assertTrue(all(pair["same_snapshot_replay_is_independent"] is False
                            for pair in report["results"]))
        manager.close()


if __name__ == "__main__":
    unittest.main()
