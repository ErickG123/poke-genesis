"""PG-17 private snapshot store, isolated branch manager and paired A/B runner.

This module never reads or writes game saves, ROMs, or neural checkpoints.
Real adapters must explicitly attest their private per-branch runtime isolation.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Self

from .emulator import EmulatorAdapter, RGBFrame, validate_frame_count, validate_input
from .event_store import EventStore, sha256_bytes

SCHEMA_VERSION = "pg17-v1"
EVENT_SCHEMA_VERSION = "1.0.0"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_MODES = {"LAB", "JOURNEY"}
_ACCESS_MODES = {"VISION_ONLY", "VISION_ORACLE_REWARD", "HYBRID", "ORACLE_ANALYSIS"}


class MultiverseError(RuntimeError):
    """A branch, snapshot or experiment violates a safety or provenance gate."""


class BranchBudgetExceeded(MultiverseError):
    """A finite branch budget was reached before its operation completed."""


class ModeViolation(MultiverseError):
    """The operation is not permitted in the selected LAB/JOURNEY mode."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _validate_id(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise MultiverseError(f"{field_name} must be an opaque ID")
    return value


def _validate_hash(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise MultiverseError(f"{field_name} must be a lowercase SHA-256")
    return value


def _validate_frame(frame: RGBFrame, *, simulated: bool) -> str:
    if not isinstance(frame, RGBFrame) or frame.status != "ok":
        raise MultiverseError("adapter did not return a valid RGB8 frame")
    if frame.simulated is not simulated:
        raise MultiverseError("adapter frame simulated flag differs from branch provenance")
    return hashlib.sha256(frame.pixels).hexdigest()


def _ensure_run_record(store: EventStore, run_id: str, *, access_mode: str,
                       simulated: bool, lifecycle_mode: str) -> None:
    existing = store.get_record(run_id)
    if existing is not None:
        if existing["record_type"] != "run":
            raise MultiverseError("run_id is already used by a non-run record")
        if existing["payload"].get("mode") != access_mode:
            raise MultiverseError("run record access mode mismatch")
        if existing["payload"].get("lifecycle_mode") != lifecycle_mode:
            raise MultiverseError("run record LAB/JOURNEY mode mismatch")
        if existing["payload"].get("simulated") is not simulated:
            raise MultiverseError("run record simulation provenance mismatch")
        return
    store.store_record({
        "record_type": "run", "record_id": run_id, "version": 1,
        "schema_version": EVENT_SCHEMA_VERSION, "created_at_utc": _utc_now(),
        "source": "pg17_multiverse", "run_id": None, "parent_id": None,
        "provenance": {"lifecycle_mode": lifecycle_mode, "simulated": simulated},
        "payload": {"kind": "multiverse", "status": "RUNNING", "mode": access_mode,
                    "lifecycle_mode": lifecycle_mode, "simulated": simulated},
    })


def _atomic_create_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink() or path.exists() or path.is_symlink():
        raise MultiverseError("refusing to overwrite a manifest or write through a symlink")
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(dict(value), stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    except FileExistsError as error:
        raise MultiverseError("manifest already exists; existing branch data is preserved") from error
    finally:
        if temporary.exists():
            temporary.unlink()


@dataclass(frozen=True, slots=True)
class SnapshotHandle:
    snapshot_id: str
    snapshot_sha256: str
    artifact_id: str
    manifest_path: str


class SnapshotStore:
    """Private immutable manifests over EventStore's verified content-addressed blobs."""

    def __init__(self, event_store: EventStore, *, root: str | Path | None = None) -> None:
        repo = Path(__file__).resolve().parents[2]
        raw_root = Path(root) if root is not None else repo / ".local" / "multiverse"
        if raw_root.is_symlink():
            raise MultiverseError("snapshot root cannot be a symlink")
        self.root = raw_root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        if self.root.is_symlink():
            raise MultiverseError("snapshot root cannot be a symlink")
        self.manifests = self.root / "snapshots"
        self.manifests.mkdir(exist_ok=True)
        if self.manifests.is_symlink():
            raise MultiverseError("snapshot manifest root cannot be a symlink")
        self.event_store = event_store

    def save(self, snapshot_bytes: bytes, *, run_id: str, access_mode: str,
             simulated: bool, lifecycle_mode: str, environment_id: str,
             rom_sha256: str | None, emulator_build: str, config_sha256: str,
             frame_index: int, frame_sha256: str, source_branch_id: str | None = None,
             parent_snapshot_id: str | None = None,
             origin_run_id: str | None = None) -> SnapshotHandle:
        if not isinstance(snapshot_bytes, bytes) or not snapshot_bytes:
            raise MultiverseError("emulator snapshot bytes must be non-empty")
        run_id = _validate_id(run_id, "run_id")
        if access_mode not in _ACCESS_MODES or lifecycle_mode not in _MODES:
            raise MultiverseError("snapshot access mode or lifecycle mode is unsupported")
        if not isinstance(simulated, bool):
            raise MultiverseError("simulated must be an explicit boolean")
        environment_id = _validate_id(environment_id, "environment_id")
        if not isinstance(emulator_build, str) or not emulator_build.strip():
            raise MultiverseError("emulator_build must be explicit or 'unknown'")
        config_sha256 = _validate_hash(config_sha256, "config_sha256")
        frame_sha256 = _validate_hash(frame_sha256, "frame_sha256")
        if isinstance(frame_index, bool) or not isinstance(frame_index, int) or frame_index < 0:
            raise MultiverseError("frame_index must be a non-negative integer")
        if not simulated or rom_sha256 is not None:
            _validate_hash(rom_sha256, "rom_sha256")
        if source_branch_id is not None:
            _validate_id(source_branch_id, "source_branch_id")
        if parent_snapshot_id is not None:
            _validate_id(parent_snapshot_id, "parent_snapshot_id")
        if origin_run_id is not None:
            _validate_id(origin_run_id, "origin_run_id")
        _ensure_run_record(self.event_store, run_id, access_mode=access_mode,
                           simulated=simulated, lifecycle_mode=lifecycle_mode)

        snapshot_id = "snapshot-" + uuid.uuid4().hex
        blob = self.event_store.store_blob(
            snapshot_bytes, media_type="application/vnd.pokegenesis.emulator-snapshot",
            retention_class="private-emulator-state", access_namespace="branch-private",
            source="pg17_snapshot_store",
            provenance={"snapshot_id": snapshot_id, "run_id": run_id,
                        "rom_sha256": rom_sha256, "emulator_build": emulator_build,
                        "environment_id": environment_id, "simulated": simulated},
        )
        artifact_id = "artifact-" + snapshot_id
        self.event_store.register_artifact(
            artifact_id, run_id=run_id, blob_sha256=blob["sha256"],
            kind="emulator_snapshot", retention_class="private-emulator-state",
            access_namespace="branch-private", source="pg17_snapshot_store",
            provenance={"snapshot_id": snapshot_id, "frame_index": frame_index,
                        "frame_sha256": frame_sha256, "source_branch_id": source_branch_id},
        )
        manifest = {
            "schema_version": SCHEMA_VERSION, "manifest_version": 1,
            "snapshot_id": snapshot_id, "snapshot_type": "emulator_snapshot",
            "artifact_id": artifact_id, "snapshot_sha256": blob["sha256"],
            "size_bytes": blob["size_bytes"], "created_at_utc": _utc_now(),
            "run_id": run_id, "origin_run_id": origin_run_id,
            "rom_sha256": rom_sha256, "emulator_build": emulator_build,
            "environment_id": environment_id, "config_sha256": config_sha256,
            "frame_index": frame_index, "frame_sha256": frame_sha256,
            "source_branch_id": source_branch_id,
            "parent_snapshot_id": parent_snapshot_id,
            "access_mode": access_mode, "lifecycle_mode": lifecycle_mode,
            "simulated": simulated, "game_save": False, "neural_checkpoint": False,
            "storage": "EventStore content-addressed private blob",
        }
        manifest_digest = sha256_bytes(json.dumps(
            manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8"))
        manifest["manifest_sha256"] = manifest_digest
        manifest_path = self.manifests / f"{snapshot_id}.json"
        _atomic_create_json(manifest_path, manifest)
        self.event_store.append_event({
            "event_id": "event-snapshot-" + snapshot_id, "event_type": "snapshot_created",
            "schema_version": EVENT_SCHEMA_VERSION, "timestamp_utc": manifest["created_at_utc"],
            "monotonic_ns": time.perf_counter_ns(), "run_id": run_id,
            "episode_id": None, "step_id": None, "frame_id": None,
            "branch_id": source_branch_id, "correlation_id": snapshot_id,
            "source": "pg17_snapshot_store", "severity": "info",
            "provenance": {"access_mode": access_mode, "lifecycle_mode": lifecycle_mode,
                           "simulated": simulated},
            "payload": {"snapshot_id": snapshot_id, "snapshot_type": manifest["snapshot_type"],
                        "snapshot_sha256": blob["sha256"], "size_bytes": blob["size_bytes"],
                        "frame_index": frame_index, "frame_sha256": frame_sha256,
                        "artifact_id": artifact_id, "manifest_sha256": manifest_digest},
        })
        return SnapshotHandle(snapshot_id, blob["sha256"], artifact_id, str(manifest_path))

    def load(self, snapshot_id: str) -> tuple[bytes, dict[str, Any]]:
        snapshot_id = _validate_id(snapshot_id, "snapshot_id")
        path = self.manifests / f"{snapshot_id}.json"
        if path.is_symlink() or not path.is_file():
            raise MultiverseError("snapshot manifest is missing or is a symlink")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if (manifest.get("schema_version") != SCHEMA_VERSION
                or manifest.get("snapshot_id") != snapshot_id
                or manifest.get("snapshot_type") != "emulator_snapshot"
                or manifest.get("game_save") is not False
                or manifest.get("neural_checkpoint") is not False):
            raise MultiverseError("snapshot manifest type or version is invalid")
        declared_digest = _validate_hash(manifest.get("manifest_sha256"), "manifest_sha256")
        manifest_body = dict(manifest)
        manifest_body.pop("manifest_sha256", None)
        actual_digest = sha256_bytes(json.dumps(
            manifest_body, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8"))
        if actual_digest != declared_digest:
            raise MultiverseError("snapshot manifest checksum mismatch")
        blob = self.event_store.read_blob(_validate_hash(manifest.get("snapshot_sha256"),
                                                         "snapshot_sha256"))
        if len(blob) != manifest.get("size_bytes"):
            raise MultiverseError("snapshot manifest size does not match verified blob")
        event = self.event_store.get_event("event-snapshot-" + snapshot_id)
        if (event is None or event["event_type"] != "snapshot_created"
                or event["run_id"] != manifest["run_id"]
                or event["branch_id"] != manifest.get("source_branch_id")
                or event["correlation_id"] != snapshot_id
                or event["payload"].get("manifest_sha256") != declared_digest
                or event["payload"].get("snapshot_sha256") != manifest["snapshot_sha256"]):
            raise MultiverseError("snapshot manifest is not anchored to its append-only event")
        artifact = self.event_store.get_record(manifest.get("artifact_id"))
        if (artifact is None or artifact["record_type"] != "artifact"
                or artifact["run_id"] != manifest["run_id"]
                or artifact["payload"].get("kind") != "emulator_snapshot"
                or artifact["payload"].get("sha256") != manifest["snapshot_sha256"]
                or artifact["payload"].get("size_bytes") != manifest["size_bytes"]):
            raise MultiverseError("snapshot artifact record is missing or inconsistent")
        return blob, manifest


@dataclass(frozen=True, slots=True)
class BranchBudget:
    max_active_branches: int
    max_total_branches: int
    max_steps_per_branch: int
    max_frames_per_branch: int
    max_total_frames: int
    max_wall_seconds_per_branch: float

    def __post_init__(self) -> None:
        for name in ("max_active_branches", "max_total_branches", "max_steps_per_branch",
                     "max_frames_per_branch", "max_total_frames"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if (isinstance(self.max_wall_seconds_per_branch, bool)
                or not isinstance(self.max_wall_seconds_per_branch, (int, float))
                or not math.isfinite(self.max_wall_seconds_per_branch)
                or self.max_wall_seconds_per_branch <= 0):
            raise ValueError("max_wall_seconds_per_branch must be finite and positive")


@dataclass(slots=True)
class _BranchRuntime:
    branch_id: str
    run_id: str
    adapter: EmulatorAdapter
    adapter_identity: int
    reset_external_state: Callable[[], None]
    directory: Path
    metadata: dict[str, Any]
    parent_branch_id: str | None
    ancestors: list[str]
    mode: str
    simulated: bool
    status: str
    started_monotonic: float
    started_at_utc: str
    steps: int = 0
    frames: int = 0
    current_snapshot_id: str | None = None
    current_frame_index: int = 0
    current_frame_sha256: str = ""
    manifest_version: int = 0
    action_ids: set[str] = field(default_factory=set)


class BranchManager:
    """Budgeted LAB branch lifecycle; the primary adapter is never stepped here."""

    def __init__(self, event_store: EventStore, snapshot_store: SnapshotStore, *,
                 mode: str, access_mode: str, budget: BranchBudget,
                 simulated: bool, run_id: str | None = None, protected_adapters: Sequence[object] = (),
                 root: str | Path | None = None) -> None:
        if mode not in _MODES:
            raise ValueError("mode must be LAB or JOURNEY")
        if access_mode not in _ACCESS_MODES:
            raise ValueError("unsupported access mode")
        self.event_store = event_store
        self.snapshot_store = snapshot_store
        self.mode = mode
        self.access_mode = access_mode
        self.budget = budget
        if not isinstance(simulated, bool):
            raise TypeError("simulated must be an explicit boolean")
        self.simulated = simulated
        self.run_id = _validate_id(run_id or ("run-pg17-" + uuid.uuid4().hex), "run_id")
        repo = Path(__file__).resolve().parents[2]
        root_input = Path(root) if root is not None else repo / ".local" / "multiverse" / "branches"
        if root_input.is_symlink():
            raise MultiverseError("branch root cannot be a symlink")
        self.root = root_input.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        if self.root.is_symlink():
            raise MultiverseError("branch root cannot be a symlink")
        self._branches: dict[str, _BranchRuntime] = {}
        self._adapter_identities: set[int] = {id(item) for item in protected_adapters}
        self._closed = False
        _ensure_run_record(event_store, self.run_id, access_mode=access_mode,
                           simulated=simulated, lifecycle_mode=mode)

    def __enter__(self) -> Self:
        self._ensure_open()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def fork(self, snapshot_id: str, *, adapter_factory: Callable[[Path, Mapping[str, Any]], EmulatorAdapter],
             reset_external_state: Callable[[], None], branch_id: str | None = None) -> str:
        self._require_lab("fork")
        self._ensure_open()
        active = sum(branch.status == "ACTIVE" for branch in self._branches.values())
        if active >= self.budget.max_active_branches:
            raise BranchBudgetExceeded("maximum active branch count reached")
        if len(self._branches) >= self.budget.max_total_branches:
            raise BranchBudgetExceeded("maximum total branch count reached")
        snapshot, meta = self.snapshot_store.load(snapshot_id)
        if meta["lifecycle_mode"] != "LAB":
            raise ModeViolation("only a LAB snapshot can be used to fork a branch")
        if meta["simulated"] is not self.simulated:
            raise MultiverseError("snapshot simulation provenance differs from run")
        branch_id = _validate_id(branch_id or ("branch-" + uuid.uuid4().hex), "branch_id")
        if branch_id in self._branches or (self.root / branch_id).exists():
            raise MultiverseError("branch_id already exists; existing branch is preserved")
        if not callable(reset_external_state):
            raise MultiverseError("fork/restore requires a reset callback for external observer/action state")
        branch_dir = self.root / branch_id
        branch_dir.mkdir(parents=False, exist_ok=False)
        runtime_dir = branch_dir / "runtime"
        runtime_dir.mkdir()
        adapter_owned = False
        branch_registered = False
        try:
            self.event_store.store_record({
                "record_type": "episode", "record_id": branch_id, "version": 1,
                "schema_version": EVENT_SCHEMA_VERSION, "created_at_utc": _utc_now(),
                "source": "pg17_branch_manager", "run_id": self.run_id, "parent_id": None,
                "provenance": {"access_mode": self.access_mode, "lifecycle_mode": self.mode,
                               "simulated": self.simulated},
                "payload": {"reset_origin": snapshot_id, "reason": "branch_fork_started",
                            "branch_id": branch_id, "parent_branch_id": meta.get("source_branch_id"),
                            "environment_id": meta["environment_id"],
                            "snapshot_sha256": meta["snapshot_sha256"]},
            })
            branch_registered = True
            adapter = adapter_factory(runtime_dir, meta)
            if id(adapter) in self._adapter_identities:
                raise MultiverseError("adapter factory reused a protected or active adapter instance")
            adapter_owned = True
            self._adapter_identities.add(id(adapter))
            simulated = adapter.capabilities.simulated
            if not isinstance(simulated, bool):
                raise MultiverseError("adapter capabilities must declare a boolean simulated flag")
            if simulated is not meta["simulated"]:
                raise MultiverseError("adapter simulation provenance differs from snapshot")
            if not simulated:
                self._verify_real_adapter_isolation(adapter, runtime_dir, meta)
            adapter.open()
            adapter.restore(snapshot)
            frame = adapter.get_frame()
            frame_digest = _validate_frame(frame, simulated=simulated)
            if frame_digest != meta["frame_sha256"] or frame.frame_index != meta["frame_index"]:
                raise MultiverseError("restored frame pixels differ from the snapshot anchor")
            reset_external_state()
            parent_branch_id = meta.get("source_branch_id")
            ancestors = self._load_ancestors(parent_branch_id) if parent_branch_id else []
            runtime = _BranchRuntime(
                branch_id=branch_id, run_id=self.run_id, adapter=adapter,
                adapter_identity=id(adapter), reset_external_state=reset_external_state,
                directory=branch_dir, metadata=meta, parent_branch_id=parent_branch_id,
                ancestors=ancestors, mode=self.mode, simulated=simulated, status="ACTIVE",
                started_monotonic=time.monotonic(), started_at_utc=_utc_now(),
                current_snapshot_id=snapshot_id, current_frame_index=frame.frame_index,
                current_frame_sha256=frame_digest,
            )
            self._branches[branch_id] = runtime
            self._write_manifest(runtime, reason="branch_forked")
            self._emit("branch_forked", runtime, {
                "snapshot_id": snapshot_id, "snapshot_sha256": meta["snapshot_sha256"],
                "parent_branch_id": parent_branch_id, "ancestor_branch_ids": ancestors,
                "frame_index": frame.frame_index, "frame_sha256": frame_digest,
            })
            return branch_id
        except Exception as error:
            cleanup_error: Exception | None = None
            try:
                if "adapter" in locals() and adapter_owned:
                    adapter.close()
            except Exception as close_error:  # noqa: BLE001 - record adapter cleanup failure and preserve original fork error
                cleanup_error = close_error
                self._emit_error(run_id=self.run_id, branch_id=branch_id,
                                 event_type="branch_fork_cleanup_failed", error=close_error,
                                 provenance={"simulated": meta["simulated"],
                                             "access_mode": self.access_mode},
                                 branch_registered=branch_registered)
            self._emit_error(run_id=self.run_id, branch_id=branch_id,
                             event_type="branch_fork_failed", error=error,
                             provenance={"simulated": meta["simulated"], "access_mode": self.access_mode},
                             branch_registered=branch_registered)
            _atomic_create_json(branch_dir / "fork-failed.json", {
                "schema_version": SCHEMA_VERSION, "branch_id": branch_id,
                "run_id": self.run_id, "status": "FAILED",
                "reason": type(error).__name__, "created_at_utc": _utc_now(),
                "cleanup_error": type(cleanup_error).__name__ if cleanup_error else None,
                "artifacts_deleted": False, "simulated": meta["simulated"],
            })
            raise

    def step(self, branch_id: str, input_mask: int, hold_frames: int, *,
             action_id: str | None = None) -> dict[str, Any]:
        self._require_lab("branch step")
        branch = self._active_branch(branch_id)
        self._check_budget(branch, requested_frames=hold_frames)
        try:
            mask = validate_input(input_mask)
            frames = validate_frame_count(hold_frames)
        except (TypeError, ValueError) as error:
            self._emit_error(run_id=self.run_id, branch_id=branch_id,
                             event_type="branch_action_rejected", error=error,
                             provenance={"simulated": branch.simulated,
                                         "access_mode": self.access_mode})
            raise
        action_id = _validate_id(action_id or ("action-" + uuid.uuid4().hex), "action_id")
        if action_id in branch.action_ids:
            raise MultiverseError("action_id is duplicated in this branch")
        pre_frame = branch.adapter.get_frame()
        pre_hash = _validate_frame(pre_frame, simulated=branch.simulated)
        if pre_frame.frame_index != branch.current_frame_index or pre_hash != branch.current_frame_sha256:
            branch.status = "FAILED"
            error = MultiverseError("branch state changed outside the recorded action sequence")
            self._emit_error(run_id=self.run_id, branch_id=branch_id,
                             event_type="branch_external_state_drift", error=error,
                             provenance={"simulated": branch.simulated,
                                         "access_mode": self.access_mode})
            self._write_manifest(branch, reason="external_state_drift")
            self._close_adapter(branch)
            raise error
        started = time.monotonic()
        started_ns = time.perf_counter_ns()
        started_at = _utc_now()
        try:
            result = branch.adapter.step(mask, frames)
            post_hash = _validate_frame(result, simulated=branch.simulated)
            delta = result.frame_index - pre_frame.frame_index
            if delta != frames:
                raise MultiverseError(f"adapter advanced {delta} frames for {frames} requested")
            branch.steps += 1
            branch.frames += frames
            branch.current_frame_index = result.frame_index
            branch.current_frame_sha256 = post_hash
            branch.action_ids.add(action_id)
            row = {"schema_version": SCHEMA_VERSION, "branch_id": branch_id,
                   "action_id": action_id, "step_index": branch.steps,
                   "timestamp_utc": started_at, "completed_at_utc": _utc_now(),
                   "duration_seconds": round(time.monotonic() - started, 9),
                   "input_mask": mask, "hold_frames": frames,
                   "previous_frame_index": pre_frame.frame_index,
                   "frame_index": result.frame_index,
                   "pre_frame_sha256": pre_hash, "post_frame_sha256": post_hash,
                   "simulated": branch.simulated, "run_id": self.run_id,
                   "snapshot_id": branch.current_snapshot_id}
            self._emit("branch_action_completed", branch, row, monotonic_ns=started_ns)
            self._write_manifest(branch, reason="action_completed")
            return row
        except BaseException as error:
            branch.status = "FAILED"
            self._emit_error(run_id=self.run_id, branch_id=branch_id,
                             event_type="branch_action_failed", error=error,
                             provenance={"simulated": branch.simulated, "access_mode": self.access_mode})
            self._write_manifest(branch, reason=type(error).__name__)
            self._close_adapter(branch)
            raise

    def snapshot(self, branch_id: str) -> SnapshotHandle:
        self._require_lab("snapshot branch")
        branch = self._active_branch(branch_id)
        frame = branch.adapter.get_frame()
        frame_hash = _validate_frame(frame, simulated=branch.simulated)
        if frame.frame_index != branch.current_frame_index or frame_hash != branch.current_frame_sha256:
            raise MultiverseError("current branch frame changed outside its recorded action queue")
        try:
            state = branch.adapter.snapshot()
            handle = self.snapshot_store.save(
            state, run_id=self.run_id, access_mode=self.access_mode,
            simulated=branch.simulated, lifecycle_mode="LAB",
            environment_id=branch.metadata["environment_id"],
            rom_sha256=branch.metadata["rom_sha256"],
            emulator_build=branch.metadata["emulator_build"],
            config_sha256=branch.metadata["config_sha256"],
            frame_index=frame.frame_index, frame_sha256=frame_hash,
            source_branch_id=branch.branch_id,
            parent_snapshot_id=branch.current_snapshot_id,
            origin_run_id=branch.metadata.get("origin_run_id") or branch.metadata["run_id"],
            )
        except BaseException as error:
            branch.status = "FAILED"
            self._emit_error(run_id=self.run_id, branch_id=branch_id,
                             event_type="branch_snapshot_failed", error=error,
                             provenance={"simulated": branch.simulated,
                                         "access_mode": self.access_mode})
            self._write_manifest(branch, reason="snapshot_failed")
            self._close_adapter(branch)
            raise
        branch.current_snapshot_id = handle.snapshot_id
        branch.current_frame_index = frame.frame_index
        branch.current_frame_sha256 = frame_hash
        self._write_manifest(branch, reason="snapshot_created")
        self._emit("branch_snapshot_created", branch, {
            "snapshot_id": handle.snapshot_id, "snapshot_sha256": handle.snapshot_sha256,
            "artifact_id": handle.artifact_id, "frame_index": frame.frame_index,
            "frame_sha256": frame_hash,
        })
        return handle

    def restore(self, branch_id: str, snapshot_id: str) -> dict[str, Any]:
        self._require_lab("restore")
        branch = self._active_branch(branch_id)
        snapshot, meta = self.snapshot_store.load(snapshot_id)
        for field_name in ("rom_sha256", "emulator_build", "environment_id", "config_sha256"):
            if meta[field_name] != branch.metadata[field_name]:
                raise MultiverseError(f"snapshot {field_name} differs from branch lineage")
        if meta["lifecycle_mode"] != "LAB" or meta["simulated"] is not branch.simulated:
            raise ModeViolation("snapshot mode or simulation provenance is incompatible")
        if meta.get("source_branch_id") not in {branch.branch_id, branch.parent_branch_id, *branch.ancestors, None}:
            raise MultiverseError("restore snapshot is not in this branch ancestry")
        try:
            branch.adapter.restore(snapshot)
            frame = branch.adapter.get_frame()
            frame_hash = _validate_frame(frame, simulated=branch.simulated)
            if frame_hash != meta["frame_sha256"] or frame.frame_index != meta["frame_index"]:
                raise MultiverseError("restored RGB frame differs from snapshot anchor")
        except BaseException as error:
            branch.status = "FAILED"
            self._emit_error(run_id=self.run_id, branch_id=branch.branch_id,
                             event_type="branch_restore_failed",
                             error=error,
                             provenance={"simulated": branch.simulated, "access_mode": self.access_mode})
            self._write_manifest(branch, reason="restore_failed")
            try:
                self._close_adapter(branch)
            except Exception as close_error:  # noqa: BLE001 - a failed close must not hide the restore failure
                self._emit_error(run_id=self.run_id, branch_id=branch.branch_id,
                                 event_type="branch_restore_close_failed", error=close_error,
                                 provenance={"simulated": branch.simulated,
                                             "access_mode": self.access_mode})
            if isinstance(error, MultiverseError):
                raise
            raise MultiverseError("adapter restore failed") from error
        try:
            branch.reset_external_state()
        except BaseException as error:
            branch.status = "FAILED"
            self._emit_error(run_id=self.run_id, branch_id=branch.branch_id,
                             event_type="branch_external_state_reset_failed", error=error,
                             provenance={"simulated": branch.simulated,
                                         "access_mode": self.access_mode})
            self._write_manifest(branch, reason="external_state_reset_failed")
            self._close_adapter(branch)
            raise MultiverseError("external observation/action state reset failed") from error
        branch.current_snapshot_id = snapshot_id
        branch.current_frame_index = frame.frame_index
        branch.current_frame_sha256 = frame_hash
        self._emit("branch_restored", branch, {
            "snapshot_id": snapshot_id, "snapshot_sha256": meta["snapshot_sha256"],
            "frame_index": frame.frame_index, "frame_sha256": frame_hash,
            "external_state_reset": True,
        })
        self._write_manifest(branch, reason="branch_restored")
        return {"branch_id": branch_id, "snapshot_id": snapshot_id,
                "frame_index": frame.frame_index, "frame_sha256": frame_hash,
                "simulated": branch.simulated}

    def commit(self, branch_id: str) -> SnapshotHandle:
        self._require_lab("commit branch")
        branch = self._active_branch(branch_id)
        handle = self.snapshot(branch_id)
        try:
            self._close_adapter(branch)
        except BaseException as error:
            branch.status = "FAILED"
            self._emit_error(run_id=self.run_id, branch_id=branch.branch_id,
                             event_type="branch_commit_close_failed", error=error,
                             provenance={"simulated": branch.simulated,
                                         "access_mode": self.access_mode})
            self._write_manifest(branch, reason="commit_close_failed")
            raise
        branch.status = "COMMITTED"
        self._emit("branch_committed", branch, {
            "snapshot_id": handle.snapshot_id, "snapshot_sha256": handle.snapshot_sha256,
            "main_trajectory_mutated": False,
        })
        self._write_manifest(branch, reason="branch_committed")
        return handle

    def discard(self, branch_id: str, *, reason: str) -> None:
        self._require_lab("discard branch")
        branch = self._active_branch(branch_id)
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("discard reason must be explicit")
        try:
            self._close_adapter(branch)
        except BaseException as error:
            branch.status = "FAILED"
            self._emit_error(run_id=self.run_id, branch_id=branch.branch_id,
                             event_type="branch_discard_close_failed", error=error,
                             provenance={"simulated": branch.simulated,
                                         "access_mode": self.access_mode})
            self._write_manifest(branch, reason="discard_close_failed")
            raise
        branch.status = "DISCARDED"
        self._emit("branch_discarded", branch, {
            "reason": reason.strip(), "artifacts_deleted": False,
            "main_trajectory_mutated": False,
        })
        self._write_manifest(branch, reason=reason.strip())

    def manifest(self, branch_id: str) -> dict[str, Any]:
        branch = self._branch(branch_id)
        path = branch.directory / f"manifest-v{branch.manifest_version:06d}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def branch_tree(self, *, persist: bool = False) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = []
        for branch_dir in sorted(self.root.iterdir()):
            if not branch_dir.is_dir() or branch_dir.is_symlink():
                continue
            manifests = sorted(branch_dir.glob("manifest-v*.json"))
            if not manifests:
                continue
            if any(path.is_symlink() for path in manifests):
                raise MultiverseError("branch tree contains a symlink manifest")
            latest = json.loads(manifests[-1].read_text(encoding="utf-8"))
            if latest.get("schema_version") != SCHEMA_VERSION:
                raise MultiverseError("branch tree contains unsupported manifest version")
            nodes.append({key: latest.get(key) for key in (
                "branch_id", "run_id", "parent_branch_id", "ancestor_branch_ids", "parent_snapshot_id",
                "current_snapshot_id", "status", "mode", "simulated", "steps", "frames",
                "frame_index", "frame_sha256", "reason")})
        for failed_path in sorted(self.root.glob("*/fork-failed.json")):
            if failed_path.is_symlink():
                raise MultiverseError("branch tree contains a symlink failure record")
            failed = json.loads(failed_path.read_text(encoding="utf-8"))
            if failed.get("schema_version") != SCHEMA_VERSION:
                raise MultiverseError("branch tree contains unsupported failure record")
            if not any(node["branch_id"] == failed.get("branch_id") for node in nodes):
                nodes.append({"branch_id": failed.get("branch_id"), "run_id": failed.get("run_id"),
                              "parent_branch_id": None, "ancestor_branch_ids": [],
                              "parent_snapshot_id": None, "current_snapshot_id": None,
                              "status": "FAILED", "mode": self.mode,
                              "simulated": failed.get("simulated"), "steps": 0, "frames": 0,
                              "frame_index": None, "frame_sha256": None,
                              "reason": failed.get("reason")})
        known = {node["branch_id"] for node in nodes}
        missing_parents = sorted({node["parent_branch_id"] for node in nodes
                                  if node["parent_branch_id"] is not None
                                  and node["parent_branch_id"] not in known})
        tree = {"schema_version": SCHEMA_VERSION, "run_id": self.run_id,
                "lifecycle_mode": self.mode, "created_at_utc": _utc_now(),
                "branch_count": len(nodes), "nodes": nodes,
                "missing_parent_branch_ids": missing_parents,
                "complete": not missing_parents}
        if persist:
            tree_root = self.root / "trees"
            tree_root.mkdir(exist_ok=True)
            if tree_root.is_symlink():
                raise MultiverseError("branch tree directory cannot be a symlink")
            path = tree_root / f"tree-{uuid.uuid4().hex}.json"
            _atomic_create_json(path, tree)
            tree["tree_manifest_path"] = str(path)
        return tree

    def close(self) -> None:
        if self._closed:
            return
        close_failures = 0
        for branch in list(self._branches.values()):
            if branch.status == "ACTIVE":
                branch.status = "INTERRUPTED"
                self._emit("branch_interrupted", branch, {
                    "reason": "manager_closed_before_commit_or_discard",
                    "artifacts_deleted": False,
                })
                self._write_manifest(branch, reason="manager_interrupted")
                try:
                    self._close_adapter(branch)
                except Exception as error:  # noqa: BLE001 - close all remaining workers and finalize partial run
                    close_failures += 1
                    branch.status = "FAILED"
                    self._emit_error(run_id=self.run_id, branch_id=branch.branch_id,
                                     event_type="branch_interruption_close_failed", error=error,
                                     provenance={"simulated": branch.simulated,
                                                 "access_mode": self.access_mode})
                    self._write_manifest(branch, reason="interruption_close_failed")
        self._closed = True
        latest = self.event_store.get_record(self.run_id)
        if latest is not None and latest["record_type"] == "run":
            statuses = [branch.status for branch in self._branches.values()]
            final_status = "COMPLETED" if close_failures == 0 and all(status in {"COMMITTED", "DISCARDED"}
                                               for status in statuses) else "PARTIAL"
            self.event_store.store_record({
                "record_type": "run", "record_id": self.run_id,
                "version": latest["version"] + 1, "schema_version": EVENT_SCHEMA_VERSION,
                "created_at_utc": _utc_now(), "source": "pg17_multiverse",
                "run_id": None, "parent_id": None,
                "provenance": {"lifecycle_mode": self.mode, "simulated": self.simulated},
                "payload": {**latest["payload"], "status": final_status,
                            "branch_count": len(statuses),
                            "branch_status_counts": {status: statuses.count(status)
                                                     for status in sorted(set(statuses))},
                            "completed_at_utc": _utc_now()},
            })

    def _verify_real_adapter_isolation(self, adapter: EmulatorAdapter, runtime_dir: Path,
                                       snapshot_meta: Mapping[str, Any]) -> None:
        declared = getattr(adapter, "branch_isolation", None)
        adapter_runtime = getattr(adapter, "runtime_dir", None)
        if not isinstance(declared, Mapping) or adapter_runtime is None:
            raise MultiverseError("real adapter must attest private ROM/save/process isolation")
        runtime_path = Path(adapter_runtime).resolve()
        expected_path = runtime_dir.resolve()
        if runtime_path != expected_path:
            raise MultiverseError("real adapter runtime_dir must equal its unique private branch runtime")
        expected_rom = snapshot_meta.get("rom_sha256")
        if (declared.get("private_runtime") is not True
                or declared.get("save_isolated") is not True
                or declared.get("rom_sha256") != expected_rom
                or not declared.get("process_id")):
            raise MultiverseError("real adapter private runtime/save/ROM attestation is incomplete")

    def _load_ancestors(self, parent_branch_id: str) -> list[str]:
        parent_branch_id = _validate_id(parent_branch_id, "parent_branch_id")
        active_parent = self._branches.get(parent_branch_id)
        if active_parent is not None:
            return [*active_parent.ancestors, active_parent.branch_id]
        parent_dir = self.root / parent_branch_id
        if parent_dir.is_symlink() or not parent_dir.is_dir():
            raise MultiverseError("parent branch manifest is missing; ancestry cannot be verified")
        manifests = sorted(parent_dir.glob("manifest-v*.json"))
        if not manifests or any(path.is_symlink() for path in manifests):
            raise MultiverseError("parent branch manifest is missing or unsafe")
        parent = json.loads(manifests[-1].read_text(encoding="utf-8"))
        if parent.get("branch_id") != parent_branch_id:
            raise MultiverseError("parent branch manifest ID mismatch")
        ancestors = parent.get("ancestor_branch_ids")
        if not isinstance(ancestors, list) or any(not isinstance(item, str) for item in ancestors):
            raise MultiverseError("parent branch ancestry is malformed")
        return [*ancestors, parent_branch_id]

    def _check_budget(self, branch: _BranchRuntime, *, requested_frames: int) -> None:
        if isinstance(requested_frames, bool) or not isinstance(requested_frames, int):
            raise TypeError("requested_frames must be an integer")
        validate_frame_count(requested_frames)
        if branch.steps + 1 > self.budget.max_steps_per_branch:
            self._budget_failure(branch, "max_steps_per_branch")
        if branch.frames + requested_frames > self.budget.max_frames_per_branch:
            self._budget_failure(branch, "max_frames_per_branch")
        total_frames = sum(item.frames for item in self._branches.values()) + requested_frames
        if total_frames > self.budget.max_total_frames:
            self._budget_failure(branch, "max_total_frames")
        if time.monotonic() - branch.started_monotonic >= self.budget.max_wall_seconds_per_branch:
            self._budget_failure(branch, "max_wall_seconds_per_branch")

    def _budget_failure(self, branch: _BranchRuntime, limit_name: str) -> None:
        branch.status = "FAILED"
        self._emit("branch_budget_exceeded", branch, {
            "limit": limit_name, "steps": branch.steps, "frames": branch.frames,
            "artifacts_deleted": False,
        }, severity="warning")
        self._write_manifest(branch, reason=limit_name)
        self._close_adapter(branch)
        raise BranchBudgetExceeded(f"branch budget exceeded: {limit_name}")

    def _active_branch(self, branch_id: str) -> _BranchRuntime:
        branch = self._branch(branch_id)
        if branch.status != "ACTIVE":
            raise MultiverseError(f"branch is not active: {branch.status}")
        return branch

    def _branch(self, branch_id: str) -> _BranchRuntime:
        branch_id = _validate_id(branch_id, "branch_id")
        try:
            return self._branches[branch_id]
        except KeyError as error:
            raise MultiverseError("branch is not owned by this manager") from error

    def _write_manifest(self, branch: _BranchRuntime, *, reason: str) -> None:
        branch.manifest_version += 1
        manifest = {
            "schema_version": SCHEMA_VERSION, "manifest_version": branch.manifest_version,
            "branch_id": branch.branch_id, "run_id": branch.run_id,
            "parent_branch_id": branch.parent_branch_id,
            "ancestor_branch_ids": list(branch.ancestors),
            "parent_snapshot_id": branch.metadata.get("parent_snapshot_id"),
            "current_snapshot_id": branch.current_snapshot_id,
            "snapshot_type": "emulator_snapshot",
            "mode": branch.mode, "access_mode": self.access_mode,
            "environment_id": branch.metadata["environment_id"],
            "rom_sha256": branch.metadata["rom_sha256"],
            "emulator_build": branch.metadata["emulator_build"],
            "config_sha256": branch.metadata["config_sha256"],
            "simulated": branch.simulated, "status": branch.status,
            "steps": branch.steps, "frames": branch.frames,
            "max_steps": self.budget.max_steps_per_branch,
            "max_frames": self.budget.max_frames_per_branch,
            "max_wall_seconds": self.budget.max_wall_seconds_per_branch,
            "started_at_utc": branch.started_at_utc, "updated_at_utc": _utc_now(),
            "frame_index": branch.current_frame_index,
            "frame_sha256": branch.current_frame_sha256,
            "reason": reason, "main_trajectory_mutated": False,
            "game_save_written": False, "neural_checkpoint_written": False,
        }
        path = branch.directory / f"manifest-v{branch.manifest_version:06d}.json"
        _atomic_create_json(path, manifest)

    def _emit(self, event_type: str, branch: _BranchRuntime,
              payload: Mapping[str, Any], *, severity: str = "info",
              monotonic_ns: int | None = None) -> None:
        self.event_store.append_event({
            "event_id": "event-" + uuid.uuid4().hex, "event_type": event_type,
            "schema_version": EVENT_SCHEMA_VERSION, "timestamp_utc": _utc_now(),
            "monotonic_ns": monotonic_ns if monotonic_ns is not None else time.perf_counter_ns(),
            "run_id": branch.run_id, "episode_id": None, "step_id": None, "frame_id": None,
            "branch_id": branch.branch_id, "correlation_id": branch.branch_id,
            "source": "pg17_branch_manager", "severity": severity,
            "provenance": {"access_mode": self.access_mode, "lifecycle_mode": branch.mode,
                           "simulated": branch.simulated},
            "payload": dict(payload),
        })

    def _emit_error(self, *, run_id: str, branch_id: str, event_type: str,
                    error: BaseException, provenance: Mapping[str, Any],
                    branch_registered: bool = True) -> None:
        self.event_store.append_event({
            "event_id": "event-" + uuid.uuid4().hex, "event_type": event_type,
            "schema_version": EVENT_SCHEMA_VERSION, "timestamp_utc": _utc_now(),
            "monotonic_ns": time.perf_counter_ns(), "run_id": run_id,
            "episode_id": None, "step_id": None, "frame_id": None,
            "branch_id": branch_id if branch_registered else None, "correlation_id": branch_id,
            "source": "pg17_branch_manager", "severity": "error",
            "provenance": dict(provenance),
            "payload": {"error_type": type(error).__name__, "reason": str(error)[:500]},
        })

    def _close_adapter(self, branch: _BranchRuntime) -> None:
        branch.adapter.close()

    def _ensure_open(self) -> None:
        if self._closed:
            raise MultiverseError("branch manager is closed")

    def _require_lab(self, operation: str) -> None:
        if self.mode != "LAB":
            raise ModeViolation(f"{operation} is forbidden in JOURNEY mode")


def run_paired_ab(manager: BranchManager, snapshot_ids: Sequence[str], *,
                  conditions: Mapping[str, Sequence[tuple[int, int]]],
                  action_randomization_seed: int,
                  adapter_factory: Callable[[Path, Mapping[str, Any]], EmulatorAdapter],
                  external_state_reset_factory: Callable[[str], Callable[[], None]]) -> dict[str, Any]:
    """Run two equal-frame arms plus a no-op control from each base snapshot."""
    manager._require_lab("paired counterfactual experiment")
    if len(conditions) != 2:
        raise ValueError("exactly two named conditions are required for paired A/B")
    names = list(conditions)
    if any(not isinstance(name, str) or not _ID.fullmatch(name) for name in names):
        raise ValueError("condition names must be opaque safe IDs")
    normalized: dict[str, list[tuple[int, int]]] = {}
    totals: set[int] = set()
    for name, actions in conditions.items():
        if not actions:
            raise ValueError("each condition requires at least one action")
        normalized[name] = [(validate_input(mask), validate_frame_count(frames)) for mask, frames in actions]
        totals.add(sum(frames for _, frames in normalized[name]))
    if len(totals) != 1:
        raise ValueError("A/B conditions must consume the same frame budget")
    if not snapshot_ids:
        raise ValueError("at least one base snapshot is required")
    if isinstance(action_randomization_seed, bool) or not isinstance(action_randomization_seed, int):
        raise TypeError("action_randomization_seed must be an integer")
    rng = random.Random(action_randomization_seed)
    start_utc = _utc_now()
    results: list[dict[str, Any]] = []
    total_frames = next(iter(totals))
    for pair_index, snapshot_id in enumerate(snapshot_ids, start=1):
        _validate_id(snapshot_id, "snapshot_id")
        order = [*names, "noop_control"]
        rng.shuffle(order)
        arms: dict[str, dict[str, Any]] = {}
        for arm_name in order:
            branch_id = manager.fork(
                snapshot_id, adapter_factory=adapter_factory,
                reset_external_state=external_state_reset_factory(
                    f"pg17-pair-{pair_index}-{arm_name}"),
            )
            if arm_name == "noop_control":
                actions = [(0, total_frames)]
            else:
                actions = normalized[arm_name]
            trace = [manager.step(branch_id, mask, frames) for mask, frames in actions]
            final = manager.commit(branch_id)
            manifest = manager.manifest(branch_id)
            arms[arm_name] = {
                "branch_id": branch_id, "snapshot_id": final.snapshot_id,
                "snapshot_sha256": final.snapshot_sha256,
                "final_frame_index": manifest["frame_index"],
                "final_frame_sha256": manifest["frame_sha256"],
                "steps": len(trace), "frames": sum(row["hold_frames"] for row in trace),
                "simulated": manifest["simulated"], "action_trace": trace,
            }
        base_blob, base_meta = manager.snapshot_store.load(snapshot_id)
        del base_blob
        results.append({
            "pair_index": pair_index, "base_snapshot_id": snapshot_id,
            "base_snapshot_sha256": base_meta["snapshot_sha256"],
            "randomized_arm_order": order, "arms": arms,
            "all_arms_same_frame_budget": len({arm["frames"] for arm in arms.values()}) == 1,
            "same_snapshot_replay_is_independent": False,
        })
    distinct_snapshots = len({row["base_snapshot_sha256"] for row in results})
    simulated = any(arm["simulated"] for pair in results for arm in pair["arms"].values())
    experiment_id = "experiment-" + uuid.uuid4().hex
    protocol = {"conditions": normalized, "control": "no-op",
                "action_randomization_seed": action_randomization_seed,
                "snapshot_ids": list(snapshot_ids), "frame_budget_per_arm": total_frames}
    protocol_hash = sha256_bytes(json.dumps(
        protocol, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8"))
    artifact_id = "artifact-" + experiment_id
    report = {
        "schema_version": SCHEMA_VERSION, "experiment_id": experiment_id,
        "run_id": manager.run_id, "started_at_utc": start_utc, "ended_at_utc": _utc_now(),
        "lifecycle_mode": manager.mode, "access_mode": manager.access_mode,
        "conditions": names, "control": "no-op", "action_randomization_seed": action_randomization_seed,
        "protocol_sha256": protocol_hash, "artifact_id": artifact_id,
        "emulator_rng_seed": None, "rtc_controlled": None,
        "paired_run_count": len(results), "distinct_base_snapshot_count": distinct_snapshots,
        "independent_snapshot_pair_count": distinct_snapshots,
        "independence_claim": "one_pair_per_distinct_snapshot_hash; duplicate snapshots are dependent",
        "simulated": simulated, "scientific_result": None,
        "results": results,
        "limitations": ["Frame hashes are evidence of observed image difference only.",
                        "No game mechanic or causal effect is inferred by this runner.",
                        "The caller must provide a verified initial state and independent evaluator."],
    }
    report_hash = sha256_bytes(json.dumps(
        report, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8"))
    report["experiment_manifest_sha256"] = report_hash
    experiment_root = manager.snapshot_store.root / "experiments"
    experiment_root.mkdir(exist_ok=True)
    report_path = experiment_root / f"{experiment_id}.json"
    _atomic_create_json(report_path, report)
    serialized_report = (json.dumps(report, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")) + "\n").encode("utf-8")
    blob = manager.event_store.store_blob(
        serialized_report, media_type="application/vnd.pokegenesis.counterfactual-report+json",
        retention_class="private-experiment-report", access_namespace="branch-private",
        source="pg17_paired_ab",
        provenance={"experiment_id": experiment_id, "run_id": manager.run_id,
                    "simulated": simulated, "protocol_sha256": protocol_hash},
    )
    manager.event_store.register_artifact(
        artifact_id, run_id=manager.run_id, blob_sha256=blob["sha256"],
        kind="counterfactual_experiment_report", retention_class="private-experiment-report",
        access_namespace="branch-private", source="pg17_paired_ab",
        provenance={"experiment_id": experiment_id, "report_sha256": report_hash},
    )
    manager.event_store.store_record({
        "record_type": "experiment", "record_id": experiment_id, "version": 1,
        "schema_version": EVENT_SCHEMA_VERSION, "created_at_utc": _utc_now(),
        "source": "pg17_paired_ab", "run_id": manager.run_id, "parent_id": None,
        "provenance": {"access_mode": manager.access_mode,
                       "lifecycle_mode": manager.mode, "simulated": simulated},
        "payload": {"protocol_hash": protocol_hash,
                    "budget": {"frame_budget_per_arm": total_frames,
                               "branch_budget": {"max_active_branches": manager.budget.max_active_branches,
                                                  "max_total_branches": manager.budget.max_total_branches,
                                                  "max_steps_per_branch": manager.budget.max_steps_per_branch,
                                                  "max_frames_per_branch": manager.budget.max_frames_per_branch,
                                                  "max_total_frames": manager.budget.max_total_frames,
                                                  "max_wall_seconds_per_branch": manager.budget.max_wall_seconds_per_branch}},
                    "stopping_rule": "finite_branch_budgets_and_all_pairs_completed",
                    "result": {"execution_status": "completed", "simulated": simulated,
                               "scientific_result": None, "experiment_manifest_sha256": report_hash,
                               "artifact_id": artifact_id},
                    "deviations": []},
    })
    manager.event_store.append_event({
        "event_id": "event-counterfactual-" + experiment_id,
        "event_type": "counterfactual_experiment_completed",
        "schema_version": EVENT_SCHEMA_VERSION, "timestamp_utc": _utc_now(),
        "monotonic_ns": time.perf_counter_ns(), "run_id": manager.run_id,
        "episode_id": None, "step_id": None, "frame_id": None, "branch_id": None,
        "correlation_id": experiment_id, "source": "pg17_paired_ab", "severity": "info",
        "provenance": {"access_mode": manager.access_mode,
                       "lifecycle_mode": manager.mode, "simulated": simulated},
        "payload": {"experiment_id": experiment_id, "protocol_sha256": protocol_hash,
                    "manifest_sha256": report_hash, "artifact_id": artifact_id,
                    "paired_run_count": len(results), "distinct_base_snapshot_count": distinct_snapshots,
                    "scientific_result": None},
    })
    return report
