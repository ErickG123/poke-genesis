# ADR-0021 — Claims de batalha exigem evidência VISION_ONLY

- **Status/data:** accepted for PG-22 / 2026-12-12.

## Contexto

O trace PG-13 armazena observações por frame e estimativas visuais de barras, não valores exatos de HP nem causalidade. Ainda faltam templates/labels de batalha e worker de branches independente.

## Decisão

O estudo PG-22 recebe somente IDs de opções visíveis ao agente e cria trials pré-registrados sem rewind. Somente texto/barra/oponente/turno observados podem ser armazenados no agent record; HP é ratio visual ou null. `oracle`, HP exato, hidden state e tabela de efetividade são proibidos no trace agent-facing. Relatórios PG-22 permanecem descritivos até revisão pós-run independente, repetição e holdout.

## Consequências

- Nenhum teste/contagem sintética altera o namespace observed ou gera regra.
- A tarefa da agent view não contém as classes do evaluator.
- A implementação ainda não tem árbitro oracle segregado, generalização, adaptação de batalha ou runner real.
