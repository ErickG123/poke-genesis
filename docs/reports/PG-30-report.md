# Relatório PG-30 — Benchmark científico e ablações

- **Status:** PARTIAL; avaliação real BLOCKED.
- **Data:** 2026-12-13.
- **SPEC/ADR:** [SPEC-0030](../specifications/SPEC-0030-benchmark-cientifico.md), [ADR-0029](../adr/ADR-0029-benchmark-readiness-before-execution.md).
- **Artefatos:** [protocolo](../benchmarks/PG-30-protocol.md), [group cards](../benchmarks/PG-30-group-cards.md), [resultados NOT RUN](../benchmarks/PG-30-results.md), [reprodução](../benchmarks/PG-30-reproduction.md), [readiness run card](../benchmarks/PG-30-readiness-run-card.md); schemas protocol e readiness em `packages/contracts/schemas/v1/`.
- **Dependências:** PG-17/20/22/24/25/26/27 permanecem PARTIAL.

## Diagnóstico e decisão

PG-20 ainda não tem worker e comparação scientist-vs-random com budget matched. PG-22 não tem batalha/holdout. PG-24 não tem variante real jogável/split privado. PG-25 não tem transições observadas e holdout por episódio/variante. PG-26 não tem política RL elegível/tarefa comum. PG-27 executou protocolo local de lineage, não gameplay, sem holdout ou replicação independente. As fases anteriores registram `observed=0/unknown`.

Como não há tarefa de jogo, holdout independente e avaliador isolado, iniciar braços ou calcular scores não seria interpretável. ADR-0029 limita a implementação desta fase à protocolização e readiness fail-closed. O código não acessa ROM, saves, frames, datasets, modelos ou oracle e não inicia agente, emulador, treino ou benchmark.

Uma inspeção inicial tentou ler `pyproject.toml` na raiz, que não existe; a busca de arquivos inicial também forneceu uma opção de formato inválida ao `rg`. A estrutura existente de `python/`, `scripts/` e toolchain do repositório foi então inspecionada corretamente. Nenhuma edição ou acesso ao jogo ocorreu antes do diagnóstico.

## Entrega de software

- `configs/benchmarks/PG-30-benchmark-v1.json` define três perguntas draft; nove grupos planejados (random, rules-only, RL, scientist completo, quatro ablações e um grupo separado para prior LLM); cinco seeds candidatas; budgets provisórios iguais; métricas, unidades, numeradores/denominadores, unknown policy, auditoria leakage, exclusões e stopping rules.
- O protocolo está `draft_blocked`; nenhum grupo está pronto. A task/success rule, mínimo efeito prático, power/variance, splits e commitment holdout ainda não existem. As seeds e tetos são propostas declaradas, não runs ou observações.
- `packages/contracts/schemas/v1/pg30-benchmark-protocol.schema.json` descreve o contrato versionado. `python/pokegenesis/benchmarking.py` verifica modo, grupos únicos/obrigatórios, seeds distintas, campos de budget, split disjunto, métricas denominadas, isolamento pendente e estado `NOT_RUN` fail-closed.
- `scripts/pg30_benchmark.py preflight` lê protocolo, `docs/STATUS.md` e reports de dependência, registra versões/packages importáveis, commit e hash de fontes, blockers e ausência de acesso ao jogo. Escreve um readiness JSON único somente em `.local/runs/`; retorna exit 3 quando BLOCKED. Não é um runner de avaliação.
- O relatório não cria tabela de scores nem plot porque não há resultado científico. Os group cards são planos com status BLOCKED, não benchmark manifests executados.

## Readiness run

