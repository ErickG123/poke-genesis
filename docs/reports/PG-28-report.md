# Relatório PG-28 — Treinamento paralelo e gerenciamento de recursos

- **Status:** PARTIAL.
- **SPEC/ADR:** [SPEC-0028](../specifications/SPEC-0028-treinamento-paralelo.md), [ADR-0027](../adr/ADR-0027-windows-spawn-resource-scheduler.md).
- **Evidências:** [resource report](../training/PG-28-resource-report.md), [parallel run card](../training/PG-28-parallel-run-card.md); raw/private artifacts em `.local/runs/`.
- **Dependências:** PG-15, PG-17 e PG-20 seguem PARTIAL. O preflight de PG-15 bloqueou treino real.

## Entrega

- `python/pokegenesis/training_parallel.py`: scheduler por prioridade e ID, Windows `spawn`, seeds derivadas, reservations finitas, tentativa isolada por pasta, event journals hash-linked, pause/resume/cancel cooperativos, heartbeat, restart cap e validação explícita de manifests/resultados sintéticos.
- Apenas três tipos de worker synthetic estão registrados: probe bounded, falha intencional e crash uma vez. Nenhum worker de treinamento, jogo, ROM, save ou oráculo está disponível.
- `scripts/pg28_resource_smoke.py` executa o smoke local com três processos e limites seguros. `parallel-worker.schema.json` e `parallel-run.schema.json` especificam manifests/summary.
- `/training` agora é Training Arena local read-only para importar `run-summary.json`. Ela mostra workers, reservas e status dos journals declarados pelo scheduler e deixa claro que o import não inicia treinamento.

## Resultado real de infraestrutura

`run-pg28-parallel-final2-20261213`: comando `python scripts/pg28_resource_smoke.py --run-id run-pg28-parallel-final2-20261213`; exit 0; duração 0,859 s; 2 slots concorrentes; 3 workers; 27 eventos pai. Run status `completed_with_failures` é esperado: o worker `worker-bravo` recebeu falha intencional, foi reiniciado uma vez e permaneceu falho; `worker-charlie` simulou crash no attempt 0 e completou no attempt 1; `worker-alpha` completou cinco passos de checksum sintético. Cinco manifests e cinco journals por tentativa foram revalidados; o chain head pai é `ff91f7fc66ca45d8dc76dd0159cfac012c3c73f6c6de11878273f28d8a69df03`.

O snapshot reportou 12 logical processors, 16.908.730.368 bytes RAM total / 7.730.585.600 disponíveis, 36.802.064.384 bytes livres no volume e GPU AMD Radeon RX 6600. CPU utilization, GPU utilization e VRAM ficaram `null`. O run usou reservas máximas de 2 CPU units, 268.435.456 bytes RAM e 2.097.152 bytes disco. São números de um probe sintético e não throughput RL.

`python scripts/pg15_model_registry.py preflight .local/runs/run-pg28-parallel-final2-20261213/preflight-input.json` retornou `BLOCKED`, exit 3, `eligible=false`, `training_started=false`, com nove blockers de task, dataset, reward, environment, framework, hashes, hardware, seeds e budgets. Nenhum treino foi iniciado.

## Validação

Ambiente Windows 11, Python 3.12.3, Ruff 0.16.0, Node 24.18.0/npm 11.5.2. Resultados de 2026-12-13:

| Comando | Resultado |
|---|---|
| `python scripts/pg.py test` | 310 testes, 2 skips, exit 0; 11,917 s |
| `$env:PYTHONPATH='python'; python -m unittest discover -s tests -p 'test_pg28_parallel_scheduler.py' -v` | 5 testes, exit 0 |
| `ruff check python/pokegenesis/training_parallel.py scripts/pg28_resource_smoke.py tests/test_pg28_parallel_scheduler.py` | exit 0 |
| `python -m py_compile python/pokegenesis/training_parallel.py scripts/pg28_resource_smoke.py tests/test_pg28_parallel_scheduler.py` | exit 0 |
| `npm test -- --watch=false` (`apps/desktop/`) | 4 arquivos, 10 testes, exit 0 |
| `npm run build` / `npm run lint` (`apps/desktop/`) | exit 0 |
| Parse dos dois schemas JSON paralelos | exit 0; sintaxe JSON verificada, metaschema draft não executado porque `jsonschema` não está instalado |
| `python scripts/pg28_resource_smoke.py --run-id run-pg28-parallel-final2-20261213` | exit 0; run 0,859 s; processos synthetic reais |
| `python scripts/pg15_model_registry.py preflight .../preflight-input.json` | exit 3 esperado; treino `BLOCKED`, não iniciado |
| `npm run format:check` (`apps/desktop/`) | exit 1; aponta dois templates HTML desta fase e três arquivos da feature Vision preexistente; build e lint passam |

As primeiras tentativas dos testes PG-28 falharam em três pontos: heartbeats não alcançavam o callback de controle; o teste de journal esperava erro em `write_text` e não no verificador; a asserção de PID não contabilizava o restart de falha intencional. Os defeitos/casos foram corrigidos e a suíte focada e workspace final passaram. Uma busca inicial usou nomes errados para os documentos PG-28, e uma tentativa de parse dos schemas usou caminho relativo errado; os caminhos corretos foram executados depois. O primeiro smoke `run-pg28-spawn-isolation-20261213` permanece privado com fingerprint pré-final; o run citado aqui é o final após os ajustes de código.

## Cobertura, estado e retomada

Antes/depois: `observed=0/unknown`; zero episódios de treino/eval e zero checkpoints reais continuam inalterados. A execução é sintética, sem estado ou conteúdo FireRed.

PG-28 fica **PARTIAL**. CPU e RAM não têm hard caps do sistema operacional; GPU não possui provider AMD verificado; checkpoint/resume persistente, vectorização de ambientes, streaming/backpressure, throughput de treino e isolation de runtime/save não foram executados. Para avançar: desbloquear PG-15 com tarefa/dataset/reward/framework aprovados, implementar provider de treino, provar worker/ROM/save isolados em PG-17, adicionar sensor GPU/RAM hard limits e executar campanha real explicitamente limitada.
