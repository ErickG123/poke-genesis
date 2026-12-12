# ADR-0011 — Observed atlas append-only e planner conservador

- **Status:** Aceita para implementação PG-12.
- **Data:** 2026-12-12.

## Contexto

PG-11 entrega observações visuais incertas, sem semântica ou pose real validada. Não há mapa observado de FireRed nem oráculo habilitado. O planner não pode consultar mapa de referência.

## Decisão

1. Espaço de observação separado `observed`, por run e variant, persistido somente em raiz privada local.
2. Snapshots/diffs versionados e imutáveis; alterações futuras se baseiam na versão anterior e mantêm refs de frame/evento.
3. Loop closure é sugestão até revisão explícita; não renomeia landmarks usando nomes do atlas técnico.
4. Frontier termina em célula conhecida e adjacente ao desconhecido. Dijkstra usa apenas edges observadas e custo/risk; hipótese de bloqueio tem risco e não vira ground truth.
5. Sem progresso gera recovery manual; nenhuma ação é enviada pelo planner.
6. Transições entre submapas exigem links de evidência; ida/volta continuam campos separados.

## Consequência

A infraestrutura pode registrar sugestões e reproduzir rota em grafo sintético, mas não prova exploração/retorno real. O módulo é fail-closed em ausência de edge/pose. Rollback remove apenas código/docs versionados; atlas/dados privados não são apagados.
