# ADR-0026 — Lineage explícito e transferência de conhecimento entre gerações

- **Status:** Aceita para a implementação PG-27; evidência comportamental permanece pendente.
- **Data:** 2026-12-13.

## Contexto

PG-18 fornece records imutáveis em `agent_knowledge`, mas não há lineage entre agentes. PG-20 agenda etapas sem executar policies; PG-26 mantém skills de gameplay experimentais. Um agente descendente poderia receber um registro inconclusivo e transformá-lo em fato se a UI ou prompt omitisse status, origem e contexto. Também não existe checkpoint validado para herdar pesos.

## Decisão

Representar cada geração por manifest versionado e content-addressed, com parent IDs, configuração/ambiente isolados, budget total e regras de herança explícitas. Toda claim herdada mantém ID/version/status/contexto/provenance originais e decisão de aceitação/rejeição da geração descendente. Mensagens estruturadas são propostas; somente uma operação auditada de replicação cria nova versão append-only. O critic tem direito de propor testes e não tem write handle para o knowledge store. Oracle e reference são proibidos no modo `VISION_ONLY`.

Pesos, episódios e skills sem artefatos aprovados não podem ser inventados: o contrato registra tipo e IDs somente se houver artefato resolvível; caso contrário a criação é rejeitada. Um ensaio LLM local com texto pareado pode verificar integridade da transmissão e não conta como aprendizagem de mecânica ou comportamento no jogo.

## Alternativas consideradas

- **Prompt livre sem provenance:** rejeitada porque apaga status/contexto e impede auditoria de crenças falsas.
- **Atualizar o claim original ao replicar:** rejeitada; isso destrói o histórico e confunde comunicação com replicação independente.
- **Herdar automaticamente todos os nós/pesos:** rejeitada porque não há checkpoints e pode vazar dados privilegiados ou contaminar holdout.

## Consequências

- Provenance, conflitos e budgets podem ser testados antes de existirem gerações comportamentais reais.
- Avaliação causal de ganho cultural exige múltiplas sessões/seeds/holdout e policies executáveis; uma chamada local do modelo não satisfaz esse gate.
- A UI deve mostrar claramente `proposed`, `inherited`, `replicated`, `rejected` e status epistêmico da claim; demo synthetic não pode parecer resultado de jogo.

## Rollback

Manifests/eventos ficam privados e append-only; desativar os novos comandos e rotas interrompe criação de gerações sem editar records PG-18. Mudanças de contrato pedem nova versão do schema, preservando manifests anteriores.
