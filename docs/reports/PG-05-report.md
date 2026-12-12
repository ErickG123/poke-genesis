# Relatório PG-05 — Desktop e IPC

- **Status:** PASS
- **Data:** 2026-12-12 (America/Sao_Paulo)
- **SPEC:** [SPEC-0005](../specifications/SPEC-0005-desktop-ipc.md)
- **ADR:** [ADR-0004](../adr/ADR-0004-ipc-desktop.md)
- **UI:** [inventário e acessibilidade](../desktop/ui-inventory.md)
- **Commit-base:** PG-04 `024f8c27d543e1036ae1643ecc0317c5fc90bf6e`; PG-05 permanece no workspace para revisão.

## Resultado

Aplicação Tauri 2 + Angular 22 abriu em janela Windows e exibiu health do subprocesso Python. A ponte mGBA real aceitou handshake Lua versão 1 e criou uma sessão manual sem entrada direcional/A/B. A sessão terminou por `desktop_stop`; o run card foi reconciliado a partir do manifesto/evento `session_completed` depois de uma falha encontrada: o primeiro código de encerramento não atualizava o run card. A lógica foi corrigida e tem teste de regressão.

## Evidência de smoke real

- Run privado: `.local/runs/run-pg05-desktop-20261212T183844Z-0670bed9`.
- Sessão: `session-7e9fcbff614641b69b5dcd5bf329e46f`; modo `manual`; `simulated=false`; estado final `COMPLETED`.
- Handshake observado: `2026-12-12T18:41:32Z`, protocolo v1, game code do cabeçalho `AGB-BPRE`. Esse valor não prova identidade, região, revisão nem compatibilidade; ROM hash/id permanecem `unknown`.
- Captura real pelo core mGBA: RGB8 240×160; frame inicial 310294; pixel SHA-256 `cddad0a9ea8a9625749ac186f5e835de1b07b75312515d2ad4f0351fa1450f78`.
- Stop registrado em `session/events.jsonl` como `session_completed`, razão `desktop_stop`; evento de liberação de emergência usou máscara 0 e não pressionou controle de jogo.
- O Lua observado sob a sessão foi gerado em `.local`; caminhos/portas são temporários por run. O diretório inicialmente aberto no seletor era de outro run, o que explica dois erros mGBA `could not connect: unknown error`; selecionadores antigos foram preservados em runs privados separados.
- Run card atualizado com fonte `session/manifest.json` e `session/events.jsonl`; correção preservada em `run-card-correction.json`.

Artefato de resumo máquina-legível: `.local/evidence/pg05-desktop-smoke.json` (privado/ignorado). Não há screenshot persistido; a janela foi inspecionada ao vivo via automação desktop e o estado foi corroborado pelos arquivos JSONL/manifests.

## Implementação

- `apps/desktop/`: workspace Angular CLI 22.3.1, Angular 22.3.3, TypeScript 6.0.3, Signals, zoneless, rotas lazy e UI responsiva PT-BR/EN. Overview/gameplay/logs/settings funcionais; áreas científicas sem implementação mostram estado vazio.
- `apps/desktop/src-tauri/`: Tauri/CLI/API 2.13.0, Rust stable MSVC 1.98.1 fixado em `rust-toolchain.toml`, módulos de supervisor e comandos, capability `core:default`, bundle desligado nesta fase.
- `scripts/pg05_backend.py`: processo Python NDJSON v1.0.0, health/heartbeat, sessões reais PG-03, log em stderr e stdout reservado ao protocolo. Timeout de ponte 180 s limitado para o carregamento manual; cancelamento/stop encerra a espera.
- `packages/contracts/schemas/v1/desktop-ipc.schema.json`: envelope compartilhado. Rust valida versão, ID correlacionado, 1 MiB/linha, fila de 16 e timeout RPC de 20 s; canal mGBA existente fica somente no loopback.
- `docs/desktop/ui-inventory.md`: páginas, estados, atalhos, acessibilidade e comportamento de privacidade. `Ctrl+Shift+1…9/0` navega pelas páginas; campos de edição são ignorados.
- `.local/` retém sessões e tentativas, inclusive erros; ROM, save e dumps não foram versionados nem enviados a serviço externo.

## Validações executadas

Todas as ferramentas foram locais ao workspace, salvo o download do Chromium Playwright para o cache de usuário. Sistema observado: Windows 11, Node 24.18.0, npm 11.5.2, Python 3.12.3, Rust/Cargo 1.98.1 stable MSVC; WebView2 158.0.4370.61.

