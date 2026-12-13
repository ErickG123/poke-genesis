# SPEC-0013 — Percepção de batalhas e enciclopédia observada

- **Fase:** PG-13
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-12 `e432476`; `main` sincronizada após commit/push.
- **Dependências:** PG-10 PARTIAL e PG-11 PARTIAL. `ScreenState.BATTLE`/`MOVE_SELECTION`, OCR e EventEnvelope existem, mas não há template FireRed, OCR visual de batalha calibrado, anotação de criaturas nem captura de batalha disponível.

## Diagnóstico

O PG-10 pode classificar apenas estados com template humano validado, ausente para FireRed; a função OCR entrega texto/caixas por palavra, sem significado de batalha. PG-11 só mantém appearance sem espécie/NPC semânticos. Não foram lidas capturas, ROM, save, atlas ou oráculo. Não há sequências de batalha nem labels para benchmark; cobertura de gameplay observada continua zero/unknown.

Ambiente já disponível: Python 3.12.3, EventEnvelope versionado, `RGBFrame` RGB8 e `vision_events`; testes do repositório usam `unittest`. O escopo inicial não adiciona dependência nem baixa modelo/dados. Nenhuma inferência de estado interno ou HP exato do adversário será usada.

## Plano

1. Criar `BattleTrace` por run/episode em `VISION_ONLY`, com eventos por frame/ref e timestamp; separar transcrição literal, interpretação candidata, ação e resultado observado.
2. Registrar início/fim apenas quando a classificação visual observada e evidências estiverem presentes; ausência/ambiguidade continua unknown.
3. Manter observações versionadas para criatura, sprite/variante shiny, texto, golpe, PP, status, nível, barra de HP aproximada e resultado. Nome/type só entram como OCR/observação citada, nunca importados do atlas; species/forma e tipo mantêm status candidate até revisão.
4. Extrair fração visual de barra somente por segmentação parametrizada com amostras RGB de pixels preenchidos/vazios e refs de calibração. A saída é proporção aproximada + confiança/método; não produz HP absoluto nem HP exato de oponente. Sem calibração, retorna unknown.
5. Criar enciclopédia observada por namespace e variante, append-only com versões/revisões/evidence refs; não mistura com reference atlas, agent knowledge ou oracle.
6. Registrar mensagens em eventos separados sem assumir que um golpe/ação causou o texto seguinte. A associação causal exige reviewer e evidência independente; múltiplas mensagens continuam ordenadas por frame.
7. Avaliar eventos somente com labels pós-run em split test/validation, IDs de treino separados; métricas contêm unknown e classes ausentes explicitamente.
8. Testar contratos e segmentos artificiais/fixtures explicitamente sintéticos. Se capturas/labels reais continuarem ausentes, declarar GAME-01 BLOCKED e atualizar coverage/report sem apresentar fixtures como batalha.

## Critérios de aceite

| ID | Critério | Evidência |
|---|---|---|
| BAT-01 | início/fim e modalidade de batalha com unknown fail-closed | evento validado por frame/ref e testes ambiguity/unknown |
| ENT-01 | enciclopédia observada revisável, com histórico/proveniência, isolada do atlas de referência | schema, API, teste de isolamento/revisão |
| HP-01 | apenas proporção aproximada de barra com calibração explicitada; sem HP exato do adversário | segmento sintético + calibração ausente => unknown |
| EVT-01 | mensagens, golpes/status/PP/resultados em sequência e refs preservadas sem causalidade inferida | sequência artificial multi-frame e teste |
| EVA-01 | métricas pós-run por evento e split protegido | labels artificiais identificadas; leakage guard |
| GAME-01 | uma batalha real gera trace semântico revisado e erro medido | BLOCKED sem screenshot/trace/anotações FireRed |

## Limites e riscos

Sem glyphs/templates calibrados, as labels reais dependem de OCR/manual. Segmentação cromática pode falhar em animação, flash, HP azul/verde, fundo e transição; amostras de cor sem evidência são inválidas. A estimativa de barra não revela escala de HP/max HP e não permite reconstruir HP do adversário. Texto simultâneo pode se referir a evento anterior; nenhuma causa será inferida pelo simples ordenamento.

## Histórico

- 2026-12-12: diagnóstico PG-10/11; gates reais ausentes; implementação iniciada após PG-12 finalizada e enviada.
- 2026-12-12: contratos de trace/enciclopédia, estimador genérico de proporção, avaliador pós-run e testes sintéticos finalizados como PARTIAL; GAME-01 bloqueado.
- 2026-12-12: revalidação Python 3.12.3 no `.venv`: 7 testes PG-13 e suíte de 190 testes (1 skip) passaram; fase permanece PARTIAL por ausência de trace e labels reais de batalha.
- 2026-12-13: sem captura de batalha disponível, não houve execução de gameplay/metric. Revalidação: 7 testes PG-13 passaram; schemas JSON corretos parseados. Uma tentativa inicial usou glob incorreto e encontrou zero schemas; preservada, não contada. GAME-01 permanece BLOCKED; evidência privada `run-pg13-followup-retry1-20261213`.

## Execução e aceite

| Critério | Estado |
|---|---|
| BAT-01 | PARTIAL: início aceita somente template validado; ausência vira unknown. Nenhuma template FireRed nem encerramento real validado |
| ENT-01 | PASS de contrato sintético: histórico/revisão privada isolados do atlas; espécies e nomes reais não identificados |
| HP-01 | PARTIAL: proporção genérica com amostra sintética; sem calibração retorna unknown; sem validação cromática em jogo |
| EVT-01 | PARTIAL: OCR por linha/frame e eventos separados; sem identificação automática de múltiplas mensagens/animação nem relação causal |
| EVA-01 | PASS da função de métricas em labels artificiais pós-run; zero labels reais, holdout real inexistente |
| GAME-01 | BLOCKED: nenhuma batalha real, trace semântico, erro/cobertura ou revisão humana de FireRed |

Validação ocorreu em `run-pg13-validation-20261212`, apenas com objetos/pixels/labels sintéticos. Comandos, versões, exit codes, durações e logs estão no JSON privado do run. Não foi realizada leitura da ROM/save, consulta ao atlas/oráculo, treino ou avaliação de gameplay.
