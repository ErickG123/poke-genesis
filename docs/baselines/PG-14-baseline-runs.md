# PG-14 baseline runs

## Run `run-pg14-synthetic-random-final-20261212`

- Execution: `synthetic_baseline_smoke`; `simulated=true`, `VISION_ONLY`; private final output `.local/runs/run-pg14-final-validation-20261212/synthetic-random-baseline.json`.
- Backend: `SyntheticEmulatorAdapter`; policy `RandomPolicy`, action IDs uniformly sampled from 11 choices using separate NumPy seed reset per episode.
- Seeds: 11, 22, 33. Each run was cut at an external five-step budget, fixed action duration 4 emulator frames, neutral reward.
- Observed software output: three episodes, five steps each, each externally truncated; zero task successes claimed. These counts validate runner behavior only and are not FireRed scores.
- No task template, ROM/save, mGBA session, capture, reward learning or model training.
- Re-run locally: `.venv\Scripts\python scripts\pg14_synthetic_baseline.py --seeds 11 22 33 --steps 5 --action-frames 4`; the CLI creates a unique UTC run ID and a new output under `.local/runs/<run-id>/`, and refuses overwrite. For a preregistered ID, pass `--run-id <opaque-id>`; the run ID must be unique and filesystem-safe.

## Run identity follow-up — 2026-12-13

The CLI originally reused a fixed ID for every output. That was corrected with timestamped default IDs and `--run-id`; a regression test covers microsecond uniqueness and path safety. The first repeated artifact with the old duplicate ID is preserved but not counted as a distinct run. Corrected synthetic artifact: `run-pg14-synthetic-random-retry1-20261213T1007Z`, three seeds, five steps, four frames/action, all three episodes truncated by the synthetic step budget, reward sum 0 and no task success claim. Full JSON/logs: `.local/runs/run-pg14-followup-retry1-20261213/`; explicitly `simulated=true`, not a game baseline.

## Not run

No real random/scripted baseline was launched. PG-10 has no reviewed FireRed terminal template/checkpoint, so a real environment episode could not score task success. The environment can wrap mGBA after private setup, but this phase did not reset or send actions to the user's game.
