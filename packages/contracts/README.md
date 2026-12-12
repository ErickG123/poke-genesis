# Contratos compartilhados

Os contratos versionados incluem EventEnvelope/registros científicos v1, IPC desktop e modos de acesso v1 em `schemas/v1/`, com migration SQLite inicial em `migrations/`. `agent-input` e `oracle-evaluation` são schemas independentes e não aceitam extensões desconhecidas. O contrato de logging é compartilhado pelos adapters Python, Rust e TypeScript. Fonte normativa: [referencias/CONTRATOS-E-REGISTROS.md](../../referencias/CONTRATOS-E-REGISTROS.md) e [SPEC-0006](../../docs/specifications/SPEC-0006-isolamento.md).
