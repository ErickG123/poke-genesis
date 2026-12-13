# PG-30 protocol — discovery, adaptation, transfer and ablations

- **Protocol ID/version:** `pg30-discovery-adaptation-transfer-v1` / 1.
- **State:** `draft_blocked`; it is not an eligible preregistration and may not be used to start a run.
- **Machine-readable draft:** [PG-30 benchmark manifest](../../configs/benchmarks/PG-30-benchmark-v1.json).
- **Schemas:** [pg30-benchmark-protocol.schema.json](../../packages/contracts/schemas/v1/pg30-benchmark-protocol.schema.json), [pg30-readiness.schema.json](../../packages/contracts/schemas/v1/pg30-readiness.schema.json).
- **Readiness evidence:** [private PG-30 preflight run](PG-30-readiness-run-card.md).

## Questions and hypotheses

The draft separates three questions so protocol lineage is not confused with game behavior:

1. **Discovery:** compare the complete scientist with random exploration under equal action, frame, wall-time and branch ceilings. Candidate primary outcome is unique claims independently accepted by a blind holdout evaluator per 1,000 agent actions. The expected direction and minimum practical effect remain unset until a task and adjudication rule exist.
2. **Adaptation:** compare scientist, rules-only and eligible RL on an explicitly modified, playable held-out variant after a preregistered change. Candidate outcome is task episodes meeting a visually verifiable success definition. No task/variant exists yet.
3. **Ablations:** compare the complete system with variants removing exactly one of branching, memory, curiosity, or world model. A local LLM prior is kept in a separate exploratory group because PG-27 did not test game performance and pretrained priors are not controlled.

These are draft research questions, not accepted hypotheses about PokéGenesis performance. No effect, advantage, discovery, adaptation, transfer, or novelty result is claimed.

## Planned groups

| Group | Role | Single contrast | Current state |
|---|---|---|---|
| `random` | baseline | random exploration | BLOCKED: no eligible game worker/task |
| `rules_only` | baseline | approved rules without scientist loop | BLOCKED: no eligible observed task/rules |
| `rl` | baseline | registered task-specific policy | BLOCKED: no eligible policy or task |
| `scientist_full` | treatment | branches + memory + curiosity + world model | BLOCKED: PG-20 has no game worker/task |
| `scientist_no_branches` | ablation | remove branching | BLOCKED: PG-17 worker/branch costs not eligible |
| `scientist_no_memory` | ablation | remove memory | BLOCKED: no eligible observed task dataset |
| `scientist_no_curiosity` | ablation | remove intrinsic exploration component | BLOCKED: no executable game policy/task |
| `scientist_no_world_model` | ablation | remove transition predictions | BLOCKED: PG-25 has no real transitions/holdout |
| `scientist_llm_prior` | separate analysis | disclose a local LLM prior as an additional factor | BLOCKED: PG-27 tested protocol text only, not game behavior |

Every proposed comparison must hold environment, task, initial state/reset source, seed, observation channel and external prior fixed, except for the declared component. Unused branch capacity remains an available ceiling; consumed branch actions, frames, restore time and storage are charged to the same total budget.

## Candidate budgets and randomization

The config currently records provisional ceilings of 200 actions, 3,000 environment frames, 900 wall-clock seconds and two branches per group/seed/task. Five candidate seeds are listed. They are planning values only: the budget is not task-preregistered, the seeds have not generated episodes, and no group is enabled. Each future task must assign identical seed/task/variant blocks, randomize group order within block, record actual consumed budgets, and preserve overruns/censoring. Runs may not continue past any ceiling.

## Outcomes and denominators

- **Verified claims per 1,000 actions:** numerator is unique, independently accepted claims; denominator is actual agent-visible actions. Repeated claims deduplicate by preregistered claim identity. Unadjudicated claims are reported as unknown.
- **False discovery fraction:** rejected claims divided only by claims actually adjudicated. Unreviewed claims are a separate count; unknown is not false.
- **Cost per verified claim:** report action, frame, branch, wall, CPU/GPU (or unknown), disk and operator costs. Undefined for zero/unknown verified claims; never display infinity as zero.
- **Variant adaptation:** numerator/denominator are preregistered task episodes; failures, early stops, evaluator-missing and censored episodes are distinct.
- **Prediction:** top-1 accuracy and Brier are allowed only with a disjoint calibration set and independent episode/variant holdout. Do not produce a probability score before calibration.
- **Leakage:** count confirmed violations and audited channels/runs; any confirmed leakage invalidates affected comparisons. Unaudited channels stay unknown.

Primary metric selection, practical effect thresholds, exact task success rules, missing/censoring rules and inferential method must be resolved before holdout assignment/unseal. The current draft does not silently choose a denominator for an absent task.

## Splits, blinding and analysis

Train/dev/holdout must be disjoint by episode and by variant. The holdout mapping and commitment key belong in private storage; only a commitment and access-policy proof may enter a public manifest. The agent receives only allowlisted VISION_ONLY observations/actions and any explicitly approved intrinsic reward. It must not receive reference atlas, oracle labels, holdout IDs/key, hidden state, evaluator logs or filename/seed-derived labels. A separate evaluator opens holdout after the agent run is sealed and its logs/hashes have been verified.

Analysis must state the independent sampling unit and cluster/repeated-session structure, report all seeds and groups, uncertainty and missing/censored outcomes, and correct confirmatory comparison families. PG-19 implements Wilson/Newcombe intervals for appropriate binary contrasts; it does not by itself establish a valid PG-30 design. Power is currently unknown because there is no task-level variance, denominator or effect threshold. Until those are fixed, any later run must be labeled exploratory and non-conclusive.

## Exclusions and stopping

Exclude only by a predeclared integrity/safety rule: invalid environment reset, missing required evidence, verified mode/leakage breach, corrupted event chain, or a resource/interaction ceiling. List every excluded and interrupted run with its reason; do not drop a failed agent or unsuccessful seed. Stop immediately on privacy/isolation breach or budget ceiling. No stopping rule may depend on interim success.

## Current gates and required activation

PG-17/20/22/24/25/26/27 must supply the real worker, observed tasks, variants/holdout, eligible rules/policy, agent ablations, independent evaluator and replication evidence. Then replace this draft with a task-level preregistration, publish a manifest hash, lock split commitment and power/analysis plan, and only then run the benchmark CLI supplied by the future eligible harness. `pg30_benchmark.py preflight` never executes a group.
