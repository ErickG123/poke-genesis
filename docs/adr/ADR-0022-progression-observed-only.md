# ADR-0022 — Progression planner observa somente catálogo observed

- **Status/data:** accepted for PG-23 / 2026-12-12.

## Contexto

O roteiro oficial completo é desconhecido para o agente e a cobertura atual tem denominador desconhecido. Tratar a lista técnica PG-07 como mapa conhecido do jogador contaminaria VISION_ONLY.

## Decisão

O scheduler aceita objetivos com IDs opacos e evidência no namespace `observed`; não lê referência. Precondições precisam ser revistas e explicitamente satisfeitas. Desconhecido/não satisfeito bloqueia ação. Cobertura só é fracionada quando o operador fornece uma lista de escopo esperada marcada como revisada; sem isso denominator e fraction permanecem null.

## Consequências

- Planos descrevem apenas fila sugerida, não acesso/completude de região.
- Fixtures e relatórios de referência não são contados como progresso observado.
- A CLI não tem executor de jogo e não persiste progress records em EventStore.
