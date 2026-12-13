"""Bounded Windows-spawn worker scheduler; registered smoke jobs are synthetic only."""

from __future__ import annotations

import ctypes
import hashlib
import json
import math
import multiprocessing
import os
import queue
import re
import shutil
import subprocess
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "pg28-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$")
_RUN_ID = re.compile(r"^run-pg28-[a-z0-9][a-z0-9-]{0,70}$")
_WORKER_KINDS = {"synthetic_probe", "synthetic_failure", "synthetic_crash_once"}
_MAX_STEPS = 10_000
_MAX_WALL_SECONDS = 300


class SchedulerError(ValueError):
    """A worker request or resource schedule violates the PG-28 contract."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise SchedulerError(f"{label} must be a safe opaque identifier")
    return value


def _write_exclusive(path: Path, value: Mapping[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _append_hash_event(path: Path, event: Mapping[str, Any], previous_hash: str,
                       *, max_total_bytes: int | None = None) -> str | None:
    body = {**dict(event), "previous_hash": previous_hash}
    digest = hashlib.sha256(_canonical(body)).hexdigest()
    encoded = json.dumps({**body, "event_hash": digest}, sort_keys=True,
                         ensure_ascii=False, allow_nan=False) + "\n"
    if max_total_bytes is not None:
        current_bytes = sum(item.stat().st_size for item in path.parent.iterdir() if item.is_file())
        if current_bytes + len(encoded.encode("utf-8")) > max_total_bytes:
            return None
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    return digest


def verify_hash_journal(path: str | Path) -> dict[str, Any]:
    """Verify sequence, predecessor and content hash for one private event journal."""
    events: list[dict[str, Any]] = []
    previous = "0" * 64
    for sequence, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SchedulerError(f"event journal has invalid JSON on line {sequence}") from exc
        digest = event.pop("event_hash", None)
        if event.get("sequence") != sequence or event.get("previous_hash") != previous:
            raise SchedulerError(f"event journal chain is broken on line {sequence}")
        if digest != hashlib.sha256(_canonical(event)).hexdigest():
            raise SchedulerError(f"event journal hash mismatch on line {sequence}")
        event["event_hash"] = digest
        previous = digest
        events.append(event)
    return {"valid": True, "event_count": len(events), "head_sha256": previous}


def derive_seed(base_seed: int, run_id: str, worker_id: str) -> int:
    if isinstance(base_seed, bool) or not isinstance(base_seed, int) or base_seed < 0:
        raise SchedulerError("base_seed must be a non-negative integer")
    _id(run_id, "run_id")
    _id(worker_id, "worker_id")
    digest = hashlib.sha256(f"pg28:{base_seed}:{run_id}:{worker_id}".encode()).digest()
    return int.from_bytes(digest[:4], "big")


def _memory_snapshot() -> dict[str, int | None]:
    if os.name == "nt":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return {"total_bytes": int(status.ullTotalPhys), "available_bytes": int(status.ullAvailPhys)}
    return {"total_bytes": None, "available_bytes": None}


def _gpu_inventory() -> dict[str, Any]:
    names: list[str] = []
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ';'"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if result.returncode == 0:
            names = [item.strip() for item in result.stdout.split(";") if item.strip()]
    except (OSError, subprocess.TimeoutExpired):
        pass
    nvml = shutil.which("nvidia-smi")
    return {"devices": names, "utilization_percent": None, "memory_used_bytes": None,
            "metrics_status": "available" if nvml else "unavailable",
            "metrics_reason": None if nvml else "no verified GPU metrics provider is installed"}


def resource_snapshot(private_root: Path) -> dict[str, Any]:
    """Collect system capacity and explicitly nullable device metrics."""
    root = Path(private_root).resolve()
    usage = shutil.disk_usage(root)
    memory = _memory_snapshot()
    return {
        "schema_version": SCHEMA_VERSION, "sampled_at_utc": _utc_now(),
        "cpu": {"logical_processors": os.cpu_count() or 1, "reserved_logical_processors": 0,
                "utilization_percent": None, "utilization_reason": "no verified system CPU sampler configured"},
        "memory": {**memory, "reserved_bytes": 0},
        "disk": {"root_id": "private-workspace", "free_bytes": int(usage.free),
                 "reserved_bytes": 0, "total_bytes": int(usage.total)},
        "gpu": _gpu_inventory(),
    }


@dataclass(frozen=True)
class WorkerBudget:
    max_steps: int
    wall_seconds: float
    cpu_units: int
    memory_bytes: int
    disk_bytes: int

    def to_dict(self) -> dict[str, int | float]:
        return {"max_steps": self.max_steps, "wall_seconds": self.wall_seconds,
                "cpu_units": self.cpu_units, "memory_bytes": self.memory_bytes,
                "disk_bytes": self.disk_bytes}


@dataclass(frozen=True)
class WorkerRequest:
    worker_id: str
    variant_id: str
    worker_kind: str
    budget: WorkerBudget
    priority: int = 0

    def validate(self) -> None:
        _id(self.worker_id, "worker_id")
        _id(self.variant_id, "variant_id")
        if self.worker_kind not in _WORKER_KINDS:
            raise SchedulerError("worker_kind is not registered; training workers are not implemented in PG-28")
        budget = self.budget
        if isinstance(budget.max_steps, bool) or not 1 <= budget.max_steps <= _MAX_STEPS:
            raise SchedulerError(f"max_steps must be between 1 and {_MAX_STEPS}")
        if isinstance(budget.wall_seconds, bool) or not isinstance(budget.wall_seconds, (int, float)) or not math.isfinite(budget.wall_seconds) or not 0 < budget.wall_seconds <= _MAX_WALL_SECONDS:
            raise SchedulerError(f"wall_seconds must be finite, positive, and <= {_MAX_WALL_SECONDS}")
        for name in ("cpu_units", "memory_bytes", "disk_bytes"):
            value = getattr(budget, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise SchedulerError(f"budget.{name} must be a positive integer")
        if budget.disk_bytes < max(4096, budget.max_steps * 1024 + 2048):
            raise SchedulerError("budget.disk_bytes is too small for the bounded manifest, events and result")
        if isinstance(self.priority, bool) or not isinstance(self.priority, int):
            raise SchedulerError("priority must be an integer")

    def manifest(self, *, run_id: str, base_seed: int, code_commit: str,
                 config_sha256: str, dirty_tree_sha256: str, attempt: int) -> dict[str, Any]:
        self.validate()
        return validate_worker_manifest({
            "schema_version": SCHEMA_VERSION, "run_id": run_id,
            "worker_id": self.worker_id, "attempt": attempt,
            "experiment_id": run_id, "variant_id": self.variant_id,
            "worker_kind": self.worker_kind, "mode": "VISION_ONLY",
            "simulated": True, "rom_sha256": None, "save_namespace": None,
            "seed": derive_seed(base_seed, run_id, self.worker_id),
            "priority": self.priority, "budget": self.budget.to_dict(),
            "code_commit": code_commit, "config_sha256": config_sha256,
            "dirty_tree_sha256": dirty_tree_sha256,
            "created_at_utc": _utc_now(),
        })


def validate_worker_manifest(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Validate that a worker has no path to non-synthetic game/training inputs."""
    required = {"schema_version", "run_id", "worker_id", "attempt", "experiment_id", "variant_id",
                "worker_kind", "mode", "simulated", "rom_sha256", "save_namespace", "seed", "priority",
                "budget", "code_commit", "config_sha256", "dirty_tree_sha256", "created_at_utc"}
    if not isinstance(manifest, Mapping) or set(manifest) != required:
        raise SchedulerError("worker manifest fields do not match pg28-v1")
    if manifest["schema_version"] != SCHEMA_VERSION or manifest["mode"] != "VISION_ONLY":
        raise SchedulerError("worker schema or access mode is unsupported")
    if manifest["simulated"] is not True or manifest["rom_sha256"] is not None or manifest["save_namespace"] is not None:
        raise SchedulerError("registered PG-28 workers must be synthetic and game-data-free")
    for field in ("run_id", "worker_id", "experiment_id", "variant_id"):
        _id(manifest[field], field)
    if not _RUN_ID.fullmatch(manifest["run_id"]):
        raise SchedulerError("worker run_id is invalid")
    if manifest["worker_kind"] not in _WORKER_KINDS:
        raise SchedulerError("worker kind is not allowlisted")
    if isinstance(manifest["attempt"], bool) or not isinstance(manifest["attempt"], int) or manifest["attempt"] < 0:
        raise SchedulerError("worker attempt must be a non-negative integer")
    if isinstance(manifest["seed"], bool) or not isinstance(manifest["seed"], int) or manifest["seed"] < 0:
        raise SchedulerError("worker seed must be a non-negative integer")
    if isinstance(manifest["priority"], bool) or not isinstance(manifest["priority"], int):
        raise SchedulerError("worker priority must be an integer")
    if not re.fullmatch(r"[a-f0-9]{40}", str(manifest["code_commit"])):
        raise SchedulerError("worker code_commit must be a Git SHA-1")
    for field in ("config_sha256", "dirty_tree_sha256"):
        if not re.fullmatch(r"[a-f0-9]{64}", str(manifest[field])):
            raise SchedulerError(f"worker {field} must be a SHA-256")
    budget = manifest["budget"]
    expected_budget = {"max_steps", "wall_seconds", "cpu_units", "memory_bytes", "disk_bytes"}
    if not isinstance(budget, Mapping) or set(budget) != expected_budget:
        raise SchedulerError("worker budget fields do not match pg28-v1")
    WorkerRequest(manifest["worker_id"], manifest["variant_id"], manifest["worker_kind"],
                  WorkerBudget(budget["max_steps"], budget["wall_seconds"], budget["cpu_units"],
                               budget["memory_bytes"], budget["disk_bytes"]), manifest["priority"]).validate()
    return dict(manifest)


