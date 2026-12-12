# SPEC-0004 — Event store, evidências e observabilidade

- **Fase:** PG-04
- **Status:** PASS
- **Data:** 2026-12-12
- **Dependências:** PG-00 PASS; integração com PG-02 e PG-03 PASS; PG-03 commit `8476a6fccb8991fa09f806240cf872a30bc18ea9`.
- **Escopo:** contratos versionados de eventos e registros científicos, journal append-only transacional local, índice SQLite, blobs privados por SHA-256, ingestão de sessões PG-03, busca/export redigido, integridade/recuperação e documentação observável.

## Diagnóstico anterior à implementação

O repositório está limpo após o commit da PG-03. Python 3.12.3 e módulo `sqlite3` da stdlib estão disponíveis; `sqlite3.sqlite_version` informa 3.45.1. Não há dependência de banco externa, `pyproject.toml`, logger central, migration SQLite, event store, schema de eventos nem CLI PG-04. Os eventos PG-03 estão em JSONL local com IDs, UTC, monotonic, run/session, ações e hashes; são fonte de ingestão, não banco consultável central. `.local/` está ignorado pelo Git.

O contrato `referencias/CONTRATOS-E-REGISTROS.md` define EventEnvelope, runs, episodes, steps, frames, observations, hypotheses, experiments, artifacts, knowledge, models e política de evidências. Os estados de ROM/savestate/imagens são privados; a fase não fará leitura da ROM, não armazenará pixels sem política explícita e não importará namespaces do oráculo ao canal do agente.

### API e armazenamento considerados

`sqlite3` está embutido em Python 3.12.3; teste de versão/runtime observou SQLite 3.45.1. A documentação oficial descreve DB-API, transações explícitas e `autocommit`; a fonte SQLite documenta modos de journal, synchronous e locks. A versão local 3.45.1 está no intervalo afetado pelo WAL-reset bug documentado por SQLite (3.7.0–3.51.2; correção em 3.51.3 e backports específicos). Por isso esta fase usará rollback journal `DELETE` + `synchronous=EXTRA`, uma conexão/escritor serializado por instância e `BEGIN IMMEDIATE`; WAL permanece bloqueado até atualizar/validar runtime sem esse risco. Sem Parquet nesta fase: não há séries volumosas medidas que justifiquem dependência.

## Requisitos testáveis

1. Contratos JSON Schema versionados para EventEnvelope e cada registro obrigatório; Python valida campos críticos sem dependência externa e rejeita tipos/IDs/timestamps inválidos.
2. Migrations ordenadas e versionadas, foreign keys, índices por run/type/ID, transação atômica e append-only demonstrado por triggers.
3. IDs repetidos idempotentes apenas quando conteúdo canônico é idêntico; payload diferente com mesmo ID retorna conflito explícito. Ordem `sequence` é única e monotônica por store.
4. `ingest-session` importa manifest/eventos PG-03 para run, episode, steps e event journal; repetir ingestão não duplica dados; falha parcial reverte a transação.
5. `query` por event/run/record ID; export local JSONL/CSV/Markdown reproduz contagem e hash do conteúdo e redige caminhos privados, ROM hash, savestates e pixels.
6. Blob store privado por SHA-256 grava atomicamente, deduplica conteúdo, aplica orçamento de tamanho e verifica hash/bytes; metadata mantém provenance e política de retenção.
7. Verificação retorna `PRAGMA integrity_check`, valida hashes e relata órfãos/corrupção sem apagar ou “corrigir” dados silenciosamente.
8. Testes exercitam concorrência, fila/saturação (não aplicável: API síncrona, sem fila assíncrona), orçamento/disco baixo via injeção, interrupção/rollback e reabertura, corrupção, reprocessamento, redaction, migrations e export.
9. Logs estruturados incluem timestamp UTC, severity, source, run_id, episode_id, step_id, correlation_id e schema version; erros preservam causa e não logam dados privados.
10. Atualizar índices, cobertura técnica, glossário/data dictionary, política de retenção, exemplo sintético de run card e relatório; não declarar experimento de jogo nem treinamento.

## Plano

1. Congelar os contratos, decisões de journal/durabilidade e critérios nesta SPEC/ADR antes do código.
2. Implementar schemas e migration inicial; validar a migration e invariantes.
3. Implementar store síncrono serializado e content-addressed blob store.
4. Integrar ingestão PG-03, consulta, exportações e CLI.
5. Testar regressão/fault injection com dados sintéticos, sem ROM/saves/assets privados.
6. Verificar documentação, segurança, comandos reais, atualizar status e emitir relatório item a item.

## Critérios de aceite

| ID | Critério | Evidência |
|---|---|---|
| EVT-01 | schemas versionados e validados | schemas e testes de campos obrigatórios/tipos |
| EVT-02 | journal durável, append-only e idempotente | migrations, triggers, teste duplicação/conflict e transações |
| EVT-03 | relações e consulta rastreáveis | ingestão de sessão PG-03 e queries por IDs/versões |
| EVT-04 | blobs content-addressed e orçamento | deduplicação, hash, limite e falha de espaço sem registro falso |
| EVT-05 | export reproduzível e redigido | contagens/hashes e testes contra vazamento |
| EVT-06 | concorrência e falhas recuperáveis | escritores concorrentes, rollback/interrupção, corrupt data e integrity check |
| EVT-07 | logs e eventos completos sem perda silenciosa | eventos de erro/abort/drop e logs estruturados testados |
| EVT-08 | docs e evidência | data dictionary, retention policy, run card sintético rotulado, status/cobertura/relatório |

## Privacidade, limites e rollback

DB, WAL/journal temporário, blobs, exports, runs e evidências reais somente em `.local/` ou armazenamento explicitamente privado. `.gitignore` exclui `.local/`; validar export e staged diff antes do commit. O original da ROM não será aberto nem copiado nesta fase. Pixels/frames não são guardados por padrão; envelopes de frame podem guardar IDs, hash, shape, capture policy e `blob_ref=null`. Retenção é configurável por classe; a fase não apaga automaticamente blobs.

Rollback só reverte código/schemas/docs PG-04, preservando o DB, blobs e experimentos privados. Migrations não fazem downgrade destrutivo. API síncrona não possui fila assíncrona; callers bloqueiam no lock/busy timeout e recebem exceção explícita em falha. Teste de “crash” será fault injection/rollback e reabertura, não alegação de queda de energia ou falha física real.

## Histórico

- 2026-12-12: diagnóstico, escolha de persistência, risco de WAL, escopo e critérios registrados antes da implementação. Dependências atendidas; PG-04 IN_PROGRESS.
- 2026-12-12: implementação, testes sintéticos/concorrentes, ingestão CLI da sessão PG-03 real, repetição idempotente, export local e integrity_check passaram; documentação e matriz de aceite fechadas. Sem experimento novo de jogo ou treinamento.
- 2026-12-12: revisão identificou que EVT-07 pede emissores Python/Rust/Angular. Foram adicionados adaptadores independentes de framework, usando o EventEnvelope v1, redaction e testes locais para Python, Rust e TypeScript consumível pelo Angular. As validações das três linguagens passaram; a integração do módulo TS no app e na UI permanece escopo PG-05.
