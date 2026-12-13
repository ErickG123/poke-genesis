# PG-21 experiment reports

## `campaign-pg21-interior-128f-20261213` — final matched-budget comparison

- **Run:** `run-pg21-interior-128f-20261213`; `manifest_complete_review_required`; `simulated=false`.
- **Preregistration:** protocol SHA-256 `8cff08028eef6bfb26f99c9df26dcb7809401f94896d67ce99d481fc3c0f9e0f`; private evaluation questions were excluded from the generic agent task.
- **Scope:** one opaque interior context, one base snapshot, three isolated strategy branches. ROM BPRE SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` (revision unknown); mGBA 0.10.5 commit `26b7884bc25a5933960f3cdcd98bac1ae14d42e2`; VISION_ONLY/LAB.
- **Budget:** 128 frames / 4 commands / arm; each command held 32 frames. Start `2026-12-13T14:43:59.584945Z`, end `2026-12-13T14:45:54.310683Z`, reported duration 114.718 s. All 3 assignments accepted; no rejected branches.

| Strategy | Branch | Masks × frames | Distinct hashes / 4 checkpoints | Final frame hash |
|---|---|---|---:|---|
| active, fixed clockwise sweep | `br-004796333565971c` | UP/RIGHT/DOWN/LEFT × 32 | 4 | `8a862b2c4a3e2567613714e14992811109833c8061f43c28c6eb9fd08723f8ab` |
| random, seeded (`20261214`) | `br-328bba798aab6eb2` | UP/LEFT/LEFT/UP × 32 | 4 | `a5a3d4883227cce98fca72f2d8a60f45f348116ecb530a20367c4e432f38f64e` |
| passive, no input | `br-2b81a973120b9a3c` | neutral × 32, four commands | 1 | `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c` |

![Distinct frame hashes at four checkpoints per strategy](PG-21-frame-hash-diversity.svg)

The plot counts unique RGB frame hashes among the initial image and the three post-command images. Inspection of selected images shows distinct character placement in active/random frames and an unchanged passive image. This is descriptive evidence of different rendered outputs in one scene. It is **not** a validated count of steps, accuracy, discovery rate, terrain rule or strategy performance. `scientific_result=null`; `effective_steps=null` with provenance `unknown`.

All branches share the same base snapshot, so independence is not established; RNG/RTC were not controlled. The campaign did not reach grass or an encounter context. No stable warp was confirmed in the route probes. The atlas and oracle were not consulted. No result was promoted to `observed`.

The private run report, four checkpoint PNGs per arm, action traces, event logs, branch manifests and runtime copies are under `.local/runs/run-pg21-interior-128f-20261213/`; preregistration/task/run card are under `.local/campaigns/PG-21/campaign-pg21-interior-128f-20261213/`. Recreate the aggregate plot with:

```powershell
$env:PYTHONPATH='scripts'
.venv\Scripts\python.exe scripts\pg21_make_plot.py --report .local\runs\run-pg21-interior-128f-20261213\campaign-report.json --output docs\campaigns\PG-21-frame-hash-diversity.svg
```

## `campaign-pg21-interior-pilot-20261213` — initial 16-frame pilot

The initial real pilot used the same base snapshot for active, seeded random and passive conditions, with 16 one-frame commands per arm over 289.625 s. Its raw reports and 16 images per arm remain under `.local/runs/run-pg21-interior-pilot-20261213/`. Selected images showed differing visible character placement in active/random and a base-matching passive final hash; some startup frames were black. This pilot is retained as exploratory evidence and is not combined with the later 128-frame checkpoints. Its manifest used the legacy `campaign-results-partial.json` filename while recording `branches_complete` internally.

## Route probes and negative observations

Additional real VISION_ONLY probes of movement near room edges/stairs and settle periods are retained in `.local/runs/run-pg21-route-*/`; preregistrations and agent tasks are in `.local/campaigns/PG-21/`. Some route attempts produced a black transition frame, but settling returned to the same room and no stable destination was confirmed. No finite no-encounter/no-transition result is evidence that the mechanic is absent.

## Status interpretation

The phase deliverable is PASS for the prompt's accessible-campaign, preregistration, evidence and non-invented comparison requirements. Gameplay mechanics remain unknown: map/terrain labels, collision, warps, interactions, grass and encounters were not established. A future scientific campaign requires an accessible relevant context, independent starting snapshots/replicates, validated visual step/state annotation and recorded RNG/RTC controls. Contract tests use synthetic fixtures and are not counted as game results.
