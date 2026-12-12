# PG-16 — Skill card

Schema: packages/contracts/schemas/v1/skill-card.schema.json.

Cada skill declara origin (scripted, learned ou human), pré e pós-condições, timeout em frames, fallback, modos de falha e referências de validação. Skills learned precisam de model_id; as de origem scripted são regras programadas, não capacidades aprendidas. Não há skill FireRed criada, executada ou validada nesta fase.

O schema não executa a skill nem confirma que uma pós-condição corresponde a estado de jogo real. Cada referência de validação deve apontar para run/evidência local revisada.
