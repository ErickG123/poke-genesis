# Relatório PG-20 — Agente cientista autônomo

- **Status:** PARTIAL. A state machine, scheduler heurístico determinístico, journal privado hash-linked, pausa/retomada, budget e export foram implementados. Ciclo real e aceites de gameplay permanecem BLOCKED.
- **SPEC/ADR:** [SPEC-0020](../specifications/SPEC-0020-agente-cientista.md), [ADR-0019](../adr/ADR-0019-journal-append-only-scientist.md).
- **Run card, diário, benchmark:** [run card](../scientist/PG-20-run-card.md), [diário](../scientist/PG-20-scientist-diary.md), [benchmark inicial](../scientist/PG-20-initial-benchmark.md).
- **Execução privada de validação:** `.local/runs/run-pg20-validation-20261212/validation-run.json` (não versionada).

## Diagnóstico e decisões

As dependências PG-12/17/18/19 estão PARTIAL. A evidência real anterior é de tela título; não há eventos VISION_ONLY de gameplay action/outcome ou worker PG-17 que comprove isolamento de runtime/save. Por isso não foi aberta ROM/sessão, enviada entrada, consultado atlas/oracle, iniciado treinamento ou reivindicada descoberta. O commit e os testes sintéticos anteriores são referências de software, não resultados do jogo.

O novo `python/pokegenesis/scientist.py` mantém a ordem observe→question→hypothesize→plan→experiment→analyze→revise→publish→select_next e registra transições. O scheduler usa apenas heurísticas informadas pelo chamador; deduplica perguntas escolhidas e não converte valores em probabilidades. O run card limita cycles/steps/frames/branches/active wall seconds/journal bytes. O consumo é verificado nos pontos de chamada; a implementação não intercepta um worker externo. O journal JSONL contém timestamp UTC, IDs sequenciais, modo, marca synthetic, payload, previous hash e event hash. Resume revalida a cadeia e recusa divergências. Reports e run IDs não sobrescrevem arquivos existentes. Referências visuais são strings fornecidas pelo chamador e não são verificadas contra artefatos revisados.

O módulo bloqueia execução real sem integração end-to-end com BranchManager PG-17: o worker e BranchManager já passaram uma comparação live A/B/no-op de uma âncora, mas o scientist não orquestra esse ciclo. O módulo não implementa policy, adapter supervisor PG-17, integração semântica PG-19, análise estatística, avaliação cega por oracle, comparação random sob budget pareado, notebook científico ou enciclopédia. O estado `experiment` é apenas parte do fluxo auditável e não significa experimento executado.

## Validação

Os testes usam diretórios temporários e fixtures explicitamente sintéticas. A primeira rodada focada encontrou uma asserção incorreta sobre hash de publicação (o arquivo representa o journal até a entrada de publicação); foi corrigida. Uma primeira rodada Ruff apontou import order, anotações e ordenação desnecessária; foram corrigidos. Validação final: 14 testes focados aprovados e suíte workspace 220 testes com 1 skip. Ruff, compileall, parse dos dois schemas JSON e CLI create/status sintético terminaram com exit code 0. Ambiente Python 3.12.3 e Ruff 0.16.0; comandos, versões, durações e saídas estão no manifesto privado acima.

Foram adicionados schemas JSON de run card e journal event. O parse JSON do schema é verificação de sintaxe, não validação de metaschema JSON Schema. Nenhuma métrica de jogo, benchmark ou treinamento foi produzida.

## Critérios

| Critério | Resultado |
|---|---|
| LOOP-01 | PASS para ordem de transição e estados registrados em teste local synthetic; integração de fases PG-19 ainda ausente |
| MEM-01 | PASS para append/hash/tamper detect/resume em fixtures locais; hash não é autoria externa |
| CUR-01 | PASS para ordenação de heurísticas caller-supplied e dedupe; não é política treinada nem informação calibrada |
| BUD-01 | PARTIAL: limits aplicados no consumo solicitado e tamanho de journal antes de append; não há worker sob supervisão nem interrupt wall-clock assíncrono |
| ISO-01 | PASS para VISION_ONLY explícito e marcação synthetic/test_fixture nos contratos do módulo; não substitui auditoria de worker |
| PUB-01 | PASS para export privado, criado uma vez, referenciando journal local |
| GAME-01 | BLOCKED: integração scientist↔worker PG-17, ações/outcomes elegíveis, avaliação cega separada e partida real curta ausentes |
| Benchmark equal-budget scientist vs random | BLOCKED: nenhuma execução de jogo nem oracle post-run disponível |

## Cobertura, limitações e retomada

Antes/depois: `observed` permanece 0/unknown; `agent_knowledge` não recebeu nós; `oracle_eval` permanece 0/unknown. Nenhum dataset/modelo foi criado. A ROM `firered.gba` e save foram preservados e não tocados.

Para completar o restante da fase: (1) integrar worker/BranchManager PG-17 ao ciclo do scientist, com runtime/save isolados por branch e health/cleanup; (2) coletar e revisar observações visuais independentes de ações e outcomes; (3) ligar hipóteses e planos PG-19 ao ciclo, mantendo preregistro íntegro; (4) separar um avaliador oracle pós-run do armazenamento visível ao agente; (5) rodar sessão real curta e comparação cientista/random com igual orçamento de frames e branches; (6) auditar diário, erros, hashes, limites e resultados inconclusivos. Até isso ocorrer, PG-20 permanece PARTIAL.

## Estabilidade do teste de wall-time — 2026-12-13

Na suíte workspace de 290 testes, `test_frame_branch_and_elapsed_wall_budgets_are_enforced` falhou uma vez antes de verificar o caso pretendido: o teste criava um run com budget wall de 10 ms e fazia operações de persistência em disco antes do primeiro consumo, que podia já exceder esse limite. O teste foi corrigido para usar 30 s no caminho permitido e simular a expiração movendo `_active_started` em 31 s antes da asserção de budget. O teste focado passou e a suíte completa repetida passou com 290 testes e 2 skips. Evidências privadas da falha e da repetição estão em `.local/runs/run-pg26-dialogue-mode-validation-20261213/` e `.local/runs/run-pg26-dialogue-mode-validation-retry1-20261213/`. A correção altera somente o determinismo do teste; PG-20 continua PARTIAL e GAME-01 BLOCKED.
