# PG-16 — Registro de curriculum

configs/curriculum/pg16-v1.json contém uma ordem proposta dos estágios explicitamente citados no prompt. Não há detector FireRed, success label, threshold, budget ou estágio ativo; null/empty e blockers são intencionais.

evaluate_curriculum_promotion só pode retornar PROMOTED quando a avaliação for real e independente, tiver referência de evidência, success booleans explícitos por episódio, budget cumprido e checks independentes aprovados que não sejam reward/return/score. A função computa rótulos recebidos; não verifica por si só a qualidade do avaliador ou prova autenticidade do run. Use namespace de avaliação separado e revisão antes de inserir os dados.

Nenhum estágio da configuração atual foi executado ou promovido.
