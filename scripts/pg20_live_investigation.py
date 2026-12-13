"""Run one real, budgeted PG-20 scientist cycle through PG-17 BranchManager.

All workers, ROM copies, saves, snapshots, event-store records and scientist
journals stay in .local. Each branch uses its own visible mGBA window. The
agent receives only VISION_ONLY frames and hashes; this script never reads an
atlas or oracle.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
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
from pokegenesis.scientist import ScientistRun


def _registry_identity() -> tuple[Path, str]:
    registry = json.loads((ROOT / ".local" / "rom-registry" / "registry.json").read_text(encoding="utf-8"))
    entry = next((item for item in registry.get("entries", []) if item.get("game_code") == "BPRE"
                  or item.get("header", {}).get("game_code") == "BPRE"), None)
    if entry is None:
        raise RuntimeError("no registered BPRE ROM entry is available")
    source = Path(entry["local_path"])
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != entry["sha256"]:
        raise RuntimeError("registered ROM identity changed; refusing to run")
    return source, digest


def run(args: argparse.Namespace) -> int:
    source, rom_sha256 = _registry_identity()
    run_id = args.run_id
    run_root = ROOT / ".local" / "runs" / run_id
    scientist = ScientistRun.create(
        ROOT / ".local" / "scientist" / "runs", run_id,
        {"cycles": 1, "steps": args.frames * 3, "frames": args.frames * 3, "branches": 3,
         "wall_seconds": args.wall_seconds, "journal_bytes": 500_000},
        mode="VISION_ONLY", simulated=False,
    )
    with EventStore(ROOT / ".local" / "event-store") as store:
        snapshots = SnapshotStore(store, root=ROOT / ".local" / "multiverse")
        _blob, meta = snapshots.load(args.snapshot_id)
        if meta["simulated"] is not False or meta["access_mode"] != "VISION_ONLY":
            raise RuntimeError("base snapshot must be real and VISION_ONLY")
        if meta["rom_sha256"] != rom_sha256:
            raise RuntimeError("base snapshot ROM hash differs from the private registry")
        observation = {
            "snapshot_id": args.snapshot_id,
            "snapshot_sha256": meta["snapshot_sha256"],
            "frame_index": meta["frame_index"],
            "frame_sha256": meta["frame_sha256"],
        }

        def adapter_factory(runtime_dir: Path, _snapshot_meta: dict[str, object]) -> MGBARuntimeWorker:
            branch_id = runtime_dir.parent.name
            worker = MGBARuntimeWorker(
                branch_id=branch_id, source_rom=source,
                run_root=run_root / "branches", executable=args.emulator,
                expected_sha256=rom_sha256, expected_game_code="AGB-BPRE",
                startup_timeout_seconds=240, branch_runtime_dir=runtime_dir,
            )
            worker.prepare()
            worker.start()
            return worker

        manager = BranchManager(
            store, snapshots, mode="LAB", access_mode="VISION_ONLY",
            budget=BranchBudget(max_active_branches=1, max_total_branches=3,
                                max_steps_per_branch=args.frames, max_frames_per_branch=args.frames,
                                max_total_frames=args.frames * 3, max_wall_seconds_per_branch=args.wall_seconds),
            simulated=False, run_id=run_id, root=run_root / "branches",
        )
        try:
            policy_rng = random.Random(args.policy_seed)
            candidates = [
                {"question": "Does the fixed UP explorer differ from a seeded random directional explorer under equal frames?",
                 "expected_information_gain_bits": None, "novelty": 0.5, "feasibility": 1.0,
                 "estimated_cost": args.frames * 3, "frames_per_arm": args.frames,
                 "steps_per_arm": args.frames,
                 "scientist_policy_actions": [(int(GbaButton.UP), 1) for _ in range(args.frames)],
                 "random_policy_seed": args.policy_seed,
                 "random_policy_actions": [
                     (int(policy_rng.choice([
                         GbaButton.UP, GbaButton.DOWN, GbaButton.LEFT, GbaButton.RIGHT
                     ])), 1)
                     for _ in range(args.frames)
                 ]},
            ]

            def executor(question: dict[str, object]) -> dict[str, object]:
                return run_paired_ab(
                    manager, [args.snapshot_id],
                    conditions={
                        "scientist_policy": question["scientist_policy_actions"],
                        "random_policy": question["random_policy_actions"],
                    },
                    action_randomization_seed=args.seed,
                    adapter_factory=adapter_factory,
                    external_state_reset_factory=lambda _label: (lambda: None),
                )

            result = scientist.execute_paired_investigation(
                evidence_refs=[f"snapshot:{args.snapshot_id}", f"rgb-sha256:{meta['frame_sha256']}"],
                observation=observation, question_candidates=candidates, executor=executor,
            )
            output = scientist.directory / "paired-experiment.json"
            output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({"status": "COMPLETED", "run_id": run_id,
                              "state": scientist.card["state"], "scientific_result": None,
                              "report": str((scientist.directory / "research-report.md").resolve()),
                              "journal": str(scientist.journal.resolve()),
                              "experiment": str(output.resolve()), "simulated": False}, ensure_ascii=False))
            return 0
        finally:
            manager.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True, help="new private run ID; existing data is never overwritten")
    parser.add_argument("--snapshot-id", required=True, help="existing real VISION_ONLY PG-17 base snapshot")
    parser.add_argument("--emulator", type=Path, default=Path(r"C:\Program Files\mGBA\mGBA.exe"))
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--wall-seconds", type=float, default=1200)
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--policy-seed", type=int, default=20261214)
    args = parser.parse_args()
    if not 1 <= args.frames <= 120 or not 1 <= args.wall_seconds <= 1200:
        parser.error("frames must be 1..120 and wall-seconds must be 1..1200")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
