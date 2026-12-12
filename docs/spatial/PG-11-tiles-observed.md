# Tiles observados PG-11

| Namespace | FireRed tile IDs/células | Denominador | Estado |
|---|---:|---|---|
| observed | 0 | unknown | NOT_MAPPED |
| synthetic_fixture | 1 gerador periódico em smoke privado | 1 fixture criada para teste | software validation only |

A fixture de 32×32 identificou candidate size 8 quando a busca foi explicitamente restrita a candidatos 8/16 e a margem foi configurada em 0.01. Com a margem default 0.05, o mesmo padrão voltou `unknown` por ambiguidade de alinhamento. Isso registra sensibilidade da heurística, não demonstra dimensão de tiles FireRed. Nenhum rótulo de terreno/colisão é atribuído.
