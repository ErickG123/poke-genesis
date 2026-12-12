# PG-14 baseline runs

## Run `run-pg14-synthetic-random-final-20261212`

- Execution: `synthetic_baseline_smoke`; `simulated=true`, `VISION_ONLY`; private final output `.local/runs/run-pg14-final-validation-20261212/synthetic-random-baseline.json`.
- Backend: `SyntheticEmulatorAdapter`; policy `RandomPolicy`, action IDs uniformly sampled from 11 choices using separate NumPy seed reset per episode.
- Seeds: 11, 22, 33. Each run was cut at an external five-step budget, fixed action duration 4 emulator frames, neutral reward.
- Observed software output: three episodes, five steps each, each externally truncated; zero task successes claimed. These counts validate runner behavior only and are not FireRed scores.
- No task template, ROM/save, mGBA session, capture, reward learning or model training.
- Re-run locally: `.venv\Scripts\python scripts\pg14_synthetic_baseline.py --seeds 11 22 33 --steps 5 --action-frames 4`; output must go to a new file under `.local/`, because the script refuses overwrite.

## Not run

No real random/scripted baseline was launched. PG-10 has no reviewed FireRed terminal template/checkpoint, so a real environment episode could not score task success. The environment can wrap mGBA after private setup, but this phase did not reset or send actions to the user's game.
