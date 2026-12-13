# Relatório PG-24 — Mundos modificados e avaliação cega

- **Status:** PARTIAL; contratos implementados, nenhuma variante real.
- **SPEC/ADR:** [SPEC-0024](../specifications/SPEC-0024-variantes-cegas.md), [ADR-0023](../adr/ADR-0023-private-variant-splits.md).
- **Variant guide/adaptation report/diary:** [guide](../variants/PG-24-variant-manifest-guide.md), [adaptação](../variants/PG-24-adaptation-report.md), [diary](../variants/PG-24-variant-diary.md).
- **Private validation:** `.local/runs/run-pg24-validation-20261212/validation-run.json`.

## Implementação

`variants.py` implementa variant manifest privado, splits pré-registrados train/dev/test por ranking HMAC sob secret caller-provided, hash de compromisso, verifier de tampering e agent view allowlisted. O split mapping e o segredo ficam fora da agent view. Uma fixture software é sempre `simulated=true`, `target=none`, sem hash de ROM/patch e sem alterações semânticas de jogo. Não é um mundo FireRed modificado.

Manifest real exige hash base/patch, IDs semânticos opacos, split commitment, booleans de base intacta/build/boot/playability e refs para cada gate. Esses campos são declarações caller-supplied; a API não compila nem executa a ROM, valida licença, confere evidências ou prova que o evaluator está isolado. Agent view requer todos os gates registrados.

## Diagnóstico e critérios

Não há source build local com licença/versão/ROM compatibility confirmada. Nenhuma variante foi feita, bootada ou jogada; o hash base não foi recalculado e ROM/save não foram tocados. Sem treinamento ou adaptação, surpresa e generalização permanecem sem métricas. O cenário real segue BLOCKED.

| Critério | Resultado |
|---|---|
| VARIANT-01 | PARTIAL: contrato e bloqueios existem; nenhum build/base real verificados nesta fase |
| BLIND-01 | PASS somente para allowlist de software; testes sintéticos, sem experiência de leakage real |
| SPLIT-01 | PASS somente para HMAC commitments no contrato; nenhum split de variante de jogo criado |
| ADAPT-REAL | BLOCKED: nenhum mundo novo real/holdout validado |

9 testes focados passaram; suíte workspace: 262 testes com 1 skip. Ruff, compileall, parse dos dois schemas e CLI software fixture/private split/verify retornaram exit 0. Python 3.12.3, Ruff 0.16.0. Testes usam software-only data, incluindo adversarial in-memory fixture explicitamente marcada no teste. O manifest privado registra versões, comandos, durações, exit codes e saídas completas. Cobertura antes/depois: `observed=0/unknown`; nenhum conhecimento ou eval namespace modificado.

Para completar: escolher source/build local legal e compatível; produzir patch privado com hash de base antes/depois; verificar boot e jogabilidade em worker com save isolado; criar semantic ground truth privado; lock train/dev/test antes de adaptação; testar strings/logs/sprites/metadata/seed leakage; executar agent e baseline; abrir holdout em evaluator separado pós-run e registrar surpresa/custo/revisões reais.
