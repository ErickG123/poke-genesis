"""Run a small real VISION_ONLY PG-21 pilot through isolated PG-17 branches.

This pilot uses one existing bedroom snapshot. It compares a fixed directional
sweep, passive observation, and seeded random directions with four 32-frame
commands per arm. It does not test grass, encounters, terrain rules, or an
autonomous learned policy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.campaign import agent_view, build_campaign, evaluate_campaign
from pokegenesis.emulator import GbaButton
from pokegenesis.event_store import EventStore
from pokegenesis.mgba_worker import MGBARuntimeWorker
from pokegenesis.multiverse import BranchBudget, BranchManager, SnapshotStore

ACTIVE_BUTTONS = (GbaButton.UP, GbaButton.RIGHT, GbaButton.DOWN, GbaButton.LEFT)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_digest(value: dict[str, Any]) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _write_new(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def _registered_rom() -> tuple[Path, str]:
    registry_path = ROOT / ".local" / "rom-registry" / "registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    entry = next((item for item in registry.get("entries", [])
                  if item.get("header", {}).get("game_code") == "BPRE"), None)
    if entry is None:
        raise RuntimeError("registered BPRE ROM is unavailable")
    source = Path(entry["local_path"])
    digest = _sha256(source)
    if digest != entry.get("sha256"):
        raise RuntimeError("registered source ROM hash changed; refusing to start workers")
    return source, digest


def _strategy_actions(seed: int, hold_frames: int) -> dict[str, list[tuple[int, int]]]:
    rng = random.Random(seed)
    buttons = (GbaButton.UP, GbaButton.DOWN, GbaButton.LEFT, GbaButton.RIGHT)
    actions = {
        "active": [(int(button), hold_frames) for button in ACTIVE_BUTTONS],
        "passive": [(0, hold_frames)] * len(ACTIVE_BUTTONS),
        "random": [(int(rng.choice(buttons)), hold_frames) for _ in ACTIVE_BUTTONS],
    }
    budgets = {sum(frames for _mask, frames in rows) for rows in actions.values()}
    if len(budgets) != 1:
        raise ValueError("strategy action budgets must match")
    return actions


def run(args: argparse.Namespace) -> int:
    source_rom, rom_sha256 = _registered_rom()
    campaign_root = ROOT / ".local" / "campaigns" / "PG-21"
    campaign_dir = campaign_root / args.campaign_id
    run_root = ROOT / ".local" / "runs" / args.run_id
    # Exclusive creation ensures that a retry never overwrites user evidence.
    campaign_dir.mkdir(parents=True, exist_ok=False)
    run_root.mkdir(parents=True, exist_ok=False)
    started_utc = _utc_now()
    started = time.monotonic()
    worker_pids: list[int] = []

    with EventStore(ROOT / ".local" / "event-store") as store:
        snapshots = SnapshotStore(store, root=ROOT / ".local" / "multiverse")
        _blob, base_meta = snapshots.load(args.snapshot_id)
        if base_meta["simulated"] is not False or base_meta["access_mode"] != "VISION_ONLY":
            raise RuntimeError("base snapshot must be a real VISION_ONLY observation")
        if base_meta["lifecycle_mode"] != "LAB" or base_meta["rom_sha256"] != rom_sha256:
            raise RuntimeError("base snapshot must be LAB and match the registered ROM hash")
        context_id = "ctx-" + base_meta["frame_sha256"][:16]
        strategy_actions = _strategy_actions(args.policy_seed, args.hold_frames)
        frame_budget = args.hold_frames * len(ACTIVE_BUTTONS)
        action_protocol = {
            "active": {"description": "four-direction clockwise sweep; scripted, not adaptive",
                       "actions": strategy_actions["active"]},
            "passive": {"description": "four neutral commands matched to active frame budget",
                        "actions": strategy_actions["passive"]},
            "random": {"description": "seeded uniform directional action for each matched command",
                       "seed": args.policy_seed, "actions": strategy_actions["random"]},
        }
        plan = build_campaign(
            campaign_id=args.campaign_id, context_ids=[context_id], replicates=1,
            frames_per_branch=args.frames, branches_per_strategy=1, seed=args.assignment_seed,
        )
        if args.frames != frame_budget:
            raise ValueError(f"--frames must equal hold-frames x {len(ACTIVE_BUTTONS)} ({frame_budget})")
        plan["campaign_scope"] = "single-anchor indoor movement comparison; no grass/encounter outcome"
        plan["base_snapshot_sha256"] = base_meta["snapshot_sha256"]
        plan["base_frame_sha256"] = base_meta["frame_sha256"]
        plan["strategy_protocol"] = action_protocol
        plan["protocol_sha256"] = _canonical_digest({key: value for key, value in plan.items()
                                                      if key != "protocol_sha256"})
        _write_new(campaign_dir / "campaign-plan-private.json", plan)
        _write_new(campaign_dir / "agent-task.json", agent_view(plan))
        _write_new(campaign_dir / "run-card.json", {
            "schema_version": "pg21-run-v1", "campaign_id": args.campaign_id,
            "run_id": args.run_id, "created_at_utc": started_utc,
            "code_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, capture_output=True, text=True).stdout.strip(),
            "rom_sha256": rom_sha256, "rom_game_code": "BPRE", "rom_revision": "unknown",
            "emulator": str(args.emulator), "mGBA_reported_version": "0.10.5 (26b7884bc25a5933960f3cdcd98bac1ae14d42e2)",
            "access_mode": "VISION_ONLY", "lifecycle_mode": "LAB", "simulated": False,
            "base_snapshot_id": args.snapshot_id,
            "base_snapshot_sha256": base_meta["snapshot_sha256"],
            "base_frame_index": base_meta["frame_index"], "base_frame_sha256": base_meta["frame_sha256"],
            "context_id": context_id,
            "strategies": action_protocol, "assignment_seed": args.assignment_seed,
            "frames_per_branch": args.frames, "frames_per_command": args.hold_frames,
            "commands_per_branch": len(ACTIVE_BUTTONS), "branch_count": len(plan["assignments"]),
            "distinct_base_snapshot_count": 1,
            "external_observer_or_action_queue": "none; reset callback is a no-op",
            "stopping_rule": f"complete all three {args.frames}-frame branches or fail and preserve partial artifacts",
            "manual_intervention": "load printed Lua bridge command in the matching private mGBA worker window",
            "limitations": ["one base snapshot; not independent replication",
                            "starting scene is an interior room, not tall grass",
                            "effective movement steps remain unknown without a validated observer",
                            "active is a fixed sweep, not an autonomous learned policy",
                            "RNG/RTC are not controlled", "no oracle evaluator is run"],
        })

        manager = BranchManager(
            store, snapshots, mode="LAB", access_mode="VISION_ONLY",
            budget=BranchBudget(max_active_branches=1, max_total_branches=3,
                                max_steps_per_branch=len(ACTIVE_BUTTONS),
                                max_frames_per_branch=frame_budget,
                                max_total_frames=frame_budget * 3,
                                max_wall_seconds_per_branch=args.wall_seconds),
            simulated=False, run_id=args.run_id, root=run_root / "branches",
        )

        def adapter_factory(runtime_dir: Path, _snapshot_meta: dict[str, Any]) -> MGBARuntimeWorker:
            branch_id = runtime_dir.parent.name
            worker = MGBARuntimeWorker(
                branch_id=branch_id, source_rom=source_rom, run_root=run_root / "branches",
                executable=args.emulator, expected_sha256=rom_sha256,
                expected_game_code="AGB-BPRE", startup_timeout_seconds=240,
                branch_runtime_dir=runtime_dir,
            )
            worker.prepare()
            identity = worker.start()
            worker_pids.append(identity.process_id)
            return worker

        raw_results: list[dict[str, Any]] = []
        branch_summaries: list[dict[str, Any]] = []
        failure: BaseException | None = None
        try:
            for assignment in sorted(plan["assignments"], key=lambda item: item["assignment_order"]):
                strategy = assignment["strategy"]
                actions = strategy_actions[strategy]
                branch_id = manager.fork(
                    args.snapshot_id, adapter_factory=adapter_factory,
                    reset_external_state=lambda: None,
                    branch_id=assignment["branch_id"],
                )
                print(json.dumps({
                    "status": "WAITING_FOR_LUA_BRIDGE", "run_id": args.run_id,
                    "campaign_id": args.campaign_id, "strategy": strategy,
                    "branch_id": branch_id, "process_id": worker_pids[-1],
                    "script": str((run_root / "branches" / branch_id / "runtime" / "mgba_bridge.lua").resolve()),
                    "lua_command": "dofile(" + json.dumps(str((run_root / "branches" / branch_id / "runtime" / "mgba_bridge.lua").resolve()).replace("\\", "/")) + ")",
                    "instructions": "In the matching private mGBA window, execute the exact Lua command; never select PID 25408.",
                }, ensure_ascii=False), flush=True)
                trace = [manager.step(branch_id, mask, frames) for mask, frames in actions]
                handle = manager.commit(branch_id)
                manifest = manager.manifest(branch_id)
                branch_dir = run_root / "branches" / branch_id
                pngs = sorted((branch_dir / "runtime" / "evidence").glob("step-*.png"))
                evidence_artifacts = [{"path": str(path.resolve()), "sha256": _sha256(path)} for path in pngs]
                trace_refs = [f"frame-sha256:{row['post_frame_sha256']}" for row in trace]
                trace_refs.extend(f"png-sha256:{item['sha256']}" for item in evidence_artifacts)
                evidence_refs = [*trace_refs, f"snapshot-sha256:{handle.snapshot_sha256}"]
                result_row = {
                    "assignment_id": assignment["assignment_id"], "branch_id": branch_id,
                    "context_id": context_id, "base_snapshot_id": args.snapshot_id,
                    "base_snapshot_sha256": base_meta["snapshot_sha256"],
                    "mode": "VISION_ONLY", "simulated": False, "closed": manifest["status"] == "COMMITTED",
                    "protocol_sha256": plan["protocol_sha256"], "frames_consumed": manifest["frames"],
                    "commands_sent": len(trace), "effective_steps": None,
                    "effective_steps_provenance": "unknown", "evidence_refs": evidence_refs,
                    "final_frame_index": manifest["frame_index"],
                    "final_frame_sha256": manifest["frame_sha256"],
                    "action_trace": trace, "evidence_artifacts": evidence_artifacts,
                    "snapshot_independent": False,
                }
                raw_results.append(result_row)
                branch_summaries.append({
                    "strategy": strategy, "branch_id": branch_id,
                    "frames_consumed": manifest["frames"], "commands_sent": len(trace),
                    "effective_steps": None, "effective_steps_provenance": "unknown",
                    "final_frame_sha256": manifest["frame_sha256"],
                    "evidence_png_count": len(evidence_artifacts),
                })
                print(json.dumps({"status": "BRANCH_COMPLETED", "strategy": strategy,
                                  "branch_id": branch_id, "frame_index": manifest["frame_index"],
                                  "final_frame_sha256": manifest["frame_sha256"],
                                  "evidence_png_count": len(evidence_artifacts)}, ensure_ascii=False), flush=True)
        except BaseException as error:
            failure = error
            raise
        finally:
            manager.close()
            execution_name = "campaign-results-partial.json" if failure else "campaign-results-execution.json"
            _write_new(run_root / execution_name, {
                "campaign_id": args.campaign_id, "run_id": args.run_id,
                "started_at_utc": started_utc, "updated_at_utc": _utc_now(),
                "simulated": False, "status": "failed_partial" if failure else "branches_complete",
                "error_type": type(failure).__name__ if failure else None,
                "error": str(failure)[:500] if failure else None,
                "worker_pids": worker_pids, "branches": branch_summaries,
                "results": raw_results,
            })

        evaluation = evaluate_campaign(plan, raw_results)
        final_report = {
            **evaluation,
            "scope": "single-anchor indoor movement pilot; no terrain/encounter claims",
            "started_at_utc": started_utc, "ended_at_utc": _utc_now(),
            "duration_seconds": round(time.monotonic() - started, 3),
            "rom_sha256": rom_sha256, "snapshot_id": args.snapshot_id,
            "distinct_base_snapshot_count": 1, "scientific_result": None,
            "strategy_results": branch_summaries,
            "limitations": [*evaluation["limitations"],
                            "one base snapshot; repeated branches are dependent",
                            "scene is an interior room, not a grass/encounter context",
                            "effective movement steps unknown; no validated screen-state observer",
                            "active is a fixed scripted sweep; no autonomous agent or learned policy",
                            "no oracle or reference atlas was accessed",
                            "mGBA RNG/RTC not controlled"],
        }
        _write_new(run_root / "campaign-report.json", final_report)
        _write_new(campaign_dir / "campaign-results-private.json", raw_results)
        _write_new(campaign_dir / "campaign-report.json", final_report)
        print(json.dumps({"status": "COMPLETED", "campaign_id": args.campaign_id,
                          "run_id": args.run_id, "campaign_status": final_report["status"],
                          "accepted_assignments": final_report["accepted_assignments"],
                          "expected_assignments": final_report["expected_assignments"],
                          "scientific_result": None,
                          "report": str((run_root / "campaign-report.json").resolve()),
                          "worker_pids": worker_pids, "simulated": False}, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--emulator", type=Path, default=Path(r"C:\Program Files\mGBA\mGBA.exe"))
    parser.add_argument("--frames", type=int, default=128)
    parser.add_argument("--hold-frames", type=int, default=32)
    parser.add_argument("--assignment-seed", type=int, default=20261213)
    parser.add_argument("--policy-seed", type=int, default=20261214)
    parser.add_argument("--wall-seconds", type=float, default=300)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", args.campaign_id):
        parser.error("campaign-id must be a safe opaque identifier")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", args.run_id):
        parser.error("run-id must be a safe opaque identifier")
    if (args.hold_frames < 1 or args.frames != args.hold_frames * len(ACTIVE_BUTTONS)
            or not 1 <= args.wall_seconds <= 1200):
        parser.error("frames must equal four matched commands; wall-seconds must be in 1..1200")
    try:
        return run(args)
    except (OSError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "FAILED", "error_type": type(error).__name__,
                          "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
