# ADR-0012 — Registro de batalha orientado por evidência

- **Status:** Aceita para implementação PG-13.
- **Data:** 2026-12-12.

## Contexto

PG-10 oferece OCR local com confiança por palavra e estado visual fail-closed; não há captura FireRed, rótulos ou template de batalha. PG-11 não dá semântica de criatura. Nenhum perfil de oráculo é aprovado para a ROM local.

## Decisão

1. O pacote PG-13 aceita somente `VISION_ONLY` e namespace `observed`, segmentado por run/variant/episode.
2. Cada interpretação mantém texto/valor original, status (`unknown`, `candidate`, `reviewed`), confiança, origem e refs. Não resolve espécie/golpe contra atlas privilegiado.
3. Barra de HP só é medida como razão visual aproximada se o caller fornece calibração RGB ligada a frames; sem calibração retorna unknown. Nunca converter razão em HP numérico, especialmente para adversário.
4. Mensagens são eventos independentes e ordenados; não criam relação causal automática com ações. Revisão posterior é outro registro append-only com evidência independente.
5. As métricas são pós-run e exigem labels/splits explícitos; fixtures artificiais são `simulated=true` e nunca contam como resultados de jogo.

## Consequências

O modelo é auditável, mas depende de OCR/labels humanos e calibração visual específica. A fase pode terminar PARTIAL com software validado e gameplay BLOCKED. Rollback remove apenas arquivos versionados; capturas e demais dados privados permanecem intocados.
