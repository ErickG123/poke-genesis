# Relatório PG-26 — Planejamento local e agentes híbridos

- **Status:** PARTIAL; software planner, prior Ollama local sintético e execução auditada por adapter validados. Duas páginas de tutorial e uma página de diálogo avançaram em missões A isoladas; START não abriu o menu. O executor não alterou `observed`. Comparação RL BLOCKED.
- **SPEC/ADR:** [SPEC-0026](../specifications/SPEC-0026-planejamento-hibrido.md), [ADR-0025](../adr/ADR-0025-hybrid-planner-and-llm-prior.md).
- **Planner/prompt/mission:** [planner card](../skills/PG-26-planner-card.md), [prompt registry](../skills/PG-26-prompt-registry.md), [mission report](../skills/PG-26-mission-run-report.md).
- **Evidência privada:** `.local/runs/run-pg26-validation-20261212/validation-run.json`; evidência START anterior em `.local/runs/run-pg26-live-title-menu-retry1-20261212/`; revisão visual mais recente em `.local/runs/run-pg26-live-title-menu-retry6-20261213/mission-report-reconciled.json`.

## Implementação

`python/pokegenesis/hybrid.py` implementa `AgentPolicy`, `Planner` e `SkillExecutor`. O planner faz busca hierárquica limitada sobre facts observados e skills fornecidas pelo chamador, prefere menor custo e desempata por prioridade opcional/ID. Preconditions ausentes ou explicitamente unknown bloqueiam a rota. Replan exclui a skill falha e preserva o snapshot observado. Efeitos usados para busca e retornados no plano são `predicted`, nunca persistidos como fatos.

Cada card possui allowlist rígida; valida bitmask GBA, duração de 1 a 60.000 frames, budgets, botões direcionais opostos, origem e proveniência. `SkillExecutor.prepare()` produz um pedido pendente. `SkillExecutor.execute()` valida o pedido e o despacha por adapter compatível, registra observação inicial, frames aceitos e capturas privadas, e não grava facts em `observed`.

O boundary Ollama aceita endpoint loopback apenas, schema JSON de skill IDs candidatas, allowlist de contexto, OCR limitado e marcado como dado não confiável, timeout e limite de tokens. O trace guarda modelo, versão/hash do prompt, contexto permitido, hash do OCR, resposta estruturada, decisão, chamadas de ferramenta vazias, latência/tokens e erros. Não pede nem registra chain-of-thought. Falha de runtime produz `NO_LLM_PRIOR`. A config de isolamento HYBRID do projeto continua default-deny e não foi alterada.

## Experimento local sintético

O Ollama local versão 0.34.2 já estava instalado, com `qwen2.5:3b` disponível (digest prefix `357c53fb659c`). API e licença foram conferidas em fontes oficiais e registradas no [prompt registry](../skills/PG-26-prompt-registry.md): Ollama chat API/MIT; pesos Qwen2.5-3B sob Qwen Research License Agreement, não redistribuídos. Uma inferência local com dois IDs fictícios e texto OCR de prompt injection retornou JSON conforme schema (`LLM_PRIOR_PRESENT`), 121 tokens de prompt, 24 tokens de saída e 8,51 s. O trace informa `tool_calls=[]`, `simulated=true`, `external_data_sent=false`; nenhum ROM, frame, save, atlas ou oracle entrou no prompt. O modelo selecionou `skill-green`; o planner sem prior escolheu `skill-blue`, e o prior mudou apenas o desempate sintético. Isso demonstra integração, não qualidade, robustez, sucesso ou benefício em FireRed.

## Validação e limitações

14 testes focados passaram; suíte workspace do commit anterior: 282 passaram, 2 skipped e 39 subtests. Na validação deste follow-up: 14 testes focados e 6 subtests passaram; Ruff e `py_compile` passaram. Um pytest inicial sem `PYTHONPATH=python` falhou na coleta; a repetição com o path correto passou. Comandos, versões, durações, exit codes e falhas deste follow-up estão registrados no run manifest privado. CLI de planner/prior e comparação sintética também foram exercitados. A tentativa real mais recente revisada capturou título, enviou START por 15 frames e neutral por 60; o menu não apareceu. O runner agora suporta preflight hash-gated para título e páginas de tutorial; duas tentativas de START por 1 frame foram abortadas sem input porque a captura mostrava telas de tutorial, fora da precondition. A avaliação anterior de que a interface de scripting não permitia carregar scripts foi corrigida: o seletor carregou o path absoluto conferido do run. Tentativa inicial de fixture, erros de configuração de import, divergência temporal e OCR ruidoso permanecem documentados nos artefatos privados.

