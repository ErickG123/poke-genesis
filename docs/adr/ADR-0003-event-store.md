# ADR-0003 — Event store local e blobs de evidência

- **Status:** Aceita para PG-04; rollout condicionado aos testes da fase.
- **Data:** 2026-12-12
- **Contexto:** PG-04 integra eventos PG-03 e contratos científicos em armazenamento local pesquisável, append-only, verificável e redigível. Python 3.12.3 está instalado com SQLite 3.45.1; o projeto não usa ORM nem dependência de banco.

## Decisão

- SQLite via `sqlite3` stdlib para índice/metadados; migrations versionadas com `PRAGMA user_version`, foreign keys e transactions `BEGIN IMMEDIATE`.
- **Rollback journal `DELETE` + `synchronous=EXTRA`; não habilitar WAL em SQLite 3.45.1.** A documentação oficial reporta WAL-reset bug presente até SQLite 3.51.2, corrigido em 3.51.3 e em backports 3.44.6/3.50.7. O runtime local 3.45.1 está no intervalo afetado. Reavaliar WAL somente ao adotar um runtime corrigido e repetir stress/crash tests. Escolha preventiva; não afirma corrupção observada.
- Um `EventStore` mantém uma conexão e serializa comandos locais com `RLock`; `BEGIN IMMEDIATE` e busy timeout serializam outros processos que respeitem SQLite. Escritas são síncronas, sem fila em memória; fila cheia é N/A, não perda silenciosa.
- Eventos e revisões de registros são append-only, com hash canônico e `event_id` idempotente; alteração de conteúdo para ID/revisão existentes é conflito. Triggers bloqueiam update/delete.
- Blobs privados em árvore por SHA-256, write-temp+flush+atomic rename, metadados em SQLite, deduplicação e rehash na leitura. Orçamento/low-space verifica disponibilidade antes da escrita.
- JSONL, CSV e Markdown são exports locais gerados de consultas determinísticas e redigidos antes da gravação. Dados originais ficam preservados.

## Alternativas

1. SQLite WAL: concorrência de leitores é atraente, mas runtime instalado contém risco de corrupção WAL documentado; rejeitado até atualização verificada.
2. JSONL/arquivos como índice único: append simples, mas sem consulta relacional, constraints e transação conjunta de ingestão.
3. Servidor DB/ORM/Parquet nesta fase: aumenta dependências e operação sem volume medido ou requisito de distribuição; adiado.

## Consequências e limites

SQLite continua um único arquivo local, com writer lock global e leitura serializada pela API atual; throughput concorrente é limitado. `synchronous=EXTRA` prioriza durabilidade sobre latência. Blobs e DB não compartilham transação física; blob gravado sem row por falha pode ficar órfão e verificador reportará isso, sem exclusão automática. Export pode conter evidência científica redigida, nunca ROM bytes/savestate/raw pixels.

## Fontes oficiais verificadas

- SQLite WAL: https://www.sqlite.org/wal.html (consultada em 2026-12-12; seção 11 documenta WAL-reset bug e versões corrigidas; licença da documentação: SQLite public domain, https://www.sqlite.org/copyright.html).
- SQLite PRAGMA synchronous: https://sqlite.org/pragma.html (consultada em 2026-12-12; diferenças de FULL/EXTRA/NORMAL e durabilidade).
- Python 3.12 `sqlite3`: https://docs.python.org/3.12/library/sqlite3.html (consultada em 2026-12-12; API DB-API, transações, autocommit, locks; PSF License Version 2 e exemplos Zero-Clause BSD).
- Ambiente observado: Python 3.12.3; `sqlite3.sqlite_version` 3.45.1; ausência de dependência adicional.

## Rollback

ADR posterior pode ativar WAL com runtime corrigido e teste de concorrência/recovery. Reverter a implementação sem apagar `.local/event-store`, blobs ou logs privados.
