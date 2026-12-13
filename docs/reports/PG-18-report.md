# Relatório PG-18 — Memória científica e grafo de conhecimento

- **Status:** PARTIAL. Grafo implementado, validado, e cadeia real vision-only observação→hipótese→experimento→revisão inconclusiva registrada. Não há regra de mecânica de jogo confirmada.
- **Data:** 2026-12-12.
- **Base da implementação:** PG-17 `04f0d1f`. **Base da revalidação:** PG-17 `dd54d97`, `main` sincronizada.
- **Dependências:** PG-04 PASS, PG-06 PASS, PG-09 PASS, PG-13 PARTIAL.
- **Run de validação:** `.local/runs/run-pg18-validation-final-20261212/validation-run.json`.
- **Run visual real privado:** `.local/runs/run-pg18-vision-observation-20261212/real-observation-manifest.json`.

## Antes da implementação

O diagnóstico e plano foram registrados na [SPEC-0018](../specifications/SPEC-0018-memoria-cientifica.md) antes das alterações. O EventStore tinha records append-only, mas sem índices relacionais próprios para entidades/arestas científicas. PG-09/13 eram parciais, sem RGB/demonstrações revisadas nem trace real de batalha. PG-09 foi posteriormente revalidada como PASS com duas capturas privadas apenas da tela de título; PG-13 continua parcial. A solução mantém o EventStore como fonte append-only e adiciona índices no mesmo DB/namespace. Nenhum atlas de referência ou dado de oráculo foi consultado pelo agente.

## Implementação

- Migration SQLite 001→002 adiciona `knowledge_nodes` e `knowledge_edges`; relações/indexes são atualizados com o record na transação e checados por integridade.
- `KnowledgeGraph` exige handles PG-06 de `agent_knowledge`, modo `VISION_ONLY`, IDs/contextos/variantes, provenance e estado `simulated` explícitos. Escrita genérica de records knowledge é bloqueada para não contornar o indexador.
- Observations, claims, hypotheses, evidence links, experiments, rule revisions, predictions, contradictions, skills, concepts e beliefs têm validador próprio; revisão cria versão imutável. Relações de evidência incluem supports/refutes/inconclusive; versões de conceito preservam alias/split/merge.
- Confidence numérica, pesos/checkpoints, caminhos privados, origem atlas/oráculo e provenance privilegiada são recusados. Regras cross-variant pedem evidência por variante.
- Busca, timeline, rule cards, perguntas e export Markdown saem de registros allowlisted locais. O export informa ausência de dados sem preencher conteúdo inventado.
- SPEC, ADR, dicionário, schema, cobertura e relatório atualizados. CLI `scripts/pg18_knowledge.py` fornece consultas e integridade.

## Evidência visual real (não sintética)

Com autorização do usuário, o mGBA **0.10.5** carregou `firered-runtime.gba` e o save copiados para diretório de execução privado `.local/runs/run-pg18-vision-observation-20261212/`. Os hashes ROM/save das cópias coincidiam com as cópias-base antes de abrir o emulador; ao fechar, o hash do save privado voltou a coincidir com o inicial. O arquivo original da ROM e saves preexistentes não foram alterados. Nenhum conteúdo foi enviado para fora do PC.

A tela de título observada exibe logo Pokémon FireRed, Charizard e o texto “PRESS START”. Capturas nativas mGBA F12:

| Artefato privado | SHA-256 | Dimensão |
|---|---|---:|
| `firered-runtime-0.png` (título com prompt) | `0412fe685b984df9dcd4bb4d1ed0c8812db2197264bb2ae486e70d7114526625` | 240×160 |
| `firered-runtime-1.png` (título sem prompt visível) | `25787832dcfc7dcc14da1464ae68321c0539047f33602418f4f21055ce578c86` | 240×160 |

Na tentativa manual foi pressionado Return, com intenção de enviar Start. A captura posterior ainda exibe o título; a visibilidade do prompt varia entre capturas. Input delivery/frame não foi independentemente instrumentado e a animação não foi controlada. Resultado: inconclusivo. Nenhuma transição para menu/gameplay, mecânica, mapa, encontro ou regra FireRed foi afirmada.

O EventStore `agent_knowledge` privado contém 7 nós, 11 versões, 12 eventos e 7 arestas. Cadeia com relações `derived_from`:

1. Observation `kg-431abd29ff707fc9e6acad4a8d87878abd591028` v1, evento 2;
2. Hypothesis `kg-078cd4d95049a932b2f3a505098d361879074d10` v3, eventos 5/9/12;
3. Experiment `kg-955a5f16fc50767150007f759700c23678307cda` v2, eventos 6/10;
4. RuleRevision `kg-9f96f70df39987b7369a609a1e64c34995327b9f` v2, eventos 8/11.

Os três últimos registros mantêm `status=inconclusive`; links EvidenceLink registram supports e inconclusive. Isso comprova funcionamento da cadeia e preserva a incerteza, não confirma a hipótese de input. Manifest associa os hashes dos PNG, cópia ROM privada e execução sem guardar pixels no grafo. Export determinístico atual do grafo: `.local/knowledge/exports/pg18-real-observation-20261212.md`, 6.109 bytes, SHA-256 `5debeee88db94f7a75d5ab48fea3b773682367b3bb13fc91bdb73982836e084e`.

## Validação executada

Ambiente: Windows PowerShell, Python 3.12.3, SQLite 3.45.1, Ruff 0.16.0; `jsonschema` não instalado.

