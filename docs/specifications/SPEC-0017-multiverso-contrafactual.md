# SPEC-0017 — Multiverso e experimentação contrafactual

- **Fase/status/data:** PG-17 / PARTIAL / 2026-12-12
- **Base:** PG-16 commit f8b1df9; main sincronizada e limpa.
- **Dependências:** PG-03 PASS; PG-04 PASS; PG-06 PASS. PG-16 não é dependência desta fase.

## Diagnóstico

PG-02/03 oferecem snapshots reais validados pelo mGBA, EmulatorAdapter e sessões; PG-04 tem EventStore append-only e blobs content-addressed; PG-06 distingue LAB/JOURNEY em orientação, mas o código não impõe branch restrictions. MGBALuaAdapter usa um processo GUI externo supervisionado pelo usuário, aceita um só canal bridge, grava savestate em runtime_dir e não declara uma cópia privada/isolada do save, nem inicia worker/processo. Nesta inspeção não há processo mgba nem executável mGBA encontrado no PATH. A existência do runtime ROM privado PG-02 foi confirmada por path metadata apenas. Não foram abertos ROM/save/snapshots privados. Portanto, experimento real de movimento nesta fase é BLOCKED até um worker de emulador isolado por branch com runtime/save privado verificado.

Python 3.12.3, SQLite 3.45.1. Não é necessária nova dependência. jsonschema não está instalado.

## Requisitos e plano

1. Envolver EventStore para blobs privados por SHA-256, artifact records e manifests append-only com tipo emulator_snapshot, ROM/emulator/environment/config/version, frame/anchor hash, run, origem/parent branch, modo, tamanho e simulação. Game save e neural checkpoint permanecem tipos distintos e não são manipulados.
2. Implementar fork/step/snapshot/restore/commit/discard com IDs opacos, árvore de ancestry, orçamento limitado de branches/steps/frames/wall-time, logs de ação/resultados/falha, e jamais excluir snapshots ao descartar.
3. Fazer cada fork via adapter factory retornar instância distinta; exigir path runtime privado por branch e atestação de save/ROM privados para adapters reais. A API atual mGBA não satisfaz esse gate.
4. Em fork/restore, validar ROM, build, environment, frame/hash; invocar callback obrigatório de reset de tracking/observation/action queue e comparar pixels RGB8 com a âncora. Se o estado externo não puder ser resetado, bloquear.
5. Impor LAB para fork/restore/rewind; em JOURNEY, bloquear operações de ramificação/restore por código e testes.
6. Implementar execução pareada tratamento vs controle no-op, ordem randomizada com seed registrada, orçamento/fundos iguais, hashes/resultados e desync; múltiplos snapshots distintos contam como replicações, reuso de snapshot é explicitamente dependente. RNG/RTC interno não é presumido controlável.
7. Testar contratos e lifecycle usando somente SyntheticEmulatorAdapter marcado simulated; executar experimento real somente se worker e jogo inicializado estiverem disponíveis sem afetar arquivos originais.
8. Atualizar schemas, ADR, status, SPEC index, coverage e relatório com logs por comando e limitações.

## Implementação e validação da fase

Os oito itens de infraestrutura foram implementados e testados com fixtures explicitamente sintéticas. A suíte PG-17 tem 14 testes; a suíte do workspace teve 178 testes aprovados e 1 skip. Schemas de snapshot, branch e experimento foram adicionados e tiveram parse JSON validado; o validador `jsonschema` não está instalado, portanto não foi alegada validação completa contra Draft 2020-12. REAL-01 permanece BLOCKED e AB-01 permanece PARTIAL: não foi realizado experimento FireRed real nem alegada conclusão de causa/resultado. Comandos, versões, durações, exit codes e logs ficam em `.local/runs/run-pg17-validation-final-20261212/validation-run.json` (arquivo local privado, não versionado).

## Aceite

| ID | Critério | Estado esperado |
|---|---|---|
| SNAP-01 | snapshot privado, hash, manifest versionado e restore ancorado | PASS de contrato em fixture; real bloqueado por worker |
| BRANCH-01 | fork/step/restore/discard/commit, ancestry e isolamento de instância | PASS de contrato; garantia de OS/processo limitada |
| MODE-01 | LAB rewind/fork e JOURNEY proíbe por teste | PASS de software |
| BUDGET-01 | caps de branch/steps/frames/wall-time e abort logging | PASS de software |
| AB-01 | ordem A/B randomized, controle no-op, paired artifacts/seeds e dependência de snapshot explícita | PARTIAL em fixture; sem protocolo FireRed aprovado |
| REAL-01 | movimento bloqueado vs permitido com hash e desync em mGBA isolado | BLOCKED sem worker/runtime/save isolados, tarefa e estado inicial revisados |

## Cobertura e documentos

Mapeamento de jogo antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`. Consulte [protocolo operacional](../multiverse/PG-17-operator-protocol.md), [relatório da fase](../reports/PG-17-report.md), [cobertura](../game/cobertura.md) e schemas `snapshot-manifest`, `branch-manifest` e `counterfactual-experiment` em `packages/contracts/schemas/v1/`.

## Limites e retomada

Snapshots do emulador contêm estado privado do jogo e nunca entram no Git/export público. commit mantém/promove o snapshot final dentro da árvore privada; não substitui trajetória principal nem grava save do jogo. discard fecha runtime e marca status; não apaga artefatos. Comparação visual/hash no mesmo snapshot não é amostra estatisticamente independente. Nenhuma conclusão causal é feita sem controles, snapshots independentes e avaliação prospectiva.

## Histórico

- 2026-12-12: inspeção do contrato de eventos/blobs, sessões, mGBA, modos e status; nenhuma ROM/save lida; plano e gates registrados antes de implementação.
- 2026-12-12: revalidação no `.venv` Python 3.12.3: 14 testes PG-17 e suíte workspace 190 testes (1 skip) passaram; REAL-01 permanece BLOCKED sem worker com isolamento real verificável.
- 2026-12-13: contratos revalidados (14 testes PG-17, suíte 343/1 skip, Ruff/compileall/pip check e schemas JSON). Sem worker/processo com ROM/save isolados, nenhum A/B real ou movimento executado; REAL-01 continua BLOCKED. Run privado `run-pg17-followup-20261213`.
