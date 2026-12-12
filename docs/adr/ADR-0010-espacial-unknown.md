# ADR-0010 — Baseline espacial sem semântica inferida

- **Status:** Aceita para implementação/validação PG-11.
- **Data:** 2026-12-12.

## Contexto

PG-09 entrega RGB8/crop/overlay; PG-10 classifica estados sob templates calibrados, mas não há screenshot FireRed, rótulo humano nem OpenCV. Não existe base para assumir dimensões de tile ou walkability da ROM local.

## Decisão

1. Baseline usa somente Python stdlib e bytes RGB8. Não instalar/baixar engine e não consultar atlas/oráculo.
2. Grid candidate usa repetição de patches, registra score, tamanho/fase e razões de unknown; score não é confiança probabilística.
3. Deslocamento de câmera, trajetória aparente e offset de avatar são entidades diferentes. Uma estimativa de scroll não prova movimento de personagem.
4. Terreno/objeto persistente começa em classe `unknown`, identificado por hash/appearance; `obstacle_hypothesis` só pode vir de evento/intervenção experimental distinto. Aparência não cria colisão confirmada.
5. BBox tracking é heurístico e ambiguidade/oclusão retorna unknown. Métricas aceitam apenas split validation/test e labels independentes.
6. Mapas, overlays e export permanecem em `.local/`; namespace observed não ganha fatos de fixtures sintéticas.

## Consequências e rollback

Implementação pode demonstrar contratos e avaliador sem fabricar descoberta de jogo, mas não substitui tracker treinado ou observação real. A validação em FireRed segue bloqueada. Reverter apenas código/config/schema/docs PG-11 versionados.
