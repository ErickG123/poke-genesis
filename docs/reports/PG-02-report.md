# Relatório PG-02 — Spike e adaptador do emulador

- **SPEC:** [SPEC-0002](../specifications/SPEC-0002-emulador.md)
- **Data:** 2026-12-12
- **Status:** PASS
- **Dependência:** PG-01 PASS
- **Backend:** mGBA GUI 0.10.5, commit `26b7884bc25a5933960f3cdcd98bac1ae14d42e2`, Lua bridge TCP loopback, protocolo v1
- **Base de código:** trabalho derivado de `0536f4cae6b4739686b08c1c1a4bcf22ac85a738`; commit de fechamento registrado no Git após relatório
- **Evidências privadas:** `.local/runs/run-pg02-mgba-smoke/` e `.local/runs/run-pg02-lifecycle/`

## Implementação

- Contrato `EmulatorAdapter`, capabilities explícitas, máscara tipada de botões e `RGBFrame` 240×160 RGB8.
- Adaptador sintético limitado a testes e marcado `simulated=True`.
- Adaptador mGBA usa screenshot do core e arquivo local de savestate; API pública do agente não inclui leitura/escrita de memória.
- Bridge TCP apenas em `127.0.0.1`, handshake versionado, captura, stepping, reset, snapshot, restore, health e liberação de input.
- Decoder PNG stdlib valida chunks/CRC e converte RGB/RGBA para RGB8.
- Smoke real automatiza as operações do core; runner de ciclo de vida coordena ações manuais explícitas da GUI. O adapter não inicia/supervisiona o frontend.

## Evidência real — smoke protocolo v1

A execução registrada em `smoke-report.json` e compartilhada pelo usuário terminou `accepted=true`, `simulated=false`. mGBA reportou `AGB-BPRE`; captura inicial ocorreu em 45,79 ms, shape 160×240×3 e pixel format RGB8. STEP neutro aceitou range `[1170,1230]` (60 frames); START aceitou `[1239,1254]` (15 frames) e alterou pixels; release aceitou `[1258,1260]` (2 frames); restore no frame 1166 reproduziu os pixels do snapshot. Health respondeu healthy. O tempo de parede de 1.067,49 ms e delta do contador externo 67 foram anotados separadamente do número interno de frames; não são benchmark de determinismo temporal.

O handshake real foi `HELLO`, versão `1`, código `AGB-BPRE`, frame 1162. Capturas/eventos com timestamps UTC constam em `.local/runs/run-pg02-mgba-smoke/events.jsonl` na execução `pg02-1797089382090351200`.

O usuário também reportou uma conexão do Lua que falhou após a conclusão do smoke. O host já havia fechado o listener; a mensagem `PokéGenesis bridge could not connect: unknown error` é esperada ao reexecutar o bridge fora de uma sessão host ativa. A tentativa foi registrada em `post-smoke-reexecution-error.json` e não substitui nem invalida o smoke aprovado. Um smoke anterior com `accepted=true`, intervalos 60/15/2 e restore idêntico permanece preservado em `smoke-report-core-criteria-passed.json`; timeout anterior de setup permanece em `smoke-report-protocol-v1-timeout.json`.

## Evidência real — ciclo de vida

O runner `.local/runs/run-pg02-lifecycle/lifecycle-report.json` terminou `accepted=true`, `simulated=false`, protocolo v1, tentativa `pg02-1797090156455933800`:

- Captura ficou pendente com o emulador pausado e só retornou após retomada (`3342` → `4802`).
- mGBA fechou; a contagem observada de processos foi `0`. O host detectou `mGBA bridge stopped responding; adapter detached`.
- Uma nova instância carregou a cópia runtime privada e o bridge conectou novamente no frame 654; captura real retornou no frame 1117.
- Logs UTC privados em `run-pg02-lifecycle/events.jsonl` e `reconnect/events.jsonl`.

Foi verificado encerramento limpo, detach, ausência de processo residual e recuperação por reconexão. Não foi simulado kill forçado do processo. A interface mGBA continua iniciada/supervisionada manualmente; não se declara backend headless.

## ROM, segurança e cobertura

A ROM original `firered.gba` não foi alterada. Original e cópia runtime privada `.local/pg02/firered-runtime.gba` têm SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` e 16.777.216 bytes. Só caminhos da cópia runtime foram usados no emulador.

O contrato do agente não expõe memória; bridge bound a loopback; artefatos, estados, screenshots, eventos e run cards são privados e ignorados pelo Git. Cobertura de jogo: `reference`, `observed`, `agent_knowledge` e `oracle_eval` permanecem 0/unknown/NOT_MAPPED. Nenhum mapa/mecânica foi catalogado e nenhum treinamento foi iniciado.

## Validação de código

- `pwsh -NoProfile -File scripts/pg.ps1 test`: exit 0, **28 passaram, 1 ignorado** (symlink indisponível neste Windows; junction e teste mocked passaram).
- `python -m py_compile python/pokegenesis/__init__.py python/pokegenesis/emulator.py python/pokegenesis/mgba_adapter.py python/pokegenesis/png.py scripts/pg02_live_smoke.py scripts/pg02_lifecycle_smoke.py tests/test_mgba_adapter.py`: exit 0.
- `git diff --check`: exit 0; apenas avisos de normalização de fim de linha do Git para arquivos previamente existentes.
- Testes unitários cobrem contrato sintético, PNG e handshake; esses testes não substituem as duas evidências reais acima.

## Aceite por requisito

| Requisito | Status | Evidência |
|---|---|---|
| EMU-01 comparação | PASS | candidatos, versão/licenças/fonte aplicáveis, disponibilidade e adequação Windows no SPEC/ADR |
| EMU-02 backend real | PASS | boot/captura em mGBA 0.10.5 e `AGB-BPRE` |
| EMU-03 stepping | PASS | callback aceitou 60→60; atraso externo e wall time explicitamente separados |
| EMU-04 imagem | PASS | screenshot do core convertido e validado RGB8 240×160 |
| EMU-05 input/release | PASS | START 15 frames alterou pixels, release 2 frames aceito |
| EMU-06 snapshot/restore | PASS | restore visual idêntico na mesma âncora do snapshot |
| EMU-07 lifecycle | PASS | pausa, retomada, close/detach, zero processos e reconexão real |
| EMU-08 isolamento/ROM | PASS | sem memória no contrato; `simulated` explícito; hash original preservado |
| EMU-09 rastreabilidade | PASS | SPEC, ADR, cobertura, run cards, eventos, falhas, testes e este relatório |

## Resultado e próximo passo

PG-02 termina **PASS**. Não houve implementação nem treinamento de PG-03 dentro deste relatório. Após validação final e commit autorizado, PG-03 é a próxima fase elegível, conforme solicitação explícita do usuário.
