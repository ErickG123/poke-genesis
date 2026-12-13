# PG-20 initial benchmark

## Result

No agent-versus-random gameplay benchmark was run. Required isolated game worker, eligible gameplay observations, and blind post-run oracle evaluation are absent. The benchmark status is **BLOCKED**, and this file reports no gameplay score, discovery count, efficiency, or sample size.

## Software contract checks only

The PG-20 unit suite exercises deterministic question ordering/deduplication, state order, hash-chain tamper detection and resume, pause/resume, finite budget enforcement, synthetic/real evidence separation, worker fail-closed behavior, and report creation. All are synthetic local tests and cannot substitute for the required equal-frame/equal-branch FireRed comparison.

## Unlock conditions

1. PG-17 provides a verified worker with isolated runtime and save per branch.
2. PG-19 receives independently reviewed VISION_ONLY action/outcome events and can run preregistered experiments.
3. An oracle evaluation process is separated from agent-visible stores and operates only after each run.
4. Execute scientist and random explorer against matched frame and branch budgets; retain manifests, journal hashes, errors, and analysis.
