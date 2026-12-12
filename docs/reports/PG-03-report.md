# Relatório PG-03 — Sessões, controle e replay

- **SPEC:** [SPEC-0003](../specifications/SPEC-0003-sessoes-replay.md)
- **Data:** 2026-12-12
- **Status:** PASS
- **Dependência:** PG-02 PASS, commit `772b2251e97a571988db81f0432ed0061d8eca61`
- **Backend:** mGBA GUI 0.10.5 + Lua TCP loopback; captura real `simulated=false`.

## Diagnóstico e decisão

Python 3.12.3; código existente usa `unittest`/stdlib. PG-02 fornece `EmulatorAdapter.step(mask, n_frames)`, frame RGB8 240×160 e snapshot/restore; em mGBA 0.10.5 a ponte neutraliza keys após completar STEP. Não existia gerenciador ou formato de sessão. Sem dependências instaladas. O frontend é iniciado pelo usuário. `SessionManager` fica backend-neutral, armazena snapshot e JSONL local, controla autoridade única e compara hash de pixels no frame inicial e após cada ação; não promete determinismo ou igualdade do estado oculto.

## Implementação desta revisão

- `python/pokegenesis/sessions.py`: estados, modo/autoridade, ações com índices de frames, UTC/monotonic, hash de frame, pausa/retomada, foco perdido, stop, falha, release neutro, snapshot, recuperação de linha final truncada, integridade de snapshot, replay e registro da primeira divergência. Replay agenda cada ação no frame absoluto do trace; no mGBA, o callback aplica neutralização e input com timing determinístico por frame, sem round-trip do controlador entre os dois.
- `python/pokegenesis/mgba_adapter.py` e `mgba_bridge.lua`: protocolo STEP_AT e registros dos limites exatos da ação.
- `scripts/pg03_sessions.py`: `play`, `record`, `replay`, `stop`, `export`; bridge real requer carregamento manual pelo usuário. Export evita caminho, ROM, snapshot e pixels.
- `tests/test_sessions.py`: somente fixtures do `SyntheticEmulatorAdapter`, todos `simulated=true`; inclui estado/autoridade, duplicação, foco, erro sintético, replay comparável, divergência da primeira ação/frame, integridade de snapshot e recuperação de trace parcial.
- [Guia de operação](../operations/pg03-sessoes-replay.md).

## Validações executadas

| Comando | Ambiente | Resultado |
|---|---|---|
| `pwsh -NoProfile -File scripts/pg.ps1 test` | Windows, Python 3.12.3 | exit 0; 41 testes passaram, 1 ignorado porque o Windows não permitiu criar symlink; 3,36 s de parede (2,333 s reportados pelo unittest) |
| `python -m py_compile python/pokegenesis/sessions.py python/pokegenesis/mgba_adapter.py scripts/pg03_sessions.py tests/test_sessions.py tests/test_mgba_adapter.py` | Python 3.12.3 | exit 0; 0,56 s |
| `python scripts/pg03_sessions.py --help` | Python 3.12.3 | exit 0; 0,49 s; listou `record`, `play`, `replay`, `stop`, `export` |
| `git diff --check` | Git 2.40.0.windows.1 | exit 0; 0,44 s; avisos de conversão LF→CRLF, sem erros whitespace |

IDs de teste/execução não-real: ambiente `unittest`, diretórios temporários removidos automaticamente; a saída não foi registrada como sessão de jogo nem preservada como evidência real.

## Aceite e pendências

| Critério | Estado | Evidência/lacuna |
|---|---|---|
| SES-01 estados/autoridade/duplicação | PASS | transições, autoridade, duplicação e corrida concorrente com action_id duplicado; só uma ação foi aplicada |
| SES-02 trilha rastreável e recuperação | PASS | manifest/eventos de sessão real `session-566ec6eef2c443cca3ef097e1975b779`; privada em `.local/runs/run-pg03-record-20261212T165841Z-e0fb655b/` |
| SES-03 release em foco/interrupção/timeout | PASS | foco e timeout cobertos por testes; stdin fechado exercitou emergência real e CLI `stop` produziu `emergency_input_released` com máscara zero |
| SES-04 snapshot/replay/divergência | PASS | fixtures sintéticas detectam primeira divergência; execução final real igualou frame inicial e hashes após ambas as ações por agendamento absoluto |
| SES-05 play/record/replay/stop/export | PASS | `play` e `record` iniciados em mGBA, encerramento por `stop` verificado, replay real PASS e export redigido de sessão real gerado/inspecionado |
| SES-06 testes automatizados | PASS | `pwsh -NoProfile -File scripts/pg.ps1 test`: 41 passed, 1 skipped; 11 testes de sessões mais testes do adapter. Skip de criação de symlink indisponível no Windows |
| SES-07 sessão real gravada e replayada | PASS | `simulated=false`; sessão `session-566ec6eef2c443cca3ef097e1975b779`, replay `session-d7daad02e76f49c9a37e67fed4bf0620`, 2/2 ações e `status=PASS` |
| SES-08 manifest/report/divergence e docs | PASS | run cards, manifests, eventos, relatório e registro real da divergência sob `.local/runs/`; este relatório, SPEC, cobertura e status atualizados |

