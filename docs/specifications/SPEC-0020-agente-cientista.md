# SPEC-0020 — Agente cientista autônomo

- **Fase/status/data:** PG-20 / PARTIAL / 2026-12-13
- **Dependências:** PG-12, PG-17, PG-18 e PG-19 estão PARTIAL. Atlas observado não tem mapa real; PG-17 passou A/B/no-op live via BranchManager em uma âncora, sem replay independente ou integração com scientist; grafo contém observação apenas da tela título; PG-19 não tem evento ou experimento causal elegível.
- **Diagnóstico original (2026-12-12):** existiam contratos locais para atlas, knowledge graph, causal candidates/plans e orçamento, sem pipeline captura→hipótese→experimento.
- **Diagnóstico atualizado (2026-12-13):** PG-17 oferece snapshot real e worker isolado. Scientist foi conectado ao BranchManager e completou uma sessão limitada; ainda faltam avaliação cega independente, comparação cientista-vs-aleatório e labels elegíveis para claims de gameplay.
- **Escopo desta fase:** orquestração determinística, seleção por heurísticas explícitas, estados auditáveis, budgets, journal append-only e integração real PG-17 A/B/no-op. Sem policy aprendida de baixa latência, consulta a atlas/oracle, treinamento ou inferência de mecânica a partir de hashes.

## Plano

1. Definir state machine observe→question→hypothesize→plan→experiment→analyze→revise→publish→select_next, com pause/resume/stop/blocked e cada transição logada.
2. Registrar estados e provenance do run. A integração completa com hypothesis/plan/result do PG-19 ficou pendente; a state machine não valida estatística nem fabrica descobertas.
3. Agendar perguntas por informação/novidade/viabilidade/custo fornecidos, sem score probabilístico; deduplicar por ID e texto normalizado; limitar ciclos.
4. Implementar budget para ciclos, steps, frames, branches, wall-time amostrado em chamadas de consumo e bytes de journal; excedente interrompe run quando é observado e fica registrado se houver espaço para o evento.
5. Armazenar run card e JSONL hash-linked sob `.local/scientist/`; abrir run existente somente por `resume`, verificar cadeia antes de retomar. Relatório Markdown é artefato novo e não sobrescreve.
6. Integrar callback PG-17 sob budget pré-reservado; validar hash, run/snapshot lineage, provenance e frames iguais antes da análise.
7. Testar workflow sintético, dedupe, isolamento, hash/linhagem, pause/resume e budget; executar uma sessão real se worker, ROM e snapshot forem elegíveis.
8. Manter comparação scientist-vs-random e oracle cego BLOCKED enquanto não houver baseline e avaliador independente.

## Critérios

| ID | Critério | Evidência |
|---|---|---|
| LOOP-01 | state machine percorre o ciclo sem saltos e registra cada transição | teste sintético end-to-end |
| MEM-01 | journal append-only, cadeia íntegra e resume sem perda | testes de hash/load/resume |
| CUR-01 | scheduler determinístico, custo/novidade/viabilidade explícitos e dedupe | testes sem LLM |
| BUD-01 | budgets de ciclo/step/frame/branch/wall/disk interrompem e registram | testes de limite |
| ISO-01 | fonte/mode/simulation propagados; privileged/synthetic não viram gameplay real | testes adversariais |
| PUB-01 | relatório de pesquisa gera somente a partir de journal | teste de export privado |
| GAME-01 | investigação real observada, limitada, encerrada e comparada sob orçamento | PARTIAL: comparação fixed-UP/random/no-op executada em uma âncora; replicação independente e avaliação oracle faltam |

## Histórico

