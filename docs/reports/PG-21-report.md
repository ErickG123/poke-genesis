# Relatório PG-21 — Mecânicas de terreno e encontros

- **Status:** PARTIAL; protocolo e gate de manifest implementados; campanha real BLOCKED.
- **SPEC/ADR:** [SPEC-0021](../specifications/SPEC-0021-campanha-terrenos.md), [ADR-0020](../adr/ADR-0020-pg21-blind-campaign.md).
- **Campaign manifest/mapa/experiment index:** [manifest](../campaigns/PG-21-campaign-manifest.md), [mapa observado](../campaigns/PG-21-map-observations.md), [relatórios de experimento](../campaigns/PG-21-experiment-reports.md).
- **Diário:** [campaign diary](../campaigns/PG-21-campaign-diary.md).
- **Evidência privada:** `.local/runs/run-pg21-validation-20261212/validation-run.json`.

## Implementado

`python/pokegenesis/campaign.py` gera design balanceado entre active/passive/random por context e réplica, exige orçamento idêntico de frames por branch, atribui branches distintos, fixa tarefa genérica para o agente e mantém perguntas de avaliação no manifesto privado fora de `agent_view`. Protocolo é hash-bound. `evaluate_campaign` valida apenas completude e consistência do manifesto real (VISION_ONLY, `simulated=false`, closed branch, frames, comandos, steps e refs); nunca infere regra de jogo. Tentativas sem evento não são evidência de inexistência.

CLI `scripts/pg21_campaign.py` prepara `campaign-plan-private.json` e `agent-task.json` sob `.local/campaigns/PG-21/<id>` sem sobrescrita e valida resultado para um relatório novo. Não inicia emulador, worker, agente, OCR, encontro, treinamento ou oracle. O “seed” só fica hash-bound em registro; ainda assim o planejador é determinístico, não criptograficamente secreto, e não prova cegamento operacional.

## Diagnóstico e limite

PG-20 é PARTIAL. PG-17 agora tem branches A/B/no-op do BranchManager em mGBA real para movimento em uma âncora, mas não uma campanha PG-21. PG-18 tem apenas evidência visual de tela título; não há dados reais revisados de gameplay para terreno, tile, colisão, warp, interação ou encontro. Nenhum nome de terreno/resposta foi consultado. Um protocolo preparado com IDs de teste é somente software; não constitui campanha. Não há tabelas/plots reais porque não há resultados de campanha. `observed` permanece 0/unknown, `agent_knowledge` inalterado e `oracle_eval` não consultado.

## Validação

9 testes locais cobrem balanceamento, limites da agent view, hash do protocolo, contexts opacos, rejeição de synthetic, igualdade de frames, branches fechados, duplicata e ausência de conclusão. Testes focados 9/9 passaram; suíte total 229 executados, 1 skipped; Ruff, compileall, parse de schema e CLI prepare/review com saída `blocked` retornaram exit 0. Python 3.12.3, Ruff 0.16.0. Comandos completos, duração, exit codes e saídas no manifesto privado. Testes sintéticos não incrementam cobertura de jogo.

| Critério | Resultado |
|---|---|
| CAMP-01 | PASS de contrato e desenho preregistrado |
| BLIND-01 | PARTIAL: arquivo agent-facing omite perguntas; avaliador/processo separado com ACL ainda ausente |
| MATCH-01 | PASS no protocolo; nenhuma execução pareada ocorreu |
| EVID-01 | PARTIAL: gate estrutural de manifesto; refs não verificam artefatos/revisão independente |
| GAME-01 | BLOCKED: falta worker, captura acessível, ações/outcomes revisados e avaliação pós-run cega |

## Retomada necessária

Reusar o worker PG-17 já integrado ao BranchManager; capturar área inicial real sem consultar atlas/oracle; revisar visualmente contexto/steps/eventos e refs; guardar plano e manifestos apenas em `.local`; garantir isolamento ACL do avaliador até close de todos os runs; executar active/passive/random com frames e branches iguais; analisar outcomes após fechamento e reportar incerteza, falhas e eventos não observados como amostra censurada. Só então podem ser adicionados mapa, propriedades ou regras a `observed`.
