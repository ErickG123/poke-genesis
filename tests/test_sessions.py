from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import RGBFrame, SyntheticEmulatorAdapter
from pokegenesis.isolation import AccessDenied
from pokegenesis.sessions import (
    SessionError,
    SessionManager,
    SessionMode,
    SessionState,
    load_replay_source,
    replay_session,
)


class AlteredPixelsAdapter(SyntheticEmulatorAdapter):
    """Synthetic mismatch fixture; never an emulator or game observation."""

    def step(self, input_mask, n_frames=1):
        frame = super().step(input_mask, n_frames)
        changed = bytes([frame.pixels[0] ^ 1]) + frame.pixels[1:]
        return RGBFrame(frame.frame_index, frame.width, frame.height, changed, simulated=True)

    def get_frame(self):
        frame = super().get_frame()
        changed = bytes([frame.pixels[0] ^ 1]) + frame.pixels[1:]
        return RGBFrame(frame.frame_index, frame.width, frame.height, changed, simulated=True)


class ActionAlteredPixelsAdapter(SyntheticEmulatorAdapter):
    """Synthetic fixture whose initial frame matches but action frame differs."""

    def step(self, input_mask, n_frames=1):
        frame = super().step(input_mask, n_frames)
        changed = bytes([frame.pixels[0] ^ 1]) + frame.pixels[1:]
        return RGBFrame(frame.frame_index, frame.width, frame.height, changed, simulated=True)

class FailingAdapter(SyntheticEmulatorAdapter):
    def step(self, input_mask, n_frames=1):
        if input_mask:
            raise TimeoutError("synthetic timeout fixture")
        return super().step(input_mask, n_frames)


