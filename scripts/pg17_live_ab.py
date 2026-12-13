"""Capture a private FireRed state or run a real isolated PG-17 paired experiment.

The emulator windows are intentionally visible. Each one prints its own Lua
``dofile(...)`` command and waits for the operator to load the bridge in that
specific mGBA window. All ROM copies, snapshots, saves and traces stay under
``.local``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import GbaButton
from pokegenesis.event_store import EventStore
from pokegenesis.mgba_worker import MGBARuntimeWorker
from pokegenesis.multiverse import (
    BranchBudget,
    BranchManager,
    SnapshotStore,
    run_paired_ab,
)


def _registry_identity(rom_arg: Path | None) -> tuple[Path, str]:
    registry = json.loads((ROOT / ".local" / "rom-registry" / "registry.json").read_text(encoding="utf-8"))
    entry = next((item for item in registry.get("entries", []) if item.get("game_code") == "BPRE"
                  or item.get("header", {}).get("game_code") == "BPRE"), None)
    if entry is None:
        raise SystemExit("no registered BPRE ROM entry is available")
    source = rom_arg or Path(entry["local_path"])
    return source, entry["sha256"]


def _validate_run_id(run_id: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", run_id):
        raise SystemExit("run-id must be a short filesystem-safe identifier")
    return run_id


def _new_worker(*, branch_id: str, source: Path, run_root: Path, executable: Path,
                rom_sha256: str, runtime_dir: Path | None = None) -> MGBARuntimeWorker:
    return MGBARuntimeWorker(
        branch_id=branch_id, source_rom=source, run_root=run_root,
        executable=executable, expected_sha256=rom_sha256,
        expected_game_code="AGB-BPRE", startup_timeout_seconds=240,
        branch_runtime_dir=runtime_dir,
    )


def capture_base(args: argparse.Namespace) -> int:
    if not sys.stdin.isatty():
        raise SystemExit("capture-base requires an interactive terminal (TTY) to protect the private runtime lifecycle")
    source, rom_sha256 = _registry_identity(args.rom)
    run_id = _validate_run_id(args.run_id)
    run_root = ROOT / ".local" / "runs" / run_id
    worker = _new_worker(branch_id="base-runtime", source=source, run_root=run_root,
                         executable=args.emulator, rom_sha256=rom_sha256)
    worker.prepare()
    worker.start()
    try:
        worker.open()
        assert worker.adapter is not None and worker.identity is not None
        print(json.dumps({"status": "BASE_RUNTIME_READY", "run_id": run_id,
                          "frame": worker.adapter.get_frame().frame_index,
                          "instructions": "Use 'step MASK FRAMES' to play the private runtime, 'capture' to inspect, 'snapshot' to record an immutable LAB base, 'restore SNAPSHOT_ID' to rewind, or 'quit'.",
                          "simulated": False}, ensure_ascii=False), flush=True)
        while True:
            try:
                line = input("pg17> ").strip()
            except EOFError:
                line = "quit"
            fields = line.split()
            if not fields:
                continue
            command = fields[0].casefold()
            if command in {"quit", "exit"}:
                break
            if command == "capture" and len(fields) == 1:
                frame = worker.adapter.get_frame()
                print(json.dumps({"status": "FRAME", "frame_index": frame.frame_index,
                                  "pixels_sha256": hashlib.sha256(frame.pixels).hexdigest(),
                                  "frame_png": str((worker.runtime_dir / "frame.png").resolve()),
                                  "simulated": False}), flush=True)
            elif command == "step" and len(fields) == 3:
                mask, frames = int(fields[1]), int(fields[2])
                frame = worker.adapter.step(mask, frames)
                print(json.dumps({"status": "STEP", "input_mask": mask, "frames": frames,
                                  "step_range": worker.adapter.last_step_range,
                                  "frame_index": frame.frame_index,
                                  "pixels_sha256": hashlib.sha256(frame.pixels).hexdigest(),
                                  "simulated": False}), flush=True)
            elif command == "snapshot" and len(fields) == 1:
                adapter = worker.adapter
                state = worker.snapshot()
                frame = adapter.last_snapshot_frame
                if frame is None:
                    raise RuntimeError("adapter did not expose the frame anchored to its snapshot")
                config_digest = hashlib.sha256(b"mGBA-default-config-isolated-empty-v1").hexdigest()
                with EventStore(ROOT / ".local" / "event-store") as store:
                    snapshots = SnapshotStore(store, root=ROOT / ".local" / "multiverse")
                    handle = snapshots.save(
                        state, run_id=run_id, access_mode="VISION_ONLY", simulated=False,
                        lifecycle_mode="LAB", environment_id="fire-red-mgba-0.10.5",
                        rom_sha256=rom_sha256, emulator_build="mGBA 0.10.5",
                        config_sha256=config_digest, frame_index=frame.frame_index,
                        frame_sha256=hashlib.sha256(frame.pixels).hexdigest(),
                    )
                print(json.dumps({"status": "SNAPSHOT_SAVED", "run_id": run_id,
                                  "snapshot_id": handle.snapshot_id,
                                  "snapshot_sha256": handle.snapshot_sha256,
                                  "manifest": handle.manifest_path,
                                  "frame_index": frame.frame_index,
                                  "frame_sha256": hashlib.sha256(frame.pixels).hexdigest(),
                                  "simulated": False}, ensure_ascii=False), flush=True)
            elif command == "restore" and len(fields) == 2:
                with EventStore(ROOT / ".local" / "event-store") as store:
                    snapshots = SnapshotStore(store, root=ROOT / ".local" / "multiverse")
                    state, manifest = snapshots.load(fields[1])
                worker.adapter.restore(state)
                frame = worker.adapter.get_frame()
                digest = hashlib.sha256(frame.pixels).hexdigest()
                print(json.dumps({"status": "SNAPSHOT_RESTORED", "snapshot_id": fields[1],
                                  "frame_index": frame.frame_index,
                                  "frame_sha256": digest,
                                  "matches_anchor": frame.frame_index == manifest["frame_index"]
                                                    and digest == manifest["frame_sha256"],
                                  "simulated": False}), flush=True)
            else:
                print(json.dumps({"status": "COMMAND_ERROR", "accepted": ["step MASK FRAMES", "capture", "snapshot", "restore SNAPSHOT_ID", "quit"]}), flush=True)
    finally:
        worker.close()
    print(json.dumps({"status": "BASE_RUNTIME_CLOSED", "run_id": run_id}), flush=True)
    return 0


def run_ab(args: argparse.Namespace) -> int:
    source, rom_sha256 = _registry_identity(args.rom)
    run_id = _validate_run_id(args.run_id)
    run_root = ROOT / ".local" / "runs" / run_id
    budget = BranchBudget(max_active_branches=1, max_total_branches=3,
                          max_steps_per_branch=8, max_frames_per_branch=args.frame_budget,
                          max_total_frames=args.frame_budget * 3,
                          max_wall_seconds_per_branch=1200)
    with EventStore(ROOT / ".local" / "event-store") as store:
        snapshots = SnapshotStore(store, root=ROOT / ".local" / "multiverse")

        def adapter_factory(runtime_dir: Path, _meta: dict[str, object]) -> MGBARuntimeWorker:
            branch_id = runtime_dir.parent.name
            worker = _new_worker(branch_id=branch_id, source=source,
                                 run_root=run_root / "branches",
                                 executable=args.emulator, rom_sha256=rom_sha256,
                                 runtime_dir=runtime_dir)
            worker.prepare()
            worker.start()
            return worker

        manager = BranchManager(
            store, snapshots, mode="LAB", access_mode="VISION_ONLY", budget=budget,
            simulated=False, run_id=run_id, root=run_root / "branches",
        )
        try:
            action_a = [(args.action_a_mask, args.hold_frames)]
            action_b = [(args.action_b_mask, args.hold_frames)]
            if args.settle_frames:
                action_a.append((0, args.settle_frames))
                action_b.append((0, args.settle_frames))
            result = run_paired_ab(
                manager, [args.snapshot_id],
                conditions={"action_a": action_a, "action_b": action_b},
                action_randomization_seed=args.seed,
                adapter_factory=adapter_factory,
                external_state_reset_factory=lambda _label: (lambda: None),
            )
            out = run_root / "paired-ab-result.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({"status": "COMPLETED", "experiment_id": result["experiment_id"],
                              "report_file": str(out.resolve()), "simulated": False}, ensure_ascii=False))
            return 0
        except Exception as error:  # noqa: BLE001 - persist all live-experiment failures
            failure_path = run_root / "live-ab-failure.json"
            failure_path.parent.mkdir(parents=True, exist_ok=True)
            failure_path.write_text(json.dumps({
                "status": "FAILED",
                "run_id": run_id,
                "snapshot_id": args.snapshot_id,
                "error_type": type(error).__name__,
                "reason": str(error)[:500],
                "simulated": False,
                "scientific_result": None,
            }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({"status": "FAILED", "run_id": run_id,
                              "error_type": type(error).__name__, "reason": str(error)[:500],
                              "failure_report": str(failure_path.resolve()),
                              "simulated": False}, ensure_ascii=False))
            return 2
        finally:
            manager.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, help="registered local .gba; defaults to the private registry entry")
    parser.add_argument("--emulator", type=Path, default=Path(r"C:\Program Files\mGBA\mGBA.exe"))
    sub = parser.add_subparsers(dest="command", required=True)
    capture = sub.add_parser("capture-base", help="play a private runtime and record a base snapshot")
    capture.add_argument("--run-id", required=True)
    paired = sub.add_parser("run-ab", help="run equal-cost real branches with one neutral control")
    paired.add_argument("--run-id", required=True)
    paired.add_argument("--snapshot-id", required=True)
    paired.add_argument("--action-a-mask", type=int, default=int(GbaButton.RIGHT))
    paired.add_argument("--action-b-mask", type=int, default=int(GbaButton.LEFT))
    paired.add_argument("--hold-frames", type=int, default=16)
    paired.add_argument("--settle-frames", type=int, default=0,
                        help="equal neutral frames after each tested action to let rendering settle")
    paired.add_argument("--frame-budget", type=int, default=180)
    paired.add_argument("--seed", type=int, default=1701)
    args = parser.parse_args()
    if args.command == "capture-base":
        return capture_base(args)
    return run_ab(args)


if __name__ == "__main__":
    raise SystemExit(main())
