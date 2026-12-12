# PG-13 — Enciclopédia observada

## Namespace e revisão

`ObservedEncyclopedia` armazena entidades observadas localmente por `run_id` e `variant_id`, sempre em `VISION_ONLY` e namespace `observed`. Tipos aceitos são creature, move, item, status_effect e interaction. O `entity_id` é opaco; `observed_text` preserva texto literal de OCR/observação, `label` só passa a existir após revisão humana com refs que não estavam na observação. As revisões e observações são append-only em `history`.

A API rejeita referências sem frame da observação, confidence fora de [0,1], modo híbrido e mistura de dados sintéticos/reais na mesma enciclopédia. Nenhum registro consulta ou resolve nome contra o atlas de referência. Identidade sem evidência suficiente fica unknown; texto com OCR pode ser apenas candidate, nunca espécie confirmada automaticamente.

## Registro de entidades

- `python/pokegenesis/battle.py`: implementação e validação em runtime.
- `packages/contracts/schemas/v1/observed-encyclopedia.schema.json`: schema snapshot.
- Evidências por observação/revisão guardam refs e modo simulado. O chamador controla persistência privada; esta fase não grava pixels ou assets proprietários no Git.

## Dados disponíveis

Nenhuma criatura, golpe, item, status ou interação de batalha real foi observada nesta fase. Fixtures unitárias são sintéticas e não são parte de um dataset de jogo. Consulte [dataset card PG-13](../datasets/PG-13-dataset-card.md).
