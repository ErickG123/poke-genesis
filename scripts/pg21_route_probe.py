"""Explore a visually selected PG-21 route through one private mGBA branch.

This probe is for locating an accessible gameplay context. It is not a
balanced campaign, mechanic test, or autonomous policy evaluation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import GbaButton
from pokegenesis.event_store import EventStore
from pokegenesis.mgba_worker import MGBARuntimeWorker
from pokegenesis.multiverse import BranchBudget, BranchManager, SnapshotStore


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_new(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def _copy_parent_manifests(source_root: Path, branch_root: Path, parent_branch_id: str) -> list[dict[str, Any]]:
    """Stage immutable parent manifests so BranchManager can verify ancestry."""
    source = source_root / parent_branch_id
    destination = branch_root / parent_branch_id
    if source.is_symlink() or not source.is_dir():
        raise RuntimeError("snapshot parent branch directory is missing or unsafe")
    manifests = sorted(source.glob("manifest-v*.json"))
    if not manifests or any(path.is_symlink() or not path.is_file() for path in manifests):
        raise RuntimeError("snapshot parent branch manifests are missing or unsafe")
    destination.mkdir(parents=True, exist_ok=False)
    staged: list[dict[str, Any]] = []
    for path in manifests:
        target = destination / path.name
        with path.open("rb") as reader, target.open("xb") as writer:
            shutil.copyfileobj(reader, writer)
        staged.append({"name": path.name, "sha256": _sha256(target)})
    return staged


def _route(route_type: str = "stairs") -> list[tuple[int, int]]:
    if route_type == "settle":
        # Let a one-frame interaction/fade finish before selecting the next
        # visually observed location.
        return [(0, 60)]
    if route_type == "settle-long":
        return [(0, 180)]
    if route_type == "approach-left":
        return [(int(GbaButton.LEFT), 8)]
    if route_type == "approach-down":
        return [(int(GbaButton.DOWN), 8)]
    if route_type == "move-left-long":
        return [(int(GbaButton.LEFT), 32)]
    if route_type == "move-right-long":
        return [(int(GbaButton.RIGHT), 32)]
    if route_type == "move-up-long":
        return [(int(GbaButton.UP), 32)]
    if route_type == "stairs-nearby":
        return [
            (int(GbaButton.RIGHT), 8),
            (int(GbaButton.UP), 16),
            (int(GbaButton.RIGHT), 8),
            (int(GbaButton.A), 1),
        ]
    if route_type == "approach-up-medium":
        return [(int(GbaButton.UP), 16)]
    if route_type == "stairs-next":
        return [
            (int(GbaButton.UP), 8),
            (int(GbaButton.RIGHT), 8),
            (int(GbaButton.A), 8),
        ]
    if route_type != "stairs":
        raise ValueError(f"unsupported route type: {route_type}")
    # From the privately reviewed bedroom frame: move toward the visible
    # upper-right staircase, then try the visible interaction control.
    return (
        [(int(GbaButton.RIGHT), 8)] * 5
        + [(int(GbaButton.UP), 8)] * 5
        + [(int(GbaButton.RIGHT), 8)] * 2
        + [(int(GbaButton.UP), 8)]
        + [(int(GbaButton.A), 1)]
    )


def run(args: argparse.Namespace) -> int:
    registry_path = ROOT / ".local" / "rom-registry" / "registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    rom = next(item for item in registry["entries"] if item.get("header", {}).get("game_code") == "BPRE")
    source_rom = Path(rom["local_path"])
    rom_sha256 = _sha256(source_rom)
    if rom_sha256 != rom.get("sha256"):
        raise RuntimeError("registered source ROM hash changed; refusing to start worker")

    campaign_dir = ROOT / ".local" / "campaigns" / "PG-21" / args.probe_id
    run_root = ROOT / ".local" / "runs" / args.run_id
    campaign_dir.mkdir(parents=True, exist_ok=False)
    run_root.mkdir(parents=True, exist_ok=False)
    actions = _route(args.route)
    total_frames = sum(frames for _mask, frames in actions)
    start_utc = datetime.now(timezone.utc).isoformat()
    started = time.monotonic()
    worker_pids: list[int] = []
    branch_id = "br-" + hashlib.sha256(args.probe_id.encode("utf-8")).hexdigest()[:16]

    _write_new(campaign_dir / "route-probe-preregistration.json", {
        "schema_version": "pg21-route-probe-v1", "probe_id": args.probe_id,
        "run_id": args.run_id, "created_at_utc": start_utc,
        "purpose": "locate an accessible outdoor/gameplay context from a private indoor snapshot",
        "access_mode": "VISION_ONLY", "lifecycle_mode": "LAB", "simulated": False,
        "snapshot_id": args.snapshot_id, "rom_sha256": rom_sha256,
        "strategy": {
            "stairs": "fixed route toward the visually selected upper-right object; no oracle/atlas use",
            "settle": "60 neutral frames to settle the prior observed transition",
            "settle-long": "180 neutral frames to settle the prior observed transition",
            "approach-left": "single leftward input toward the visually selected object",
            "approach-down": "single downward input toward the visually observed room exit",
            "move-left-long": "bounded 32-frame leftward movement to test for a visible effective step",
            "move-right-long": "bounded 32-frame rightward movement toward the visible staircase",
            "move-up-long": "bounded 32-frame upward movement toward the visible staircase",
            "stairs-nearby": "short visually planned path from the rug toward the upper-right staircase, then A",
            "approach-up-medium": "single 16-frame upward input toward the visually observed staircase",
            "stairs-next": "short upward/rightward approach to the visible staircase followed by sustained A",
        }[args.route],
        "route_type": args.route,
        "actions_button_enum_and_frames": [[mask, frames] for mask, frames in actions],
        "command_count": len(actions), "frame_budget": total_frames,
        "stop_rule": "complete the bounded route once; do not claim a mechanic or infer absence from no event",
        "limitations": ["single exploratory branch, not a comparative campaign",
                        "position and path are not independently annotated",
                        "ROM revision unknown", "terrain and encounters are not guaranteed"],
    })
    _write_new(campaign_dir / "agent-task.json", {
        "schema_version": "pg21-agent-task-v1", "context_id": "ctx-unknown-private-snapshot",
        "task": "Inspect only the supplied screen observations and explore the visible route. Report visible transitions; do not infer absent mechanics.",
        "access_mode": "VISION_ONLY", "simulated": False,
    })
    _write_new(campaign_dir / "run-card.json", {
        "schema_version": "pg21-route-run-v1", "probe_id": args.probe_id,
        "run_id": args.run_id,
        "code_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       check=True, capture_output=True, text=True).stdout.strip(),
        "rom_sha256": rom_sha256, "rom_game_code": "BPRE", "rom_revision": "unknown",
        "emulator": str(args.emulator), "mGBA_reported_version": "0.10.5 (26b7884bc25a5933960f3cdcd98bac1ae14d42e2)",
        "access_mode": "VISION_ONLY", "lifecycle_mode": "LAB", "simulated": False,
        "snapshot_id": args.snapshot_id, "command_count": len(actions),
        "route_type": args.route,
        "frames_per_command": [frames for _mask, frames in actions],
        "total_frames": total_frames, "branch_id": branch_id,
        "manual_intervention": "execute the printed Lua command only in the matching private mGBA window",
    })

    with EventStore(ROOT / ".local" / "event-store") as store:
        snapshots = SnapshotStore(store, root=ROOT / ".local" / "multiverse")
        _snapshot, metadata = snapshots.load(args.snapshot_id)
        if (metadata["simulated"] is not False or metadata["access_mode"] != "VISION_ONLY"
                or metadata["lifecycle_mode"] != "LAB" or metadata["rom_sha256"] != rom_sha256):
            raise RuntimeError("source snapshot is not eligible for this real VISION_ONLY route probe")
        parent_manifests: list[dict[str, Any]] = []
        if metadata.get("source_branch_id"):
            parent_run_id = metadata.get("run_id")
            if not isinstance(parent_run_id, str) or not parent_run_id:
                raise RuntimeError("snapshot source run ID is missing; cannot verify parent branch")
            parent_root = ROOT / ".local" / "runs" / parent_run_id / "branches"
            parent_manifests = _copy_parent_manifests(
                parent_root, run_root / "branches", metadata["source_branch_id"]
            )
            _write_new(campaign_dir / "parent-branch-provenance.json", {
                "parent_run_id": parent_run_id,
                "parent_branch_id": metadata["source_branch_id"],
                "parent_manifest_count": len(parent_manifests),
                "manifests_copied_read_only_for_ancestry_check": parent_manifests,
            })
        manager = BranchManager(
            store, snapshots, mode="LAB", access_mode="VISION_ONLY",
            budget=BranchBudget(max_active_branches=1, max_total_branches=1,
                                max_steps_per_branch=len(actions), max_frames_per_branch=total_frames,
                                max_total_frames=total_frames, max_wall_seconds_per_branch=args.wall_seconds),
            simulated=False, run_id=args.run_id, root=run_root / "branches",
        )

        def adapter_factory(runtime_dir: Path, _snapshot_meta: dict[str, Any]) -> MGBARuntimeWorker:
            worker = MGBARuntimeWorker(
                branch_id=runtime_dir.parent.name, source_rom=source_rom,
                run_root=run_root / "branches", executable=args.emulator,
                expected_sha256=rom_sha256, expected_game_code="AGB-BPRE",
                startup_timeout_seconds=240, branch_runtime_dir=runtime_dir,
            )
            worker.prepare()
            identity = worker.start()
            worker_pids.append(identity.process_id)
            return worker

        failure: BaseException | None = None
        trace: list[dict[str, Any]] = []
        summary: dict[str, Any] = {}
        try:
            branch = manager.fork(args.snapshot_id, adapter_factory=adapter_factory,
                                  reset_external_state=lambda: None, branch_id=branch_id)
            script = (run_root / "branches" / branch / "runtime" / "mgba_bridge.lua").resolve()
            lua_command = "dofile(" + json.dumps(str(script).replace("\\", "/")) + ")"
            print(json.dumps({"status": "WAITING_FOR_LUA_BRIDGE", "probe_id": args.probe_id,
                              "run_id": args.run_id, "branch_id": branch,
                              "process_id": worker_pids[-1], "script": str(script),
                              "lua_command": lua_command,
                              "instructions": "Execute this exact command in the matching private mGBA window; do not use the user's mGBA instance."}, ensure_ascii=False), flush=True)
            trace = [manager.step(branch, mask, frames) for mask, frames in actions]
            handle = manager.commit(branch)
            manifest = manager.manifest(branch)
            branch_dir = run_root / "branches" / branch
            pngs = sorted((branch_dir / "runtime" / "evidence").glob("step-*.png"))
            summary = {
                "probe_id": args.probe_id, "run_id": args.run_id,
                "status": "route_probe_complete", "simulated": False,
                "branch_id": branch, "parent_snapshot_id": args.snapshot_id,
                "snapshot_id": handle.snapshot_id,
                "frames_consumed": manifest["frames"], "commands_sent": len(trace),
                "final_frame_index": manifest["frame_index"],
                "final_frame_sha256": manifest["frame_sha256"],
                "snapshot_sha256": handle.snapshot_sha256,
                "evidence_pngs": [{"path": str(path.resolve()), "sha256": _sha256(path)} for path in pngs],
                "action_trace": trace, "scientific_result": None,
                "limitations": ["single exploratory route probe; no matched comparison",
                                "visual outcome requires human review",
                                "no terrain/encounter conclusion without observed context"],
            }
            print(json.dumps({"status": "BRANCH_COMPLETED", "branch_id": branch,
                              "frames_consumed": manifest["frames"],
                              "final_frame_sha256": manifest["frame_sha256"],
                              "evidence_png_count": len(pngs)}, ensure_ascii=False), flush=True)
        except BaseException as error:
            failure = error
            raise
        finally:
            manager.close()
            _write_new(run_root / ("route-probe-partial.json" if failure else "route-probe-result.json"), {
                "status": "failed_partial" if failure else "route_probe_complete",
                "error_type": type(failure).__name__ if failure else None,
                "error": str(failure)[:500] if failure else None,
                "worker_pids": worker_pids, "trace": trace, "summary": summary,
                "ended_at_utc": datetime.now(timezone.utc).isoformat(),
                "duration_seconds": round(time.monotonic() - started, 3),
            })
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--route", choices=("stairs", "settle", "settle-long", "approach-left", "approach-down", "move-left-long", "move-right-long", "move-up-long", "stairs-nearby", "approach-up-medium", "stairs-next"), default="stairs")
    parser.add_argument("--emulator", type=Path, default=Path(r"C:\Program Files\mGBA\mGBA.exe"))
    parser.add_argument("--wall-seconds", type=float, default=300)
    args = parser.parse_args()
    for value, label in ((args.probe_id, "probe-id"), (args.run_id, "run-id")):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", value):
            parser.error(f"{label} must be a safe opaque identifier")
    if not 1 <= args.wall_seconds <= 1200:
        parser.error("wall-seconds must be in 1..1200")
    try:
        return run(args)
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "FAILED", "error_type": type(error).__name__,
                          "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
