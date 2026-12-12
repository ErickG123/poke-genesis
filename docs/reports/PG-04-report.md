# Relatório PG-04 — Event store, evidências e observabilidade

- **SPEC:** [SPEC-0004](../specifications/SPEC-0004-event-store.md)
- **ADR:** [ADR-0003](../adr/ADR-0003-event-store.md)
- **Data:** 2026-12-12
- **Status:** PASS
- **Dependências:** PG-00/01/02/03 PASS; PG-03 commit `8476a6fccb8991fa09f806240cf872a30bc18ea9`.
- **Ambiente:** Windows PowerShell; Python 3.12.3; SQLite 3.45.1; Git 2.40.0.windows.1.

## Escopo e resultado

Foram criados contratos JSON versionados para EventEnvelope e os dez tipos de registros científicos, migration SQLite v1, journal append-only com sequência/hash encadeados, revisões imutáveis, deduplicação/idempotência, blobs locais por SHA-256, API síncrona, redaction, logs JSON estruturados, CLI de ingestão/consulta/export/integridade e documentação operacional. Nenhum arquivo original de ROM foi aberto, copiado ou alterado nesta fase; `.local/event-store/` permanece ignorado pelo Git.

Foi ingerida uma sessão PG-03 existente e real (`simulated=false`) apenas para integração: run `run-pg03-record-20261212T165841Z-e0fb655b`, episode `session-566ec6eef2c443cca3ef097e1975b779`. A primeira ingestão indexou 6 eventos, 1 episódio, 2 steps e 4 frames por metadados/hash (sem pixels); a segunda retornou `idempotent=true`. Nenhuma nova ação no jogo, experimento científico ou treinamento foi executado. A integração é evidência da ingestão de uma sessão anterior, não resultado científico novo.

## Decisões e documentação

- [ADR-0003](../adr/ADR-0003-event-store.md): SQLite stdlib, `journal_mode=DELETE`, `synchronous=EXTRA`, `BEGIN IMMEDIATE` e sem fila assíncrona. WAL foi bloqueado para o SQLite 3.45.1 observado, conforme a documentação oficial SQLite sobre risco WAL-reset; a escolha é preventiva e não decorre de corrupção observada.
- [Dicionário de dados](../architecture/data-dictionary-pg04.md): envelope, relações, tipos de registro, tabelas, hashes e limites de integridade.
- [Política de retenção](../operations/politica-retencao-pg04.md): classes, orçamento, privacidade e retenção sem exclusão automática.
- [Guia de operação](../operations/pg04-event-store.md): CLI, consultas, integridade, recuperação e limitações.
- [Run card sintético](../examples/run-card-pg04-synthetic.json): fixture explicitamente `simulated=true`, `NOT_EXECUTED`; não é treino ou benchmark.
- Cobertura de mapa/mecânicas permanece `0 / unknown / NOT_MAPPED` em todos os namespaces; consulte [mapa de cobertura](../game/cobertura.md).

## Implementação

- `packages/contracts/schemas/v1/event-envelope.schema.json` e `scientific-record.schema.json`: EventEnvelope e registros run/episode/step/frame/observation/hypothesis/experiment/artifact/knowledge/model.
- `packages/contracts/migrations/001_initial.sql`: tabelas/indexes, foreign keys e triggers append-only.
- `python/pokegenesis/event_contracts.py`: normalização/validação crítica dos contratos.
- `python/pokegenesis/event_store.py`: migrations, transações, hashing, ingestão, busca, exports, blob store e verificação.
- `python/pokegenesis/event_logging.py`: JSON logs e redaction de paths/campos privados.
- `crates/pg-logging/`: adaptador Rust sem dependências, com UTC, relógio monotônico, ID e redaction.
- `apps/desktop/src/app/core/logging/structured-logger.ts`: adaptador TypeScript consumível pelo Angular, testado standalone antes do scaffold do app.
- `tests/structured_logger.test.mjs`: duas verificações Node do adapter TypeScript contra o schema e redaction.
- `scripts/pg04_events.py`: CLI `ingest-session`, `query` (evento/run/registro/versão), `export`, `integrity`, `stats`.
- `tests/test_event_store.py`: 17 testes PG-04; fixtures são sintéticas e não consultam atlas nem oráculo.

Os adaptadores Rust e TypeScript não requerem que a UI/serviço estejam iniciados nesta fase. O adapter TS usa somente APIs da linguagem/ambiente e foi executado com Node 24.18.0; a integração com Angular será validada quando o scaffold da PG-05 existir.

## Validações executadas

