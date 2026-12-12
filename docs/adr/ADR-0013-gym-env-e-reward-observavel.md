# ADR-0013 — Gymnasium Env com recompensa observável e separada

- **Status:** Aceita para implementação PG-14.
- **Data:** 2026-12-12.

## Contexto

O projeto tem adaptador de emulador e isolamento científico, mas não env de aprendizagem. O Gymnasium não está instalado. Não há checkpoint FireRed validado nem evento visual suficiente para recompensa de sucesso.

## Decisão

1. Um Env Gymnasium recebe somente `EmulatorAdapter`; nenhuma interface de memória/oráculo é adicionada.
2. Observation é frame RGB8 e `info` é uma allowlist vazia/mínima com contadores públicos do episódio e reward breakdown, sem nomes, paths, ROM identity, offsets, atlas ou state privileged.
3. Recompensa default é neutra. Reward visual só é habilitado quando função/version/provenance explicitamente configuradas; reward privilegiado fica fora do Env agent.
4. `terminated` significa objetivo de tarefa validado; `truncated` significa limite externo de orçamento. Sem terminal visual revisado, tarefas não alegam sucesso.
5. Random baseline é uma sequência de inputs seeded, sem aprendizagem. Scripted baseline é permitido somente sobre campos de pixels explicitamente allowlisted; trilha com informação externa fica rotulada como assisted e não serve de benchmark VISION_ONLY.
6. Gymnasium é dependência estritamente local, fixada, instalada em `.venv`; nenhuma instalação global.

## Consequências

Checker e contrato sintético poderão ser aprovados mesmo que o gate de jogo permaneça BLOCKED. A reward neutra não resolve o objetivo de treino; rollout/treino não iniciam nesta fase sem recompensa/tarefa validada. Rollback altera somente arquivos do projeto e `.venv` é descartável/ignorado.
