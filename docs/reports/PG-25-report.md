# Relatório PG-25 — World model e previsão de consequências

- **Status:** PARTIAL; software baseline/predictor implemented, FireRed model evaluation BLOCKED.
- **SPEC/ADR:** [SPEC-0025](../specifications/SPEC-0025-modelo-de-mundo.md), [ADR-0024](../adr/ADR-0024-predictions-are-not-observations.md).
- **Model card, prediction logs, evaluation, diary:** [model card](../world-model/PG-25-model-card.md), [prediction logs](../world-model/PG-25-prediction-logs.md), [evaluation](../world-model/PG-25-world-model-evaluation.md), [diary](../world-model/PG-25-model-diary.md).
- **Private validation:** `.local/runs/run-pg25-validation-final-20261212/validation-run.json`.

## Implementação

`world_model.py` fits counts for categorical next-state conditional on action/context with explicit Laplace smoothing; includes persistence and Hamming-nearest transition baselines. Data contract requires opaque state/action/context, episode/variant, `VISION_ONLY`, split label and evidence refs. Train and holdout episode AND variant IDs must be disjoint and explicitly preregistered. Oracle/hidden/exact values are rejected.

Predictions have stable prediction ID, model hash, distribution, `evidence_status=predicted`, `recorded_as_observation=false`, `writes_observed_namespace=false`. An unseen action/context returns unknown. Holdout scoring supports top-1 accuracy, multiclass Brier and unknown rate against persistence/nearest baselines. These code paths do not write EventStore/KnowledgeGraph or planner branches.

The implementation is intentionally small; no neural latent model, pixel generation, multi-step rollout, calibration curves, planner integration or long training was started. It is not evidence that the agent has learned FireRed dynamics.

## Diagnóstico e resultados

There are no eligible observed `(observation, action, next observation)` gameplay records or episode/variant holdout. PG-18 evidence covers only title UI. Therefore no real model was fit, no real split scored, no adaptation/causal effect inferred, and no planner comparison conducted. Synthetic tests exercise the methods with explicit simulated markers and do not produce reported FireRed metrics. Coverage remains `observed=0/unknown`; no dataset/model artifacts were added outside private validation fixtures.

## Validação e critérios

14 focused tests passed; workspace suite ran 276 tests with 1 skip. Ruff, compileall, schema parse and CLI fit/predict/evaluate returned exit 0. Python 3.12.3 and Ruff 0.16.0. CLI fit and holdout scoring were synthetic (`simulated=true`); prediction output was explicitly predicted-only. Full commands, outputs, timings and failed attempts are in the private run manifest.

| Critério | Resultado |
|---|---|
| DATA-01 | PASS de contrato; não há dataset real elegível |
| SPLIT-01 | PASS de contrato; nenhum holdout real |
| PRED-01 | PASS de software; predicted-only lineage |
| BASE-01 | PASS em fixtures synthetic; sem domínio FireRed |
| REAL-EVAL | BLOCKED; sem transições/holdout game real |
| Multistep planner comparison | BLOCKED; não implementado sem world evidence/runtime |

Para desbloquear: produzir transitions visuais revisadas; congelar train/dev/test por episódios/variantes; comparar baseline com modelo no holdout; relatar calibration/unknown/OOD e multi-step error antes de planejar com rollout; manter as previsões separadas de frames/eventos observados e verificar cada ação prevista no jogo real.
