# ADR-0023 — Variant manifests e splits privados

- **Status/data:** accepted for PG-24 / 2026-12-12.

## Contexto

Uma avaliação em mundo alterado exige ground truth oculto, variante bootável verificada, base imutável e holdout fora do agente. Nenhuma variante/licença/toolchain foi validada para a ROM local.

## Decisão

Guardar manifest e split mapping só em `.local`. Gerar split uma vez por HMAC key local; incluir apenas hash de compromisso no manifest de variante. IDs opacos `var-<hex>`. Agent task vem de allowlist explícita e não inclui base/patch hash, alterações, key, split ou log. Software fixture se marca como `simulated=true`, `target=none` e não pode entrar no agent view de mundo modificado.

## Consequências

- Os contratos são testáveis sem alterar/download/distribuir ROM.
- Booleans e refs de verificação ainda são caller assertions; o agente não atesta boot/playability ou licença.
- Sem worker e evaluator processualmente separados, holdout real permanece BLOCKED.