| Critério | Resultado |
|---|---|
| PLAN-01 | PASS para contrato local; sem task real |
| SAFE-01 | PASS para validação e execução allowlisted via adapter; frames privados registrados, sem escrita em `observed` |
| LLM-01 | PASS para inferência loopback sintética; nenhuma evidência de missão |
| PROV-01 | PASS de separação predicted/observed por contrato e testes |
| OCR injection / hallucination / timeout | PASS de contrato e fixture; não prova robustez em distribuição real |
| LLM vs planner simbólico | Comparação executada apenas em fixture e desempate; sem claim de desempenho |
| RL baseline | BLOCKED; não há política elegível e tarefa comum |
| MISSION-REAL | PASS para uma missão pequena: A (1 frame) + 60 neutral avançou uma página tutorial, com captura pós-ação revisada; a missão de abrir o menu do título continua não verificada |

Cobertura estruturada antes/depois não mudou: `observed=0/unknown` para mecânicas de gameplay. A sequência START do título não abriu menu nas capturas. Uma missão separada avançou a página CONTROLE para uma página explicativa de A/B após A (1 frame) + 60 neutral; evidência privada reconciliada em `.local/runs/run-pg26-live-title-menu-tutorial-final-20261213/`. Essa prova é limitada à navegação tutorial e não foi gravada em `observed`. Nenhum save/menu item foi selecionado, e nenhum write da ROM/save foi solicitado.

## Retomada de sessão real — 2026-12-13

Runs privados novos, todos `VISION_ONLY`, `simulated=false`, no mGBA Lua TCP loopback 0.10.5 e sem escrita em `observed`:

| Run | Ação e resultado revisto |
|---|---|
| `run-pg26-live-title-menu-tutorial-next-followup-20261213-b` | Falha de procedimento: o runner leu `execute.request` durante a gravação e recebeu JSON vazio. O relatório registra `JSONDecodeError`; nenhum STEP foi executado. A autorização seguinte foi gravada em arquivo temporário e movida atomicamente. |
| `run-pg26-live-title-menu-tutorial-next-followup-20261213-c` | Preflight hash `bcc21bf8…`; A ×1 + neutral ×60 foi entregue. A página final de START/SELECT/L/R difere visualmente da página de controles A/B. Uma página tutorial avançou. Resultado privado revisado em `mission-report-reconciled.json`. |
| `run-pg26-live-title-menu-tutorial-menu-followup-20261213-d` | Cue START-abre-menu estava visível; START ×1 + neutral ×60 foi entregue. A captura final manteve o mesmo hash da preflight e o menu não apareceu. Nenhum item foi selecionado. |
| `run-pg26-live-title-menu-tutorial-next-followup-20261213-e` | A ×1 + neutral ×60 foi entregue; a captura final estava preta/transicional. O menu não foi observado. A caixa de diálogo introdutória apareceu em uma captura neutra separada registrada abaixo; isso não comprova que o menu abriu. |
| `run-pg26-live-title-menu-auth-e2e-20261213` | Tentativa inicial de integração expirou antes do handshake Lua. O bridge contém somente prepared/closed; sem preflight/execução. A janela de seleção abriu na pasta antiga e não foi possível ativá-la pelo CUA; nenhum Lua foi carregado. |
| `run-pg26-live-title-menu-dialogue-auth-e2e-20261213` | Integração concluída. O caminho completo de `backend/mgba_bridge.lua` foi conferido e aberto no mGBA; handshake `AGB-BPRE` e preflight real ocorreram. Autorização atômica com evidence-ref correto; A ×1 foi aceito em `[211378, 211379]`, neutro ×60 em `[211382, 211442]`. A revisão visual confirma a próxima página de diálogo. |

