# Relatório PG-17 — Multiverso e experimentação contrafactual

- **SPEC:** [SPEC-0017](../specifications/SPEC-0017-multiverso-contrafactual.md)
- **ADR:** [ADR-0016](../adr/ADR-0016-snapshots-e-branches-isolados.md)
- **Status:** **PARTIAL**. Store privado, lifecycle de branches, orçamento, modos, rastreabilidade e runner A/B/no-op implementados. O teste real de movimento FireRed continua BLOCKED por falta de worker real com isolamento verificável.
- **Data:** 2026-12-12.
- **Base da implementação:** PG-16 `f8b1df9`. **Base da revalidação:** PG-16 `722db69`, `main` sincronizada.
- **Run de validação:** `run-pg17-validation-final-20261212`; saída privada em `.local/runs/run-pg17-validation-final-20261212/`.

## Diagnóstico e privacidade

Dependências PG-03, PG-04 e PG-06 estavam PASS. EventStore dispõe de blobs content-addressed, artifacts e eventos append-only. `MGBALuaAdapter` conversa com GUI externa/bridge, não inicia worker próprio nem declara cópias privadas de ROM/save por branch. Na inspeção não havia processo mGBA nem executável no PATH. Somente metadata de caminho do runtime privado já existente foi consultada; ROM, save e snapshots não foram abertos. Nenhum experimento de movimento real foi iniciado.

## Entregue

- `python/pokegenesis/multiverse.py`: `SnapshotStore` armazena estado opaco do core em blob privado e manifesto imutável; registra `emulator_snapshot`, separado de save e checkpoint neural; verifica SHA-256, tamanho, evento associado, artifact e proveniência ao carregar.
- `BranchManager`: fork, step, snapshot, restore, commit, discard, árvore/ancestry e budgets finitos. Exige adapter novo por branch; protege instâncias marcadas como principais/ativas. Para adapter real, exige `runtime_dir` exclusivo e atestação explícita de ROM/save/processo privado. Descartar preserva evidências. Falhas de restore/fork/close são registradas, sem apagar artefatos.
- `LAB` habilita ramificações; `JOURNEY` rejeita essas operações. Restore compara frame RGB8/índice/hash e chama callback obrigatório para o consumidor reiniciar tracking, histórico e fila de ações. A eficácia de componentes externos depende do callback do chamador e não pode ser inspecionada pela biblioteca.
- Runner `run_paired_ab`: dois braços de mesmo custo em frames e controle no-op, ordem randomizada por seed, runtime por braço, trace/hash, snapshot base e contagem de hashes distintos. RNG/RTC são registrados como não controlados (`null`); replay do mesmo hash de snapshot não conta como réplica independente. Nenhum resultado científico ou causal é inferido.
- Schemas `snapshot-manifest`, `branch-manifest` e `counterfactual-experiment`; SPEC, ADR, protocolo operacional, índice, status, cobertura e este relatório atualizados.

## Validação

Ambiente: Windows PowerShell, Python 3.12.3, SQLite 3.45.1, Ruff 0.16.0. `jsonschema` não está instalado.

| Comando | Resultado | Duração |
|---|---:|---:|
| `.venv\Scripts\python.exe -m unittest tests.test_pg17_multiverse -v` | 14 testes, exit 0 | 2204,37 ms |
| `PYTHONPATH=scripts; .venv\Scripts\python.exe -m unittest discover -s tests` | 179 testes, 178 passaram, 1 skip, exit 0 | 6357,94 ms |
| `ruff check python/pokegenesis/multiverse.py tests/test_pg17_multiverse.py` | exit 0 | 40,89 ms |
| `.venv\Scripts\python.exe -m compileall -q python tests scripts` | exit 0 | 121,76 ms |
| Parse JSON dos 3 schemas PG-17 | exit 0; validação estrutural JSON Schema não executada | 77,97 ms |
| `.venv\Scripts\python.exe -m pip check` | sem dependências quebradas; exit 0 | 626,46 ms |

