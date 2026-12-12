# ADR-0017 — Índices relacionais para conhecimento versionado

- **Status/data:** aceita e validada para PG-18 / 2026-12-12

## Contexto

PG-04/EventStore armazena records em `record_ids`/`record_versions` com revisões append-only. O PG-18 exige queries e relações allowlisted com integridade referencial, sem misturar o grafo do agente com atlas de referência ou avaliação privilegiada. Criar um DB paralelo criaria dual writes e risco de divergência entre registro e índice.

## Opções

1. Guardar todas as relações como JSON dentro de records `knowledge` e fazer scan completo.
2. Adicionar migration SQLite v2, mantendo records/eventos append-only como fonte e tabelas relacionais de índice no mesmo EventStore/mesma transação.
3. Criar banco paralelo e sincronizar manualmente os records.

## Decisão

Adotar opção 2. Cada entidade segue armazenada como record `knowledge` no EventStore; `knowledge_nodes` indexa tipo/variante/contexto; `knowledge_edges` indexa relation, origem, destino e contexto, com referência externa opaca quando evidência não for outro nó. Inserção do record, seus índices e evento de versionamento será atômica. O grafo reside no namespace `agent_knowledge`, aberto através do router PG-06 e sujeito à ACL de aplicação.

## Consequências

- O schema v2 é aditivo e migra de v1 sem reescrever dados.
- Índices são append-only e reconstruíveis/checáveis contra records; eles não substituem o journal nem fornecem assinatura de autoria.
- Role agent não recebe acesso de leitura a reference_atlas ou oracle_eval. Isolamento continua aplicação/processo local, não sandbox do SO.
- KnowledgeGraph pode produzir apenas inferências registradas; campos de “confidence” são qualitativos ou acompanhados de calibração explícita, nunca probabilidade inventada.

## Rollback

Reverter código consumidor, preservando DB/records/edges. Não fazer downgrade destrutivo nem excluir dados. Código futuro que leia schema v2 deve recusar database version superior desconhecida.

## Fontes e versões

Código local na base PG-17 `04f0d1f`: `python/pokegenesis/event_store.py`, `python/pokegenesis/isolation.py`, `packages/contracts/migrations/001_initial.sql`; runtime observado Python 3.12.3/SQLite 3.45.1. Não foi introduzida API ou dependência externa.
