# PG-30 readiness run card

- **Run ID:** `run-pg30-readiness-final2-20261213`.
- **Run kind:** documentation/protocol readiness preflight only.
- **Command:** `python scripts/pg30_benchmark.py preflight --run-id run-pg30-readiness-final2-20261213`.
- **Exit:** 3 (expected `BLOCKED` result); command completed in about 0.6 s.
- **Created at UTC:** `2026-12-13T06:42:28.221720Z`.
- **Status:** `BLOCKED`; eligible=false; benchmark_started=false; training_started=false; gameplay_executed=false; 19 blockers.
- **Code:** HEAD at execution `ba51e92a12c49ae87333a97252d3732d6181dfea`; protocol config SHA-256 `27fa9547fe2eeab794d09dc5f16599dbf0494cba34c4badfddc77845d5b44db8`; source/config/schema content SHA-256 `32753695ee452e22df5895546e8a41571924890ca0eca356cec433214d1e14ec`.
- **Environment:** Windows 11 build 26300, Python 3.12.3 global interpreter. Importable there: NumPy; Gymnasium, Torch, Stable-Baselines3, SciPy and jsonschema unavailable. The separate `.venv` has Gymnasium and NumPy but no Torch/SB3. No package was installed.
- **Dependency statuses read from `docs/STATUS.md`:** PG-17/20/22/24/25/26/27 all PARTIAL.
- **Data access:** ROM=false, save=false, frames=false, datasets=false, models=false, oracle=false. Readiness read the allowlisted protocol, `STATUS.md` and seven versioned phase reports only.
- **Artifacts:** full JSON report is private under `.local/runs/run-pg30-readiness-final2-20261213/readiness.json`; it lists all 19 blockers and no outputs/results. A second invocation with the same run ID returned exit 2; SHA-256 before/after matched, confirming no overwrite.

No agent, game, train job, evaluator or benchmark group executed. The nonzero exit is the expected machine-readable gate and not a failed experiment.