class RealtimeGapAdapter(SyntheticEmulatorAdapter):
    """Synthetic fixture modelling wall-clock frames elapsed before a command."""

    def step(self, input_mask, n_frames=1):
        self._frame_index += 900
        return super().step(input_mask, n_frames)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.adapter = SyntheticEmulatorAdapter()
        self.adapter.open()
        self.manager = SessionManager(self.adapter, self.root / "session", mode=SessionMode.MANUAL,
                                      authority="manual-terminal")
        self.manager.start()

    def tearDown(self):
        if self.adapter.health()["status"] != "closed":
            self.adapter.close()

    def test_state_transitions_authority_unique_action_and_trace_fields(self):
        with self.assertRaisesRegex(TypeError, "pre_action_neutral_frames"):
            self.manager.act(0, 1, pre_action_neutral_frames=False)
        with self.assertRaisesRegex(SessionError, "rejected"):
            self.manager.act(1, 2, controller="agent")
        row = self.manager.act(1, 3, action_id="action-fixed")
        self.assertEqual(row["mode"], "manual")
        self.assertEqual(row["previous_frame"], 0)
        self.assertEqual(row["next_frame"], 3)
        self.assertEqual(row["hold_frames"], 3)
        self.assertTrue(row["released_after_action"])
        self.assertIsInstance(row["monotonic_ns"], int)
        with self.assertRaisesRegex(SessionError, "duplicate"):
            self.manager.act(1, 3, action_id="action-fixed")
        self.manager.pause()
        self.assertEqual(self.manager.state, SessionState.PAUSED)
        with self.assertRaises(SessionError):
            self.manager.act(0, 1)
        self.manager.resume()
        self.manager.stop()
        self.assertEqual(self.manager.state, SessionState.COMPLETED)
        manifest = json.loads((self.root / "session" / "manifest.json").read_text())
        self.assertTrue(manifest["simulated"])
        self.assertEqual(manifest["mode"], "manual")

    def test_concurrent_duplicate_command_executes_only_once(self):
        gate = threading.Barrier(3)
        results = []
        errors = []
        outcome_lock = threading.Lock()

        def invoke():
            gate.wait()
            try:
                value = self.manager.act(1, 3, action_id="concurrent-duplicate")
                with outcome_lock:
                    results.append(value)
            except SessionError as error:
                with outcome_lock:
                    errors.append(error)

        threads = [threading.Thread(target=invoke) for _ in range(2)]
        for thread in threads:
            thread.start()
        gate.wait()
        for thread in threads:
            thread.join(timeout=2)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("duplicate", str(errors[0]))
        events = (self.root / "session" / "events.jsonl").read_text().splitlines()
        actions = [json.loads(line) for line in events if '"action_completed"' in line]
        self.assertEqual(len(actions), 1)

    def test_focus_lost_releases_and_pauses(self):
        self.manager.act(1 << 4, 2)
        row = self.manager.focus_lost()
        self.assertEqual(row["button_mask"], 0)
        self.assertEqual(self.manager.state, SessionState.PAUSED)
        self.assertEqual(self.adapter._held_mask, 0)

    def test_action_records_exact_adapter_step_range_separately_from_old_observation(self):
        self.adapter.close()
        self.adapter = RealtimeGapAdapter()
        self.adapter.open()
        self.manager = SessionManager(self.adapter, self.root / "gap")
        self.manager.start()
        row = self.manager.act(8, 8)
        self.assertEqual(row["previous_observed_frame"], 0)
        self.assertEqual(row["previous_frame"], 900)
        self.assertEqual(row["step_start_frame"], 900)
        self.assertEqual(row["step_end_frame"], 908)
        self.assertEqual(row["next_frame"], 908)

    def test_step_timeout_fails_session_and_releases(self):
        self.adapter.close()
        self.adapter = FailingAdapter()
        self.adapter.open()
        self.manager = SessionManager(self.adapter, self.root / "failed")
        self.manager.start()
        with self.assertRaisesRegex(TimeoutError, "synthetic timeout"):
            self.manager.act(1, 1)
        self.assertEqual(self.manager.state, SessionState.FAILED)
        self.assertEqual(self.adapter._held_mask, 0)

    def test_replay_uses_snapshot_and_reports_match_for_synthetic_fixture(self):
        source = self.root / "source"
        record_adapter = SyntheticEmulatorAdapter()
        record_adapter.open()
        recorder = SessionManager(record_adapter, source, mode="agent", authority="agent-1")
        recorder.start()
        recorder.act(1, 5)
        recorder.act(1 << 4, 2)
        recorder.stop()
        record_adapter.close()

        replay_adapter = SyntheticEmulatorAdapter()
        replay_adapter.open()
        report = replay_session(replay_adapter, source, self.root / "replay")
        replay_adapter.close()
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["simulated"])
        self.assertEqual(report["actions_completed"], 2)
        self.assertIsNone(report["first_divergence"])

    def test_replay_reproduces_neutral_frames_elapsed_before_actions(self):
        source = self.root / "source-gap"
        record_adapter = SyntheticEmulatorAdapter()
        record_adapter.open()
        recorder = SessionManager(record_adapter, source)
        recorder.start()
        record_adapter.step(0, 7)  # Synthetic elapsed frames outside manager.act.
        action = recorder.act(1 << 3, 2)
        recorder.stop()
        record_adapter.close()

        replay_adapter = SyntheticEmulatorAdapter()
        replay_adapter.open()
        report = replay_session(replay_adapter, source, self.root / "replay-gap")
        replay_adapter.close()
        replay_events = [json.loads(line) for line in
                         (self.root / "replay-gap" / "events.jsonl").read_text().splitlines()]
        replay_action = next(row for row in replay_events if row["event_type"] == "action_completed")
        self.assertEqual(action["frames_elapsed_before_action"], 7)
        self.assertEqual(replay_action["pre_action_neutral_frames"], 7)
        self.assertEqual(report["status"], "PASS")

    def test_replay_reports_first_pixel_divergence(self):
        source = self.root / "source-diverge"
        record_adapter = SyntheticEmulatorAdapter()
        record_adapter.open()
        recorder = SessionManager(record_adapter, source)
        recorder.start()
        recorder.act(1, 1)
        recorder.act(2, 1)
        recorder.stop()
        record_adapter.close()

        replay_adapter = ActionAlteredPixelsAdapter()
        replay_adapter.open()
        report = replay_session(replay_adapter, source, self.root / "replay-diverge")
        replay_adapter.close()
        self.assertEqual(report["status"], "DIVERGED")
        self.assertEqual(report["first_divergence"]["action_index"], 1)
        self.assertTrue((self.root / "replay-diverge" / "divergence-record.json").is_file())

    def test_recovery_ignores_only_truncated_final_line(self):
        self.manager.act(1, 1)
        events_path = self.root / "session" / "events.jsonl"
        with events_path.open("ab") as stream:
            stream.write(b'{"event_type":"action_completed"')
        manifest, snapshot, events = load_replay_source(self.root / "session")
        self.assertTrue(snapshot)
        self.assertEqual(manifest["session_id"], self.manager.session_id)
        self.assertEqual(len(events), 1)

    def test_replay_detects_initial_frame_divergence(self):
        source = self.root / "source-initial-diverge"
        record_adapter = SyntheticEmulatorAdapter()
        record_adapter.open()
        recorder = SessionManager(record_adapter, source)
        recorder.start()
        recorder.act(1, 1)
        recorder.stop()
        record_adapter.close()

        replay_adapter = AlteredPixelsAdapter()
        replay_adapter.open()
        report = replay_session(replay_adapter, source, self.root / "replay-initial-diverge")
        replay_adapter.close()
        self.assertEqual(report["status"], "DIVERGED")
        self.assertEqual(report["first_divergence"]["action_index"], 0)

    def test_replay_rejects_modified_initial_snapshot(self):
        source = self.root / "tampered"
        recorder = SessionManager(self.adapter, source)
        recorder.start()
        snapshot_path = source / "initial.snapshot"
        snapshot_path.write_bytes(snapshot_path.read_bytes() + b"tamper")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            load_replay_source(source)

    def test_agent_session_defaults_to_vision_only_and_projects_no_manifest_metadata(self):
        self.adapter.close()
        self.adapter = SyntheticEmulatorAdapter()
        self.adapter.open()
        manager = SessionManager(
            self.adapter,
            self.root / "agent-vision-only",
            mode=SessionMode.AGENT,
            metadata={"filename": "SYNTHETIC_CANARY_ROM.gba", "rom_id": "SYNTHETIC_CANARY_ID"},
        )
        manager.start()
        manifest = json.loads((self.root / "agent-vision-only" / "manifest.json").read_text())
        self.assertEqual(manifest["access_control"]["access_mode"], "VISION_ONLY")
        self.assertEqual(manifest["access_control"]["reward_provenance"], "none")
        self.assertTrue(manifest["simulated"])
        first = manager.agent_observation()
        self.assertEqual(first["observation"]["action_history"], [])
        manager.act(16, 3)
        second = manager.agent_observation()
        self.assertEqual(len(second["observation"]["action_history"]), 1)
        serialized = json.dumps(second)
        self.assertNotIn("SYNTHETIC_CANARY", serialized)
        self.assertNotIn("metadata", serialized)
        manager.stop()

    def test_agent_reward_provenance_is_required_and_recorded(self):
        self.adapter.close()
        self.adapter = SyntheticEmulatorAdapter()
        self.adapter.open()
        with self.assertRaises(AccessDenied):
            SessionManager(
                self.adapter, self.root / "wrong-reward-mode", mode=SessionMode.AGENT,
                access_mode="VISION_ORACLE_REWARD",
            )
        manager = SessionManager(
            self.adapter, self.root / "oracle-reward-mode", mode=SessionMode.AGENT,
            access_mode="VISION_ORACLE_REWARD", reward_provenance="privileged_oracle_reward",
        )
        manager.start()
        row = manager.act(0, 1, reward={
            "value": 0.5, "provenance": "privileged_oracle_reward", "method_id": "synthetic-score-v1",
        })
        self.assertEqual(row["access_mode"], "VISION_ORACLE_REWARD")
        self.assertEqual(row["reward_provenance"], "privileged_oracle_reward")
        self.assertEqual(row["reward"], 0.5)
        self.assertEqual(row["reward_method_id"], "synthetic-score-v1")
        manager.stop()

    def test_manual_session_cannot_create_agent_observation_or_attach_oracle_mode(self):
        with self.assertRaises(AccessDenied):
            self.manager.agent_observation()
        with self.assertRaises(AccessDenied):
            SessionManager(
                self.adapter, self.root / "oracle-analysis-session", mode=SessionMode.MANUAL,
                access_mode="ORACLE_ANALYSIS",
            )


if __name__ == "__main__":
    unittest.main()
