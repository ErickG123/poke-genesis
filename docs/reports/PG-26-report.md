# Relatório PG-26 — Planejamento local e agentes híbridos

- **Status:** PARTIAL; software planner, prior Ollama local sintético e execução auditada por adapter validados. START real foi enviado com precondition visual revisada, mas as capturas permaneceram no título. O executor não observou o menu nem alterou `observed`. Comparação RL BLOCKED.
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

Para fechar a fase, PG-15 precisa fornecer uma policy RL elegível e uma tarefa/budget comuns para a comparação requerida. A pequena missão real de tutorial já passou; o experimento opcional de abrir o menu do título permanece inconclusivo. As tentativas de START de 1 frame foram canceladas no preflight sem input ao capturar páginas tutorial. Até COMPARE-RL ser satisfeito, PG-26 permanece PARTIAL.
