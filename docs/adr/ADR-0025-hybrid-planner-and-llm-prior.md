# ADR-0025 — Planejamento simbólico com prior local opcional

- **Status:** Aceito para contrato local; integração/execução no jogo bloqueada.
- **Data:** 2026-12-12.
- **Contexto:** PG-16/18/20/25 permanecem PARTIAL; não há skills de gameplay revisadas, world transitions, executor isolado ou missão reproduzível. Ollama e modelos locais existem, mas não legitimam afirmações sobre FireRed.
- **Decisão:** O planner é determinístico, baseado em facts observados e skill cards fornecidos pelo chamador. Efeitos servem apenas à busca projetada e são rotulados `predicted`; não gravam no namespace observed. LLM local pode somente selecionar IDs entre candidatos simbólicos via JSON Schema. OCR é dado não confiável. Falha/timeout equivale a `NO_LLM_PRIOR`; nenhum comando é executado pelo modelo.
- **Executor:** `SkillExecutor.prepare` cria um pedido com estado `pending_external_execution`. Não existe chamada ao emulador nesta fase. Um executor futuro deverá usar o boundary/isolamento vigente e devolver evidência observada revisável.
- **Alternativas consideradas:** LLM gerando botões/skills foi rejeitada por risco de ação inventada. Misturar predição com observed foi rejeitada por proveniência. O modo HYBRID existente permanece default-deny enquanto a allowlist de produção estiver vazia.
- **Consequências:** Contratos testáveis localmente e fallback simbólico; não há prova de sucesso em tarefa de jogo nem comparação com RL. É necessária revisão das skills e worker isolado para habilitar missão real.
