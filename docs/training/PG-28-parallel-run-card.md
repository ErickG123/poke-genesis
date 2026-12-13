# PG-28 parallel run card

## Bounded Windows process smoke

- **Run:** `run-pg28-parallel-final2-20261213`
- **Execution:** Windows `multiprocessing` `spawn`; Python 3.12.3; local only; `VISION_ONLY`; `simulated=true`; no ROM, save, model, game environment or external service
- **Code:** commit `a52c9edc3a0ccda2833ccf2731355b38d26b8e34`; dirty tree SHA-256 `587666ff57c7f1bc4e897793dcb61d634ac749de82c9c0f056f550d039961783`; config SHA-256 is in the private run summary
- **Seed policy:** base seed 28013; deterministic child seed derived from run ID and worker ID
- **Peak reservations:** 2 logical CPU units, 268,435,456 bytes RAM, 2,097,152 bytes disk, at most two active processes
- **Budgets per worker:** five steps, ten seconds wall time, one CPU unit, 134,217,728 bytes RAM reservation and 1,048,576 bytes disk reservation
- **Runtime:** 0.859 seconds wall time; this is scheduler smoke duration, not training throughput
- **Journal:** 27 parent events; head `ff91f7fc66ca45d8dc76dd0159cfac012c3c73f6c6de11878273f28d8a69df03`; five worker attempt manifests and five worker journals validated
- **Resource snapshot:** 12 logical processors; total RAM 16,908,730,368 bytes, available 7,730,585,600 bytes; volume free 36,802,064,384 bytes; AMD Radeon RX 6600; CPU/GPU utilization and VRAM `null`

| Worker | Attempts | Final result |
|---|---:|---|
| `worker-alpha` | 1 | `completed`, 5 synthetic checksum steps |
| `worker-bravo` | 2 | `failed` after the intentionally injected failure repeated under the one-restart cap |
| `worker-charlie` | 2 | Attempt 0 exited with the injected crash; attempt 1 completed 5 synthetic checksum steps in a new directory |

The run status is `completed_with_failures`, by design. Each attempt writes under its own private namespace and never shares a save. `steps_per_second` present in raw worker results describes a tiny checksum probe only and is not RL throughput or speedup.

## Training gate

`.local/runs/run-pg28-parallel-final2-20261213/preflight-input.json` was checked with `python scripts/pg15_model_registry.py preflight`. Result: `BLOCKED`, exit code 3, `eligible=false`, `training_started=false`. Blockers include missing approved task, real licensed dataset/split, reward, validated environment, pinned framework, three seeds, finite train/checkpoint budgets, hardware record, and code/config/dirty hashes in the PG-15 training manifest.

The complete local run card, resource snapshot, parent journal, attempt manifests, results, worker journals and preflight output remain private and ignored under `.local/runs/run-pg28-parallel-final2-20261213/`.
