# Contratos de dados, evidência e documentação

Especificação inicial a implementar, não banco de dados existente. Tipos e campos podem evoluir por migration/ADR. Validar schemas e gerar tipos compartilhados quando possível. Campos desconhecidos são null/unknown com motivo, não zero. IDs opacos e únicos; timestamps UTC ISO-8601 e relógio monotônico para duração. Cada registro tem schema_version, created_at, source e provenance. Não escrever conteúdo privado no Git.

## 1. Entidades mínimas
| Entidade | Campos e relações essenciais |
|---|---|
| RomManifest | rom_id, sha256, sha1 opcional, tamanho, header, revisão, idioma, compatibilidade, local_path privado |
| EnvironmentManifest | environment_id, rom_id, variant_id, emulator_build, profile, action/obs/reward schema, mode, frame_skip |
| Run | run_id, kind (manual/train/eval/science/replay), environment_id, agent_id, model_id, code_commit, dirty_hash, config_hash, seeds, mode, lab/journey, hardware, budget, start/end, status, reason |
| Episode | episode_id, run_id, reset_origin, checkpoint_id opaco, seed, start/end, steps, return, terminated, truncated, reason, outcome |
| Step | step_id, episode_id, step_index, pre/post frame_id, action_id, reward components, duration, terminated/truncated, error |
| Action | action_id, controller, button_mask, hold_frames, release_frames, reason/decision_id, input source, result |
| Frame | frame_id, emulator_frame, run_id, sha256, shape, pixel_format, blob_ref opcional, capture_policy, dropped flag |
| Observation | observation_id, frame_id/step_id, perception_version, type, ROI, extracted value, confidence/method, source, evidence_refs |
| EventEnvelope | event_id, sequence, event_type, schema_version, UTC, monotonic_ns, run_id, episode_id, step_id, frame_id, branch_id, correlation_id, source, severity, payload |
| Artifact | artifact_id, kind, path local, sha256, size, creator, run_id, retention_class, access_namespace |
| MapEntry | map_entry_id, variant_id, namespace (reference/observed), entity_type, geometry/attributes, source, confidence, evidence_refs, first/last seen, version |
| Concept | concept_id, appearance/features, provisional label, aliases, links, confidence, evidence, revisions |
| Claim/Hypothesis | claim_id, version, statement estruturada, context, variables, alternative/null, predicted_outcome, scope, status, confidence/method, provenance, evidence_refs |
| Experiment | experiment_id, hypothesis_id/version, protocol_hash, intervention, control, outcomes, confounders, budget, sampling, stopping_rule, branch_ids, result, uncertainty, deviations |
| EvidenceLink | link_id, claim_id/version, evidence_id, relation (supports/refutes/inconclusive), rationale, source, quality |
| RuleRevision | revision_id, rule_id, previous_version, statement, scope, conditions, exceptions, status, support/refutation refs, reason, confidence_method |
| Prediction | prediction_id, model_id, pre-state, action, predicted outcome/distribution, horizon, actual_observation opcional, error, imagined flag |
| Contradiction | contradiction_id, claims, evidence, context, disposition, resolution revision |
| Snapshot/Branch | snapshot_id, branch_id, parent_id, rom/emulator hash, frame, blob_hash, status, cost, run_id, restore validation |
| Dataset | dataset_id/version, manifest_hash, sources, splits, label provenance, transform version, counts, license/access, evaluation policy |
| Model | model_id/version, algorithm, architecture, training_run_ids, dataset/environment, checkpoint hashes, hyperparameters, metrics, limits |
| Skill | skill_id/version, origin (scripted/learned/human), pre/postconditions, policy_ref, validation, failure modes |
| Generation | generation_id, parent_ids, inheritance types, inherited artifact/claim refs, budget, evaluation_id |
| Benchmark | benchmark_id/version, protocol_hash, holdout IDs privados, evaluator_version, seeds, group definitions, metrics, run refs, exclusions, leakage status |
| Coverage | namespace, variant_id, category, unit_id, status, source/evidence, known denominator or unknown, gaps, last_review |

## 2. Eventos a capturar
- ROM registrada/verificada, emulador iniciado/parado, sessão criada/iniciada/pausada/retomada/finalizada/falha, autoridade alterada, ação manual/agente, frame capturado/amostrado/perdido, replay divergente.
- Tela alterada, OCR obtido/incerto, objeto/terreno visto, deslocamento, colisão candidata, transição, warp observado, interação NPC, menu, item, encontro, batalha iniciada/terminada, turno, golpe, HP estimado, status, captura, fuga, evolução, progresso observado. Evento deve ser rotulado observed/inferred/privileged e conter evidência.
- Treino iniciado, episódio, step, reward breakdown, métricas amostrais, checkpoint, avaliação, erro, recurso excedido, cancelamento, resume/warm-start, modelo registrado.
- Hipótese criada/revisada, plano de teste, branch criada/restaurada/descartada, intervenção, resultado, evidência vinculada, contradição, crença revista, regra aceita/refutada/inconclusiva, skill aprendida, conhecimento herdado, mensagem entre agentes, decisão de não executar.
- Variante gerada/validada, benchmark iniciado/concluído, leakage detectado, run invalidado, export, backup/restore, migration, erro de integridade. Logs de oráculo separados do canal do agente.

