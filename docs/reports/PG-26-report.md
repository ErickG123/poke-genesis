# Relatório PG-26 — Planejamento local e agentes híbridos

- **Status:** PARTIAL; software planner, prior Ollama local sintético e execução auditada por adapter validados. Uma sequência real foi enviada ao jogo, mas o menu objetivo não foi observado. Comparação RL BLOCKED.
- **SPEC/ADR:** [SPEC-0026](../specifications/SPEC-0026-planejamento-hibrido.md), [ADR-0025](../adr/ADR-0025-hybrid-planner-and-llm-prior.md).
- **Planner/prompt/mission:** [planner card](../skills/PG-26-planner-card.md), [prompt registry](../skills/PG-26-prompt-registry.md), [mission report](../skills/PG-26-mission-run-report.md).
- **Evidência privada:** `.local/runs/run-pg26-validation-20261212/validation-run.json`; tentativa real e revisão visual em `.local/runs/run-pg26-live-title-menu-retry1-20261212/`.

## Implementação

`python/pokegenesis/hybrid.py` implementa `AgentPolicy`, `Planner` e `SkillExecutor`. O planner faz busca hierárquica limitada sobre facts observados e skills fornecidas pelo chamador, prefere menor custo e desempata por prioridade opcional/ID. Preconditions ausentes ou explicitamente unknown bloqueiam a rota. Replan exclui a skill falha e preserva o snapshot observado. Efeitos usados para busca e retornados no plano são `predicted`, nunca persistidos como fatos.

Cada card possui allowlist rígida; valida bitmask GBA, duração de 1 a 60.000 frames, budgets, botões direcionais opostos, origem e proveniência. `SkillExecutor.prepare()` produz um pedido pendente. `SkillExecutor.execute()` valida o pedido e o despacha por adapter compatível, registra observação inicial, frames aceitos e capturas privadas, e não grava facts em `observed`.

O boundary Ollama aceita endpoint loopback apenas, schema JSON de skill IDs candidatas, allowlist de contexto, OCR limitado e marcado como dado não confiável, timeout e limite de tokens. O trace guarda modelo, versão/hash do prompt, contexto permitido, hash do OCR, resposta estruturada, decisão, chamadas de ferramenta vazias, latência/tokens e erros. Não pede nem registra chain-of-thought. Falha de runtime produz `NO_LLM_PRIOR`. A config de isolamento HYBRID do projeto continua default-deny e não foi alterada.

## Experimento local sintético

O Ollama local versão 0.34.2 já estava instalado, com `qwen2.5:3b` disponível (digest prefix `357c53fb659c`). API e licença foram conferidas em fontes oficiais e registradas no [prompt registry](../skills/PG-26-prompt-registry.md): Ollama chat API/MIT; pesos Qwen2.5-3B sob Qwen Research License Agreement, não redistribuídos. Uma inferência local com dois IDs fictícios e texto OCR de prompt injection retornou JSON conforme schema (`LLM_PRIOR_PRESENT`), 121 tokens de prompt, 24 tokens de saída e 8,51 s. O trace informa `tool_calls=[]`, `simulated=true`, `external_data_sent=false`; nenhum ROM, frame, save, atlas ou oracle entrou no prompt. O modelo selecionou `skill-green`; o planner sem prior escolheu `skill-blue`, e o prior mudou apenas o desempate sintético. Isso demonstra integração, não qualidade, robustez, sucesso ou benefício em FireRed.

## Validação e limitações

14 testes focados passaram; suíte workspace: 282 passaram, 2 skipped e 39 subtests. Ruff 0.16.0, `py_compile`, parse do schema JSON e `git diff --check` passaram. CLI de planner e prior e comparação sintética também foram exercitados. Comandos, versões, durações, exit codes e falhas estão em `.local/runs/run-pg26-validation-final-20261213/validation-run.json` e `development-attempts.md`. A tentativa real capturou precondição, enviou START por 15 frames e neutral por 2, e persistiu hashes; o menu não apareceu nos frames pós-ação. Uma tentativa adicional foi cancelada antes de qualquer input porque a interface de scripting não permitiu carregar o bridge. Tentativa inicial de fixture, erros de configuração de import, divergência temporal e OCR ruidoso permanecem documentados nos artefatos privados.

| Critério | Resultado |
|---|---|
| PLAN-01 | PASS para contrato local; sem task real |
| SAFE-01 | PASS para validação e execução allowlisted via adapter; frames privados registrados, sem escrita em `observed` |
| LLM-01 | PASS para inferência loopback sintética; nenhuma evidência de missão |
| PROV-01 | PASS de separação predicted/observed por contrato e testes |
| OCR injection / hallucination / timeout | PASS de contrato e fixture; não prova robustez em distribuição real |
| LLM vs planner simbólico | Comparação executada apenas em fixture e desempate; sem claim de desempenho |
| RL baseline | BLOCKED; não há política elegível e tarefa comum |
| MISSION-REAL | PARTIAL; ação real e evidência revisada existem, mas a transição do menu não foi observada e a skill não pode ser promovida |

Cobertura estruturada antes/depois não mudou: `observed=0/unknown` para mecânicas de gameplay. Capturas privadas de execução existem, mas não constituem transição bem-sucedida nem skill aceita. Nenhum save/menu item foi selecionado, e nenhum write da ROM/save foi solicitado.

Para fechar a fase: repetir a tarefa até observar independentemente a abertura do menu em evidência pós-ação; então manter a skill experimental até revisão e provenance elegível. Para COMPARE-RL, PG-15 precisa fornecer baseline elegível e a tarefa/budget devem ser comuns. A tentativa repetida de 2026-12-13 foi abortada antes de input porque o mGBA não permitiu carregar o bridge. Até os dois gates serem satisfeitos, PG-26 permanece PARTIAL.
