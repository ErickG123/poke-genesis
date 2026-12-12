"""Run a clearly synthetic PG-14 random-policy smoke, never a game benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import SyntheticEmulatorAdapter
from pokegenesis.gym_env import PokegenesisEnv, RandomPolicy, RewardSpec, run_baseline


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 22, 33])
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--action-frames", type=int, default=4)
    parser.add_argument("--output", type=Path,
                        default=ROOT / ".local/runs/run-pg14-final-validation-20261212/synthetic-random-baseline.json")
    args = parser.parse_args()
    target = args.output.resolve()
    private_root = (ROOT / ".local").resolve()
    if not target.is_relative_to(private_root):
        parser.error("output must stay under the ignored .local/ directory")
    if args.steps < 1 or args.action_frames < 1 or len(set(args.seeds)) != len(args.seeds):
        parser.error("steps/action-frames must be positive and seeds must be distinct")
    env = PokegenesisEnv(SyntheticEmulatorAdapter(), action_frames=args.action_frames,
                         max_episode_steps=max(args.steps, 1) + 1,
                         reward_spec=RewardSpec(), run_id="run-pg14-synthetic-random-final-20261212")
    try:
        result = run_baseline(env, RandomPolicy(0), seeds=tuple(args.seeds),
                              max_steps_per_episode=args.steps)
    finally:
        env.close()
    record = {"execution_kind": "synthetic_baseline_smoke", "simulated": True,
              "rom_accessed": False, "mode": "VISION_ONLY", "run_id": env.run_id,
              "environment_version": "pg14-gymnasium-v1", "emulator": "SyntheticEmulatorAdapter",
              "code_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                             capture_output=True, check=True).stdout.strip(),
              "source_sha256": hashlib.sha256((ROOT / "python/pokegenesis/gym_env.py").read_bytes()
                                               + (ROOT / "scripts/pg14_synthetic_baseline.py").read_bytes()).hexdigest(),
              "host_platform": platform.platform(),
              "policy_seed_strategy": "reset RandomPolicy with each episode seed",
              "action_frames": args.action_frames,
              "max_steps_per_episode": args.steps, "reward_version": env.reward_spec.version,
              "reward_mode": env.reward_spec.mode, "result": result,
              "limitations": ["Synthetic adapter frames only; no game semantics or task success."]}
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"artifact": str(target.relative_to(ROOT)), "simulated": True,
                      "episodes": len(result["episodes"]), "steps": [row["steps"] for row in result["episodes"]],
                      "truncation_count": result["truncation_count"],
                      "game_success_claimed": result["game_success_claimed"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
