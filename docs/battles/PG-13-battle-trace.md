# PG-13 — Battle trace

## Contrato

`BattleTrace` registra EventEnvelope versionado por frame, run, episódio, variante e modo. O início exige `ScreenClassification` de estado battle com template marcado validado. Estado ausente/ambíguo gera `battle_observation_unknown`; não cria início. Encerramento precisa ser chamado com uma categoria observada e evidências. Nenhum resultado é inferido de nome de ROM, memória ou atlas.

OCR é agrupado por linha preservando texto literal, bboxes, confiança por palavra e idioma solicitado; confiança por caractere continua null. Uma linha não vira automaticamente espécie, golpe, PP, status ou causa. Ações/mensagens/resultados devem ser eventos separados. Relação causal permanece null até existir protocolo de revisão independente.

Evento de barra armazena somente `fill_ratio` e `quantity_unit=visual_ratio_only`, refs e calibração de cores. `hp_exact` é sempre null. Ausência de calibração ou segmentação ambígua produz unknown. O estimador não é calibrado para uma UI FireRed real nesta fase.

## Avaliação por evento

`evaluate_battle_events` aceita apenas rótulos humanos pós-run, split `validation` ou `test` e IDs disjuntos do conjunto de treino fornecido. Retorna suporte por classe, precision/recall/F1 macro e micro e contagem de saída unknown. A função mede rótulos de eventos alinhados fornecidos pelo chamador; não cria labels nem mede uma batalha por conta própria.

Schema: [battle-trace.schema.json](../../packages/contracts/schemas/v1/battle-trace.schema.json), com eventos referenciando [EventEnvelope v1](../../packages/contracts/schemas/v1/event-envelope.schema.json).