def validate_run_summary(summary: Mapping[str, Any]) -> dict[str, Any]:
    """Validate an exported run summary and reject any non-synthetic worker result."""
    if not isinstance(summary, Mapping) or summary.get("schema_version") != SCHEMA_VERSION:
        raise SchedulerError("run summary schema is unsupported")
    if summary.get("execution_kind") != "synthetic_process_scheduler_smoke" or summary.get("simulated") is not True:
        raise SchedulerError("run summary must describe an explicitly synthetic scheduler smoke")
    if summary.get("mode") != "VISION_ONLY" or summary.get("mp_start_method") != "spawn":
        raise SchedulerError("run summary mode or process start method is invalid")
    if not _RUN_ID.fullmatch(str(summary.get("run_id", ""))):
        raise SchedulerError("run summary run_id is invalid")
    if summary.get("status") not in {"completed", "completed_with_failures"}:
        raise SchedulerError("run summary status is invalid")
    workers = summary.get("worker_results")
    if not isinstance(workers, list) or not workers or len(workers) > 64:
        raise SchedulerError("run summary worker_results must contain 1 to 64 items")
    worker_ids: set[str] = set()
    for worker in workers:
        if not isinstance(worker, Mapping) or not isinstance(worker.get("worker_id"), str):
            raise SchedulerError("run summary worker result is malformed")
        worker_id = _id(worker["worker_id"], "worker_id")
        if worker_id in worker_ids:
            raise SchedulerError("run summary worker IDs must be unique")
        worker_ids.add(worker_id)
        if worker.get("status") not in {"completed", "failed", "cancelled", "budget_exceeded", "blocked"}:
            raise SchedulerError("run summary worker status is invalid")
        result = worker.get("result")
        if result is not None and (not isinstance(result, Mapping) or result.get("simulated") is not True):
            raise SchedulerError("run summary contains a result not explicitly marked synthetic")
    for field in ("config_sha256", "dirty_tree_sha256"):
        if not re.fullmatch(r"[a-f0-9]{64}", str(summary.get(field, ""))):
            raise SchedulerError(f"run summary {field} must be a SHA-256")
    if not re.fullmatch(r"[a-f0-9]{40}", str(summary.get("code_commit", ""))):
        raise SchedulerError("run summary code_commit must be a Git SHA-1")
    if not isinstance(summary.get("resource_snapshot"), Mapping):
        raise SchedulerError("run summary requires a resource snapshot")
    journal = summary.get("journal_verification")
    if not isinstance(journal, Mapping) or journal.get("valid") is not True:
        raise SchedulerError("run summary journal must verify")
    worker_journals = summary.get("worker_journal_verification")
    if not isinstance(worker_journals, Mapping) or any(
            not isinstance(item, Mapping) or item.get("valid") is not True
            for item in worker_journals.values()):
        raise SchedulerError("all worker journals must verify")
    return dict(summary)


