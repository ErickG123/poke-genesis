# SPEC-0019 — Hipóteses e descoberta causal

- **Fase/status/data:** PG-19 / PARTIAL / 2026-12-12
- **Dependências:** PG-17 PARTIAL e PG-18 PARTIAL. PG-17 agora fornece BranchManager A/B/no-op real em uma âncora, com replay exato dependente; ainda faltam observações independentes revisadas para causalidade. PG-18 só contém uma observação de tela de título com cadeia inconclusiva.
- **Diagnóstico:** não há eventos estruturados de ação/resultado de jogo, amostras independentes, nem dados reais elegíveis para gerar uma hipótese de mecânica. Python `.venv` 3.12.3; implementação deve usar stdlib e preservar o EventEnvelope. Nenhuma ROM/save/atlas/oráculo será consultado.
- **Limite da fase:** motor contract-first que transforma eventos explícitos não privilegiados em propostas associativas testáveis, planeja intervenções pré-registradas e analisa contagens proporcionais com incerteza. Sem runner de jogo PG-17 disponível; não produzir descoberta causal real, hipótese de gameplay confirmada ou resultado de treino.

## Plano

1. Definir DSL imutável de hipótese com antecedente/contexto/intervenção/outcome, alternativa, hipótese nula, controles, confundidores, tamanho mínimo do efeito, budget e regra de parada.
2. Gerar pares candidatos determinísticos de eventos action/outcome coobservados, apenas em VISION_ONLY, fonte observada, execução real, sem proveniência privilegiada; rótulo sempre association_candidate/proposed.
3. Ordenar por campos de informação/novidade/custo/viabilidade explicitamente fornecidos, com unidades e aviso de heurística; informação esperada desconhecida continua null, sem probabilidades fabricadas.
4. Validar protocolos randomizados, controle, confounders, replicações independentes, budgets finitos, missingness e parada pré-registrada.
5. Avaliar proporções dos grupos por intervalo score Wilson/Newcombe (95% configurável) e limiar de efeito mínimo. Somente status supported/refuted se protocolo e poder mínimo passarem; caso contrário inconclusive. Sem dados suficientes, manter unknown.
6. Adicionar API/CLI local, schemas, cards/protocolo/análise, e testes sintéticos que não entram em cobertura do jogo.
7. Atualizar status/cobertura/relatório; validação real GAME-01 permanece BLOCKED até PG-17 dispor de worker/branches reais e receber observações humanas revisadas.

## Critérios de aceite

| ID | Critério | Evidência |
|---|---|---|
| HYP-01 | DSL de hipótese refutável, versionada, rastreável | schema/API/testes |
| CAND-01 | candidatos reprodutíveis, association-only; input privileged/synthetic recusado | testes positivos e adversariais |
| RANK-01 | ordenar por componentes declarados; null preservado e sem score probabilístico inventado | teste determinístico |
| EXP-01 | protocolo pre-registrado com intervenção, controle, randomização, confounders, amostra/budget e stop-rule | validator/tests |
| STAT-01 | efeito e incerteza reportados; missingness/replicação/multiplicidade explícitos; fail-closed | fixtures sintéticas identificadas |
| GAME-01 | hipótese gerada de observação real, experimento executado e conclusão replicada | BLOCKED sem worker/dados/labels reais independentes |

## Histórico

- 2026-12-12: diagnóstico/plano anteriores à implementação; nenhuma entrada elegível de gameplay localizada; limites e critérios registrados.
- 2026-12-12: engine determinístico stdlib, proposta associativa, protocolo randomizado hash-bound, análise Wilson/Newcombe, CLI e schemas implementados; todas as entradas de teste são marcadas `simulated=true`.
- 2026-12-13: recheck dos contratos: 16 testes PG-19 e suíte atual 343/1 skip; Ruff, compileall, pip check e parse dos três schemas passaram. Nenhum evento/experimento real elegível; GAME-01 segue BLOCKED e cobertura observada permanece inalterada. Tentativas iniciais de harness/import estão preservadas no run privado.

## Execução e aceite

| Critério | Estado observado |
|---|---|
| HYP-01 | PASS em contratos e teste sintético; sem hipótese real |
| CAND-01 | PASS no modo sintético explicitamente marcado e rejeição de synthetic/privileged no caminho normal; zero evento elegível do jogo |
| RANK-01 | PASS com ordenação determinística e expected-information unknown preservado |
| EXP-01 | PASS em randomização equilibrada por réplica, budgets finitos e hash do protocolo; nenhum experimento executado |
| STAT-01 | PASS em fixtures conhecidos para suporte/refutação/inconclusivo, missingness e correção Bonferroni; sem métrica empírica de FireRed |
| GAME-01 | BLOCKED: worker no-op existe, mas faltam branches A/B reais, eventos de jogo revisados e replicações independentes |

Validação: 16 testes focados; suíte workspace 206 testes/1 skip; Ruff focado, compileall, parse JSON dos três schemas e smoke CLI sintético passaram. Logs completos em `.local/runs/run-pg19-complete-20261212/validation-run.json` (privado). Parsing valida sintaxe JSON; nenhum validador externo de JSON Schema foi executado.
