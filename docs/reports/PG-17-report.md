# Relatório PG-17 — Multiverso e experimentação contrafactual

- **SPEC:** [SPEC-0017](../specifications/SPEC-0017-multiverso-contrafactual.md)
- **ADR:** [ADR-0016](../adr/ADR-0016-snapshots-e-branches-isolados.md)
- **Status:** **PARTIAL**. Infraestrutura, worker isolado e execução A/B/no-op real com replay exato no mesmo snapshot passaram. O resultado é limitado a uma âncora visual e não conta como replicação independente; RNG/RTC e estado mecânico continuam sem avaliação independente.
- **Data de implementação:** 2026-12-12. **Revalidação final:** 2026-12-13.
- **Base da implementação:** PG-16 `f8b1df9`. **Base da revalidação:** PG-16 `722db69`, `main` sincronizada.
- **Run de validação:** `run-pg17-validation-final-20261213T`; saída privada em `.local/runs/run-pg17-validation-final-20261213T/`.

## Diagnóstico e privacidade

Dependências PG-03, PG-04 e PG-06 estavam PASS. EventStore dispõe de blobs content-addressed, artifacts e eventos append-only. `MGBALuaAdapter` conversa com GUI externa/bridge, não inicia worker próprio nem declara cópias privadas de ROM/save por branch. Na inspeção não havia processo mGBA nem executável no PATH. Somente metadata de caminho do runtime privado já existente foi consultada; ROM, save e snapshots não foram abertos. Nenhum experimento de movimento real foi iniciado.

## Entregue

- `python/pokegenesis/multiverse.py`: `SnapshotStore` armazena estado opaco do core em blob privado e manifesto imutável; registra `emulator_snapshot`, separado de save e checkpoint neural; verifica SHA-256, tamanho, evento associado, artifact e proveniência ao carregar.
- `python/pokegenesis/mgba_worker.py`: worker estruturalmente compatível com `EmulatorAdapter`, inicia um processo mGBA por runtime, cria ROM copiada e verificada pelo hash fixado, `APPDATA`/`LOCALAPPDATA` privados e bridge/frame/savestate próprios; reporta PID, caminhos e hash para a atestação do `BranchManager`. Não modifica ROM nem save original. `scripts/pg17_mgba_worker_probe.py` oferece smoke real de inicialização e stepping neutro.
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
| SNAP-01 | PASS: blob privado, hash/manifests/eventos verificados e restore real ancorado em frame/pixels |
| BRANCH-01 | PASS: lifecycle/ancestry e proteção do adapter principal em software; três workers reais do BranchManager usaram processos e runtime dirs próprios |
| MODE-01 | PASS sintético: teste impõe bloqueio de fork em JOURNEY; LAB exercitado |
| BUDGET-01 | PASS sintético: limites ativo/total/steps/frame e log de limite excedido; wall-time implementado |
| AB-01 | PARTIAL: A/B, controle no-op, ordem randomizada, mesmo budget e replay exato real; somente um hash-base distinto, RTC/RNG não controlados |
| REAL-01 | PARTIAL: UP+settle retornou à âncora e DOWN+settle produziu deslocamento visual aparente em um snapshot; falta âncora independente e avaliador mecânico independente |

