# Relatório PG-22 — Descoberta de mecânicas de batalha

- **Status:** PARTIAL; plano e gate de observações implementados, pesquisa real BLOCKED.
- **SPEC/ADR:** [SPEC-0022](../specifications/SPEC-0022-ciencia-batalhas.md), [ADR-0021](../adr/ADR-0021-battle-claims-need-vision-evidence.md).
- **Diário:** [PG-22 battle diary](../battles/PG-22-battle-diary.md).
- **Science report, cards, revisions:** [science report](../battles/PG-22-battle-science-report.md), [experiment cards](../battles/PG-22-experiment-cards.md), [rule revisions](../battles/PG-22-rule-revisions.md).
- **Run validation:** `.local/runs/run-pg22-validation-20261212/validation-run.json` (private).

## Implementação e limites

`python/pokegenesis/battle_science.py` cria plano de trials preregistrado com opções observáveis fornecidas por ID opaco, contextos, ordem aleatorizada, orçamento fixo por trial, JOURNEY e sem rewind. Agent view oculta o contrato de outcomes e a política do evaluator. Observações guardam texto/status literal, turno, adversário observado/unknown, nível visível/null e razões visuais de HP em [0,1]/null. O formato rejeita exact HP, oracle, hidden state e type effectiveness. Resumos são apenas contagens descritivas; `effectiveness_relation=null`, `causal_claim=false`, `exact_hp=null` sempre.

O caminho de teste exige `synthetic_test_mode=true`, `simulated=true` e `provenance=test_fixture`; estes dados não passam pelo validator real e não viram battle evidence. Evidência real exige `VISION_ONLY`, proveniência visual/revisão humana, budget exato, trial fechado e refs; refs ainda não são abertas/verificadas contra assets revisados. Não há evaluator oracle segregado, labels battle UI revisados, modelo de OCR/move, decisão adaptativa, holdout ou execução mGBA.

## Diagnóstico

PG-13/17/20 PARTIAL; nenhuma battle capture real ou outcome revisado. Nenhum adversário/golpe/espécie foi identificado, nenhuma regra revisada, nenhuma ROM/save/atlas/oracle acessado. `observed` e enciclopédia PG-13 não mudaram. A suíte não produz alegação de generalização ou de vantagem sobre baseline.

## Validação e critérios

10 testes focados exercitam contratos com fixtures sintéticas; suíte workspace: 239 testes, 1 skip. Ruff, compileall, parse dos dois schemas e CLI prepare/review vazio também retornaram exit 0. Python 3.12.3, Ruff 0.16.0. Comandos, duração e saídas estão no run manifest privado. O review vazio retorna `blocked`, não “0 descobertas”. Fixtures são software evidence, não combate real.

| Critério | Resultado |
|---|---|
| PLAN-01 | PASS de contrato: opções opacas, budget, randomização e JOURNEY sem rewind |
| SEP-01 | PARTIAL: agent view separada; oracle pós-run com ACL isolada ainda ausente |
| CLAIM-01 | PASS: relação de efetividade/causalidade e HP exato nunca preenchidos pelo resumo |
| GEN-01 | BLOCKED: sem batalha/holdout independente |
| BATTLE-REAL | BLOCKED: sem UI battle real, worker PG-17, refs revisadas ou comparação JOURNEY |

## Próximos gates

1. Validar visualmente a entrada em battle UI em sessão privada sem consultar tabela de tipos.
2. Habilitar PG-17 worker por trial com run/save isolados e jornada sem rewind.
3. Coletar mensagens, turno, barras, status, miss/crítico e evidências RGB independentes; registrar unknowns.
4. Guardar outcome oracle em store/processo separado e avaliar só após cada JOURNEY fechado.
5. Repetir intervenção em contextos e holdout, reportar contraexemplos e custo; somente regras revisadas podem entrar na enciclopédia.
