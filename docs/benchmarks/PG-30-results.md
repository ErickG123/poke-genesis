# PG-30 results — NOT RUN

**No scientific benchmark results exist for PG-30.** The current run is a readiness preflight only. It did not launch an agent, game, training job, holdout evaluator, or benchmark arm; it read only versioned project status/report/config metadata. All result tables and plots are intentionally absent until eligible runs exist.

## Readiness run

- **Run ID:** `run-pg30-readiness-final2-20261213`.
- **Status:** BLOCKED; `eligible=false`, `benchmark_started=false`, `training_started=false`, `gameplay_executed=false`.
- **Mode:** preflight metadata audit; no experiment mode was executed.
- **Dependencies:** PG-17/20/22/24/25/26/27 all PARTIAL.
- **Protocol SHA-256:** `27fa9547fe2eeab794d09dc5f16599dbf0494cba34c4badfddc77845d5b44db8`.
- **Readiness report:** private at `.local/runs/run-pg30-readiness-final2-20261213/readiness.json`; no private dataset or holdout was opened.

## Blockers observed

1. No task-level preregistered gameplay task, success definition, independent observation dataset or holdout commitment.
2. No verified PG-17 worker with runtime/save isolation.
3. PG-20 matched-budget scientist-vs-random comparison is BLOCKED.
4. PG-22 battle observations/holdout and PG-24 playable real variant/split are absent.
5. PG-25 has no eligible observed transitions or episode/variant holdout.
6. PG-26 has no registered task-eligible RL policy or comparison.
7. PG-27 has no behavioral transfer task, holdout or independent replication; its Ollama protocol trial is not a game group.
8. Blind post-run evaluator/oracle separation is not implemented.

## Outcome table

| Outcome | Result |
|---|---|
| Game runs / episodes / independent seeds completed | NOT RUN |
| Claims independently verified / false discoveries | NOT RUN; denominator unknown |
| Scientist, random, rules-only or RL scores | NOT RUN |
| Ablation effects | NOT RUN |
| Variant adaptation / transfer | NOT RUN |
| Prediction accuracy / Brier / calibration | NOT RUN |
| Leakage rate | NOT RUN; evaluator isolation not available |
| Coverage change | none; `observed=0/unknown` |

Read the [protocol](PG-30-protocol.md) for candidate metrics, denominators and stop rules, and the [reproduction guide](PG-30-reproduction.md) for the blocked preflight command. Never convert missing outcomes into zeros or failures. This report contains no synthetic benchmark score, plot or effect estimate.
