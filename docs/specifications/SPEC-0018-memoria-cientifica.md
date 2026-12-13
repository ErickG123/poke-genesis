# SPEC-0018 — Memória científica e grafo de conhecimento

- **Fase/status/data:** PG-18 / PARTIAL / 2026-12-12
- **Base:** PG-17 `04f0d1f` commitada e enviada a `origin/main`; árvore limpa no início.
- **Dependências:** PG-04 PASS, PG-06 PASS, PG-09 PASS, PG-13 PARTIAL. Implementação validada; observação visual real restrita à tela título foi obtida, mas o experimento de input é inconclusivo e PG-13 permanece PARTIAL.

## Diagnóstico antes da implementação

EventStore possui record versions append-only, IDs opacos, eventos encadeados e namespaces físicos por ACL PG-06, mas tipos de record limitados a `knowledge`, `hypothesis`, `observation`, `experiment` etc. Relações de conhecimento não têm tabelas relacionais próprias. `agent_knowledge` é acessível a role agent/researcher, enquanto `reference_atlas` e `oracle_eval` não são consultáveis por agent. PG-09 e PG-13 fornecem contratos/parsers sintéticos, sem dataset RGB humano revisado, observações de jogo ou battle traces reais; o atlas de agente permanece vazio/unknown. No diagnóstico inicial, nenhum conteúdo de ROM/save nem atlas/oráculo foi consultado. Após a implementação, foi carregada somente cópia privada para observação visual da tela título; nenhum namespace de referência/oráculo foi consultado.

Ambiente observado: Windows PowerShell, Python 3.12.3, SQLite 3.45.1, EventStore schema v1 no código. Sem dependência `jsonschema`. Proposta: migration aditiva v2 no DB do namespace, com índices normalizados `knowledge_nodes` e `knowledge_edges`; record versions/EventStore seguem fonte append-only. Migration deve atualizar bases v1 sem apagar dados e ser validada com DB temporário. Nós guardam ponte para o record version; edges aceitam alvo local de node ou ref opaca externa (evento/frame/artifact) sem ler namespaces proibidos.

## Plano e critérios de aceite

1. Definir contratos versionados e validadores para Observation, Claim, Hypothesis, EvidenceLink, Experiment, RuleRevision, Prediction, Contradiction, Skill, Concept e Belief como subtipos de `knowledge`; IDs por variante/contexto; versões append-only.
2. Criar migração v2 idempotente e tabelas normalizadas read-only/append-only com índices de entidade, variante, contexto, fonte, relation e timestamp; validar FK/integridade/migração v1→v2.
3. Implementar KnowledgeGraph que requer `NamespaceHandle` agent_knowledge autorizado; query allowlisted; nunca expor atlas de referência/oráculo; rejeitar provenance privilegiada e modos não permitidos.
4. Implementar revisão por nova versão, supports/refutes/inconclusive, contradições, conceitos com aliases/provisional label e split/merge, memória episódica/espacial/semântica/procedural e regras por variante. Cross-variant precisa evidência de validação em cada variante; modelo/checkpoint não entra como conhecimento explícito.
5. Gerar busca, timeline, rule cards, enciclopédia e perguntas abertas deterministicamente a partir de registros existentes. Export vazio declara “sem registros”; não inventar conteúdo.
6. Testar identidade, validação, histórico, relação, contaminação, queries allowlisted, migração, export, integridade e redaction com fixtures próprias marcadas synthetic.
7. Atualizar dicionário, schemas, ADR, SPEC index, cobertura, status e relatório com comandos/versões/duração/exit/artefatos.

| ID | Critério | Aceite previsto |
|---|---|---|
| KG-01 | Tipos científicos versionados/provenance/scope | testes de contrato sintéticos; nenhum registro de jogo alegado |
| KG-02 | Grafo normalizado com relações e migrations | FK, integridade, append-only e migração v1→v2 provados em fixture |
| KG-03 | Queries allowlisted e isolamento epistemológico | teste agent não lê/escreve atlas/oracle; provenance ref/oracle bloqueada |
| KG-04 | Revisão/contradições/conceitos/versioning | revisão imutável, aliases/split/merge sem apagar histórico |
| KG-05 | Export e timeline determinísticos | checksum/links por IDs e saída reproduzível |
| REAL-01 | Cadeia real observação→hipótese→experimento→regra revisada | PASS para persistência/rastreabilidade da cadeia inconclusiva: manifest privado, 4 nós, versões e arestas verificadas. Nenhuma regra de gameplay aceita. |

## Limites

Nenhum número de confidence será tratado como probabilidade sem método de calibração e amostra registradas. Operação de agente cego só terá leitura do próprio `agent_knowledge` e `observed_atlas` permitido pelo PG-06; reference/oracle ficam bloqueados. Migrations são aditivas. A evidência real desta fase está restrita à tela título FireRed; não afirma mecânica, gameplay, treino ou generalização cross-variant.

## Histórico

- 2026-12-12: diagnóstico, ambiente, dependências parciais, escopo, plano e critérios registrados antes de alterações de código. PG-17 `04f0d1f`; sem acesso à ROM/save ou atlas/oracle.

## Resultado real após implementação

- mGBA 0.10.5 carregou a cópia privada em `.local/runs/run-pg18-vision-observation-20261212/`; duas capturas nativas de 240×160 e hash SHA-256 estão no manifest privado. Não foram selecionadas ROM/save originais. Hash do save privado após encerrar mGBA coincidiu com o hash da cópia antes do teste.
- Captura observada: logotipo FireRed, Charizard e prompt PRESS START. Uma interação manual Return, pretendida como Start, não demonstrou transição: captura posterior ainda mostra o título e o prompt varia entre imagens. O mapeamento/entrega do input e frame timing não foram confirmados independentemente.
- Run `run-pg18-vision-observation-20261212`, modo VISION_ONLY, `simulated=false`. Observation, Claim, Hypothesis, Experiment, EvidenceLinks e RuleRevision estão no DB privado agent_knowledge. A cadeia de nós e versões/arestas é recuperável; hipótese e regra estão inconclusivas. Não há observação de mapa/mecânica promovida a `observed`.
- A captura F12 do mGBA já é evidência observada, não fixture; testes automatizados permanecem sintéticos e marcados como tal.

### Resultado dos critérios

| Critério | Resultado | Evidência |
|---|---|---|
| KG-01..KG-06 | PASS | 11 testes PG-18, suite workspace, CLI timeline/integrity e export hash descritos em `docs/reports/PG-18-report.md` |
| REAL-01 | PASS para cadeia auditável; resultado científico inconclusivo | 4 IDs vinculados por `derived_from`, revisões append-only, PNGs e manifest privado |
| Promoção de regra FireRed | INCONCLUSIVE | uma interação manual, sem input telemetry, controle temporal ou transição confirmada |

A SPEC mantém status geral PARTIAL: PG-09 e PG-13 continuam parciais e não existe regra de jogo aceita a partir de gameplay.

## Histórico

- 2026-12-12: observação real de tela título; experimento único de Start sem transição confirmada; cadeia registrada e revisada como inconclusiva. Detalhes e hashes em relatório e manifest privado.
- 2026-12-13: integridade somente leitura confirmou DB ok, 12 eventos/versões, 7 nós e 7 arestas; sem escrita nova, consulta de atlas/oracle ou promoção de regra. 11 testes PG-18 e suíte 343/1 skip passaram. Hipótese de título continua inconclusiva, sem novo fato de gameplay. Run privado `run-pg18-followup-20261213`.
