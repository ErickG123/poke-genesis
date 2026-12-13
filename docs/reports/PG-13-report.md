# Relatório PG-13 — Percepção de batalhas e enciclopédia observada

- **SPEC:** [SPEC-0013](../specifications/SPEC-0013-batalhas-observadas.md)
- **ADR:** [ADR-0012](../adr/ADR-0012-batalha-observada-evidence-first.md)
- **Status:** **PARTIAL**. Contratos e primitivas de software estão implementados; trace e métricas de batalha FireRed continuam BLOCKED.
- **Data:** 2026-12-12.
- **Base:** `e432476` PG-12, branch `main` sincronizada.
- **Run privado:** `run-pg13-validation-20261212`, `.local/runs/run-pg13-validation-20261212/validation-run.json`.
- **Modo/dados:** validação de software `VISION_ONLY`, variante sintética `variant-synthetic-pg13-tests`, sem ROM/save/emulador/modelo e sem seed de gameplay; hash de árvore de trabalho `59ff20e4c9b932e02f3f5e3e0f19c63a66f151221d8575e85eb30ffa07534495`.

## Diagnóstico

PG-10 fornece OCR Tesseract por palavra e estados como battle/move selection, mas nenhuma template FireRed foi calibrada. PG-11 não fornece identificação semântica de sprite. Não há capturas ou anotação de batalha disponíveis; nenhuma verdade privilegiada foi consultada. A ROM local permanece unknown/unmatched e não foi aberta nesta fase.

## Implementação entregue

- `python/pokegenesis/battle.py`: `BattleTrace` ordenado por frame/evento; start visual só com template revisado e desconhecido explicitamente rastreado; OCR agrupado por linha com texto, bbox, idioma e confiança de palavra; status de observação e refs; fim/resultado requer registro observado explícito.
- `ObservedEncyclopedia`: observações append-only para creature, move, item, status_effect e interaction; texto literal fica como candidate, identidade só é revisada com evidência independente. Export privado local com nome content-addressed e recusa de overwrite.
- Estimador genérico de barra exige amostra de cor cheia/vazia e refs de calibração; estados ambíguos/non-contiguous retornam unknown. Salva apenas razão visual aproximada. Campo `hp_exact` permanece null; não há conversão de proporção a HP do oponente.
- Avaliador pós-run retorna suporte, precision/recall/F1 macro/micro e contagem unknown somente com labels humanas, split validation/test e IDs de treino disjuntos.
- Schemas `battle-trace`/`observed-encyclopedia`; documentação de trace, enciclopédia, dataset e limitações.

## Validação

Ambiente: Windows 11, Python 3.12.3, Ruff 0.16.0.

| Comando | Resultado |
|---|---|
| `.venv\Scripts\python.exe -m unittest tests.test_pg13_battle -v` | exit 0; 7 testes sintéticos passaram |
| suíte: `python -m unittest discover -s tests -v` com `PYTHONPATH=scripts;python` | exit 0; 141 passaram, 1 skip |
| Ruff focado em módulo e testes PG-13 | exit 0 |
| `python -m compileall -q python tests` | exit 0 |
| Parse dos schemas JSON | exit 0; não foi executado engine externo de JSON Schema |
| `git diff --check` | exit 0 |

Durações de parede e logs por comando do run original estão junto do JSON privado; todos os fixtures e labels são sintéticos com `simulated=true`, sem resultado de batalha real. Revalidação em 2026-12-12, com `.venv` Python 3.12.3 e Ruff 0.16.0: 7 testes PG-13 passaram; suíte workspace 190 testes, 1 skip; Ruff focado e `compileall` passaram. Logs, durações e exit codes em `.local/runs/run-pg13-revalidation-20261212/validation-run.json`.

## Critérios e cobertura

| Critério | Estado |
|---|---|
| BAT-01 | PARTIAL: estado visual ambíguo é unknown e início exige template validada; não há template FireRed nem batalha observada |
| ENT-01 | PASS de contratos sintéticos; revisão independente e namespace isolado |
| HP-01 | PARTIAL: proporção genérica com fixture; calibração/robustez FireRed ausentes |
| EVT-01 | PARTIAL: palavras preservadas por linha/frame, sem identificar automaticamente causalidade, sequência de animação ou efeito |
| EVA-01 | PASS de métrica sobre labels artificiais explicitamente no split; zero avaliação humana de jogo |
| GAME-01 | BLOCKED: sem batalha real, trace revisado, cobertura, erro ou avaliação variada |

Antes/depois da cobertura de jogo: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`; denominador de batalha permanece unknown. Nenhum nome de espécie/golpe/status/resultado foi incorporado ao conhecimento observado. Nenhum treinamento ocorreu.

## Limitações e retomada

Não há identificação automática wild/trainer, species/forma/shiny, level, PP, estado de turno, fuga/captura/derrota ou menus party/bag/summary/evolution. O método não lida semanticamente com mensagens parciais, texto animado, critical/miss ou atribuição entre ações/mensagens. O estimador RGB não possui modelo de UI do jogo. Funcionalidades não implementadas não foram simuladas.

Para desbloquear GAME-01: gravar sessão privada com batalhas diversas e frame/action IDs; validar template de batalha; anotar início/fim, textos e resultados por dois revisores; medir OCR/eventos em split agrupado por batalha; calibrar barra usando refs visuais e incluir unknown/erros; verificar semântica das sequências sem memória/oráculo no run; comparar com labels somente após fechar a captura. Preservar todos os pixels/ROM/saves somente em `.local/`.

## Revalidação de software — 2026-12-13

Não foi encontrada uma captura de batalha para avaliar. A janela mGBA observada estava numa página de tutorial/dialogue; comandos visuais de tecla não produziram transição verificável, e nenhum trace/métrica foi criado. Status e cobertura de jogo não mudam.

No Python 3.12.3, `python -m unittest tests.test_pg13_battle -v` passou 7/7 (0,277 s) e as duas fontes JSON em `packages/contracts/schemas/v1/{battle-trace,observed-encyclopedia}.schema.json` foram parseadas com exit 0 (0,081 s); parse valida JSON, não schema externo. O run correto está em `.local/runs/run-pg13-followup-retry1-20261213/validation.json`. Uma tentativa anterior usou um caminho/glob de schemas inexistente, encontrou zero arquivos e ainda saiu 0; foi preservada em `.local/runs/run-pg13-followup-20261213/` e não foi contada como validação de schema. A suíte workspace passou 336 testes/2 skips durante a revalidação PG-12 imediatamente anterior, sem mudança de código desde então; os logs estão em `.local/runs/run-pg12-followup-20261213/`. PG-13 continua PARTIAL; GAME-01 permanece BLOCKED.