Nenhum resultado foi simulado. A primeira gravação (`run-pg03-record-20261212T165631Z-25918807`) revelou que `previous_frame` usava uma observação antiga, levando ao registro explícito do intervalo exato de STEP e a um teste de regressão. O primeiro replay real (`run-pg03-replay-20261212T170042Z-60ef3f0a`) divergiu na ação 1 porque ignorava o intervalo neutro. Reproduzir gap relativo corrigiu a primeira ação mas mostrou deriva entre comandos; o replay por intervalo relativo também divergiu na segunda ação. A correção final agenda cada input pelo `step_start_frame` absoluto no callback Lua. Execução final `run-pg03-replay-20261212T171447Z-5f252d71`: status `PASS`, real (`simulated=false`), 2 ações esperadas/concluídas, nenhuma divergência. Hashes de ação coincidiram com a gravação: `0df526518c20e4b79a7eed327e2ac39a0066639f38a12f210a9e0e47a02f4e0b` em 14546–14554 e `394db60d8d1107ff15d623e29d7a7e8ebc774954b9ac91d12e1d1df2f9a369c0e` em 14847–14849. As tentativas divergentes foram preservadas como evidência da evolução, sem substituir o resultado. Evidência de origem do código do replay final em `.local/runs/run-pg03-replay-20261212T171447Z-5f252d71/code-provenance.json`; ROM, snapshots, traces e telas continuam privados em `.local/runs/` e não são versionados.

### Comandos e execução

| Comando | Exit code | Duração observada | Evidência |
|---|---:|---:|---|
| `pwsh -NoProfile -File scripts/pg.ps1 test` | 0 | 3,36 s (unittest: 2,333 s) | 41 passaram, 1 skipped |
| `python -m py_compile python/pokegenesis/sessions.py python/pokegenesis/mgba_adapter.py scripts/pg03_sessions.py tests/test_sessions.py tests/test_mgba_adapter.py` | 0 | 0,56 s | compilação local |
| `python scripts/pg03_sessions.py --help` | 0 | 0,49 s | CLI enumerou cinco subcomandos |
| `python scripts/pg03_sessions.py export .local/runs/run-pg03-record-20261212T165841Z-e0fb655b/session .local/runs/run-pg03-record-20261212T165841Z-e0fb655b/session/export-redacted.json` | 0 | 0,70 s | `EXPORTED`, duas ações, artefato redigido inspecionado; permaneceu em `.local/` |
| `python scripts/pg03_sessions.py stop .local/runs/run-pg03-record-20261212T171719Z-099c41bb/session` | 0 | 0,34 s | `STOP_REQUESTED`; sessão real `play` terminou COMPLETED com release neutro |
| `python scripts/pg03_sessions.py replay .local/runs/run-pg03-record-20261212T165841Z-e0fb655b/session` | 0 | 56,18 s | real, `PASS`; report `replay-report-c10a10b3bc8443e099621e7f6a1e98da`; 2/2 ações; run final `run-pg03-replay-20261212T171447Z-5f252d71` |
| `git diff --check` | 0 | 0,44 s | sem erros whitespace; avisos LF→CRLF do Git for Windows |

## Cobertura, risco e retomada

A cobertura do jogo permanece inalterada (todos os namespaces `NOT_MAPPED`). Cobertura técnica adicionada: gravação, stop e replay por hash validados em mGBA real. Replay demonstrou igualdade visual nos pontos amostrados; isso não prova equivalência do estado oculto. Identidade/build/configuração do emulador continuam parcialmente desconhecidas e o build não é exposto no handshake.

PG-03 está finalizada e não autoriza avanço automático; a fase seguinte depende de solicitação explícita conforme o protocolo. Manter as execuções divergentes e aprovadas como evidência privada. A igualdade por pixels permanece uma verificação amostral, não prova estado interno idêntico.