| Validação | Resultado | Duração |
|---|---:|---:|
| `python -m unittest tests.test_pg18_knowledge -v` | 11 testes passaram; exit 0 | 1.299,80 ms |
| `PYTHONPATH=scripts; python -m unittest discover -s tests` | 190 executados: 189 passaram, 1 skip; exit 0 | 11.755,95 ms |
| `ruff check python/pokegenesis/knowledge.py tests/test_pg18_knowledge.py scripts/pg18_knowledge.py` | exit 0 | 91,21 ms |
| `ruff check --select F python/pokegenesis/event_store.py python/pokegenesis/isolation.py` | exit 0 | 33,19 ms |
| `python -m compileall -q python tests scripts` | exit 0 | 118,73 ms |
| Parse JSON do schema Knowledge Entity | exit 0; `jsonschema` não disponível para validação metaschema | 69,34 ms |
| `python -m pip check` | sem dependências quebradas; exit 0 | 728,96 ms |
| `python scripts/pg18_knowledge.py integrity` após registros reais | PASS: 12 eventos, 12 versões, 7 nós, 7 arestas; exit 0 | 152,29 ms |
| Query CLI timeline real | retornou a cadeia de observação com provenance `simulated=false`; exit 0 | 147,35 ms |
| `git diff --check` | exit 0 | 58,95 ms |
| Conferência de export vazio inicial | SHA-256/bytes coincidiram; exit 0 | 86,73 ms |

Resultados e logs estruturados completos, versões, comandos, durações, exit codes e tentativas corrigidas estão em `.local/runs/run-pg18-validation-final-20261212/`. Um Ruff abrangente incluiu E501 e apontou linhas longas preexistentes em arquivos legados; os arquivos PG-18 novos passam Ruff completo, e F-check nos legados passa. Dois erros iniciais de fixture foram corrigidos antes da execução final.

Revalidação em 2026-12-12: `.venv` Python 3.12.3, SQLite 3.45.1 e Ruff 0.16.0; 11 testes focados e 190 testes workspace (1 skip) passaram; Ruff/compileall passaram. A consulta somente leitura de integridade privada retornou `PASS`: DB `ok`, 12 eventos, 12 record versions, 7 nós e 7 arestas; blobs checked=0. Manifest/logs em `.local/runs/run-pg18-revalidation-20261212/validation-run.json`. Esta revalidação não acrescentou nós, labels ou conclusões de gameplay.

## Critérios e cobertura

| Critério | Estado | Evidência/limite |
|---|---|---|
| KG-01 tipos, scope e provenance versionados | PASS | 11 testes e entidades VISION_ONLY reais/sintéticas devidamente rotuladas |
| KG-02 migration/grafo normalizado | PASS | teste de migração v1→v2; FK/integridade e índices verificados |
| KG-03 consulta isolada/allowlist | PASS | teste de bloqueio atlas/oracle e leitura agent namespace |
| KG-04 revisão, relações, contradições e conceitos | PASS | fixtures sintéticas; real record revision append-only |
| KG-05 timeline/busca/export determinístico | PASS | testes sintéticos e export privado real com hash |
| KG-06 integração e isolamento sem contaminação | PASS | suíte focada + revisão namespace; nenhuma consulta atlas/oráculo |
| REAL-01 observação→hipótese→experimento→regra revisada | PASS para a cadeia; resultado da hipótese **inconclusivo** | 4 nós reais, 11 versões e 7 arestas; sem conclusão de gameplay |
| Cobertura de mecânicas FireRed | NOT_MAPPED | nenhuma regra, mapa ou mecânica promovida a fato |

Cobertura anterior: `agent_knowledge=0`, `observed=0`, denominadores `unknown`. Após esta fase: `agent_knowledge=7 nós` versionados; `observed=0` (namespace separado, sem promoção); nenhuma contagem de mapa/mecânica. Não há fração de cobertura porque denominadores continuam desconhecidos.

## Limitações e retomada

- PG-09 é PASS para o pipeline/título capturado; isso não substitui dataset revisado, ground truth, battle trace nem experiência de gameplay. PG-13 segue PARTIAL. Por isso status global da PG-18 continua PARTIAL.
- A ROM continua identificação local de variante/revisão desconhecida; tela de título sozinha não valida header, região nem compatibilidade.
- Teste de Start é uma única interação manual sem confirmação independente do input ou frame timing. Para transformar em regra aceita, instrumentar input e frames pelo bridge mGBA, conduzir série repetida com controle no-op alinhado, e revisar independentemente a transição.
- `jsonschema` não instalado; schema foi parseado como JSON, sem validar draft metaschema.
- Cobertura do jogo, batalhas, terreno, mapas e movimento continua não mapeada; não houve treino.

Próximo passo: usar captura/loop de input rastreável PG-02/05 e dados visuais humanos revisados PG-09 para repetir o experimento em VISION_ONLY; reabrir PG-18 para nova versão da regra somente com evidência suficiente. Não avançar para descoberta causal autônoma dependente de PG-17/18 enquanto os gates correspondentes estiverem abertos.

## Revalidação de integridade — 2026-12-13

O grafo privado foi verificado em modo leitura pela CLI `integrity`: SQLite `ok`, 12 eventos, 12 record versions, 7 nós e 7 arestas, sem erros; nenhum registro foi adicionado/revisado. Essa verificação confirma consistência do índice, não veracidade das claims. Não consultei atlas de referência nem oracle e não promovi a hipótese inconclusiva.

No `.venv` Python 3.12.3/SQLite 3.45.1: `python -m unittest tests.test_pg18_knowledge -v` passou 11/11 (0,379 s); `python scripts/pg.py test` 343 testes, 1 skip (10,763 s); Ruff focado, compileall, pip check e parse JSON do schema saíram 0. Integridade levou 0,156 s. Logs privados em `.local/runs/run-pg18-followup-20261213/validation.json`. A revalidação não acrescentou evidência de jogo; PG-18 segue PARTIAL.