@dataclass
class _WorkerState:
    request: WorkerRequest
    manifest: dict[str, Any]
    attempt_dir: Path
    process: multiprocessing.Process
    pause_event: Any
    cancel_event: Any
    started_at: float
    attempt: int
    heartbeat_at: float
    terminal: bool = False
    cancel_reason: str | None = None


class SchedulerController:
    """Cooperative controls exposed to a local supervisor during a run."""

    def __init__(self, states: dict[str, _WorkerState], emit: Callable[[str, dict[str, Any]], None]):
        self._states = states
        self._emit = emit

    def pause(self, worker_id: str) -> None:
        state = self._states.get(worker_id)
        if state is None or state.terminal:
            raise SchedulerError("worker is not active")
        state.pause_event.set()
        self._emit("worker_pause_requested", {"worker_id": worker_id, "attempt": state.attempt})

    def resume(self, worker_id: str) -> None:
        state = self._states.get(worker_id)
        if state is None or state.terminal:
            raise SchedulerError("worker is not active")
        state.pause_event.clear()
        self._emit("worker_resume_requested", {"worker_id": worker_id, "attempt": state.attempt})

    def cancel(self, worker_id: str) -> None:
        state = self._states.get(worker_id)
        if state is None or state.terminal:
            raise SchedulerError("worker is not active")
        state.cancel_event.set()
        state.cancel_reason = "user_cancel"
        self._emit("worker_cancel_requested", {"worker_id": worker_id, "attempt": state.attempt})