- 2026-12-12: escopo e plano registrados antes da implementação; PG-12/17/18/19 continuam parciais; nenhuma ROM/save/atlas/oracle consultada.
- 2026-12-12: state machine, persistência hash-linked, heurística caller-supplied, limites e export local implementados. 11 testes cobrem contratos por diretório temporário; nenhuma execução de jogo ou treinamento.
- 2026-12-12: status PARTIAL mantido: integração PG-19, avaliação cega, comparação com explorador random sob budget pareado e sessão FireRed real continuam BLOCKED por dependências/dados ausentes.
- 2026-12-13: teste de budget de wall-time tornou-se determinístico: a janela antes da chamada usa 30 s, e o teste avança `_active_started` em 31 s para simular a expiração após consumir frames/branches. Uma suíte completa anterior falhou porque um limite de 10 ms era menor que o overhead de operações locais; teste focado e suíte subsequente passaram. Nenhuma mudança de comportamento de runtime nem evidência de jogo.
- 2026-12-13: integração real executada em `run-pg20-live-cycle-20261213`: um snapshot real, três workers BranchManager isolados, A/B/no-op de 16 frames cada; ciclo journal até `complete`; hipótese não confirmada gerada a partir dos hashes. Sem oracle independente ou comparação com explorador random; GAME-01 PARTIAL.
- 2026-12-13: `scripts/pg20_live_investigation.py` foi ampliado para comparar braços fixed-UP, random direcional seeded e no-op sob budget pareado. Tentativa inicial (`run-pg20-policy-comparison-20261213`) teve colisão de ações; primeira caminhada real (`run-pg20-policy-walk-20261213`) terminou braços, mas o validador marcou o ciclo bloqueado ao exigir steps incorretos no no-op. Corrigido para aceitar o controle agregado (1 step/16 frames) e reservar 33 steps totais. Repetição `run-pg20-policy-walk-retry-20261213` completou 3 branches reais, 16 frames/arm, uma âncora, hash de manifest validado e journal completo. Resultado permanece inconclusivo: sem RNG/RTC controlados, réplicas independentes, avaliação cega ou label de outcome; `scientific_result=null`, GAME-01 PARTIAL.
## Reavaliação do gate e plano de execução — 2026-12-13

- **Estado pré-edição:** árvore limpa em `1e703332258f82fce738b4a9bc252eb58699842c`; PG-17 recém-concluída como PARTIAL e dispõe de BranchManager real, workers mGBA isolados, snapshot privado e A/B/no-op em uma âncora. ROM e saves originais não serão alterados.
- **Ambiente/referências:** Python 3.12.3, mGBA 0.10.5 (commit registrado em `docs/STATUS.md`), contrato VISION_ONLY e protocolo de fase conforme prompt PG-20. Inspecionados `scientist.py`, `mgba_worker.py`, `multiverse.py`, runner PG-17, run card, diário e benchmark. Nenhuma API externa ou serviço será consultado.
- **Diagnóstico atualizado:** existe executor real elegível, portanto a alegação anterior de ausência absoluta de worker está obsoleta. Scientist não invoca BranchManager; journal não autentica evidência/referências de artefato; comparação random pareada, post-run oracle independente e dados de avaliação ainda não existem.
- **Plano desta retomada:** (1) manter workflow local e budgets fail-closed; (2) implementar runner PG-20 VISION_ONLY que conecta ciclo/journal ao BranchManager, usa apenas hashes e metadados visuais observados para formular hipótese após experimento, e preserva artefatos privados; (3) limitar origem a snapshot real registrado, ações determinísticas e orçamento explícito; (4) adicionar testes de integração sintéticos marcados e teste de bloqueio de proveniência; (5) documentar como rodar uma execução real na UI do mGBA sem acesso a atlas/oracle; (6) executar se o ambiente local e a interface permitirem; (7) atualizar cobertura/status/report/catalog e só avançar fase após gate reportado.
- **Critérios mantidos:** execução FireRed real, pergunta/hipótese derivadas de evidência observada, trilha/budgets/cleanup; benchmark matched-budget scientist-vs-random e avaliação oracle independente pós-run. Não promover inferência de pixels a fato mecânico.