- **Run ID:** `run-pg30-readiness-final2-20261213`.
- **Comando:** `python scripts/pg30_benchmark.py preflight --run-id run-pg30-readiness-final2-20261213`.
- **Exit/duração:** exit 3 esperado, aproximadamente 0,6 s. JSON resumo: BLOCKED, `eligible=false`, `benchmark_started=false`, `training_started=false`, `blocker_count=19`.
- **Data/hashes:** `2026-12-13T06:42:28.221720Z`; config SHA-256 `27fa9547fe2eeab794d09dc5f16599dbf0494cba34c4badfddc77845d5b44db8`; conteúdo de fontes/config/schema `32753695ee452e22df5895546e8a41571924890ca0eca356cec433214d1e14ec`; commit base `ba51e92a12c49ae87333a97252d3732d6181dfea`.
- **Ambiente do preflight:** Windows 11 build 26300, Python 3.12.3 global; NumPy importável, Gymnasium/Torch/SB3/SciPy/jsonschema não. `.venv` separado contém Gymnasium/NumPy, não Torch/SB3. Nenhuma dependência foi instalada.
- **Acesso:** manifest privado confirma ROM/save/frames/datasets/models/oracle=false; sete reports de dependência presentes; nenhuma saída de benchmark.
- **Artefato completo:** `.local/runs/run-pg30-readiness-final2-20261213/readiness.json`, ignorado pelo Git.

Os 19 blockers incluem status PARTIAL das sete dependências, task/dataset/worker ausentes, gates específicos de battle/variant/RL/world-model/transfer, falta de evaluator isolado, compromisso holdout ausente e avaliação cega não implementada.

## Validação

Windows 11, Python 3.12.3, Ruff 0.16.0. Validação executada em 2026-12-13:

| Comando | Resultado |
|---|---|
| `$env:PYTHONPATH='python'; python -m unittest discover -s tests -p 'test_pg30_benchmarking.py' -v` | 6 testes, exit 0; 0,124 s; testa somente contratos/readiness |
| `python scripts/pg.py test` | 318 testes, 2 skips, exit 0; 10,193 s |
| `ruff check python/pokegenesis/benchmarking.py scripts/pg30_benchmark.py tests/test_pg30_benchmarking.py` | exit 0 |
| `python -m py_compile python/pokegenesis/benchmarking.py scripts/pg30_benchmark.py tests/test_pg30_benchmarking.py` | exit 0 |
| Parse JSON do config + dois schemas PG-30 | exit 0; validação metaschema não executada porque `jsonschema` não está instalado no interpreter do preflight |
| `python scripts/pg30_benchmark.py preflight --run-id run-pg30-readiness-final2-20261213` | exit 3 esperado, BLOCKED; nenhum benchmark/training iniciado; repetir run ID retorna exit 2 e deixa o relatório byte-idêntico |

A primeira rodada Ruff apontou `noqa` inerte/import order; foi removida e os imports de teste foram carregados via path de arquivo para manter a coleta reprodutível. Testes focados passaram antes e depois dessa correção. Uma tentativa do `rg` e leitura do `pyproject.toml` inexistente estão registradas como falhas de inspeção, sem efeito no projeto. Não houve falha/score de um grupo científico porque grupo algum foi executado.

## Cobertura, gates e retomada

- Antes/depois: `observed=0/unknown`; nenhum episódio, transição, claim, resultado oracle ou modelo foi adicionado.
- PRE-01, BAL-01, STAT-01: PARTIAL (rascunho/documentação, sem task eligible).
- REPRO-01: PASS somente para validação/readiness de software.
- SPLIT-01, SEP-01, REAL-01, ABLA-01: BLOCKED.
- **Resultados do benchmark:** NOT RUN; não existe média, dispersão, intervalo, curva, métrica ou claim de ganho.

Para destravar: validar worker PG-17, selecionar tarefa visual e success rule, construir dados observados VISION_ONLY e variantes/holdout disjuntos, registrar política RL e baseline, implementar evaluator pós-run com isolamento verificado, fixar orçamento/seed/order/estatística/power a partir da tarefa e auditar leakage antes do primeiro resultado. Só então converter o draft em preregistro de uma tarefa e executar todas as seeds/grupos com falhas preservadas.