Cobertura do jogo antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`. Casos de teste usam `SyntheticEmulatorAdapter`, `simulated=true`, e não aumentam cobertura do jogo nem demonstram colisão ou movimento.

## Limitações e retomada

O adapter compartilhado PG-02/03 não fornece isolamento de processo/arquivo por branch; o worker PG-17 fornece runtime/processo privado, sem sincronização interprocesso para dois managers concorrentes usando a mesma raiz de branches. A atestação do worker comprova os paths/PID/hash observados, não é uma prova independente de todas as garantias do sistema operacional. `branch_tree()` pode agregar runs no mesmo root e inclui `run_id` por nó. O cliente tem que garantir reset do estado externo. A comparação RGB/hash, sozinha, não prova resultado da mecânica.

Para completar REAL-01, obter segunda âncora independentemente preparada, declarar previamente avaliador/critério visual, repetir movimento permitido e bloqueado com no-op, randomização, hashes e desync. A probe neutra inicial não criou save `.sav`; os workers dos runs A/B geraram saves somente dentro dos diretórios privados. Preservar ROM/save originais e não generalizar para outras colisões/mapas sem nova evidência. jsonschema local ou equivalente ainda deve validar os três schemas contra o draft; até aqui houve parse JSON apenas.

## Worker isolado e probe real — 2026-12-13

Foi implementado `MGBARuntimeWorker` e exercitado em mGBA 0.10.5 real usando cópia privada da ROM e processo distinto do mGBA já aberto. A [API oficial de scripting do mGBA (documentação 0.10.2)](https://mgba.io/docs/scripting.html) descreve carga pelo menu Tools > Scripting; o pedido de um flag CLI `--script` foi fechado como not planned na [issue oficial #3706](https://github.com/mgba-emu/mgba/issues/3706), consultada em 2026-12-13. Em vez do seletor modal, executei `dofile("C:/.../mgba_bridge.lua")` no console Lua da janela privada. O handshake retornou `AGB-BPRE`; a probe avançou exatamente 60 frames neutros (intervalo [2375, 2435]), frame RGB8 240×160, `simulated=false`. SHA-256 da cópia runtime coincidiu com o manifest registrado. O processo criado pela probe encerrou ao final; a única instância mGBA restante foi a anterior do usuário. Não houve input de jogo, savestate nem criação do save esperado, e nenhum desfecho de gameplay foi inferido.

A tentativa inicial via seletor de arquivo falhou porque a automação não conseguiu focar o diálogo modal; seu relatório de timeout foi preservado em `.local/runs/run-pg17-worker-probe-20261213T1200Z/branch-live-probe/worker-probe-report.json`. A alternativa de console Lua passou em `.local/runs/run-pg17-worker-probe-retry1-20261213T1200Z/branch-live-probe/worker-probe-report.json`; a execução final após refatoração passou em `.local/runs/run-pg17-worker-probe-final-20261213T1300Z/branch-live-probe/worker-probe-report.json`. Logs completos e retries estão em cada diretório privado; `validation-summary.json` registra a rodada final. O probe é smoke de processo/ponte/no-op, não A/B.

No `.venv` Python 3.12.3: 18 testes PG-17 focados e suíte workspace 347/1 skip passaram; Ruff 0.16.0, compileall, pip check e parse dos três schemas passaram. Os quatro novos testes de worker usam executable sintético marcado por testes; não simulam o resultado do probe real. O primeiro schema discovery selecionou zero arquivos e foi descartado como validação; o parse corrigido incluiu `snapshot-manifest`, `branch-manifest` e `counterfactual-experiment`. ROM original re-hashada e idêntica ao registry.

## BranchManager real e replay A/B — 2026-12-13

Após a probe, `MGBARuntimeWorker` foi exercitado por `BranchManager` e `run_paired_ab()` no mGBA 0.10.5, sempre com três processos separados (ação A, no-op e ação B), ROM copiada por branch e runtime/save/config privados. A sessão principal mGBA permaneceu fora do experimento. Nenhum save original foi usado. O snapshot de base `snapshot-54118643f3254797b9a8760625639b32` tem blob SHA-256 `437d8e2c3d0c26714e983d1a8c865229501fb1dd140b0afe8543adddf96b1362`, frame RGB8 240×160, frame index 30763 e pixels SHA-256 `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`.

| Run privado | Condições (máscara GBA) | Frames/branch | Resultado medido |
|---|---|---:|---|
| `run-pg17-live-ab-rollback2-20261213T` | UP=64, no-op=0, DOWN=128 | 16 | As três branches restauraram a mesma âncora/hash e terminaram em frame 30779. UP mudou pixels (`496431…14f4`); no-op preservou a âncora (`8c0c…b94c`); DOWN mudou pixels (`1db1…31d3`). |
| `run-pg17-live-ab-repeat1-20261213T` | Repetição das mesmas condições e mesmo snapshot | 16 | Os hashes finais de UP/no-op/DOWN foram idênticos aos do primeiro run. É replay exato da mesma âncora, dependente e não uma réplica independente. |
| `run-pg17-live-ab-settle1-20261213T` | UP=64 + 60 neutros, no-op=76, DOWN=128 + 60 neutros | 76 | Todas as arms consumiram 76 frames; UP+settle retornou ao hash da âncora; no-op preservou a âncora; DOWN+settle terminou em `8773ab7f4592e202828de33a37c1b87377206e6096cb84a5b8b6ca9c25686b05`. |

Na inspeção das PNGs privadas, a imagem UP após 16 frames ficou escura, mas após os 60 frames neutros voltou exatamente à imagem-base. A imagem DOWN após 16 e após settle mostra o personagem mais abaixo em relação ao tapete e objetos do quarto. Isso sustenta somente a observação visual, nesse snapshot, de que UP não alterou o estado final capturado enquanto DOWN produziu deslocamento aparente. Não consultamos atlas/oráculo. Hash de imagem não é, por si só, prova de posição ou regra do jogo. `scientific_result` permanece `null`; `emulator_rng_seed` e `rtc_controlled` permanecem `null`.

Para corrigir divergência entre o quadro pós-step e snapshot final, o bridge dos workers agora faz rollback opt-in entre chamadas e restaura o estado estável antes de `SAVE`; evidências selecionadas de restore/step/snapshot são preservadas em `runtime/evidence/`. O adapter mGBA normal continua sem esse modo. Uma tentativa A/B anterior à correção produziu drift no artefato `runtime/frame.png` pós-commit e não é usada como resultado visual; seu trace/hash original permanece privado.

### Gate atualizado

| Critério | Estado após runs ao vivo |
|---|---|
| SNAP-01 | PASS: restore real comparou frame e pixels com a âncora. |
| BRANCH-01 | PASS: branches do BranchManager usaram processos, ROMs e diretórios runtime próprios; restore e commit não alteraram a âncora ou a sessão principal. |
| MODE-01 / BUDGET-01 | PASS de software, mantidos sem mudança. |
| AB-01 | PARTIAL: A/B, no-op, ordem randomizada, orçamento igual e replay exato da mesma âncora foram medidos; só há um hash-base distinto, sem RNG/RTC controlados nem avaliação independente de posição. |
| REAL-01 | PARTIAL: uma comparação visual real UP/DOWN/no-op em um estado privado foi observada, com imagens e hashes reproduzíveis no mesmo snapshot. Não há segunda âncora independente nem desfecho mecânico validado; não generalizar para colisões ou mapa. |

Os dados/PNGs dos três runs ficam apenas em `.local/runs/` e não são versionados. As mudanças de ROM original foram zero: cópias runtime foram hash-verificadas; o save `.sav` criado automaticamente ficou dentro dos diretórios privados. `observed`, `agent_knowledge` e `oracle_eval` não receberam entidades nem labels; cobertura de jogo antes/depois permanece `0/unknown`. O relatório detalhado dos runs está em cada `paired-ab-result.json`, mais traces e PNGs de cada branch.

### Validação de encerramento

Ambiente final: Windows PowerShell, Python 3.12.3, Ruff 0.16.0, mGBA 0.10.5. O log de validação estruturado, com comandos, exit codes, durações, versões e limitações, está em `.local/runs/run-pg17-validation-final-20261213T/validation-run.json`.

| Validação | Resultado |
|---|---|
| Foco PG-17 (adapter, worker, multiverse) | 24 testes passaram |
| Suíte Python workspace | 349 testes, 1 skip, exit 0 |
| Ruff | todos os checks passaram; duas tentativas iniciais de invocação PowerShell/venv falharam e foram preservadas no log |
| compileall / pip check | exit 0; sem erro de compilação nem dependência quebrada |
| Schemas PG-17 | três schemas parseados como JSON; validação Draft 2020-12 não executada pois `jsonschema` não está instalado |
| Catálogo PG-29 | válido, 180 documentos; gerador `--check` exit 0 |
| ROM de origem | SHA-256 igual ao registry: `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` |
| Processos mGBA após os runs | somente PID 25408, instância preexistente do usuário; workers privados encerrados |

O status final da fase permanece PARTIAL: a implementação e os checks de integração passaram, mas a evidência live tem uma única âncora independente; o replay exato do mesmo snapshot não aumenta o número de replicações. Para avançar o gate científico, preparar uma segunda âncora independente, repetir UP/DOWN/no-op sob o mesmo protocolo e aplicar avaliação visual previamente declarada, sem atlas/oráculo durante a execução.