def _worker_main(manifest: dict[str, Any], attempt_dir_text: str, event_queue: Any,
                 pause_event: Any, cancel_event: Any, step_delay: float) -> None:
    """Spawn target. Only bounded synthetic probes are registered in this phase."""
    attempt_dir = Path(attempt_dir_text)
    worker_id = manifest["worker_id"]
    event_path = attempt_dir / "worker-events.jsonl"
    disk_budget = manifest["budget"]["disk_bytes"]
    previous_hash = "0" * 64
    sequence = 0

    def record(event_type: str, payload: dict[str, Any]) -> bool:
        nonlocal previous_hash, sequence
        sequence += 1
        body = {"schema_version": SCHEMA_VERSION, "event_id": f"{worker_id}:{manifest['attempt']}:{sequence}",
                "sequence": sequence, "created_at_utc": _utc_now(), "worker_id": worker_id,
                "attempt": manifest["attempt"], "event_type": event_type, "payload": payload}
        limit = disk_budget if event_type == "worker_finished" else max(0, disk_budget - 2048)
        new_hash = _append_hash_event(event_path, body, previous_hash, max_total_bytes=limit)
        if new_hash is None:
            return False
        previous_hash = new_hash
        event_queue.put({"worker_id": worker_id, "attempt": manifest["attempt"],
                         "event_type": event_type, "payload": payload, "created_at_utc": body["created_at_utc"]})
        return True

    started = time.monotonic()
    steps_done = 0
    digest = hashlib.sha256()
    status = "failed"
    error: str | None = None
    record("worker_started", {"pid": os.getpid(), "worker_kind": manifest["worker_kind"],
                               "seed": manifest["seed"], "simulated": True})
    try:
        kind = manifest["worker_kind"]
        if kind == "synthetic_crash_once" and manifest["attempt"] == 0:
            os._exit(71)
        if kind == "synthetic_failure":
            raise RuntimeError("intentional synthetic worker failure")
        budget = manifest["budget"]
        was_paused = False
        for step in range(budget["max_steps"]):
            while pause_event.is_set():
                if not was_paused:
                    record("worker_paused", {"steps_done": steps_done})
                    was_paused = True
                if cancel_event.is_set():
                    status = "cancelled"
                    break
                time.sleep(0.02)
            if was_paused and not cancel_event.is_set():
                record("worker_resumed", {"steps_done": steps_done})
                was_paused = False
            if status == "cancelled" or cancel_event.is_set():
                status = "cancelled"
                break
            if time.monotonic() - started >= budget["wall_seconds"]:
                status = "budget_exceeded"
                break
            digest.update(f"{manifest['seed']}:{step}".encode("ascii"))
            steps_done += 1
            if not record("heartbeat", {"steps_done": steps_done,
                                         "elapsed_seconds": round(time.monotonic() - started, 6)}):
                status = "budget_exceeded"
                error = "worker disk budget exceeded while recording heartbeat"
                break
            if step_delay > 0:
                time.sleep(step_delay)
        else:
            status = "completed"
    except Exception as exc:  # noqa: BLE001 - isolate arbitrary failures at the worker boundary
        status = "failed"
        error = f"{type(exc).__name__}: {exc}"
        record("worker_exception", {"error": error})
    result = {"schema_version": SCHEMA_VERSION, "worker_id": worker_id, "attempt": manifest["attempt"],
              "status": status, "simulated": True, "worker_kind": manifest["worker_kind"],
              "pid": os.getpid(), "seed": manifest["seed"], "steps_done": steps_done,
              "duration_seconds": round(time.monotonic() - started, 6),
              "steps_per_second": round(steps_done / max(time.monotonic() - started, 1e-9), 6),
              "output_sha256": digest.hexdigest() if steps_done else None,
              "error": error, "events_head_sha256": previous_hash,
              "finished_at_utc": _utc_now()}
    result_bytes = len((json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    current_bytes = sum(item.stat().st_size for item in attempt_dir.iterdir() if item.is_file())
    if current_bytes + result_bytes > disk_budget:
        result = {**result, "status": "budget_exceeded", "error": "worker disk budget exceeded before result write"}
        result_bytes = len((json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    if current_bytes + result_bytes <= disk_budget:
        _write_exclusive(attempt_dir / "worker-result.json", result)
    record("worker_finished", {"status": status, "steps_done": steps_done, "error": error})
    event_queue.put({"worker_id": worker_id, "attempt": manifest["attempt"],
                     "event_type": "terminal", "payload": result, "created_at_utc": _utc_now()})


class ParallelTrainingScheduler:
    """Local process scheduler; no ROM, save, model or real training access is implemented."""

    def __init__(self, *, private_root: str | Path, run_id: str, base_seed: int,
                 code_commit: str, config_sha256: str, max_workers: int = 1,
                 dirty_tree_sha256: str | None = None,
                 minimum_free_ram_bytes: int = 1024 * 1024 * 1024,
                 minimum_free_disk_bytes: int = 1024 * 1024 * 1024,
                 max_restarts: int = 0, step_delay_seconds: float = 0.0,
                 heartbeat_timeout_seconds: float = 10.0) -> None:
        if not _RUN_ID.fullmatch(run_id):
            raise SchedulerError("run_id must match run-pg28-<lowercase-id>")
        requested_root = Path(private_root).expanduser().absolute()
        if any(item.is_symlink() or bool(getattr(item, "is_junction", lambda: False)())
               for item in (requested_root, *requested_root.parents)):
            raise SchedulerError("private root cannot be a symlink")
        self.private_root = requested_root.resolve()
        if isinstance(max_workers, bool) or not 1 <= max_workers <= 8:
            raise SchedulerError("max_workers must be in [1, 8]")
        if max_workers > (os.cpu_count() or 1):
            raise SchedulerError("max_workers cannot exceed detected logical processors")
        if isinstance(max_restarts, bool) or not 0 <= max_restarts <= 2:
            raise SchedulerError("max_restarts must be in [0, 2]")
        for name, amount in (("minimum_free_ram_bytes", minimum_free_ram_bytes),
                             ("minimum_free_disk_bytes", minimum_free_disk_bytes)):
            if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
                raise SchedulerError(f"{name} must be a non-negative integer")
        if not math.isfinite(step_delay_seconds) or not 0 <= step_delay_seconds <= 1:
            raise SchedulerError("step delay must be between 0 and 1 second")
        if not math.isfinite(heartbeat_timeout_seconds) or not 0.1 <= heartbeat_timeout_seconds <= 60:
            raise SchedulerError("heartbeat timeout must be between 0.1 and 60 seconds")
        if not re.fullmatch(r"[a-f0-9]{40}", code_commit):
            raise SchedulerError("code_commit must be a Git SHA-1")
        if not re.fullmatch(r"[a-f0-9]{64}", config_sha256):
            raise SchedulerError("config_sha256 must be a SHA-256")
        if dirty_tree_sha256 is not None and not re.fullmatch(r"[a-f0-9]{64}", dirty_tree_sha256):
            raise SchedulerError("dirty_tree_sha256 must be a SHA-256")
        self.run_id = run_id
        derive_seed(base_seed, run_id, "pg28-validation-worker")
        self.base_seed = base_seed
        self.code_commit = code_commit
        self.config_sha256 = config_sha256
        self.dirty_tree_sha256 = dirty_tree_sha256 or hashlib.sha256(b"").hexdigest()
        self.max_workers = max_workers
        self.minimum_free_ram_bytes = minimum_free_ram_bytes
        self.minimum_free_disk_bytes = minimum_free_disk_bytes
        self.max_restarts = max_restarts
        self.step_delay_seconds = step_delay_seconds
        self.heartbeat_timeout_seconds = heartbeat_timeout_seconds

    def run(self, requests: Sequence[WorkerRequest], *,
            on_event: Callable[[dict[str, Any], SchedulerController], None] | None = None) -> dict[str, Any]:
        if not requests:
            raise SchedulerError("at least one worker request is required")
        for request in requests:
            request.validate()
        worker_ids = [request.worker_id for request in requests]
        if len(set(worker_ids)) != len(worker_ids):
            raise SchedulerError("worker IDs must be unique within a run")
        ordered = sorted(requests, key=lambda item: (-item.priority, item.worker_id))
        priority_order = [item.worker_id for item in ordered]
        if len(ordered) > 64:
            raise SchedulerError("at most 64 workers may be queued")
        if max(item.budget.cpu_units for item in ordered) > (os.cpu_count() or 1):
            raise SchedulerError("a worker requests more CPU units than the host exposes")
        if any(item.budget.disk_bytes > 1024 * 1024 * 1024 for item in ordered):
            raise SchedulerError("per-worker disk budget exceeds the 1 GiB PG-28 cap")
        self.private_root.mkdir(parents=True, exist_ok=True)
        inventory = resource_snapshot(self.private_root)
        cpu_windows = [sum(item.budget.cpu_units for item in ordered[index:index + self.max_workers])
                       for index in range(len(ordered))]
        memory_windows = [sum(item.budget.memory_bytes for item in ordered[index:index + self.max_workers])
                          for index in range(len(ordered))]
        disk_windows = [sum(item.budget.disk_bytes for item in ordered[index:index + self.max_workers])
                        for index in range(len(ordered))]
        total_cpu = max(cpu_windows)
        total_memory = max(memory_windows)
        total_disk = max(disk_windows)
        if total_cpu > int(inventory["cpu"]["logical_processors"]):
            raise SchedulerError("peak worker CPU reservations exceed logical processors")
        if total_memory > int(inventory["memory"]["available_bytes"] or 0) - self.minimum_free_ram_bytes:
            raise SchedulerError("worker memory reservations exceed available RAM with safety reserve")
        if total_disk > int(inventory["disk"]["free_bytes"]) - self.minimum_free_disk_bytes:
            raise SchedulerError("worker disk reservations exceed free space with safety reserve")
        run_dir = self.private_root / self.run_id
        run_dir.mkdir(exist_ok=False)
        worker_root = run_dir / "workers"
        worker_root.mkdir()
        events_path = run_dir / "events.jsonl"
        event_head = "0" * 64
        event_sequence = 0

        def emit(event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
            nonlocal event_head, event_sequence
            event_sequence += 1
            event = {"schema_version": SCHEMA_VERSION, "event_id": f"{self.run_id}:{event_sequence}",
                     "sequence": event_sequence, "created_at_utc": _utc_now(), "source": "pg28_scheduler",
                     "mode": "VISION_ONLY", "simulated": True, "event_type": event_type,
                     "payload": payload}
            event_head = _append_hash_event(events_path, event, event_head)
            return event

        _write_exclusive(run_dir / "resource-snapshot.json", inventory)
        config = {"run_id": self.run_id, "base_seed": self.base_seed, "max_workers": self.max_workers,
                  "max_restarts": self.max_restarts, "worker_ids": priority_order,
                  "worker_budgets": {item.worker_id: item.budget.to_dict() for item in ordered},
                  "code_commit": self.code_commit, "dirty_tree_sha256": self.dirty_tree_sha256}
        config_sha = hashlib.sha256(_canonical(config)).hexdigest()
        run_card = {"schema_version": SCHEMA_VERSION, "run_id": self.run_id,
                    "created_at_utc": _utc_now(), "status": "running",
                    "execution_kind": "synthetic_process_scheduler_smoke", "simulated": True,
                    "mode": "VISION_ONLY", "mp_start_method": "spawn", "priority_order": priority_order,
                    "max_workers": self.max_workers, "reserved_cpu_units_peak": total_cpu,
                    "reserved_memory_bytes": total_memory, "reserved_disk_bytes": total_disk,
                    "queued_worker_count": len(ordered),
                    "resource_snapshot": inventory, "scheduler_config_sha256": config_sha,
                    "config_sha256": self.config_sha256, "dirty_tree_sha256": self.dirty_tree_sha256,
                    "code_commit": self.code_commit,
                    "limitations": ["synthetic workers; no training or game environment",
                                     "CPU units are scheduler reservations, not OS affinity",
                                     "GPU utilization and VRAM are unavailable without a verified provider"]}
        _write_exclusive(run_dir / "run-card.json", run_card)
        emit("run_created", {"worker_count": len(ordered), "priority_order": priority_order,
                              "resource_reservations": {"cpu_units": total_cpu,
                                  "memory_bytes": total_memory, "disk_bytes": total_disk}})
        for request in ordered:
            emit("worker_queued", {"worker_id": request.worker_id, "priority": request.priority,
                                   "variant_id": request.variant_id, "simulated": True})

        ctx = multiprocessing.get_context("spawn")
        message_queue = ctx.Queue()
        states: dict[str, _WorkerState] = {}
        terminal: dict[str, dict[str, Any]] = {}
        attempts = {item.worker_id: 0 for item in ordered}
        started_total = time.monotonic()
        last_resource_sample = started_total
        pending = list(ordered)
        controller = SchedulerController(states, emit)

        def start_worker(request: WorkerRequest, attempt: int) -> None:
            attempt_dir = worker_root / request.worker_id / f"attempt-{attempt:03d}"
            attempt_dir.mkdir(parents=True, exist_ok=False)
            manifest = request.manifest(run_id=self.run_id, base_seed=self.base_seed,
                                        code_commit=self.code_commit, config_sha256=self.config_sha256,
                                        dirty_tree_sha256=self.dirty_tree_sha256,
                                        attempt=attempt)
            _write_exclusive(attempt_dir / "worker-manifest.json", manifest)
            pause_event, cancel_event = ctx.Event(), ctx.Event()
            process = ctx.Process(target=_worker_main,
                                  args=(manifest, str(attempt_dir), message_queue,
                                        pause_event, cancel_event, self.step_delay_seconds),
                                  name=f"pg28-{request.worker_id}-{attempt}")
            process.start()
            now = time.monotonic()
            states[request.worker_id] = _WorkerState(request, manifest, attempt_dir, process,
                                                     pause_event, cancel_event, now, attempt, now)
            emit("worker_started", {"worker_id": request.worker_id, "attempt": attempt,
                                    "pid": process.pid, "namespace": str(attempt_dir.relative_to(run_dir)),
                                    "seed": manifest["seed"], "simulated": True})

        def finish(worker_id: str, status: str, result: dict[str, Any] | None,
                   error: str | None = None) -> None:
            state = states[worker_id]
            state.terminal = True
            if state.process.is_alive():
                state.process.join(timeout=0.1)
            state.process.join(timeout=1)
            if state.process.is_alive():
                state.process.terminate()
                state.process.join(timeout=2)
                error = error or "worker did not stop after terminal event"
                status = "failed"
            if result is not None and result.get("status") != status:
                result = {**result, "status": status, "error": error or result.get("error")}
            terminal[worker_id] = {"worker_id": worker_id, "attempt": state.attempt,
                                   "status": status, "result": result, "error": error,
                                   "pid": state.process.pid}
            emit("worker_" + status, {"worker_id": worker_id, "attempt": state.attempt,
                                      "result": result, "error": error})

        while len(terminal) < len(ordered):
            if time.monotonic() - last_resource_sample >= 1.0:
                memory_now = _memory_snapshot()
                disk_now = shutil.disk_usage(run_dir)
                emit("resource_sample", {"sampled_at_utc": _utc_now(),
                                          "memory_available_bytes": memory_now["available_bytes"],
                                          "disk_free_bytes": disk_now.free,
                                          "cpu_logical_processors": os.cpu_count() or 1,
                                          "gpu_metrics_status": inventory["gpu"]["metrics_status"]})
                last_resource_sample = time.monotonic()
            while pending and len([state for state in states.values() if not state.terminal]) < self.max_workers:
                request = pending.pop(0)
                start_worker(request, attempts[request.worker_id])
            try:
                message = message_queue.get(timeout=0.025)
            except queue.Empty:
                message = None
            if message is not None:
                worker_id = message.get("worker_id")
                state = states.get(worker_id)
                if state is None or message.get("attempt") != state.attempt:
                    emit("stale_worker_message", {"worker_id": worker_id,
                                                  "attempt": message.get("attempt")})
                else:
                    state.heartbeat_at = time.monotonic()
                    event_type = message.get("event_type")
                    payload = message.get("payload", {})
                    if event_type == "heartbeat":
                        scheduler_event = emit("worker_heartbeat", {"worker_id": worker_id,
                                                                      "attempt": state.attempt, **payload})
                        if on_event is not None:
                            on_event(scheduler_event, controller)
                    elif event_type in {"worker_paused", "worker_resumed", "worker_exception"}:
                        scheduler_event = emit(event_type, {"worker_id": worker_id, "attempt": state.attempt, **payload})
                        if on_event is not None:
                            on_event(scheduler_event, controller)
                    elif event_type == "terminal":
                        status = payload.get("status", "failed")
                        if status == "cancelled" and state.cancel_reason == "budget":
                            status = "budget_exceeded"
                        if status == "failed" and attempts[worker_id] < self.max_restarts:
                            attempts[worker_id] += 1
                            state.terminal = True
                            state.process.join(timeout=1)
                            emit("worker_restart", {"worker_id": worker_id,
                                                     "next_attempt": attempts[worker_id],
                                                     "previous_error": payload.get("error")})
                            start_worker(state.request, attempts[worker_id])
                        else:
                            finish(worker_id, status, payload, payload.get("error"))
                    elif on_event is not None:
                        on_event(message, controller)
            now = time.monotonic()
            for worker_id, state in list(states.items()):
                if state.terminal or worker_id in terminal:
                    continue
                if now - state.started_at > state.request.budget.wall_seconds:
                    state.cancel_event.set()
                    state.cancel_reason = "budget"
                    if now - state.started_at > state.request.budget.wall_seconds + 1:
                        if state.process.is_alive():
                            state.process.terminate()
                            state.process.join(timeout=1)
                        finish(worker_id, "budget_exceeded", None, "wall-time budget exceeded")
                elif state.process.exitcode is not None:
                    if attempts[worker_id] < self.max_restarts:
                        attempts[worker_id] += 1
                        state.terminal = True
                        emit("worker_restart", {"worker_id": worker_id,
                                                 "next_attempt": attempts[worker_id],
                                                 "previous_exit_code": state.process.exitcode})
                        start_worker(state.request, attempts[worker_id])
                    else:
                        finish(worker_id, "failed", None,
                               f"worker exited without terminal event (exit={state.process.exitcode})")
                elif now - state.heartbeat_at > self.heartbeat_timeout_seconds:
                    state.cancel_event.set()
                    emit("worker_unresponsive", {"worker_id": worker_id,
                                                  "attempt": state.attempt})
            if time.monotonic() - started_total > _MAX_WALL_SECONDS + 10:
                for state in states.values():
                    if not state.terminal:
                        state.cancel_event.set()
                        if state.process.is_alive():
                            state.process.terminate()
                            state.process.join(timeout=1)
                        finish(state.request.worker_id, "failed", None, "run-level wall-time budget exceeded")
                for request in pending:
                    terminal[request.worker_id] = {"worker_id": request.worker_id, "status": "blocked",
                                                   "attempt": None, "result": None,
                                                   "error": "run-level wall-time budget exceeded"}
                    emit("worker_blocked", {"worker_id": request.worker_id,
                                             "reason": "run-level wall-time budget exceeded"})
                pending.clear()

        duration = round(time.monotonic() - started_total, 6)
        result_ordered = [terminal[item.worker_id] for item in ordered]
        successes = sum(item["status"] == "completed" for item in result_ordered)
        final_status = "completed" if successes == len(ordered) else "completed_with_failures"
        run_card.update({"status": final_status, "finished_at_utc": _utc_now(),
                         "duration_seconds": duration, "worker_results": result_ordered,
                         "event_count": event_sequence + 1})
        emit("run_finished", {"status": final_status, "duration_seconds": duration,
                              "completed_workers": successes, "worker_count": len(ordered)})
        run_card["journal_verification"] = verify_hash_journal(events_path)
        run_card["worker_journal_verification"] = {
            str(path.relative_to(run_dir)): verify_hash_journal(path)
            for path in sorted(worker_root.glob("**/worker-events.jsonl"))
        }
        validate_run_summary(run_card)
        _write_exclusive(run_dir / "run-summary.json", run_card)
        for state in states.values():
            state.process.join(timeout=0.1)
        message_queue.close()
        return run_card
