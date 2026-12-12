"""Local, auditable session recording and frame-hash replay for emulator adapters.

Session artifacts may contain private savestates and must stay under `.local/`.
This module never reads emulator memory and does not claim game determinism.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable

from .emulator import EmulatorAdapter, validate_frame_count, validate_input


class SessionState(str, Enum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPING = "STOPPING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class SessionMode(str, Enum):
    MANUAL = "manual"
    AGENT = "agent"
    REPLAY = "replay"


class SessionError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def frame_sha256(frame: Any) -> str:
    return hashlib.sha256(frame.pixels).hexdigest()


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


class SessionManager:
    """Own one control authority and append a frame-indexed event trace."""

    SCHEMA_VERSION = "1.0.0"
    TRANSITIONS = {
        SessionState.CREATED: {SessionState.RUNNING, SessionState.FAILED},
        SessionState.RUNNING: {SessionState.PAUSED, SessionState.STOPPING, SessionState.COMPLETED, SessionState.FAILED},
        SessionState.PAUSED: {SessionState.RUNNING, SessionState.STOPPING, SessionState.FAILED},
        SessionState.STOPPING: {SessionState.COMPLETED, SessionState.FAILED},
        SessionState.COMPLETED: set(),
        SessionState.FAILED: set(),
    }

    def __init__(
        self,
        adapter: EmulatorAdapter,
        session_dir: str | Path,
        *,
        mode: SessionMode | str = SessionMode.MANUAL,
        authority: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.adapter = adapter
        self.session_dir = Path(session_dir).resolve()
        self.mode = SessionMode(mode)
        self.authority = authority or self.mode.value
        if not self.authority.strip():
            raise ValueError("authority must be a non-empty identifier")
        self.metadata = dict(metadata or {})
        self.session_id = "session-" + uuid.uuid4().hex
        self.state = SessionState.CREATED
        self._lock = threading.RLock()
        self._last_frame_index: int | None = None
        self._last_action_id: str | None = None
        self._action_sequence = 0
        self._started_utc: str | None = None
        self._started_monotonic_ns: int | None = None
        self._initial_frame: int | None = None
        self._initial_frame_sha256: str | None = None
        self._snapshot_sha256: str | None = None
        self._snapshot_path = self.session_dir / "initial.snapshot"
        self._events_path = self.session_dir / "events.jsonl"
        self._manifest_path = self.session_dir / "manifest.json"

    def start(self, *, restore_snapshot: bytes | None = None) -> None:
        with self._lock:
            self._require_state(SessionState.CREATED)
            self.session_dir.mkdir(parents=True, exist_ok=True)
            if restore_snapshot is None:
                restore_snapshot = self.adapter.snapshot()
            else:
                self.adapter.restore(restore_snapshot)
            self._snapshot_path.write_bytes(restore_snapshot)
            frame = self.adapter.get_frame()
            self._last_frame_index = frame.frame_index
            self._initial_frame = frame.frame_index
            self._initial_frame_sha256 = frame_sha256(frame)
            self._snapshot_sha256 = hashlib.sha256(restore_snapshot).hexdigest()
            self._started_utc = utc_now()
            self._started_monotonic_ns = time.perf_counter_ns()
            self._transition(SessionState.RUNNING, "session_started", {
                "initial_frame": frame.frame_index,
                "initial_frame_sha256": self._initial_frame_sha256,
                "snapshot_sha256": self._snapshot_sha256,
                "snapshot_bytes": len(restore_snapshot),
                "simulated": bool(frame.simulated),
            })
            self._write_manifest(status="RUNNING", initial_frame=frame.frame_index,
                                 initial_frame_sha256=self._initial_frame_sha256,
                                 snapshot_sha256=self._snapshot_sha256)

    def act(
        self,
        input_mask: int,
        hold_frames: int,
        *,
        controller: str | None = None,
        action_id: str | None = None,
        expected_frame_sha256: str | None = None,
        pre_action_neutral_frames: int = 0,
        target_frame: int | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self._require_state(SessionState.RUNNING)
            self._check_authority(controller)
            mask = validate_input(input_mask)
            frames = validate_frame_count(hold_frames)
            if isinstance(pre_action_neutral_frames, bool) or not isinstance(pre_action_neutral_frames, int):
                raise TypeError("pre_action_neutral_frames must be an integer")
            neutral_frames = validate_frame_count(pre_action_neutral_frames) if pre_action_neutral_frames else 0
            if action_id is None:
                self._action_sequence += 1
                action_id = f"{self.session_id}-action-{self._action_sequence:06d}"
            if action_id == self._last_action_id:
                raise SessionError(f"duplicate action_id: {action_id}")
            previous_observed = self._last_frame_index
            started_ns = time.perf_counter_ns()
            started_utc = utc_now()
            try:
                sequence_step = getattr(self.adapter, "step_with_neutral", None)
                scheduled_step = getattr(self.adapter, "step_at", None)
                neutral_execution = "none"
                if target_frame is not None and callable(scheduled_step):
                    result = scheduled_step(mask, frames, target_frame)
                    neutral_execution = "absolute_frame_schedule"
                elif neutral_frames and callable(sequence_step):
                    result = sequence_step(mask, frames, neutral_frames)
                    neutral_execution = "atomic_sequence"
                elif neutral_frames:
                    self.adapter.step(0, neutral_frames)
                    result = self.adapter.step(mask, frames)
                    neutral_execution = "separate_steps"
                else:
                    result = self.adapter.step(mask, frames)
                step_range = getattr(self.adapter, "last_step_range", None)
                step_start = step_range[0] if isinstance(step_range, tuple) and len(step_range) == 2 else result.frame_index - frames
                step_end = step_range[1] if isinstance(step_range, tuple) and len(step_range) == 2 else result.frame_index
                digest = frame_sha256(result)
                row = {
                    "event_id": "event-" + uuid.uuid4().hex,
                    "event_type": "action_completed",
                    "schema_version": self.SCHEMA_VERSION,
                    "session_id": self.session_id,
                    "mode": self.mode.value,
                    "controller": self.authority,
                    "source": "session_manager",
                    "created_at": started_utc,
                    "timestamp_utc": utc_now(),
                    "monotonic_ns": started_ns,
                    "action_id": action_id,
                    "button_mask": mask,
                    "hold_frames": frames,
                    "pre_action_neutral_frames": neutral_frames,
                    "neutral_gap_execution": neutral_execution,
                    "scheduled_action_start_frame": target_frame,
                    "release_frames": 0,
                    "released_after_action": True,
                    "previous_frame": step_start,
                    "previous_observed_frame": previous_observed,
                    "next_frame": result.frame_index,
                    "step_start_frame": step_start,
                    "step_end_frame": step_end,
                    "frames_elapsed_before_action": None if previous_observed is None else step_start - previous_observed,
                    "emulator_frame": result.frame_index,
                    "ai_tick": None,
                    "wall_duration_ns": time.perf_counter_ns() - started_ns,
                    "frame_sha256": digest,
                    "simulated": bool(result.simulated),
                }
                if expected_frame_sha256 is not None:
                    row["expected_frame_sha256"] = expected_frame_sha256
                    row["divergence"] = digest != expected_frame_sha256
                self._append_event(row)
                self._last_frame_index = result.frame_index
                self._last_action_id = action_id
                return row
            except BaseException as error:
                self._release_after_error(error)
                raise

    def pause(self) -> None:
        with self._lock:
            self._require_state(SessionState.RUNNING)
            self._transition(SessionState.PAUSED, "session_paused", {})
            self._write_manifest(status="PAUSED")

    def resume(self) -> None:
        with self._lock:
            self._require_state(SessionState.PAUSED)
            self._transition(SessionState.RUNNING, "session_resumed", {})
            self._write_manifest(status="RUNNING")

    def focus_lost(self) -> dict[str, Any]:
        """Release all controls and advance one neutral frame after focus loss."""
        with self._lock:
            self._require_state(SessionState.RUNNING)
            before = self._last_frame_index
            started_ns = time.perf_counter_ns()
            try:
                frame = self.adapter.step(0, 1)
                self._last_frame_index = frame.frame_index
                row = {
                    "event_id": "event-" + uuid.uuid4().hex,
                    "event_type": "focus_lost_input_released",
                    "schema_version": self.SCHEMA_VERSION,
                    "session_id": self.session_id,
                    "mode": self.mode.value,
                    "controller": self.authority,
                    "source": "local_focus_signal",
                    "timestamp_utc": utc_now(),
                    "monotonic_ns": started_ns,
                    "button_mask": 0,
                    "hold_frames": 1,
                    "release_frames": 0,
                    "previous_frame": before,
                    "next_frame": frame.frame_index,
                    "emulator_frame": frame.frame_index,
                    "ai_tick": None,
                    "wall_duration_ns": time.perf_counter_ns() - started_ns,
                    "frame_sha256": frame_sha256(frame),
                    "simulated": bool(frame.simulated),
                }
                self._append_event(row)
                self.pause()
                return row
            except BaseException as error:
                self._release_after_error(error)
                raise

    def emergency_stop(self, reason: str = "local_emergency_stop") -> None:
        with self._lock:
            if self.state in {SessionState.COMPLETED, SessionState.FAILED}:
                return
            if self.state == SessionState.CREATED:
                self._transition(SessionState.FAILED, "session_failed", {"reason": reason})
                self._write_manifest(status="FAILED", reason=reason)
                return
            self._transition(SessionState.STOPPING, "emergency_stop_requested", {"reason": reason})
            try:
                if self.state == SessionState.STOPPING:
                    before = self._last_frame_index
                    frame = self.adapter.step(0, 1)
                    self._last_frame_index = frame.frame_index
                    self._append_event({
                        "event_id": "event-" + uuid.uuid4().hex,
                        "event_type": "emergency_input_released",
                        "schema_version": self.SCHEMA_VERSION,
                        "session_id": self.session_id,
                        "mode": self.mode.value,
                        "controller": "local_emergency_stop",
                        "source": "local_emergency_stop",
                        "timestamp_utc": utc_now(),
                        "monotonic_ns": time.perf_counter_ns(),
                        "button_mask": 0,
                        "hold_frames": 1,
                        "previous_frame": before,
                        "next_frame": frame.frame_index,
                        "emulator_frame": frame.frame_index,
                        "ai_tick": None,
                        "frame_sha256": frame_sha256(frame),
                        "simulated": bool(frame.simulated),
                    })
                self._transition(SessionState.COMPLETED, "session_completed", {"reason": reason})
                self._write_manifest(status="COMPLETED", reason=reason)
            except BaseException as error:
                self._transition(SessionState.FAILED, "session_failed", {"reason": type(error).__name__})
                self._write_manifest(status="FAILED", reason=type(error).__name__)
                raise

    def stop(self, reason: str = "completed") -> None:
        self.emergency_stop(reason)

    def fail(self, error: BaseException) -> None:
        with self._lock:
            if self.state in {SessionState.COMPLETED, SessionState.FAILED}:
                return
            if self.state != SessionState.STOPPING:
                self._transition(SessionState.STOPPING, "session_stop_requested", {"reason": type(error).__name__})
            try:
                self.adapter.step(0, 1)
            except BaseException:
                pass
            self._transition(SessionState.FAILED, "session_failed", {"reason": type(error).__name__})
            self._write_manifest(status="FAILED", reason=type(error).__name__)

    def _release_after_error(self, error: BaseException) -> None:
        try:
            self.adapter.step(0, 1)
        except BaseException as release_error:
            self.fail(release_error)
            return
        self.fail(error)

    def _check_authority(self, controller: str | None) -> None:
        if controller is not None and controller != self.authority:
            raise SessionError(f"control authority is {self.authority!r}; rejected {controller!r}")

    def _require_state(self, required: SessionState) -> None:
        if self.state != required:
            raise SessionError(f"operation requires {required.value}; current state is {self.state.value}")

    def _transition(self, state: SessionState, event_type: str, details: dict[str, Any]) -> None:
        if state not in self.TRANSITIONS[self.state]:
            raise SessionError(f"invalid transition {self.state.value} -> {state.value}")
        previous = self.state
        self.state = state
        self._append_event({
            "event_id": "event-" + uuid.uuid4().hex,
            "event_type": event_type,
            "schema_version": self.SCHEMA_VERSION,
            "session_id": self.session_id,
            "mode": self.mode.value,
            "controller": self.authority,
            "source": "session_manager",
            "timestamp_utc": utc_now(),
            "monotonic_ns": time.perf_counter_ns(),
            "previous_state": previous.value,
            "state": state.value,
            **details,
        })

    def _append_event(self, event: dict[str, Any]) -> None:
        self.session_dir.mkdir(parents=True, exist_ok=True)
        with self._events_path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(event, sort_keys=True, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def _write_manifest(self, **fields: Any) -> None:
        manifest = {
            "schema_version": self.SCHEMA_VERSION,
            "session_id": self.session_id,
            "kind": "replay" if self.mode == SessionMode.REPLAY else "manual_session",
            "mode": self.mode.value,
            "authority": self.authority,
            "status": self.state.value,
            "created_at": self._started_utc or utc_now(),
            "started_monotonic_ns": self._started_monotonic_ns,
            "rom_sha256": self.metadata.get("rom_sha256", "unknown"),
            "rom_id": self.metadata.get("rom_id", "unknown"),
            "emulator_build": self.metadata.get("emulator_build", "unknown"),
            "code_commit": _git_commit(self.session_dir),
            "dirty_hash": "unknown",
            "initial_snapshot": "initial.snapshot",
            "initial_frame": self._initial_frame,
            "initial_frame_sha256": self._initial_frame_sha256,
            "snapshot_sha256": self._snapshot_sha256,
            "events": "events.jsonl",
            "simulated": bool(self.adapter.capabilities.simulated),
            "metadata": self.metadata,
            "provenance": "local SessionManager; adapter health and ROM manifest not implicitly queried",
            **fields,
        }
        _atomic_json(self._manifest_path, manifest)


def load_replay_source(session_dir: str | Path) -> tuple[dict[str, Any], bytes, list[dict[str, Any]]]:
    root = Path(session_dir).resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != SessionManager.SCHEMA_VERSION:
        raise ValueError("unsupported session manifest schema")
    snapshot_name = manifest.get("initial_snapshot")
    if not isinstance(snapshot_name, str) or Path(snapshot_name).name != snapshot_name:
        raise ValueError("invalid initial snapshot reference")
    snapshot = (root / snapshot_name).read_bytes()
    expected_snapshot_hash = manifest.get("snapshot_sha256")
    if expected_snapshot_hash and hashlib.sha256(snapshot).hexdigest() != expected_snapshot_hash:
        raise ValueError("initial snapshot SHA-256 does not match session manifest")
    events_name = manifest.get("events", "events.jsonl")
    if not isinstance(events_name, str) or Path(events_name).name != events_name:
        raise ValueError("invalid events reference")
    events: list[dict[str, Any]] = []
    with (root / events_name).open("rb") as stream:
        for line_number, raw in enumerate(stream, start=1):
            if not raw.endswith(b"\n"):
                # Preserve crash-partial final line; do not reinterpret it as an action.
                if stream.peek(1):
                    raise ValueError(f"truncated event in middle of trace at line {line_number}")
                break
            event = json.loads(raw.decode("utf-8"))
            if event.get("event_type") == "action_completed":
                events.append(event)
    return manifest, snapshot, events


def replay_session(
    adapter: EmulatorAdapter,
    source_dir: str | Path,
    output_dir: str | Path,
    *,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    source_manifest, snapshot, source_actions = load_replay_source(source_dir)
    manager = SessionManager(adapter, output_dir, mode=SessionMode.REPLAY,
                             authority="replay", metadata={"source_session_id": source_manifest["session_id"],
                                                            **(metadata or {})})
    manager.start(restore_snapshot=snapshot)
    replay_manifest = json.loads((Path(output_dir).resolve() / "manifest.json").read_text(encoding="utf-8"))
    initial_expected = source_manifest.get("initial_frame_sha256")
    initial_observed = replay_manifest.get("initial_frame_sha256")
    first_divergence: dict[str, Any] | None = None
    if initial_expected and initial_expected != initial_observed:
        first_divergence = {
            "action_id": None,
            "action_index": 0,
            "expected_frame": source_manifest.get("initial_frame"),
            "observed_frame": replay_manifest.get("initial_frame"),
            "expected_sha256": initial_expected,
            "observed_sha256": initial_observed,
            "candidate_causes": ["snapshot compatibility", "RNG state", "RTC", "emulator build/configuration"],
            "simulated_source": bool(source_manifest.get("simulated")),
            "simulated_replay": bool(adapter.capabilities.simulated),
        }
    completed = 0
    for action in source_actions:
        neutral_gap = action.get("frames_elapsed_before_action", 0)
        if isinstance(neutral_gap, bool) or not isinstance(neutral_gap, int):
            neutral_gap = 0
        neutral_gap = max(0, neutral_gap)
        target_frame = action.get("step_start_frame", action.get("previous_frame"))
        if isinstance(target_frame, bool) or not isinstance(target_frame, int) or target_frame < 0:
            target_frame = None
        observed = manager.act(action["button_mask"], action["hold_frames"],
                               pre_action_neutral_frames=neutral_gap,
                               target_frame=target_frame)
        completed += 1
        expected_hash = action.get("frame_sha256")
        if first_divergence is None and expected_hash != observed["frame_sha256"]:
            first_divergence = {
                "action_id": action.get("action_id"),
                "action_index": completed,
                "expected_frame": action.get("next_frame"),
                "observed_frame": observed["next_frame"],
                "expected_sha256": expected_hash,
                "observed_sha256": observed["frame_sha256"],
                "candidate_causes": ["RNG state", "RTC", "emulator build/configuration", "snapshot compatibility"],
                "simulated_source": bool(source_manifest.get("simulated")),
                "simulated_replay": bool(observed["simulated"]),
            }
    manager.stop("replay_finished")
    passed = bool(source_actions) and first_divergence is None and completed == len(source_actions)
    report = {
        "schema_version": "1.0.0",
        "report_id": "replay-report-" + uuid.uuid4().hex,
        "source_session_id": source_manifest["session_id"],
        "replay_session_id": manager.session_id,
        "created_at": utc_now(),
        "status": "PASS" if passed else ("DIVERGED" if first_divergence else "EMPTY"),
        "simulated": bool(source_manifest.get("simulated")) or bool(adapter.capabilities.simulated),
        "actions_expected": len(source_actions),
        "actions_completed": completed,
        "first_divergence": first_divergence,
        "limitations": ["pixel hash equality does not prove equal hidden emulator state", "real determinism not guaranteed"],
    }
    _atomic_json(Path(output_dir).resolve() / "replay-report.json", report)
    if first_divergence is not None:
        _atomic_json(Path(output_dir).resolve() / "divergence-record.json", {
            "schema_version": "1.0.0", "divergence_id": "divergence-" + uuid.uuid4().hex,
            **first_divergence,
        })
    return report


def _git_commit(path: Path) -> str:
    import subprocess

    for parent in (path, *path.parents):
        if (parent / ".git").exists():
            try:
                result = subprocess.run(["git", "-C", str(parent), "rev-parse", "HEAD"],
                                        capture_output=True, text=True, timeout=2, check=False)
                if result.returncode == 0:
                    return result.stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                pass
    return "unknown"


def event_types(events: Iterable[dict[str, Any]]) -> list[str]:
    """Small helper used by tests and trace inspection."""
    return [str(event.get("event_type", "unknown")) for event in events]
