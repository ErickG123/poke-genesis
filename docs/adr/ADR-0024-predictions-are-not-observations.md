# ADR-0024 — Predições do world model nunca são observações

- **Status/data:** accepted for PG-25 / 2026-12-12.

## Contexto

Rollout/model prediction pode ser útil para planejamento, mas inserir um estado imaginado no observed namespace cria feedback falso e contamina avaliação.

## Decisão

World-model artifacts recebem `evidence_status=predicted`, `recorded_as_observation=false` e `writes_observed_namespace=false`. A função não escreve EventStore, KnowledgeGraph ou cobertura. O modelo atual é só one-step discreto; planner/virtual branches não são integrados.

## Consequências

- Métricas dependem de labels de holdout fornecidos separadamente, por episode/variant disjoint.
- Test fixtures precisam usar synthetic test mode, não se passando por captura real.
- Real prediction review permanece bloqueada sem dataset e worker.