O log estruturado completo da implementação guarda comandos, durations, versões, exit codes, artefatos e tentativas corrigidas em `validation-run.json`. Duas invocações iniciais tiveram contexto de importação incompleto para `test_pg.py`; a invocação válida define `PYTHONPATH=scripts`. A primeira Ruff reportou findings corrigidos antes da execução final. Uma expectativa inicial de teste também foi corrigida para preservar a exceção original do adapter e verificar o evento de falha.

Revalidação em 2026-12-12: `.venv` Python 3.12.3, 14 testes focados e suíte workspace com 190 testes/1 skip passaram; Ruff 0.16.0 e compileall passaram. Comandos e medições estão em `.local/runs/run-pg17-revalidation-20261212/validation-run.json`. Sem nova sessão de jogo: verificada recentemente uma janela mGBA com script antigo sem bridge conectada e caminho da ROM/save carregadas não identificável (registro de observação no run privado de revalidação PG-12). Nenhum dado de jogo novo foi contado.

## Critérios e cobertura

| Critério | Estado/evidência |
|---|---|
| SNAP-01 | PASS de contrato sintético: blob privado, hash/manifests/eventos verificados, restore ancorado em pixels |
| BRANCH-01 | PASS de contrato sintético: lifecycle, ancestry entre reinícios e proteção de adapter principal; não prova isolamento do SO |
| MODE-01 | PASS sintético: teste impõe bloqueio de fork em JOURNEY; LAB exercitado |
| BUDGET-01 | PASS sintético: limites ativo/total/steps/frame e log de limite excedido; wall-time implementado |
| AB-01 | PARTIAL: braços randomizados, no-op e dependência de snapshots testados somente com fixture; RTC/RNG não controlados |
| REAL-01 | BLOCKED: movimento bloqueado/permitted não executado; não há worker que ateste runtime/save isolados |

Cobertura do jogo antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`. Casos de teste usam `SyntheticEmulatorAdapter`, `simulated=true`, e não aumentam cobertura do jogo nem demonstram colisão ou movimento.

## Limitações e retomada

Não há isolamento de processo/arquivo real fornecido pelo adapter PG-02/03, nem sincronização interprocesso para dois managers concorrentes usando a mesma raiz de branches. A atestação de isolamento real é um contrato exigido do adapter, não uma prova independente do sistema operacional. `branch_tree()` pode agregar runs no mesmo root e inclui `run_id` por nó. O cliente tem que garantir reset do estado externo. A comparação RGB/hash, sozinha, não prova resultado da mecânica.

Para desbloquear REAL-01, implementar/adquirir worker mGBA que inicie um processo por branch com ROM runtime e save privados, ofereça metadados verificáveis (runtime path, PID, hash ROM, save isolation), e obter estado inicial e pares de movimentos aprovados. Preservar ROM/save originais e não alegar o experimento até executar e guardar traces, hashes, logs e desyncs. jsonschema local ou equivalente também deve validar os três schemas antes de considerá-los validados contra o draft.

## Revalidação de contratos — 2026-12-13

Não há worker PG-17 isolado por processo/ROM runtime/save privado; a janela mGBA GUI compartilhada e tentativas de input não substituem esse isolamento nem geram comparação A/B válida. Nenhum branch real, movimento bloqueado/livre ou medição de desync foi executado. `REAL-01` permanece BLOCKED e cobertura `observed=0/unknown` não muda.

Validação no `.venv` Python 3.12.3, run privado `.local/runs/run-pg17-followup-20261213/validation.json`: 14 testes focados (2,380 s) e suíte workspace 343/1 skip (10,583 s); Ruff focado, compileall, pip check e parse dos 3 schemas JSON saíram 0. Os testes exercitam contratos/snapshots sintéticos; não são resultado contrafactual de jogo. PG-17 continua PARTIAL.
