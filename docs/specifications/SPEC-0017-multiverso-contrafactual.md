# SPEC-0017 — Multiverso e experimentação contrafactual

- **Fase/status/data:** PG-17 / PARTIAL / revalidada em 2026-12-13
- **Base:** PG-16 commit f8b1df9; main sincronizada e limpa.
- **Dependências:** PG-03 PASS; PG-04 PASS; PG-06 PASS. PG-16 não é dependência desta fase.

## Diagnóstico

PG-02/03 oferecem snapshots reais validados pelo mGBA, EmulatorAdapter e sessões; PG-04 tem EventStore append-only e blobs content-addressed; PG-06 distingue LAB/JOURNEY em orientação, mas o código não impõe branch restrictions. MGBALuaAdapter usa um processo GUI externo supervisionado pelo usuário, aceita um só canal bridge, grava savestate em runtime_dir e não declara uma cópia privada/isolada do save, nem inicia worker/processo. Nesta inspeção não há processo mgba nem executável mGBA encontrado no PATH. A existência do runtime ROM privado PG-02 foi confirmada por path metadata apenas. Não foram abertos ROM/save/snapshots privados. Portanto, experimento real de movimento nesta fase é BLOCKED até um worker de emulador isolado por branch com runtime/save privado verificado.

Python 3.12.3, SQLite 3.45.1. Não é necessária nova dependência. jsonschema não está instalado.

## Requisitos e plano

1. Envolver EventStore para blobs privados por SHA-256, artifact records e manifests append-only com tipo emulator_snapshot, ROM/emulator/environment/config/version, frame/anchor hash, run, origem/parent branch, modo, tamanho e simulação. Game save e neural checkpoint permanecem tipos distintos e não são manipulados.
2. Implementar fork/step/snapshot/restore/commit/discard com IDs opacos, árvore de ancestry, orçamento limitado de branches/steps/frames/wall-time, logs de ação/resultados/falha, e jamais excluir snapshots ao descartar.
3. Fazer cada fork via adapter factory retornar instância distinta; exigir path runtime privado por branch e atestação de save/ROM privados para adapters reais. `MGBARuntimeWorker` prepara paths/PID/hash privados e foi exercitado em forks reais do `BranchManager`; save runtime foi localizado somente no diretório privado de cada worker.
4. Em fork/restore, validar ROM, build, environment, frame/hash; invocar callback obrigatório de reset de tracking/observation/action queue e comparar pixels RGB8 com a âncora. Se o estado externo não puder ser resetado, bloquear.
5. Impor LAB para fork/restore/rewind; em JOURNEY, bloquear operações de ramificação/restore por código e testes.
6. Implementar execução pareada tratamento vs controle no-op, ordem randomizada com seed registrada, orçamento/fundos iguais, hashes/resultados e desync; múltiplos snapshots distintos contam como replicações, reuso de snapshot é explicitamente dependente. RNG/RTC interno não é presumido controlável.
7. Testar contratos e lifecycle usando somente SyntheticEmulatorAdapter marcado simulated; executar experimento real somente se worker e jogo inicializado estiverem disponíveis sem afetar arquivos originais.
8. Atualizar schemas, ADR, status, SPEC index, coverage e relatório com logs por comando e limitações.

## Implementação e validação da fase

Na implementação inicial, os oito itens de infraestrutura foram exercitados com fixtures explicitamente sintéticas. A suíte original tinha 14 testes; os três schemas foram parseados, sem validação Draft 2020-12 porque `jsonschema` não estava instalado. REAL-01 ficou BLOCKED e AB-01 PARTIAL.

## Aceite

| ID | Critério | Estado esperado |
|---|---|---|
| SNAP-01 | snapshot privado, hash, manifest versionado e restore ancorado | PASS em fixtures e restore real; frame e pixels da âncora coincidiram |
| BRANCH-01 | fork/step/restore/discard/commit, ancestry e isolamento de instância | PASS de contrato sintético e três workers reais em branches do BranchManager com runtime/ROM/save privados |
| MODE-01 | LAB rewind/fork e JOURNEY proíbe por teste | PASS de software |
| BUDGET-01 | caps de branch/steps/frames/wall-time e abort logging | PASS de software |
| AB-01 | ordem A/B randomized, controle no-op, paired artifacts/seeds e dependência de snapshot explícita | PARTIAL: A/B/no-op e replay exato repetido no mesmo snapshot; só um hash-base distinto, sem RNG/RTC controlados |
| REAL-01 | movimento bloqueado vs permitido com hash e desync em mGBA isolado | PARTIAL: em uma âncora, UP+settle preservou hash visual e DOWN+settle alterou a imagem com deslocamento aparente; falta segundo snapshot independente e avaliação mecânica independente |

