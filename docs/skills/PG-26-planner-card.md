# PG-26 planner card

- **Planner:** busca determinística bounded de skills (`python/pokegenesis/hybrid.py`). Menor custo primeiro; desempate determinístico por ordem priorizada e ID.
- **Input:** IDs opacos de fatos `observed`, goals, skills com preconditions/effects e sequências GBA de botão+frames. Campos não allowlisted são rejeitados.
- **Output:** skill IDs, ações planejadas e efeitos separados em `predicted`; nenhum output é evidência ou observação.
- **Fallback:** precondition unknown/ausente, plano inexistente, timeout ou prior inválido mantém `NO_LLM_PRIOR`/`no_plan`; não executa fallback em emulador.
- **Replan:** exclui a skill falha e recomeça das mesmas observações. Só um novo evento observado externo pode alterar facts.
- **Limites:** 8 skills de profundidade, 64 skills, 64 ações, 60.000 frames totais; ações individuais 1..60.000 frames. Botões opostos simultâneos são rejeitados.
- **Executor:** `SkillExecutor.execute()` valida o pedido, chama somente as capacidades de frame/input do adapter, limita frames, registra frames/hash e deixa facts `observed` intactos. Requests são únicos por instância do executor.
- **Proveniência atual:** skill de missão experimental, não promovida. A execução mGBA foi `simulated=false`; fixtures continuam `source=test_fixture`, `simulated=true`.
- **Resultado:** sequência START+neutral foi entregue; menu não foi observado nos frames capturados e a skill continua experimental. Consulte [relatório](../reports/PG-26-report.md) e [run report](PG-26-mission-run-report.md).
