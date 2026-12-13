"""Run a short, synthetic-only Windows spawn/resource scheduler smoke."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.training_parallel import (
    ParallelTrainingScheduler,
    WorkerBudget,
    WorkerRequest,
    verify_hash_journal,
)


def code_fingerprint() -> tuple[str, str]:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.strip()
    diff = subprocess.run(["git", "diff", "--binary", "HEAD"], cwd=ROOT,
                          capture_output=True, check=True).stdout
    digest = hashlib.sha256(diff)
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "-z"],
                               cwd=ROOT, capture_output=True, check=True).stdout.split(b"\0")
    for relative in sorted(item for item in untracked if item):
        relative_path = relative.decode("utf-8")
        source = (ROOT / relative_path).resolve(strict=True)
        source.relative_to(ROOT)
        digest.update(relative)
        digest.update(source.read_bytes())
    return commit, digest.hexdigest()


def config_hash() -> str:
    config = {"kind": "synthetic_process_scheduler_smoke", "steps": 5,
              "delay_seconds": 0.04, "max_workers": 2, "max_restarts": 1}
    encoded = json.dumps(config, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def run_smoke(run_id: str) -> dict[str, Any]:
    commit, dirty_hash = code_fingerprint()
    requests = [
        WorkerRequest("worker-alpha", "synthetic-variant-a", "synthetic_probe",
                      WorkerBudget(5, 10, 1, 128 * 1024 * 1024, 1 * 1024 * 1024), priority=10),
        WorkerRequest("worker-bravo", "synthetic-variant-b", "synthetic_failure",
                      WorkerBudget(5, 10, 1, 128 * 1024 * 1024, 1 * 1024 * 1024), priority=5),
        WorkerRequest("worker-charlie", "synthetic-variant-c", "synthetic_crash_once",
                      WorkerBudget(5, 10, 1, 128 * 1024 * 1024, 1 * 1024 * 1024), priority=0),
    ]
    scheduler = ParallelTrainingScheduler(
        private_root=ROOT / ".local" / "runs", run_id=run_id, base_seed=28013,
        code_commit=commit, config_sha256=config_hash(), dirty_tree_sha256=dirty_hash, max_workers=2,
        minimum_free_ram_bytes=1024 * 1024 * 1024,
        minimum_free_disk_bytes=1024 * 1024 * 1024,
        max_restarts=1, step_delay_seconds=0.04,
    )
    summary = scheduler.run(requests)
    run_dir = ROOT / ".local" / "runs" / run_id
    summary["journal_verification"] = verify_hash_journal(run_dir / "events.jsonl")
    worker_journals = sorted(run_dir.glob("workers/**/worker-events.jsonl"))
    summary["worker_journals"] = {
        str(path.relative_to(run_dir)): verify_hash_journal(path) for path in worker_journals
    }
    summary["run_dir"] = str(run_dir)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    try:
        result = run_smoke(args.run_id)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 2
    print(json.dumps({"run_id": result["run_id"], "status": result["status"],
                      "simulated": result["simulated"], "worker_results": result["worker_results"],
                      "journal_verification": result["journal_verification"],
                      "run_dir": result["run_dir"]}, ensure_ascii=False))
    return 0 if result["status"] == "completed_with_failures" and result["journal_verification"]["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
