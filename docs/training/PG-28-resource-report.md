# PG-28 resource report

## Machine snapshot

Collected locally on 2026-12-13 using Windows Management Instrumentation, `GlobalMemoryStatusEx`, and `shutil.disk_usage`:

| Resource | Observed value | Measurement limit |
|---|---:|---|
| CPU | Intel Core i5-12400, 6 cores / 12 logical processors | CPU utilization sampler unavailable; worker units are admission reservations, not OS affinity |
| RAM | 16,908,730,368 bytes total; 7,730,585,600 available at run snapshot | Per-worker RAM is reserved/admitted, not a Windows Job Object hard cap |
| Disk C: | 478,982,172,672 bytes total; 36,802,064,384 free at run snapshot | Reservations are checked at admission; no OS quota provider is configured |
| GPU | AMD Radeon RX 6600 detected | Utilization and VRAM are unknown; `nvidia-smi` and verified AMD metrics provider were unavailable |
| Python | 3.12.3 | `.venv`: Gymnasium 1.4.0, NumPy 2.5.5; Torch, Stable-Baselines3, psutil and Ruff absent in `.venv` |

Global Python also had Ruff 0.16.0 and NumPy 2.3.2. No package was installed as part of PG-28. The inventory values are snapshots and are not reservations for other software on the machine.

## Scheduler behavior observed

The final smoke used `max_workers=2`, each of three queued synthetic requests had the same CPU/RAM/disk/steps/wall budget, and the queue order was deterministic by priority then worker ID. The scheduler reserved two concurrent slots, created process namespaces per worker/attempt, sampled resources, wrote hash-linked events, and stopped after the bounded probe. A deliberate process crash retried in a fresh attempt directory. A separate deliberate task error reached the restart cap and remained failed without stopping the other workers.

Pause, resume and cancel were also exercised by a unit test through the supervisor callback. Parent and worker journals were validated, and one modified event payload was rejected. Disk reservations are checked before starting the run; each synthetic attempt also checks its bounded event output against its per-worker disk budget. The current runtime does not enforce CPU affinity or hard RAM quotas, and it cannot inspect GPU utilization/VRAM.

## Limits and next resource work

The 0.859-second run did not measure scaling efficiency and must not be used as an estimate of training speed. No frame/log stream was produced, so streaming backpressure was not measured. GPU scheduling, vectorized environments, real checkpoint writes, restart from a checkpoint after supervisor/host loss, multi-worker save isolation, and long-run resource pressure remain untested. These require an approved PG-15 training task/provider and PG-17 game worker isolation first.
