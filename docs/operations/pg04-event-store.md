# Operação do event store PG-04

## Configuração e comandos

O padrão é `.local/event-store/`; `--root` seleciona outro diretório privado.

```powershell
python scripts/pg04_events.py stats
python scripts/pg04_events.py ingest-session .local/runs/<run>/session
python scripts/pg04_events.py query --run-id <run-id> --limit 1000
python scripts/pg04_events.py query --event-id <event-id>
python scripts/pg04_events.py query --record-id <record-id>
python scripts/pg04_events.py export <run-id> .local/event-store/exports/<run>.jsonl --format jsonl
python scripts/pg04_events.py integrity
```

`ingest-session` lê manifest e JSONL PG-03 completo, recusa linha final truncada e repetições idênticas são idempotentes. A ingestão não copia ROM, snapshots nem pixels. O PG-03 manifest pode conter identificadores privados, mantidos somente no banco local; exports os redigem. Consulte [política de retenção](politica-retencao-pg04.md).

## Jornal e concorrência

SQLite usa migration versionada, `journal_mode=DELETE`, `synchronous=EXTRA`, foreign keys e `BEGIN IMMEDIATE`. Uma instância serializa operações locais; conexões/processos concorrentes seguem locks SQLite e busy timeout. Não há worker/fila; chamadas bloqueiam ou retornam erro. Eventos e revisões não podem ser atualizados/deletados. Em falha, preserve o banco e execute `integrity`; não remova journal temporário ou blobs manualmente.

## Recuperação e limitações

Testes exercitam rollback de transação, fechamento/reabertura, hash inválido, blob alterado/órfão e reingestão. Isto não equivale a teste de queda física de energia, falha de disco ou kill do processo durante cada instrução. Blob e banco não são uma transação física única; falha entre as gravações pode deixar blob órfão, que é reportado. A API não corrige nem remove dados automaticamente.

## Logs estruturados

Os adaptadores Python (`JsonLogFormatter`), Rust (`crates/pg-logging`) e TypeScript para Angular (`apps/desktop/src/app/core/logging/structured-logger.ts`) emitem JSONL compatível com EventEnvelope v1: ID, tipo, UTC, severity, source, provenance, payload e contexto run/episode/step/frame/branch/correlation. Os três redigem caminhos privados nas mensagens e erros. O módulo TypeScript é framework-free para permitir teste antes do scaffold da UI; PG-05 fará a integração no app. Não coloque dados secretos em mensagens sem redaction prevista.
