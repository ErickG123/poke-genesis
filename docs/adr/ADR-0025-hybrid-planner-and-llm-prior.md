# ADR-0025 — Planejamento simbólico com prior local opcional

- **Status:** Aceito para contrato local e integração pelo adapter; sucesso de missão/benchmark real bloqueados.
- **Data:** 2026-12-12.
- **Contexto:** PG-16/18/20/25 permanecem PARTIAL; não há skills de gameplay revisadas, world transitions nem política RL elegível. Ollama e modelos locais existem, mas não legitimam afirmações sobre FireRed.
- **Decisão:** O planner é determinístico, baseado em facts observados e skill cards fornecidos pelo chamador. Efeitos servem apenas à busca projetada e são rotulados `predicted`; não gravam no namespace observed. LLM local pode somente selecionar IDs entre candidatos simbólicos via JSON Schema. OCR é dado não confiável. Falha/timeout equivale a `NO_LLM_PRIOR`; nenhum comando é executado pelo modelo.
- **Executor:** `SkillExecutor.prepare` cria um pedido `pending_external_execution`; `execute` só o despacha por adapter com capacidade de avanço/captura e provenance simulada compatível, registrando frames e hashes. Efeitos continuam predicted até revisão visual; a implementação não atualiza o namespace observed.
- **Alternativas consideradas:** LLM gerando botões/skills foi rejeitada por risco de ação inventada. Misturar predição com observed foi rejeitada por proveniência. O modo HYBRID existente permanece default-deny enquanto a allowlist de produção estiver vazia.
- **Consequências:** Contratos testáveis localmente, execução allowlisted por adapter e fallback simbólico; a tentativa real registrada não mostrou o menu objetivo e não existe comparação com RL. A skill segue experimental, sem promoção a conhecimento aceito.