| Comando | Resultado observado |
|---|---|
| `python -m unittest tests/test_event_store.py -v` | exit 0; 17 passaram; 0,404 s, incluindo idempotência de artifact, redaction do logger e limite explícito de exportação. |
| `pwsh -NoProfile -File scripts/pg.ps1 test` | exit 0; 58 passaram, 1 skipped; 2,717 s pelo unittest. Skip: criação de symlink indisponível (`OSError`) no Windows. |
| `cargo test --manifest-path crates/pg-logging/Cargo.toml --offline` | exit 0; 2 Rust tests passaram; sem dependências externas. |
| `cargo fmt --manifest-path crates/pg-logging/Cargo.toml -- --check` e `cargo clippy --manifest-path crates/pg-logging/Cargo.toml --offline -- -D warnings` | exit 0; formatação e lint sem warnings. |
| `node --experimental-strip-types --test tests/structured_logger.test.mjs` | exit 0; 2 testes TypeScript passaram no Node 24.18.0 em 0,117 s, incluindo propriedades requeridas do EventEnvelope e redaction. |
| `cargo test --manifest-path crates/pg-logging/Cargo.toml --offline` | exit 0; 2 Rust tests passaram, 0,61 s após compilação incremental; primeiro build local compilou sem dependências externas em 9,15 s. |
| `python -m py_compile python/pokegenesis/event_contracts.py python/pokegenesis/event_store.py python/pokegenesis/event_logging.py scripts/pg04_events.py tests/test_event_store.py` | exit 0; compila os módulos PG-04 depois da opção `--version` na CLI. |
| `python scripts/pg04_events.py --help` | exit 0; lista cinco subcomandos; opção `query --version` foi adicionada para revisões imutáveis. |
| `python scripts/pg04_events.py ingest-session <sessão PG-03>` (duas vezes) | exit 0; 4,3 s no conjunto das seis operações subsequentes; primeira importação não idempotente, repetição idempotente. |
| `python scripts/pg04_events.py stats` | SQLite 3.45.1, journal `DELETE`, 6 eventos, registros: run 1, episode 1, step 2, frame 4. |
| `python scripts/pg04_events.py query --run-id <run> --limit 100` | exit 0; retornou os 6 envelopes com eventos e relações rastreáveis. |
| `python scripts/pg04_events.py export <run> .local/event-store/exports/pg03-session.jsonl --format jsonl` | exit 0; 6 eventos; SHA-256 `cf2801e8c5f533e9993f71061026454ee5fdbda7342b9b834515a8552b9987ab`; artefato e manifest privados em `.local/`. |
| `python scripts/pg04_events.py integrity` | exit 0; `PASS`; SQLite `ok`, 6 eventos, 8 versões, 0 blobs; nenhum erro. |
| `git diff --check` | exit 0; sem erros whitespace; apenas avisos LF→CRLF do Git for Windows. |

Os comandos de CLI de integração, saída JSON, banco e export continuam em `.local/` e não são versionados. A primeira importação veio de uma execução mGBA real já registrada em PG-03; seus eventos mantêm `simulated=false`. Os testes de erro/disco/concorrência usam fixtures e injeção sintéticas, identificadas nos nomes e provenance.

## Critérios de aceite

| ID | Status | Evidência e limite |
|---|---|---|
| EVT-01 | PASS | JSON Schema v1 e validação Python; testes de versão, campos/timestamp e tipos |
| EVT-02 | PASS | migration 001, FK, triggers update/delete, conflito de conteúdo, idempotência e transação atômica |
| EVT-03 | PASS | ingestão real PG-03, consulta por run/event/record e API de versão de registro; repetição não duplicou |
| EVT-04 | PASS | blobs content-addressed, deduplicação/hash, falha de orçamento injetada e metadados registrados |
| EVT-05 | PASS | JSONL/CSV/Markdown e manifest; teste de redaction; export real de 6 eventos em `.local/` |
| EVT-06 | PASS | 12 escritas concorrentes em duas conexões, rollback+reabertura, hash de evento/blobs alterados, órfãos e integrity check |
| EVT-07 | PASS | formatter Python, crate Rust e adapter TypeScript verificam envelope/contexto/redaction; teste de integração com Angular fica para PG-05 |
| EVT-08 | PASS | SPEC, ADR, data dictionary, retenção, run card sintético, cobertura, status e este relatório |

## Falhas, limites e retomada

A primeira bateria de 14 testes revelou expectativas antigas sobre sequências/contagem após a emissão automática de `record_version_created`; essas expectativas foram atualizadas. A primeira bateria seguinte apontou uma leitura incorreta de JSONL como um único JSON; o teste foi corrigido para validar cada linha. No adapter TS, o primeiro teste encontrou sintaxe de propriedades de parâmetro não suportada pelo modo nativo de type stripping do Node; outra asserção esperava preservar parte de uma mensagem com caminho, enquanto o redactor remove a mensagem inteira, e uma verificação inicial tratava `sequence` opcional do schema como obrigatório. O código/assertions foram ajustados à API do Node, ao redaction conservador e aos campos obrigatórios reais. As falhas foram preservadas nesta narrativa; todas as suítes finais passaram.

O “crash recovery” validado é rollback transacional/fault injection, close/reopen e integrity check, não corte físico de energia, kill do processo em cada instrução ou falha de disco. O teste de espaço baixo injeta capacidade reportada; não esgota o volume real. Blob e SQLite não compartilham transação física; uma interrupção entre gravações pode deixar um blob órfão, reportado sem remoção automática. Sem fila, pressão síncrona pode bloquear ou falhar explicitamente. Hash chain não é assinatura/autoria e pode ser recalculada por atacante com acesso de escrita ao store. Runtime SQLite 3.45.1 permanece sem WAL até atualização/validação.

PG-04 está PASS; os adaptadores de log convergem no EventEnvelope v1, embora o adapter TypeScript ainda não esteja conectado a uma UI (essa integração pertence à PG-05). Não foi mapeado jogo, treinado modelo nem executado novo experimento. Próxima fase não começa automaticamente; agora depende da solicitação explícita já recebida para PG-05.
