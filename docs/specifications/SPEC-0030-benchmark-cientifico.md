# SPEC-0030 — Benchmark científico e ablações

- **Status/data:** PARTIAL / 2026-12-13.
- **Dependências:** PG-20/22/24/25/26/27 PARTIAL. Os reports atuais bloqueiam workers/rewards/policies elegíveis, battle/variant holdouts, modelo FireRed, comparação RL matched-budget e avaliação cega pós-run.
- **Diagnóstico:** há somente um benchmark inicial PG-20 que documenta a ausência de comparação scientist-vs-random; PG-25 avaliador de uma etapa só foi exercitado em fixtures sintéticas; PG-27 tem três chamadas Ollama para protocolo de lineage, um seed, sem gameplay. Não há protocolo PG-30 versionado, manifest de benchmark, plano de ablações, holdout independente elegível, harness de jogo ou resultados FireRed. A cobertura permanece `observed=0/unknown`.
- **Ambiente:** Windows 11, Python 3.12.3; `.venv` tem Gymnasium e NumPy; Torch e Stable-Baselines3 não estão instalados. CPU/i5-12400 e GPU/Radeon são inventários antigos de PG-28, não condição suficiente para avaliação. O checkout não tem `pyproject.toml` na raiz; as ferramentas/scripts são geridos pelo repo.
- **Falhas de inspeção:** um comando de busca inicial acionou uma opção de formato inválida do `rg`; tentativa de ler `pyproject.toml` na raiz recebeu arquivo ausente. Prompt correto `prompts/PG-30-benchmark.md` foi lido. Nenhuma execução de jogo ou edição ocorreu nessa inspeção.

## Plano e escopo

1. Versionar hipóteses concorrentes, grupos-alvo, métricas, denominadores, custos, múltiplas seeds e orçamento comum como plano bloqueado; não chamar isso de pré-registro elegível sem task/holdout.
2. Definir schemas strict para protocolo, grupos/ablations, orçamento pareado, separação train/dev/holdout, resultados e preflight.
3. Implementar validator fail-closed para invariantes metodológicos e CLI de prontidão que lê apenas status/docs versionados; não abrir ROM, `.local` datasets, modelo, frames ou oracle.
4. Registrar readiness local com código/config hashes, dependências, blockers e `benchmark_started=false`; nenhuma métrica ou amostra de jogo será produzida por este comando.
5. Criar reprodução, resultado bloqueado e benchmark cards sem inventar outcomes; preservar lacunas e condições de retomada.
6. Atualizar índice de SPECs, status, cobertura e relatório.

## Gates

| Gate | Critério |
|---|---|
| PRE-01 | perguntas refutáveis, grupo/controle, outcome primário, métrica/unidade/denominador, exclusões e stopping rule versionados |
| BAL-01 | grupos elegíveis usam mesmas seeds e teto de ações/frames/wall-time; custo de branches é contabilizado |
| SPLIT-01 | train/dev/holdout privados, disjuntos por episódio e variante, com commitment e controle de acesso |
| SEP-01 | visão do agente separada do evaluator/gabarito; holdout só aberto após run fechado |
| STAT-01 | regras para missing/unknown/censored, multiplicidade, incerteza e poder declaradas antes dos dados |
| REPRO-01 | manifest/CLI reproduzem protocolo; IDs, código/config e outputs hash-linked |
| REAL-01 | benchmark executado em dados de jogo elegíveis com todos gates e múltiplas seeds; preserva falhas |
| ABLA-01 | ablações são matched-budget e removem um componente sem alterar outros fatores relevantes |

## Estado inicial e restrições

O plano pode ser construído e validado como software, mas a fase não pode alegar demonstrar diferencial ou generalização enquanto os gates de dados/policy/evaluator forem BLOCKED. Run synthetic ou teste de schema não conta como baseline científico. Não haverá treino longo nem chamada LLM como substituto de política de jogo. Teste auxiliar de scheduler/estatística permanecerá rotulado synthetic.

## Estado final dos gates

| Gate | Estado | Evidência |
|---|---|---|
| PRE-01 | PARTIAL | três perguntas, grupos e métricas definidos em draft; task, outcome rule e mínimo efeito ainda não elegíveis |
| BAL-01 | PARTIAL | cinco seeds e tetos comuns registrados como candidatos; nenhuma comparação executou |
| SPLIT-01 | BLOCKED | listas train/dev/holdout vazias; sem commitment/variantes elegíveis |
| SEP-01 | BLOCKED | evaluator pós-run independente não implementado |
| STAT-01 | PARTIAL | regras de unknown/censura/multiplicidade registradas; poder/estimativa de tarefa não disponíveis |
| REPRO-01 | PASS (preflight) | CLI valida protocolo e cria report privado com commit/config/source hash; sem executar grupo |
| REAL-01 | BLOCKED | preflight exit 3, `eligible=false`, `benchmark_started=false`; dependências PG-17/20/22/24/25/26/27 PARTIAL |
| ABLA-01 | BLOCKED | oito grupos/treatment/ablation declarados como BLOCKED; nenhum componente testado comparativamente |

**Status final:** PARTIAL. A fase entrega protocolo de pesquisa draft, schema, validator, group cards, reprodução e readiness audit. Não entrega um benchmark elegível nem conclusões experimentais.
