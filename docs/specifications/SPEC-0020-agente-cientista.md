# SPEC-0020 — Agente cientista autônomo

- **Fase/status/data:** PG-20 / PARTIAL / 2026-12-12
- **Dependências:** PG-12, PG-17, PG-18 e PG-19 estão PARTIAL. Atlas observado não tem mapa real; PG-17 passou A/B/no-op live via BranchManager em uma âncora, sem replay independente ou integração com scientist; grafo contém observação apenas da tela título; PG-19 não tem evento ou experimento causal elegível.
- **Diagnóstico:** há contratos locais para atlas, knowledge graph, causal candidates/plans e modelagem de budget. Não há pipeline que ligue captura real → hipótese → experimento executado. A sessão mGBA aberta em revisão anterior tinha script sem host e ROM/save path desconhecido. Sem OCR/template FireRed calibrado, agente científico não pode atuar com segurança no jogo.
- **Escopo desta fase:** orquestrador determinístico de ciclo científico, seleção de perguntas, estados auditáveis, budget, pausa/retomada por journal append-only, bloqueio de execução se não houver evidência real/worker registrado, e relatório local. Sem controlador de emulador, policy de baixa latência, consulta a atlas/oracle, treinamento ou conclusão de gameplay.

## Plano

1. Definir state machine observe→question→hypothesize→plan→experiment→analyze→revise→publish→select_next, com pause/resume/stop/blocked e cada transição logada.
2. Registrar estados e provenance do run. A integração completa com hypothesis/plan/result do PG-19 ficou pendente; a state machine não valida estatística nem fabrica descobertas.
3. Agendar perguntas por informação/novidade/viabilidade/custo fornecidos, sem score probabilístico; deduplicar por ID e texto normalizado; limitar ciclos.
4. Implementar budget para ciclos, steps, frames, branches, wall-time amostrado em chamadas de consumo e bytes de journal; excedente interrompe run quando é observado e fica registrado se houver espaço para o evento.
5. Armazenar run card e JSONL hash-linked sob `.local/scientist/`; abrir run existente somente por `resume`, verificar cadeia antes de retomar. Relatório Markdown é artefato novo e não sobrescreve.
6. Recusar pedido de executar experimento real porque não há executor isolado PG-17. A etapa `experiment` da máquina é apenas registro de fluxo; não roda ações, valida assignment, nem analisa um resultado PG-19.
7. Testar ciclo synthetic completo, dedupe, scheduler, rejeição de vazamento, pause/resume e budget; publicar relatório e status PARTIAL com GAME-01 BLOCKED.

## Critérios

| ID | Critério | Evidência |
|---|---|---|
| LOOP-01 | state machine percorre o ciclo sem saltos e registra cada transição | teste sintético end-to-end |
| MEM-01 | journal append-only, cadeia íntegra e resume sem perda | testes de hash/load/resume |
| CUR-01 | scheduler determinístico, custo/novidade/viabilidade explícitos e dedupe | testes sem LLM |
| BUD-01 | budgets de ciclo/step/frame/branch/wall/disk interrompem e registram | testes de limite |
| ISO-01 | fonte/mode/simulation propagados; privileged/synthetic não viram gameplay real | testes adversariais |
| PUB-01 | relatório de pesquisa gera somente a partir de journal | teste de export privado |
| GAME-01 | investigação real observada, limitada, encerrada e comparada sob orçamento | BLOCKED sem integração scientist↔BranchManager e dados de gameplay independentes elegíveis |

## Histórico

- 2026-12-12: escopo e plano registrados antes da implementação; PG-12/17/18/19 continuam parciais; nenhuma ROM/save/atlas/oracle consultada.
- 2026-12-12: state machine, persistência hash-linked, heurística caller-supplied, limites e export local implementados. 11 testes cobrem contratos por diretório temporário; nenhuma execução de jogo ou treinamento.
- 2026-12-12: status PARTIAL mantido: integração PG-19, avaliação cega, comparação com explorador random sob budget pareado e sessão FireRed real continuam BLOCKED por dependências/dados ausentes.
- 2026-12-13: teste de budget de wall-time tornou-se determinístico: a janela antes da chamada usa 30 s, e o teste avança `_active_started` em 31 s para simular a expiração após consumir frames/branches. Uma suíte completa anterior falhou porque um limite de 10 ms era menor que o overhead de operações locais; teste focado e suíte subsequente passaram. Nenhuma mudança de comportamento de runtime nem evidência de jogo.
