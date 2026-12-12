# SPEC-0006 — Isolamento científico e modos de acesso

- **Fase:** PG-06
- **Status:** PASS
- **Data:** 2026-12-12
- **Dependências:** PG-02 PASS, PG-04 PASS, PG-05 PASS; PG-05 commit/push `968d3f5eb30cbbee0790a1996cee8174cfac7096`.
- **Escopo:** contratos explícitos para VISION_ONLY, VISION_ORACLE_REWARD, HYBRID e ORACLE_ANALYSIS; projeção allowlist do contexto do agente; separação por processo e namespace com autorização da aplicação; provenance do reward; trilha e invalidação por vazamento; threat model e matriz de campos.

## Diagnóstico antes da implementação

- Repositório `main` sincronizado com `origin/main` após commit/push da PG-05; sem alterações pendentes no início da fase.
- Ambiente observado: Windows PowerShell, Python 3.12.3, Git 2.40.0.windows.1. A aplicação PG-05 usa Python local por stdin/stdout NDJSON; PG-04 usa `sqlite3` stdlib. Não há `pyproject.toml` nem `requirements.txt`; esta fase não introduz dependência Python externa.
- PG-03 `SessionManager` distingue sessão manual/agente/replay, mas seu `metadata` é livre, o manifesto inclui esse objeto integralmente e não registra `access_mode` nem provenance de reward. A interface do emulador entrega pixels e controles, sem leitura de memória.
- PG-04 `EventStore` aceita um diretório de armazenamento e oferece leitura geral; `access_namespace` classifica apenas blobs. A migration mantém uma base por instância, sem ACL de namespace. Não existem serviços de agente, `info` de ambiente, reward ou processo avaliador implementados.
- `.local/oracle` existe no ambiente; seu conteúdo não foi listado nem lido. Nenhum dado privilegiado será usado como fixture; os testes de vazamento usarão canários sintéticos próprios.
- Namespaces científicos estão vazios/desconhecidos conforme cobertura. Esta fase valida a infraestrutura de acesso e não cria mapa, knowledge, reward, benchmark ou treino.

## Intenção e contratos

Modos de execução são distintos de `SessionMode` (manual/agent/replay):

- `VISION_ONLY`: observação RGB8 e histórico de ações; reward ausente ou derivado exclusivamente de pixels/objetivos intrínsecos com provenance `intrinsic_visual`. Nenhum campo privilegiado em observação, `info`, log, ferramenta ou metadado.
- `VISION_ORACLE_REWARD`: mesmos pixels/histórico e somente o canal de reward privilegiado declarado, carimbado `privileged_oracle_reward`; não libera score, mapa ou rótulo ao agente.
- `HYBRID`: pixels/histórico mais campos escalares explicitamente allowlisted em configuração versionada, cada um com origem/provenance privilegiada. Deny by default.
- `ORACLE_ANALYSIS`: papel de avaliador pós-episódio com contrato e processo separados; nunca é modo de agente competidor nem produz observação para o agente.

IDs e hashes de ROM, título/código de jogo, nomes de ROM/variante, seeds identificáveis, paths privados, labels de atlas, offsets, snapshots/saves, scores de avaliação, prompts/respostas de oráculo, debug/info, logs privilegiados, caches e embeddings derivados são proibidos no payload do agente em VISION_ONLY. IDs públicos são opacos. O contrato separa proveniência do input, reward e campos híbridos. Runs contaminadas recebem status `INVALID_LEAKAGE`, motivo e referências de auditoria; nunca entram em benchmark.

Namespaces físicos: `reference_atlas`, `observed_atlas`, `agent_knowledge`, `oracle_eval`, cada qual em diretório/DB isolado. A autorização da aplicação define papéis e operações; o worker do agente só recebe payload tipado allowlisted e não recebe caminho/handle/endpoint privilegiado. A separação em processos e arquivos sob a mesma conta Windows **não é sandbox de segurança forte**: código malicioso com o mesmo usuário pode ler outros arquivos do usuário. Isso será declarado no threat model.

## Requisitos testáveis e aceite

