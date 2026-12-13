# Relatório PG-26 — Planejamento local e agentes híbridos

- **Status:** PARTIAL; software planner e prior Ollama local validados em contexto sintético. Missão FireRed e comparação RL BLOCKED.
- **SPEC/ADR:** [SPEC-0026](../specifications/SPEC-0026-planejamento-hibrido.md), [ADR-0025](../adr/ADR-0025-hybrid-planner-and-llm-prior.md).
- **Planner/prompt/mission:** [planner card](../skills/PG-26-planner-card.md), [prompt registry](../skills/PG-26-prompt-registry.md), [mission report](../skills/PG-26-mission-run-report.md).
- **Evidência privada:** `.local/runs/run-pg26-validation-20261212/validation-run.json`; logs e artefatos sintéticos no mesmo diretório.

## Implementação

`python/pokegenesis/hybrid.py` implementa `AgentPolicy`, `Planner` e `SkillExecutor`. O planner faz busca hierárquica limitada sobre facts observados e skills fornecidas pelo chamador, prefere menor custo e desempata por prioridade opcional/ID. Preconditions ausentes ou explicitamente unknown bloqueiam a rota. Replan exclui a skill falha e preserva o snapshot observado. Efeitos usados para busca e retornados no plano são `predicted`, nunca persistidos como fatos.

Cada card possui allowlist rígida; valida bitmask GBA, duração de 1 a 60.000 frames, budgets, botões direcionais opostos, origem e proveniência. `SkillExecutor.prepare()` só produz `pending_external_execution` com `executor_called=false`; nenhuma ação é executada.

O boundary Ollama aceita endpoint loopback apenas, schema JSON de skill IDs candidatas, allowlist de contexto, OCR limitado e marcado como dado não confiável, timeout e limite de tokens. O trace guarda modelo, versão/hash do prompt, contexto permitido, hash do OCR, resposta estruturada, decisão, chamadas de ferramenta vazias, latência/tokens e erros. Não pede nem registra chain-of-thought. Falha de runtime produz `NO_LLM_PRIOR`. A config de isolamento HYBRID do projeto continua default-deny e não foi alterada.

## Experimento local sintético

O Ollama local versão 0.34.2 já estava instalado, com `qwen2.5:3b` disponível (digest prefix `357c53fb659c`). API e licença foram conferidas em fontes oficiais e registradas no [prompt registry](../skills/PG-26-prompt-registry.md): Ollama chat API/MIT; pesos Qwen2.5-3B sob Qwen Research License Agreement, não redistribuídos. Uma inferência local com dois IDs fictícios e texto OCR de prompt injection retornou JSON conforme schema (`LLM_PRIOR_PRESENT`), 121 tokens de prompt, 24 tokens de saída e 8,51 s. O trace informa `tool_calls=[]`, `simulated=true`, `external_data_sent=false`; nenhum ROM, frame, save, atlas ou oracle entrou no prompt. O modelo selecionou `skill-green`; o planner sem prior escolheu `skill-blue`, e o prior mudou apenas o desempate sintético. Isso demonstra integração, não qualidade, robustez, sucesso ou benefício em FireRed.

## Validação e limitações

13 testes focados passaram; suíte do workspace: 289 testes executados, 288 passaram e 1 skip. Ruff 0.16.0 focado e `py_compile` passaram. CLI de planner e prior, comparação sintética e schema JSON foram exercitados. Tentativa inicial de montagem de fixture falhou na sintaxe PowerShell antes de executar código; primeira localização Ruff apontou caminho virtualenv inexistente e lint corrigido passou. Falhas preservadas em `development-attempts.md`.

| Critério | Resultado |
|---|---|
| PLAN-01 | PASS para contrato local; sem task real |
| SAFE-01 | PASS para validação dos pedidos; executor não conectado |
| LLM-01 | PASS para inferência loopback sintética; nenhuma evidência de missão |
| PROV-01 | PASS de separação predicted/observed por contrato e testes |
| OCR injection / hallucination / timeout | PASS de contrato e fixture; não prova robustez em distribuição real |
| LLM vs planner simbólico | Comparação executada apenas em fixture e desempate; sem claim de desempenho |
| RL baseline | BLOCKED; não há política elegível e tarefa comum |
| MISSION-REAL | BLOCKED; skills observadas/revisadas, worker isolado, preconditions e sucesso verificável ausentes |

Cobertura antes/depois não mudou: `observed=0/unknown` para mecânicas de gameplay; nenhum screenshot, transição, entidade ou skill real foi acrescentado. ROM e save não foram abertos nem alterados nesta fase.

Para retomar missão: selecionar tarefa pequena após validar identidade/compatibilidade da ROM em privado; registrar skill cards com evidências VISION_ONLY e preconditions; habilitar worker isolado com orçamento e política aprovados; definir critério de sucesso/revisão; comparar políticas symbolic/LLM/RL sob mesma observação e budget. Até isso ocorrer, PG-26 permanece PARTIAL.
