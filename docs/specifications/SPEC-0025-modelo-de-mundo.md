# SPEC-0025 — World model e previsão de consequências

- **Status/data:** PARTIAL / 2026-12-12.
- **Dependências:** PG-09 PASS, PG-14/17/18 PARTIAL. Não há transições de gameplay reviewed suficientes, holdout episode/variant real ou worker para verificação física.
- **Diagnóstico:** PG-18 observado tem apenas tela título; nenhuma sequência (observation, action, next observation) de gameplay elegível. Não há treinamento/predição de consequência FireRed. Não rodar treino neural nem alegar métricas em fixture como real.
- **Escopo implementável:** prequential discrete transition model leve e baselines persistence/exact-neighbor; episode/variant-disjoint split contract; predicted-only rollouts; avaliação em labels visuais pós-run; sem pixel generation/PyTorch nesta fase.

## Plano e critérios

1. Validar VISION_ONLY transitions com provenance, evidence refs, episode/variant IDs, `simulated` e explicit split.
2. Ajustar contagens condicionais por action/context; persistência e nearest Hamming neighbor como baselines.
3. Produzir previsão marcada `predicted`, nunca Observed/EventEnvelope/coverage.
4. Avaliar apenas em episode- e variant-holdout; calcular top-1, Brier categórico e unknown rate.
5. Fixture/test mode precisa ser explícito e propagar simulated; nenhum treinamento longo.
6. World-model real/holdout BLOCKED; previsão multi-step e planner não vão ser ligados sem runner.

| Critério | Estado |
|---|---|
| DATA-01 | PASS de contrato — provenance/split/refs explicit |
| SPLIT-01 | PASS de contrato — episode/variant disjoint |
| PRED-01 | PASS — predictions stay predicted-only, no observed write |
| BASE-01 | PASS em software tests — persistence e nearest Hamming |
| REAL-EVAL | BLOCKED — sem dataset real/holdout |

## Histórico

- 2026-12-12: diagnóstico pré-edição; sem ROM, screenshot, atlas, oracle ou GPU treino acessados.
- 2026-12-12: estimador discreto, baselines, CLI e artefatos adicionados; 13 tests com dados sintéticos explicitamente rotulados.
- 2026-12-12: sem dados real elegíveis, holdout ou integração planner; nenhuma métrica FireRed nem treinamento longo.