| ID | Critério | Evidência prevista |
|---|---|---|
| ISO-01 | Modos versionados, reward provenance e run card obrigatório | schema JSON, validação Python e integração com manifesto/sessão |
| ISO-02 | Projeção fechada VISION_ONLY e contratos separados para os quatro modos | campos estranhos/privilegiados são rejeitados; visão recebe apenas pixels/histórico e reward permitido |
| ISO-03 | Isolamento físico e ACL da aplicação por namespace/papel/operação | roteador fixa caminhos; agente não abre reference/oracle; evaluator só após episódio |
| ISO-04 | Boundary do agente em subprocesso fixo sem path/endpoint privilegiado | worker NDJSON tipado, ambiente/argv examináveis e teste subprocesso sintético |
| ISO-05 | Testes adversariais de vazamento e contaminação | canários sintéticos em metadata, filename, logs, API info, reward, prompt, cache, tool e embeddings; run leakada inválida |
| ISO-06 | Threat model, matriz de campos, SPEC, ADR, cobertura, status e relatório | documentação versionada e critérios item a item, limitações sem sandbox forte |

## Plano

1. Implementar contratos de modo/provenance, projector strict allowlist e schemas separados para agente e avaliador.
2. Ligar o `SessionManager` a `access_mode`, provenance, action history projetável e estado terminal de contaminação, mantendo `SessionMode` independente.
3. Implementar autorização de papéis e roteamento de quatro namespaces físicos sem paths fornecidos pelo agente; impedir leituras privilegiadas no fluxo agent.
4. Implementar worker/broker local com protocolo bounded e testes subprocesso, sem simular decisão/inferência de modelo.
5. Escrever testes adversariais unitários, integração e regressão com canários sintéticos para as superfícies listadas.
6. Executar validações locais; atualizar ADR, threat model, matriz, índices, cobertura, `docs/STATUS.md` e relatório; parar na PG-06.

## Segurança, riscos e rollback

- Não há agente visual, Gymnasium, reward service, atlas ou oráculo em operação; testes de processo/ACL demonstram a fronteira do contrato, não segurança de um modelo ou sandbox do sistema operacional.
- Acesso de mesma conta, administrador, depurador de processo, cópia direta dos arquivos ou código comprometido pode contornar ACL Python; avaliação privilegiada não deve ocorrer no processo/episódio competitivo.
- Payload de pixels pode revelar conteúdo observável legitimamente. Allowlist não é classificador semântico de imagens nem controle contra inferência visual.
- Não ler nem alterar `.local/oracle`, ROM, savestates, modelos ou artefatos privados. Rollback reverte somente código/docs PG-06, preservando todos os dados locais.

## Histórico

- 2026-12-12: diagnóstico, estado de dependências, riscos, plano e critérios definidos antes da implementação. Nenhuma execução de agente, avaliação ou treinamento foi alegada.
- 2026-12-12: contratos, schemas, ACL de aplicação, stores isolados, workers de protocolo sintéticos e integração de manifesto/sessão implementados. O gate de avaliador exige manifesto COMPLETED, elegibilidade positiva, modo agent/replay e hash de manifesto estável; contaminação revoga a capacidade. Ver validações e limites item-a-item em `docs/reports/PG-06-report.md`.

## Aceite PG-06

| ID | Resultado | Evidência |
|---|---|---|
| ISO-01 | PASS | `session-access.schema.json`, run card aninhado `access_control`, provenance no action event; testes de sessão |
| ISO-02 | PASS | schemas fechados agente/evaluator, projectors e validadores para os quatro modos; testes de campos adversariais e reward |
| ISO-03 | PASS | quatro diretórios/DBs distintos e router por papel/operação; testes de leitura/escrita negada e capability pós-episódio |
| ISO-04 | PASS (harness de protocolo) | subprocessos isolados por diretório temporário, `-I -S`, env mínimo, stdin/stdout limitado; teste inspeciona argv/env/cwd. Não há agente/evaluator/modelo executável |
| ISO-05 | PASS (canários sintéticos) | canários de `info`, prompt, logs, filename, cache, embeddings, ferramentas, score, reward e namespace; invalidação e revogação de token verificadas |
| ISO-06 | PASS | threat model, matriz, ADR, cobertura, status e relatório PG-06 atualizados |

**Limite do aceite:** PASS cobre contratos e infraestrutura de isolamento em testes sintéticos, não comportamento de modelo nem segurança contra leitura direta por processo na mesma conta. Nenhum treinamento, benchmark de jogo ou avaliação real ocorreu.
