# Relatório PG-23 — Campanhas de mapeamento e progressão

- **Status:** PARTIAL; campanha real/journey BLOCKED.
- **SPEC/ADR:** [SPEC-0023](../specifications/SPEC-0023-campanhas-mapeamento-progressao.md), [ADR-0022](../adr/ADR-0022-progression-observed-only.md).
- **Dashboard/regional/journey reports:** [coverage dashboard](../progression/PG-23-coverage-dashboard.md), [regional template](../progression/PG-23-regional-report-template.md), [journey report](../progression/PG-23-journey-report.md), [diary](../progression/PG-23-campaign-diary.md).
- **Private validation:** `.local/runs/run-pg23-validation-20261212/validation-run.json`.

## Implementação

`progression.py` planeja targets por IDs opacos e categorias de exploração, interação, captura, inventário, cura, treino, navegação, ginásio, progressão e inferência de flag. Uma prioridade e custo são estimativas explícitas do chamador. O scheduler ordena tarefas elegíveis dentro do budget de tasks/frames/branches/tempo e bloqueia targets com prerequisitos desconhecidos ou não satisfeitos. Targets marcados observed/complete exigem refs revisadas e `simulated=false`.

`observed_coverage` não calcula fraction quando denominador é desconhecido; scope passado pelo caller gera fração apenas dentro desse scope. `compare_observed_runs` diffa snapshots `observed` versionados sem merge e rejeita namespace reference/synthetic. `scripts/pg23_progression.py` cria planos, dashboard e diff local sem dirigir jogo ou entregar mapa conhecido ao agente.

## Diagnóstico e limites

PG-12 tem frontier/atlas contracts, mas `observed=0` com denominator unknown; PG-13/17/20/22 não dão evidência para jornada, combate ou acesso. Não ocorreu sessão nem ação manual; nenhuma região/rota/interação/captura/cura/gym/progression flag foi validada. Nenhuma alteração de mapa ou conhecimento observados. A fase não compara runs de gameplay nem implementa executor de campanha na UI. O scope fornecido como denominator é uma suposição revisada, não prova de census completo.

## Validação e aceite

14 testes focados passaram; a suíte workspace executou 253 testes com 1 skip. Ruff, compileall, parse do schema e CLI plan/coverage retornaram exit 0. O smoke de cobertura vazia deixou denominator/fraction null. Testes focados cobrem budget/prioridade, bloqueio de prerequisitos, exigência de refs ao dizer complete, scope explícito, filtro synthetic, diff, rejeição de snapshots reference e forma do JSON. As falhas de asserção, serialização e tentativa de overwrite são preservadas no run manifest. Ambiente Python 3.12.3 e Ruff 0.16.0.

| Critério | Resultado |
|---|---|
| PLAN-01 | PASS de contrato; não é navegação executada |
| BLOCK-01 | PASS em teste synthetic |
| COVER-01 | PASS: unknown permanece null |
| COMPARE-01 | PASS: diff somente observed, sem merge |
| JOURNEY-REAL | BLOCKED: worker, captures e ações reais não executados |

Para continuar: atestar PG-17 executor e save privado, calibrar PG-10/11 visualmente, obter observações e reviewer de região/escopo, manter reference atlas oculto até fechar cada run, logar ações manuais e executar journey curta sem rewind. Somente evidence de gameplay pode mudar coverage.
