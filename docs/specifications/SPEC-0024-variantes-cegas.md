# SPEC-0024 — Mundos modificados e avaliação cega

- **Status/data:** IN_PROGRESS / 2026-12-12.
- **Dependências:** PG-01/06/17/20 PARTIAL. Não há variant worker isolado, gameplay runner científico ou romhack privada decompilada e licenciada para este target.
- **Diagnóstico:** ROM local é desconhecida/unmatched e deve permanecer imutável. Não se confirmou compatibilidade de source build, toolchain, alteração semântica verificável, boot/playability nem patch. Não modificar nem distribuir ROM.
- **Escopo implementável:** contratos privados para variant manifests, separação do agente, compromissos/splits pré-registrados, bloqueio fail-closed de variante real sem evidências e fixtures somente software, claramente synthetic.

## Plano e critérios

1. Registrar hash base/patch e alteração semântica sem depender da ROM no módulo.
2. Manter ground truth, alterações e split no manifesto privado; expor apenas IDs opacos e task genérica.
3. Pré-registrar uma partição train/dev/test por IDs com segredo local e hash de compromisso; nunca retornar split ao agent view.
4. Rejeitar promoção de fixture sintética para variant FireRed real; exige verificação independente de build, boot/jogabilidade e base hash intacto.
5. Testar leakage via allowlist agent view, tampering e não sobrescrita; todos os dados de teste `simulated=true`.
6. Adaptação real e avaliação cega ficam BLOCKED.

| Critério | Estado |
|---|---|
| VARIANT-01 | PARTIAL — schema/gates definidos, mas nenhuma variante real construída/validada |
| BLIND-01 | PASS de contrato allowlist; sem experiência real de leakage |
| SPLIT-01 | PASS de contrato HMAC; key/assignments ficam fora da agent view |
| ADAPT-REAL | BLOCKED — sem variante real validada |

## Histórico

- 2026-12-12: diagnóstico realizado antes de editar; ROM/save/toolchain/decompilação não usados nem alterados.
- 2026-12-12: private manifest/split contract, agent view e software-only fixture implementados; 9 testes sintéticos.
- 2026-12-12: real variant/adaptation permanece BLOCKED sem source/build licença verificada, patch, boot/playability, refs e isolated evaluator.
