# PG-18 — Memória científica e consultas

## Namespace e acesso

O grafo vive no DB EventStore do namespace `agent_knowledge`, aberto via router PG-06 e role application-level. `KnowledgeGraph.open_private()` abre read/write handles fixos; não aceita path, atlas, ROM ou namespace informado pelo agente. A biblioteca permite somente `VISION_ONLY` na proveniência para evitar mistura silenciosa com recompensa privilegiada/HYBRID. `reference_atlas` e `oracle_eval` permanecem namespaces diferentes e não têm rota de consulta nesta API. ACL de aplicação não é sandbox contra outro processo executado pela mesma conta Windows.

## Identidade, records e relações

`knowledge_id(entity_type, local_key, variant_id, context_id)` deriva ID opaco estável do escopo. `create()` escreve um record `knowledge` versionado e atualiza o índice relacional de nó. `revise()` exige `expected_version`; cada revisão cria versão adicional e mantém as anteriores. `link_evidence()` registra uma entidade EvidenceLink e cria relação normalizada `supports`, `refutes` ou `inconclusive` apontando a outro nó local ou a ref opaca externa, como ID de evento/frame. IDs externos são apenas ponteiros; o grafo não abre nem consulta outro namespace.

Tipos permitidos: Observation, Claim, Hypothesis, EvidenceLink, Experiment, RuleRevision, Prediction, Contradiction, Skill, Concept e Belief. Relacionamentos `alias_of`, `split_from`, `merged_from` preservam alterações de conceito. `Prediction` exige `imagined` explícito. Skills separam origem `scripted`/`learned`/`human`; pesos/checkpoints e bytes de modelo não são entidades explícitas e são recusados. Confidence numérica/probabilidade é recusada na API; os records usam `confidence_basis` qualitativo ou ref a calibration artifact.

`memory_type` classifica memórias `episodic`, `spatial`, `semantic` ou `procedural`. Não há fato de jogo real nesse catálogo na implementação inicial. Records em fixture usam `simulated=true`; o report não os exporta como enciclopédia de FireRed.

Regras com `scope_variant_ids` de mais de uma variante exigem `validated_variant_evidence` e `evidence_refs` para cada variante. Sem isso, criação é recusada. O escopo por variante/contexto é parte da identidade do nó e não pode ser alterado em revisão.

## API/CLI

- Python: `KnowledgeGraph.search`, `.timeline`, `.rule_cards`, `.open_questions`, `.export_markdown` e `.integrity_report`.
- CLI: `python scripts/pg18_knowledge.py search [texto]`, `timeline`, `export-markdown`, `integrity`. Consultas são allowlisted e com limite; não aceita SQL arbitrário.
- Export é Markdown local privado, determinístico e sem overwrite. Quando não há registro de um tipo, escreve `_Sem registros._`. Export não lê dados de referência nem produz afirmações novas.

## Integridade e evolução

Migration 001→002 adiciona `knowledge_nodes` e `knowledge_edges` com índices e triggers append-only; o EventStore versionado continua fonte de registros e a migration não transforma dados antigos em conhecimento. `EventStore.verify_integrity()` confere integridade SQLite, FK, eventos, hashes, blobs e consistência básica do índice. Revisões concorrentes são protegidas por `expected_version` e pelos IDs/version constraints do EventStore; conexões separadas usam a serialização/transação do EventStore SQLite.

Antes de incorporar uma observação: conservar `run_id`, origem do dado, `simulated`, frame/event ref, variante e contexto. Não inferir causalidade de mera ordem temporal. Contradições e resultados negativos são records/edges novos; não apague uma regra anterior. Para promover uma regra real, anexar evidência do experimento e revisar com avaliação independente. Nenhuma revisão humana ou causal está sendo alegada nesta fase.
