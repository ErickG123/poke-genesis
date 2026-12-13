# PG-15 training manifest and metrics

## Current behavior

`training_preflight()` checks task evidence/status, real approved private dataset, verified grouped splits and license, approved reward, validated real environment, pinned framework lock, ≥3 distinct integer seeds, finite steps/wall/storage budgets, `VISION_ONLY`, code/config/dirty hashes and hardware metadata. It returns `BLOCKED` with explicit reason codes or `ELIGIBLE_FOR_EXPLICIT_START`; it never starts training.

`ModelRegistry.append_training_run()` writes an immutable versioned JSON card under a caller-selected private root and refuses an existing run/version. Ineligible runs cannot be marked RUNNING or COMPLETED. Model registration requires local artifact inside the registry root and `safetensors`/`onnx`; it computes SHA-256 and never deserializes. Hash verification reports `artifact_loaded=false`.

`summarize_episodes()` consumes recorded return/length/seed/success/provenance, rejects duplicate IDs, preserves `success=null`, and declares mixed simulated/real provenance explicitly. The values passed by tests are synthetic contract fixtures, not model metrics.

## Commands

- `python scripts/pg15_model_registry.py preflight <private-manifest.json>`: validates eligibility without train.
- `python scripts/pg15_model_registry.py append-run <private-manifest.json> --private-root .local/models`: stores a versioned immutable run card; path must be private.
- `python scripts/pg15_model_registry.py verify-model <private-model-card.json> --private-root .local/models`: hashes the referenced artifact without loading it.

There are intentionally no `train`, `evaluate`, `resume` or `stop` commands in this partial release. No framework or task is available to execute those operations honestly.

## Revalidation 2026-12-13

The local preflight again returned `BLOCKED` (`eligible=false`, `training_started=false`) for a minimal private manifest. PyTorch and Stable-Baselines3 are absent; no packages were installed and no training ran. PG-15 focused tests (8) and the `.venv` workspace suite (343, 1 skipped) passed. The latest private run is `.local/runs/run-pg15-followup-20261213/`; see [phase report](../reports/PG-15-report.md) for blockers and command results.