## 3. Persistência e volume
SQLite para índices/transações e relações, JSONL segmentado ou Parquet para séries volumosas conforme ADR, blobs content-addressed por SHA-256, escrita atômica e recuperação. Sequência monotônica por stream; eventos idempotentes por event_id. Traces de ações e eventos semânticos completos para runs científicos; frames por mudança relevante, keyframe, falha, intervalo e opção full capture com orçamento. 240×160×3 bytes por frame RGB bruto; dimensionar espaço de armazenamento com taxa real de captura/compressão. Não armazenar todos os frames indefinidamente por padrão. Se dropped/sampled, registrar explicitamente; não ocultar perda. Limites de espaço e cancelamento com flush. Modelos/checkpoints e datasets locais privados; verificar integridade e não excluir automaticamente. Export de metadados redigido e artefatos permitidos apenas.

## 4. Estrutura sugerida do armazenamento privado
```
.local/
  rom-registry/
  runs/<run_id>/{manifest.json,events/,metrics/,artifacts/,report.md}
  snapshots/<snapshot_id>/
  datasets/<dataset_id>/<version>/
  models/<model_id>/<version>/
  atlas/{reference,observed}/
  knowledge/<agent_id>/
  oracle/               # namespace separado e não consultável pelo agente cego
  variants/             # manifest privado e cópias locais
  benchmarks/
  backups/
```

## 5. Templates de documentação (gerar arquivos reais nas fases)

### Relatório de fase
- Fase, SPEC, data, commit/config, status e dependências.
- Diagnóstico antes, decisões/ADRs, arquivos e mudanças, contratos alterados.
- Execução: comando exato, ambiente, exit code, duração, testes reais vs mock, artefato/ID. Resultados negativos, evidências e lacunas.
- Cobertura técnica e científica antes/depois; segurança/isolamento; riscos e bloqueios.
- Aceite item a item PASS/PARTIAL/BLOCKED/FAIL, próximos passos e rollback.

### Run card (manual, treinamento, avaliação, ciência, replay)
- Identidade e propósito, versão do agente/modelo/percepção/reward/env, ROM hash e emulador, modo (VISION_ONLY etc.) e LAB/JOURNEY.
- Configuração resolvida, seeds e limitações de determinismo, origem do reset, parâmetros, hardware e dependências.
- Orçamento planejado/consumido (steps, frames, forks, wall time, compute, disco), início/fim, status, interrupções, intervenções humanas.
- Métricas por episódio e agregadas, dados faltantes, checkpoint(s), links de evidências e logs, avaliação independente, falhas e conclusão.
- Para RL: algoritmo, policy, hyperparameters, reward version/breakdown, losses aplicáveis, optimizer state, checkpoint/resume/warm-start e seeds. Nenhuma curva fictícia.

### Hypothesis / rule card
- ID e versão, agente/geração, origem da pergunta, observações, enunciado refutável, escopo, contexto, previsão, hipótese nula/alternativas, confundidores.
- Protocolo, controle/intervenção, orçamento/amostra, regra de parada, evidências positivas/negativas, resultados e análise, incerteza/calibração.
- Estado proposed/testing/supported/refuted/inconclusive/superseded; histórico de revisões, exceções, contradições, próxima investigação. Distinguir hipótese de fato verificado.

### Model / dataset / generation card
- IDs e versões, origem, hashes, configuração, licença/restrição, splits e validação de leakage, métricas/limites, lineage e artefatos locais. Geração: herança explícita e custo agregado. Dataset: labels humanos/visuais/privilegiados, dedup, cobertura e erros. Modelo: train/eval runs, hardware, métodos, resultados e limitações.

### Entrada do atlas e campanha
- Namespace (reference/observed), ROM/variante, entidade/categoria, ID, nome visto ou alias provisório, atributos, fontes/evidências, primeira/última observação, confiança, revisão, status de cobertura e lacunas. Campanha: objetivo, escopo, orçamento, ações, progresso real, falhas, descobertas/revisões, cobertura e próximos passos.

### Diário científico gerado
Por data/run: observações novas, perguntas, hipóteses propostas, experimentos e resultados, regras revisadas/refutadas, conhecimento herdado, questões em aberto, falhas e decisões. Links por ID até trace/frames; separar verdade de referência. Resumo automático deve usar consultas determinísticas e indicar se LLM foi usado apenas para redação.

## 6. Validação de documentação
Teste de integridade referencial e schema, eventos sem órfãos, manifest hash verificável, relatório regenerável, redaction, migrations, crash recovery e ausência de vazamento. Relatórios são documentos de evidência e não promessas. Dados de avaliação privada não são exportados ao agente durante a execução.
