# PG-30 reproduction and activation guide

## Reproduce the current preflight

On Windows PowerShell, from the repository root:

```powershell
python scripts/pg30_benchmark.py preflight --run-id run-pg30-readiness-<unique-id>
```

Expected while dependencies remain partial: exit code `3`, JSON summary with `status=BLOCKED`, `eligible=false`, `benchmark_started=false`, and `training_started=false`. The detailed manifest is written once under `.local/runs/<run_id>/readiness.json`; run IDs are never overwritten. Exit 2 means protocol/IO error, not a blocked result. This command audits the checked-in protocol and phase reports. It does not start an agent, mGBA, training, a baseline, an evaluator, or any game action.

Software checks use no ROM/save/assets:

```powershell
$env:PYTHONPATH = 'python'
python -m unittest discover -s tests -p 'test_pg30_benchmarking.py' -v
ruff check python/pokegenesis/benchmarking.py scripts/pg30_benchmark.py tests/test_pg30_benchmarking.py
python -m py_compile python/pokegenesis/benchmarking.py scripts/pg30_benchmark.py tests/test_pg30_benchmarking.py
```

Tests validate only protocol shape, equal ceiling fields, split disjointness, seed uniqueness, fail-closed state, and readiness reporting; their records are not observations and must not be imported into benchmark results.

## Conditions before any future game run

1. All dependency gates needed by the chosen task pass with traceable evidence.
2. A visual task and success/adjudication rule are reviewed independently; source task IDs and holdout mapping remain private.
3. PG-17 worker isolation is verified per branch/variant/save; cleanup and resource accounting work under failure.
4. Scientist, random, rules-only, policy baseline and selected ablations are executable; the declared factor is the only planned difference within a comparison.
5. Fix the exact task, split commitment, budget, seeds, order randomization, outcome denominators, effect threshold, multiplicity family, uncertainty method and stopping/exclusion rules. Set protocol status to preregistered only after review.
6. Provide an independent post-run evaluator that cannot expose reference/oracle/holdout to the agent and records its own audit trail.
7. Hash code/config/data manifests; run a bounded smoke of the infrastructure, then the preregistered paired seeds. Keep the smoke separate from confirmatory results.
8. Preserve every failure/censored run and publish only redacted permitted summaries.

No future evaluator, train command, actual benchmark or score generator is implemented by this reproduction helper. Implement and review those only after the activation gates are met.
