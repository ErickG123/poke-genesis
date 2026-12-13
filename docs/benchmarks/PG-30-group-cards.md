# PG-30 planned benchmark group cards

These cards summarize groups in the versioned draft. **Every group is BLOCKED and has no run ID, score, outcome, model or holdout access.** Do not use a card as a result record.

| Group ID | Planned role and contrast | Available assets/evidence now | Gate |
|---|---|---|---|
| `random` | baseline exploration against the same task and budget | PG-14 synthetic random fixture only; no eligible FireRed task/worker | BLOCKED |
| `rules_only` | approved observed rules without scientist loop | no eligible task-scoped rule set | BLOCKED |
| `rl` | registered task-specific learned policy | PG-15 preflight BLOCKED; no eligible policy | BLOCKED |
| `scientist_full` | full branches, memory, curiosity and world model | PG-20 orchestrator has no game worker/task | BLOCKED |
| `scientist_no_branches` | full scientist except branch operations | PG-17 lacks verified isolated worker/cost trace | BLOCKED |
| `scientist_no_memory` | full scientist without memory retrieval/write | no eligible observed task dataset; PG-18 game claim remains inconclusive | BLOCKED |
| `scientist_no_curiosity` | full scientist without intrinsic curiosity | no executable game policy/task | BLOCKED |
| `scientist_no_world_model` | full scientist without PG-25 transition model | no eligible real transition/holdout | BLOCKED |
| `scientist_llm_prior` | separately disclosed local model prior | PG-27 measured text protocol lineage only; game behavior not evaluated | BLOCKED |

Each future card must be instantiated from an immutable run manifest with task/variant/seed, model/code/config hashes, mode, split commitment, budget planned/consumed, branch cost, event refs, evaluator version, exclusions, missingness and uncertainty. The runtime must reject unregistered/mismatched groups before any input is sent.
