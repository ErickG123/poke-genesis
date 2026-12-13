# ADR-0029 — Prontidão fail-closed antes de benchmark real

- **Status:** Aceita para PG-30.
- **Data:** 2026-12-13.

## Contexto

PG-20/22/24/25/26/27 registram ausência de tarefas, policies, outcomes visuais, variants/holdout ou avaliador separado. Uma execução parcial com dados sintéticos poderia preencher tabelas sem responder a pergunta científica, e abrir benchmark real sem split/evaluator isolados poderia vazar referência/oracle.

## Decisão

Publicar um plano PG-30 versionado com critérios mensuráveis, orçamento comum e groups/ablations marcados indisponíveis, acompanhado de schema/validator e comando `preflight`. O comando só lê `docs/STATUS.md`, relatórios de dependência, manifest versionado e metadados básicos do código; não abre `.local/`, ROM, save, frames, modelo, dataset ou namespace oracle. Ele registra status e blockers, não inicia treino/experimento nem produz métricas.

Dados de resultado só poderão ser avaliados após worker PG-17 isolado, protocolo por task com holdout comprometido, grupos ativos comparáveis, múltiplas seeds, evaluator pós-run independente e auditoria de vazamento. Unknown/missing/censored são categorias distintas. Os métodos de intervalo de PG-19 serão reutilizados/referenciados e aplicados somente a outcome binário adequado, sem tratar episódio determinístico como amostra independente.

## Alternativas

- Executar um benchmark limitado na ROM mesmo sem worker/holdout: rejeitada; não há base para isolamento, avaliação cega nem outcome de gameplay, e um número não seria interpretável.
- Usar chamadas de LLM do PG-27 como grupo scientist: rejeitada; tarefas não são jogo, seed único, controle confuso, não há avaliação comportamental/holdout.
- Sintetizar runs para completar tabelas ou gráficos: rejeitada; testes sintéticos não satisfazem REAL-01.

## Consequências e rollback

A fase pode entregar protocolo, auditoria de prontidão, validator e reprodução local sem alegar descoberta. O status final permanece PARTIAL/BLOCKED para avaliação científica. Rollback remove CLI/schemas/protocol docs; nenhum dataset ou resultado é descartado. Após gates, um ADR posterior deve fixar task, orçamento final, acesso do evaluator, critérios estatísticos e governança de holdout antes de pré-registrar run elegível.

## Fontes

Decisão fundamentada nas SPEC/reports internos PG-19, PG-20, PG-22, PG-24, PG-25, PG-26 e PG-27; nenhuma API externa foi adicionada.
