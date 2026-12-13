# Pacote Python

O pacote implementa interfaces locais para emulação, visão, OCR, percepção espacial, batalha, atlas observado, ambientes, registry de treino, demonstrações, multiverso, memória científica e hipóteses causais. Consulte os respectivos módulos e `docs/STATUS.md` para saber quais contratos têm evidência real, sintética ou permanecem bloqueados. O diagnóstico/bootstrap PG-00 usa somente Python stdlib em `scripts/pg.py`.

PG-20 (`scientist.py`) implementa state machine, seleção determinística de perguntas com heurísticas explícitas, budget finito e journal JSONL hash-linked com retomada. É um orquestrador documental, sem controlador mGBA, modelo de política ou treinamento; execução real é bloqueada enquanto não houver executor PG-17 isolado. Veja `docs/scientist/PG-20-run-card.md`.

PG-21 (`campaign.py`) gera protocolo balanceado active/passive/random, separa tarefa agent-facing das perguntas privadas e valida manifests de resultados reais sem inferir verdade de mecânica. A campanha FireRed e seu oracle estão bloqueados por ausência de worker isolado e dados observados; consulte `docs/campaigns/PG-21-campaign-manifest.md`.

PG-22 (`battle_science.py`) planeja intervenções em opções visíveis com ID opaco, jornada sem rewind, captures de mensagens/turno/status e proporção visual de HP; proíbe campos privilegiados e sempre deixa efetividade/causalidade como null. Nenhuma batalha real foi executada.

PG-23 (`progression.py`) agenda objetivos com preconditions explícitas e budget finito, calcula observed coverage sem inventar denominador e compara snapshots sem mesclar referência. Não executa journey nem altera mapas observados.

PG-24 (`variants.py`) define manifests privados, compromisso de split e allowlist agent-facing. Fixture só de software fica `simulated=true`, `target=none`; não cria nem simula mundo FireRed modificado.

PG-25 (`world_model.py`) fits discrete one-step transition counts with persistence/nearest baselines and disjoint episode/variant holdout scoring. Predicted outputs never enter observed. No real transition dataset or FireRed metric exists.

PG-26 (`hybrid.py`) adds bounded hierarchical skill planning, replan after failure, strict GBA action validation, adapter-backed SkillExecutor requests with private frame evidence, and an optional loopback Ollama skill-ID prior. Model output cannot create facts/actions and OCR is untrusted data. One real START attempt was recorded; menu success and RL comparison remain unverified/blocked. See `docs/skills/PG-26-planner-card.md`.
