# ADR-0018 — Causal claims require preregistered intervention

- **Status/data:** accepted for PG-19 / 2026-12-12

## Context

PG-18 stores observations and hypotheses, but does not provide randomized gameplay experiments. Co-occurrence and temporal sequence alone cannot establish a causal relation. PG-17 currently lacks a process-isolated real emulator worker.

## Decision

Use a stdlib-only, deterministic candidate engine that emits association-only proposals. Require explicit intervention, control, confounders, finite budgets, balanced randomization, preregistered sample size, independent replication and stopping rule before analysis. Report proportions and Wilson/Newcombe uncertainty with explicit missingness; return inconclusive when design or sample gates fail. Candidate-ranking fields remain caller estimates and are not probabilities. No gameplay execution is implemented without a verified PG-17 worker.

## Consequences

Fixtures validate code paths but are marked simulated. The analysis uses a minimum practical effect declared before assignment and Bonferroni-adjusted confidence for declared comparison families. This intentionally reduces claims rather than manufacturing certainty. No ROM/oracle/atlas access or new dependency is needed.

## Rollback

Remove PG-19 code and schemas while preserving private run artifacts and all earlier evidence.
