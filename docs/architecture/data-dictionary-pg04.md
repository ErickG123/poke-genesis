# Dicionário de dados PG-04

Contratos em `packages/contracts/schemas/v1/` usam `schema_version=1.0.0`. O banco é privado em `.local/event-store/`; timestamps são UTC e hashes SHA-256 em hexadecimal minúsculo. Este documento descreve o contrato, não afirma que todo tipo de registro já exista em execuções reais.

## Envelope e journal

| Campo | Tipo | Obrigatório | Semântica |
|---|---|---:|---|
| `event_id` | string | sim | ID estável; mesmo ID e mesmo conteúdo é idempotente; conteúdo divergente é conflito |
| `event_type` | string | sim | Nome semântico do evento, por exemplo `action_completed` |
| `schema_version` | string | sim | Versão do envelope |
| `timestamp_utc` | RFC 3339 UTC `Z` | sim | Tempo de parede observado |
| `monotonic_ns` | inteiro ou null | não | Relógio monotônico do processo de origem |
| `run_id`, `episode_id`, `step_id`, `frame_id`, `branch_id` | string ou null | não | Liga evento aos registros correspondentes |
| `correlation_id` | string ou null | não | Agrupa operações correlatas |
| `source` | string | sim | Componente que observou ou emitiu o evento |
| `severity` | enum | sim | `debug`, `info`, `warning`, `error` ou `critical` |
| `provenance` | objeto | sim | Origem, fixture, ingestão e contexto científico verificável |
| `payload` | objeto | sim | Dados específicos do evento; sem bytes privados de ROM |
| `sequence`, `previous_hash`, `event_sha256` | gerados | — | Ordem global do journal e cadeia de integridade |

## Registros versionados

Todos têm `record_type`, `record_id`, `version` crescente, `schema_version`, `created_at_utc`, `source`, `provenance`, `payload` e relações `run_id`/`parent_id` quando aplicáveis. Cada revisão é imutável.

| Tipo | Campos mínimos em `payload` | Uso |
|---|---|---|
| `run` | `kind`, `status`, `mode` | Unidade de execução/configuração |
| `episode` | `reset_origin`, `reason` | Trecho entre resets/condições iniciais |
| `step` | `step_index`, `action_id`, `button_mask`, `hold_frames` | Ação e frames pré/pós |
| `frame` | `emulator_frame`, `sha256`, `shape`, `pixel_format`, `capture_policy`, `dropped`, `blob_ref` | Índice de captura; sem pixels por padrão |
| `observation` | `observation_type`, `source`, `confidence`, `evidence_refs` | Observação com proveniência explícita |
| `hypothesis` | `statement`, `status`, `provenance`, `evidence_refs` | Hipótese revisável sem sobrescrever histórico |
| `experiment` | `protocol_hash`, `budget`, `stopping_rule`, `result`, `deviations` | Protocolo e resultado real ou rotulado como sintético |
| `artifact` | `kind`, `sha256`, `size_bytes`, `retention_class`, `access_namespace` | Metadado de blob privado |
| `knowledge` | `namespace`, `statement`, `status`, `evidence_refs` | Conhecimento separado por namespace |
| `model` | `algorithm`, `version`, `training_run_ids`, `checkpoint_hashes`, `limits` | Proveniência de modelo; não implica treino executado |

## PG-18 — Grafo de conhecimento

Entidades científicas PG-18 ficam como registros `knowledge` no EventStore append-only com `payload.entity_type` allowlisted (`observation`, `claim`, `hypothesis`, `evidence_link`, `experiment`, `rule_revision`, `prediction`, `contradiction`, `skill`, `concept`, `belief`). Cada ID opaco é derivado de entity type + local key + `variant_id` + `context_id`; novas crenças/revisões adicionam record version. `confidence_basis` é qualitativo ou aponta artifact de calibração; não é valor probabilístico.

Migration 002 adiciona `knowledge_nodes` (entity type/variante/contexto) e `knowledge_edges` (source/version, relation, evidence target, scope). As tabelas são índices relacionais/reconstruíveis; o record version mantém conteúdo, status e provenance. Edges que apontam para eventos/frames/artifacts externos guardam somente ID opaco e não abrem o store de origem. Relações de EvidenceLink são `supports`, `refutes` e `inconclusive`; outras relações allowlisted descrevem contradição, revisão, previsão e linhagem de conceito.

`memory_type` declara episodic/spatial/semantic/procedural. Isso descreve a função do record; não coloca pesos de rede/checkpoints dentro do grafo. `VISION_ONLY`, `simulated`, run/frame/evidence refs e origem acompanham cada execução. Migration v1→v2 é aditiva; integrity report inclui `PRAGMA foreign_key_check`, consistência do índice e verificação da hash-chain já oferecida pelo EventStore.

## Tabelas SQLite e blobs

`events` guarda envelope canônico, sequência, hash do payload, hash do input para idempotência e hash encadeado. `record_ids` guarda o tipo/ID; `record_versions` guarda cada revisão e seus hashes. `blobs` indexa SHA-256, caminho relativo, tamanho, MIME, classe de retenção e namespace de acesso. Bytes ficam em `blobs/sha256/<2 primeiros hex>/<hash>`, gravados atomicamente; órfãos/corrupção são reportados e nunca apagados automaticamente.

`input_sha256` compara o envelope recebido, não é campo do contrato público. `record_sha256` protege a revisão canônica. O hash chain detecta alterações, mas não é assinatura criptográfica nem prova de autoria contra alguém que reescreva o banco e recalcule toda a cadeia.