| Comando | Resultado | Exit code | Duração observada |
|---|---|---:|---:|
| `npm ci` | PASS; lock local, zero vulnerabilidades reportadas pelo npm | 0 | não instrumentada |
| `npm run build` em `apps/desktop` | PASS; bundle inicial 255.40 kB raw | 0 | 4.62 s |
| `npm test -- --watch=false` | PASS; 2 Vitest | 0 | 6.17 s |
| `npm run lint` | PASS; ESLint todos os arquivos | 0 | 5.56 s |
| `npm run format:check` | PASS; Prettier após correção do caminho Lua | 0 | 1.25 s |
| `npx playwright test --reporter=line --workers=1` | PASS; 2 testes Chromium (estado browser vazio e atalho) | 0 | 7.07 s |
| `python -m unittest tests/test_pg05_backend.py -v` | PASS; 6 testes incluindo subprocesso NDJSON health/heartbeat/shutdown e regressão do run card | 0 | 0.73 s |
| `python -m py_compile scripts/pg05_backend.py tests/test_pg05_backend.py` | PASS | 0 | 0.30 s |
| `cargo fmt -- --check; cargo test --locked; cargo clippy --locked --all-targets -- -D warnings` | PASS; build/link Windows; sem testes unitários Rust definidos; warning de mensagem stdout do linker MSVC, sem falha | 0 | 24.70 s após cache |
| `cargo metadata --locked --format-version 1 --no-deps` | PASS | 0 | 0.25 s |
| `npm run tauri:dev` | PASS; janela abriu; backend real respondeu e sessão/mGBA foi observada e encerrada; encerrado manualmente via Ctrl+C | não registrado | não medido |
| `npm run tauri:build` | PASS; executável Windows release compilado sem bundle; linker MSVC emitiu aviso stdout não fatal | 0 | 119.80 s |

Os tempos foram medidos com Stopwatch nesta execução local, salvo onde indicados; não são benchmarks de performance.

## Falhas e correções preservadas

1. O scaffold Angular encontrou conflito de `README.md`; o conteúdo anterior foi preservado em `DESKTOP-NOTES.md` e a documentação atual está em `README.md`.
2. Primeira build Angular revelou o campo `payload.error` incompatível com `noPropertyAccessFromIndexSignature`; foi alterado para indexação por chave.
3. Estilo de gameplay excedeu o aviso Angular de 4 kB; o budget de aviso foi ajustado para 5 kB após medição de 4.84 kB (erro continua 8 kB).
4. Primeira tentativa E2E não tinha Chromium no cache do usuário; uma asserção de heading falhou por correspondência dupla, foi restringida ao nível h1 e a execução final passou 2/2.
5. Primeiro `cargo clippy -D warnings` apontou três `collapsible_if`; o Rust foi corrigido e clippy final passou sem supressões.
6. As duas primeiras execuções da ponte tinham timeout de 15 s e terminaram `TimeoutError`; o seletor foi aberto no diretório de um run antigo, resultando em Lua com porta sem listener. A UI e o README agora instruem usar Ctrl+L na barra de endereço com o caminho absoluto exibido e conferir `.local/runs/<run-id>/backend/mgba_bridge.lua`. Falhas permanecem em `.local/runs/`.
7. A conexão bem-sucedida exigiu até 168 s entre listener e handshake; timeout bounded foi ampliado para 180 s. O smoke posterior capturou dados reais e fechou a sessão.
8. O primeiro `stop()` completou o manifesto de sessão mas deixou `run-card.json` em `RUNNING`. Código agora sincroniza card terminal; teste de regressão passou. O card do smoke foi reconciliado com trilha privada.
9. Uma tentativa inicial executou `python scripts/pg.ps1 doctor` e retornou `SyntaxError`; a chamada PowerShell correta foi executada com exit 0 e o erro consta no diagnóstico da SPEC.

## Cobertura e limites

Antes/depois, namespaces de jogo: `reference 0/unknown`, `observed 0/unknown`, `agent_knowledge 0/unknown`, `oracle_eval 0/unknown`. PG-05 só acrescenta evidência de infraestrutura/UI e não altera cobertura científica.

Frame stream binário na UI permanece fora desta fase; painel informa indisponibilidade. Nenhum OCR, treinamento, benchmark, memória/oráculo, ID/hash/revisão confirmados ou resultado científico foram produzidos. A captura local não foi exibida ao agente como atlas/referência.

## Gate seguinte

PG-05 PASS. Próxima fase elegível: PG-06 (isolamento científico/modos de acesso). Este relatório não inicia PG-06.
