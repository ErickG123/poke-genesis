# Relatório PG-12 — Atlas observado e navegação

- **SPEC:** [SPEC-0012](../specifications/SPEC-0012-atlas-observado.md)
- **ADR:** [ADR-0011](../adr/ADR-0011-atlas-observado-planner.md)
- **Status:** **PARTIAL**. Núcleo de atlas/planner validado com fixtures sintéticas; exploração e retorno real permanecem BLOCKED.
- **Data:** 2026-12-12.
- **Base da implementação:** `d6c5ff9` PG-11. **Base da revalidação:** `0297423` (revisão PG-11), branch `main` sincronizada antes da revalidação.
- **Run privado:** `run-pg12-validation-20261212`, `.local/runs/run-pg12-validation-20261212/validation-run.json`.

## Diagnóstico e escopo

PG-11 está PARTIAL e não oferece poses ou mapa FireRed validados. PG-06 PASS fornece isolamento por modo. Nenhuma ROM, save, atlas de referência ou oráculo foi consultado para validar o atlas. Na revisão de 2026-12-12, mGBA 0.10.5 já estava aberto no desktop com um script Lua antigo (`run-pg10-dialogue-20261212`) cujo erro visível informa que não conseguiu conectar; não havia host de bridge ativo associado. A ROM/save atualmente carregados não puderam ser identificados, portanto nenhuma ação ou captura dessa sessão foi usada como evidência PG-12. A cobertura observada começa em zero e segue sem denominador. A implementação é infraestrutura local para dados observados futuros, não prova de navegação.

## Implementação entregue

- `python/pokegenesis/observed_atlas.py`: atlas privado isolado por run/variant e limitado a `VISION_ONLY`; submapas, observações de célula com histórico/proveniência, pose incerta, landmarks sem rótulo privilegiado, edges de travessia direcionadas com evidências de frames dos dois extremos, warp com evidência de ida/volta, loop closure como proposta aguardando revisão independente, Dijkstra por edges observadas, frontier adjacente a unknown, detecção de falta de progresso e solicitação de recuperação manual.
- Snapshots incluem hash SHA-256, vínculo com snapshot pai e resumo de diff; exportação é caller-rooted, local e não sobrescreve arquivo existente. Métricas deixam denominador como unknown quando não informado.
- Schema versionado `observed-atlas.schema.json`, SPEC-0012, ADR-0011, dataset card e relatório de exploração documentam limites e proveniência.
- Planejador apenas recomenda rota; não controla o emulador. Uma edge prova apenas a direção do movimento observado. Similaridade visual não aceita loop closure nem demonstra que um tile desconhecido é caminhável.

## Validações executadas

Ambiente: Python 3.12.3, Ruff 0.16.0, Windows. Os comandos, exit codes, duração de parede e logs por comando estão em `validation-run.json` e arquivos vizinhos.

| Validação | Resultado |
|---|---|
| `python -m unittest tests.test_pg12_observed_atlas -v` | exit 0; 7 testes passaram |
| `python -m unittest discover -s tests -v` com `PYTHONPATH=scripts;python` | exit 0; 134 passaram, 1 skip |
| `ruff check python/pokegenesis/observed_atlas.py tests/test_pg12_observed_atlas.py` | exit 0 |
| `ruff check python tests` | exit 1; 29 achados em arquivos preexistentes fora dos dois arquivos da fase |
| `python -m compileall -q python tests` | exit 0 |
| Parse do schema JSON | exit 0; valida sintaxe JSON, não executa um validador JSON Schema |
| `git diff --check` | exit 0 |

Revalidação em 2026-12-12: `.venv\Scripts\python.exe` 3.12.3, Ruff 0.16.0; 7 testes PG-12 passaram; suíte workspace passou com 190 testes e 1 skip. Ruff focalizado e `compileall` passaram. Comandos, exit codes, durações e logs em `.local/runs/run-pg12-revalidation-20261212/validation-run.json`. Uma execução comparativa com Python global descobriu 184 testes/2 skips; não é o ambiente de validação de referência e foi preservada nos logs privados.

Falhas preservadas: `unittest discover` sem `-s tests` termina com exit 5 e zero testes; descoberta em `tests` sem incluir `scripts` no `PYTHONPATH` falha ao importar `pg` (`test_pg`). O comando configurado posteriormente passa. O lint amplo reporta 29 avisos/erros legados; o escopo alterado passa lint focado.

## Critérios e cobertura

| Critério | Estado |
|---|---|
| MAP-01, MAP-02 | PASS em contratos e testes sintéticos; persistência privada/snapshot exercitada |
| LOOP-01 | PASS em contrato sintético; propostas não são autoaceitas e revisão usa refs distintas |
| NAV-01 | PASS em grafo sintético; sentido reverso só existe após evidência de retorno explícita |
| NAV-02 | PASS no detector sintético; emite `manual_required`, sem controle automático |
| WARP-01 | PASS em teste sintético com ida/volta separadas |
| EVD-01 | PASS em envelopes de eventos validados nos testes |
| GAME-01 | BLOCKED; nenhuma sessão de jogo, mapa de Pallet Town ou caminho de retorno foi observado |

Antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`; sem denominador para cobertura. Todos os resultados desta fase são validações de software com fixture sintética. Nenhuma métrica de gameplay ou treinamento foi executada.

## Limitações e retomada

Pose, grid e appearance dependem dos componentes ainda parciais do PG-11. A implementação não detecta colisões/semântica, não resolve camera contra movimento do personagem e não controla o frontend. Uma falha/stuck só solicita recuperação manual. Os testes não validam schema com um engine externo, exploração, transições reais, save/restore ou retorno.

Para fechar GAME-01: executar sessão manual privada com frames sequenciais em Pallet Town e áreas acessíveis; anotar pose/células/travessias com refs independentes; observar retorno em direção oposta; registrar obstáculos e warps ida/volta; manter modo VISION_ONLY sem consulta privilegiada; e comparar a cobertura com referência somente após fechar a execução. A ROM e o save permanecem intactos.

## Nota de rastreabilidade

Correção editorial do relatório PG-11: a frase “validações finais previstas” foi atualizada para refletir a suíte e os comandos já executados e registrados naquele run; nenhuma evidência de jogo foi acrescentada retroativamente.

## Revalidação após diagnóstico PG-11 — 2026-12-13

O diagnóstico PG-11 executou dois frames privados da tela de título e confirmou `grid=unknown/ambiguous_grid_alignment`, `translation dx=0,dy=0 candidate`; não há sequência de área jogável, pose, célula ou edge observada. Esses frames não fornecem entrada válida para reconstruir atlas ou testar exploração/retorno, então nenhum run de jogo foi iniciado e `GAME-01` continua BLOCKED. Nenhuma informação do atlas de referência/oráculo foi consultada nesta retomada.

Revalidação de software no Python 3.12.3, registrada em `.local/runs/run-pg12-followup-20261213/validation.json`: `python -m unittest tests.test_pg12_observed_atlas -v` exit 0, 7 testes (0,139 s); `python scripts/pg.py test` exit 0, 336 testes e 2 skips (17,607 s). Os logs privados preservam saída completa. Trata-se de validação de código/contrato, sem exploração FireRed, mapa, retorno, cobertura ou treino. Status continua PARTIAL.