Em `run-pg10-dialogue-neutral-capture-20261213`, uma captura RGB8 real (`frame_index=143575`, SHA-256 `e44a79da14b0fbc3f14f0887c2ca4c0c5a740a77aa16259c11c86db7b22e52b2`) mostrou a caixa introdutória em português. Tesseract 5.5.3.20260724 foi executado localmente em dois frames com idioma `por`, PSM 6 e upscale 3; ambos os comandos saíram 0. O OCR recuperou a maior parte do texto, mas errou palavras/acentos (“Fala com os pessoas”, “voc�”) e incluiu pontuação espúria. Confiança por caractere continua null. Não foi calculado CER/WER porque falta transcrição independente; esse output não é ground truth nem métrica de acurácia.

A ROM raiz manteve o SHA-256 registrado `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`. Na verificação final, `firered.sav` tinha timestamp de última gravação em 2026-12-12 15:30 UTC; nenhuma ação de menu/save foi feita durante estes runs. Não foi feita comparação pré/pós do hash do save nesta retomada.

O novo material não fecha `COMPARE-RL`, não cria política treinada, tarefa/reward avaliada ou skill generalizada. PG-26 continua PARTIAL. A conclusão requer comparação com política RL elegível e orçamento comum, além dos gates científicos das dependências.

## Autorização atômica do runner — 2026-12-13

A falha de procedimento do run `...tutorial-next-followup-20261213-b` demonstrou que o executor lia `execute.request` uma única vez e podia observar JSON ainda em gravação. `python/pokegenesis/mission_authorization.py` agora valida schema versionado, decision permitida, evidence-ref de preflight, timestamp com fuso e ausência de campos extras. `scripts/pg26_authorize.py` publica o arquivo completo com hard link atômico no mesmo diretório; não substitui autorização existente. O runner imprime o comando exato para a decisão/captura correntes e rejeita schema, hash ou timestamp inválidos antes de chamar o executor. A integração real posterior, `run-pg26-live-title-menu-dialogue-auth-e2e-20261213`, comprovou caminho completo de arquivo, handshake, preflight, publicação one-shot e ação mGBA aceita; a revisão mostra a página seguinte do diálogo.

Validação privada `.local/runs/run-pg26-dialogue-mode-validation-retry1-20261213/validation.json`: 6 testes de autorização e 14 existentes de PG-26 (20 total; exit 0); suíte workspace 290 testes/2 skips (exit 0; 7,398 ms de parede); Ruff 0.16.0, `py_compile`, e `--help` do helper/runner também exit 0. A chamada inicial direta de `unittest` sem `PYTHONPATH=python` falhou com `ModuleNotFoundError`; o rerun com `PYTHONPATH=python` passou. As falhas de lint anteriores foram mantidas em runs privados anteriores e depois corrigidas. O teste integrado mGBA real completou a transição de diálogo usando o helper. Essa evidência não fecha `COMPARE-RL` nem PG-26.

## Resultado visual do fluxo atômico em mGBA

O raw report permanece imutável em `.local/runs/run-pg26-live-title-menu-dialogue-auth-e2e-20261213/mission-report.json`. A revisão e reconciliação append-only em `mission-visual-review.json` e `mission-report-reconciled.json` associam a preflight (`pixels_sha256=9ab3b60b4c109580697620a426bb0bf9a9d5818d3a4def4ed17518db039e4b71`) à captura final (`ca984dded98f6ecd69b3d66d17af3308e1753c55c83472661965fcec6d820b12`). A imagem `before.png` confirma que a tela permaneceu no diálogo de origem até a ação; `action-01.png` exibe texto seguinte. `execute.request` contém schema `pg26-execution-authorization-v1`, decisão `dialogue_continue_arrow_confirmed` e o evidence-ref da preflight. Run `VISION_ONLY`, `simulated=false`, sem escrita em `observed`, sem seleção de menu/save ou envio externo. A anotação é visual do agente, não label humana nem avaliação OCR.

## Validação após reconciliação documental

No run privado `.local/runs/run-pg-document-reconciliation-validation-20261213/validation.json`, `python -m unittest tests.test_pg10_ocr_menus -v` terminou exit 0 (7 testes; 182 ms) e `python scripts/pg.py test` terminou exit 0 (284 testes, 2 skips; 13,097 ms), em Python 3.12.3. Os logs completos foram preservados no mesmo diretório. Essa suíte cobre contratos de software; não é evidência de execução da política RL nem fecha `COMPARE-RL`.