## Cobertura e documentos

Mapeamento de jogo antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`. Consulte [protocolo operacional](../multiverse/PG-17-operator-protocol.md), [relatório da fase](../reports/PG-17-report.md), [cobertura](../game/cobertura.md) e schemas `snapshot-manifest`, `branch-manifest` e `counterfactual-experiment` em `packages/contracts/schemas/v1/`.

## Limites e retomada

Snapshots do emulador contêm estado privado do jogo e nunca entram no Git/export público. commit mantém/promove o snapshot final dentro da árvore privada; não substitui trajetória principal nem grava save do jogo. discard fecha runtime e marca status; não apaga artefatos. `MGBARuntimeWorker` passou probe real e três branches sequenciais do BranchManager com processo/cópia/configuração privados; saves `.sav` ficaram nos próprios diretórios runtime. Branches simultâneas do BranchManager e sincronização interprocesso entre managers não foram testadas. Comparação visual/hash no mesmo snapshot não é amostra estatisticamente independente. Nenhuma conclusão causal é feita sem controles, snapshots independentes e avaliação prospectiva.

## Histórico

- 2026-12-12: inspeção do contrato de eventos/blobs, sessões, mGBA, modos e status; nenhuma ROM/save lida; plano e gates registrados antes de implementação.
- 2026-12-12: revalidação no `.venv` Python 3.12.3: 14 testes PG-17 e suíte workspace 190 testes (1 skip) passaram; REAL-01 permanece BLOCKED sem worker com isolamento real verificável.
- 2026-12-13: contratos revalidados (14 testes PG-17, suíte 343/1 skip, Ruff/compileall/pip check e schemas JSON). Sem worker/processo com ROM/save isolados, nenhum A/B real ou movimento executado; REAL-01 continua BLOCKED. Run privado `run-pg17-followup-20261213`.
- 2026-12-13: retomada do bloqueio de worker: mGBA 0.10.5 instalado em `C:\Program Files\mGBA\mGBA.exe`; a CLI não expõe autoload Lua. A [documentação oficial de scripting mGBA 0.10.2](https://mgba.io/docs/scripting.html) requer Tools > Scripting e o pedido de opção `--script` foi fechado como not planned na [issue #3706](https://github.com/mgba-emu/mgba/issues/3706), consultada em 2026-12-13. Plano: implementar gerenciador de processos com cópia ROM verificada por branch, diretório/configuração privada e ciclo start/attach/close; teste sintético de processo em separado.
- 2026-12-13: implementado `MGBARuntimeWorker`, probe CLI e contrato estrutural de isolamento por PID/ROM/config/bridge. Probe real em mGBA 0.10.5 conectou via `dofile()` no console Lua e avançou 60 frames neutros; hash da ROM privada coincide com registry e o processo da probe encerrou. Nenhum save ou input de jogo foi usado. Suites: 18 focados, 347/1 skip; Ruff/compileall/pip check e parse dos três schemas passaram. Movimento/A-B REAL-01 segue bloqueado por ausência de posição/outcome revisados e validação de dois branches com BranchManager.
- 2026-12-13: três branches reais do BranchManager, executadas em processos mGBA separados, restauraram a mesma âncora e rodaram UP=64, no-op e DOWN=128 com 16 frames cada. O replay repetido no mesmo hash-base reproduziu exatamente os três hashes finais. Um run adicional usou 60 frames neutros de settle: UP retornou à imagem-base, DOWN terminou em imagem alterada com personagem visualmente deslocado. Resultado permanece observacional, não causal; um único snapshot não é replicação independente, RNG/RTC são null, e nenhum fato de jogo foi promovido para `observed`.
