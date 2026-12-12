# SPEC-0005 — Fundação desktop e IPC

- **Fase:** PG-05
- **Status:** PASS
- **Data:** 2026-12-12
- **Dependências:** PG-00 e PG-04 PASS; PG-04 commit/push `024f8c2`.
- **Escopo:** scaffold Tauri 2 + Angular 22, rotas iniciais, i18n PT-BR/EN, estado real backend/emulador, IPC versionado, controle de processo Python, acessibilidade/tema, permissões mínimas e observabilidade.

## Diagnóstico anterior à implementação

- Branch `main` sincronizada com `origin/main` após o push de PG-04; worktree limpa.
- Node 24.18.0 e npm 11.5.2. Angular CLI global 21.2.6, sem workspace Angular no repositório. O registry npm consultado lista Angular CLI 22.3.1; Angular 22 aceita Node `^24.15.0` e TypeScript `>=6.0.0 <6.1.0` segundo a matriz oficial.
- Rust/Cargo stable MSVC 1.98.1 instalados ao lado de nightly 1.101.0. O nightly está ativo globalmente; o projeto usará `rust-toolchain.toml` para selecionar stable sem mudar configuração global. Tauri CLI não está instalada; registry lista `@tauri-apps/cli` 2.13.0.
- Visual Studio 18 Community com componente C++ x64 localizado via `vswhere`; Edge WebView2 Runtime 158.0.4370.61 presente. `npm run tauri:build` compilou o executável Windows em release sem bundle; o linker emitiu mensagem de criação de `.lib/.exp` em stdout, classificada como warning não fatal pelo Cargo.
- Python 3.12.3 e CLI PG-03 existentes. A CLI real usa mGBA Lua loopback e espera carregamento do script pela GUI; `mgba` não é encontrado no PATH pelo `doctor`. A UI deve exibir `WAITING_FOR_SCRIPT`/`BLOCKED` observado; não inventar estado de jogo ou métricas.
- Não existe `package.json`, `Cargo.toml` Tauri, roteador, IPC ou configuração de UI. O módulo TypeScript de logs PG-04 é framework-free e testado separadamente.
- Diagnóstico corrigido: um comando de `doctor` foi inicialmente passado ao interpretador Python por engano e retornou `SyntaxError`; o comando PowerShell correto `pwsh -NoProfile -File scripts/pg.ps1 doctor` terminou exit 0.

## Base técnica e fontes

- Angular CLI/Angular 22.3.1, Node 24.18.0, TypeScript compatível escolhido pelo lockfile, Vitest default e Signals/zoneless conforme docs Angular. Angular é MIT.
- Tauri/CLI 2.13.0; a release oficial reporta MSRV Rust 1.92, abaixo do stable local 1.98.1. Tauri é MIT OR Apache-2.0. Windows requer MSVC C++ Build Tools e WebView2, ambos detectados localmente.
- Comandos Tauri tipados `invoke` para controle; Channels/eventos para stream de frames. Python backend local é subprocesso sem shell com protocolo JSON-RPC NDJSON v1 em stdin/stdout; stderr local estruturado. Sem sockets externos.
- Fontes consultadas em 2026-12-12: [Angular compatibility](https://angular.dev/reference/versions), [Angular releases](https://angular.dev/reference/releases), [Angular zoneless](https://angular.dev/api/core/provideZonelessChangeDetection), [Angular signals](https://angular.dev/guide/signals), [Angular Vitest](https://angular.dev/guide/testing), [Tauri releases 2.13](https://github.com/tauri-apps/tauri/releases/tag/tauri-v2.13.0), [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/), [Tauri project setup](https://v2.tauri.app/start/create-project/), [Tauri IPC](https://v2.tauri.app/concept/inter-process-communication/), [Tauri frontend calls](https://v2.tauri.app/develop/calling-frontend/) e [Tauri capabilities](https://v2.tauri.app/security/capabilities/).

## Protocolo de IPC

Versão `1.0.0`. Request line: `{"jsonrpc":"2.0","protocol_version":"1.0.0","id":"…","method":"…","params":{}}`. Response correlaciona `id` e tem `result` ou `error`; eventos/notificações não têm id. Máximo por linha 1 MiB; fila até 16 comandos; RPC Rust timeout 20 s; health heartbeat da UI a cada 5 s. Métodos: `system.health`, `system.heartbeat`, `session.start`, `session.action`, `session.pause`, `session.resume`, `session.stop`, `system.cancel`, `system.shutdown`. A sessão manual usa a ponte existente mGBA por TCP efêmero exclusivamente em `127.0.0.1`; a interface Tauri não expõe listener de rede. Stream binário de frames não foi implementado nesta fase; a prévia declara indisponibilidade e evita duplicar imagens no JSON. Schemas/status não incluem dado de oráculo.

## Critérios de aceite

| ID | Critério | Resultado/evidência | Estado |
|---|---|---|---|
| DESK-01 | Angular 22 e Tauri 2 com lockfiles locais | Angular `22.3.3`, CLI `22.3.1`, Tauri CLI/API `2.13.0`, Rust stable MSVC `1.98.1`; `npm ci`, `cargo metadata --locked` | PASS |
| DESK-02 | Abre janela desktop no ambiente suportado | `tauri dev` abriu janela Windows PokéGenesis; backend Python respondeu health real | PASS |
| DESK-03 | Rotas previstas, estados vazios/falhas verdadeiras | 10 rotas; Vitest 2/2; Playwright 2/2; páginas sem resultados não inventam métricas | PASS |
| DESK-04 | Health e sessão PG-03 via IPC | Run `run-pg05-desktop-20261212T183844Z-0670bed9`; handshake mGBA v1; code de header observado AGB-BPRE; captura RGB8 240×160; `simulated=false`; stop concluído | PASS |
| DESK-05 | Supervisor: timeout, backpressure, heartbeat, cancel e shutdown | Rust: timeout 20 s, limite 1 MiB/linha, fila 16, cancelamento mata subprocesso bloqueado, shutdown gracioso; Python processo NDJSON round-trip health/heartbeat/shutdown testado | PASS |
| DESK-06 | Logs locais visíveis e privados | eventos Python mGBA e SessionManager em `.local/runs`; UI consome eventos estruturados; logs nunca incluem payload de frame | PASS |
| DESK-07 | Separação, Signals/zoneless, tema e idioma | Angular standalone Signals, zoneless; TS/HTML/SCSS separados; PT-BR/EN e tema persistente; IPC isolado em Rust/Python | PASS |
| DESK-08 | Acessibilidade, teclado e atalhos | skip link, nav nomeada, labels de controle, foco visível, reduced motion; Ctrl+Shift+1…9/0 navega e ignora campos de edição; UI inventory | PASS |
| DESK-09 | Capabilities mínimas sem execução arbitrária | apenas `core:default`; sem shell/fs plugin; backend sem shell/args de UI; bridge mGBA só loopback privado | PASS |
| DESK-10 | SPEC, ADR, inventário, cobertura, status e relatório | atualização em árvore; relatório lista critérios, comandos, falhas preservadas e limitações | PASS |

## Plano

1. Fixar IPC e versões/segurança no ADR; adicionar schema de request/response e pin de Rust stable.
2. Gerar workspace Angular 22 com build/test Vitest e integração Tauri 2, sem instalação global.
3. Implementar rotas, layout, i18n, tema, estados sem dados e acessibilidade.
4. Construir supervisor Rust e Python NDJSON versionado com limites e ciclo de vida de sessão.
5. Conectar frontend e logs; validar build/test desktop, permissões e integração quando mGBA real estiver acessível.
6. Atualizar inventário de UI, cobertura, SPEC, status, ADR e relatório; parar nesta fase.

## Riscos e rollback

Angular 22.3.3/CLI 22.3.1 e Tauri 2.13.0 são versões efetivamente instaladas no lockfile. A licença de produto não foi inventada (não há licença-raiz declarada); dependências framework/runtime seguem MIT ou Apache-2.0 conforme pacote. Tentativas iniciais de ponte expiraram em 15 s; uma delas também usou o diretório de uma execução anterior no seletor, que carregaria um script Lua ligado a uma porta já encerrada. A orientação da UI/README foi corrigida para colar o caminho absoluto atual pela barra de endereço e conferir `.local/runs/<run-id>/backend/mgba_bridge.lua`. O timeout da ponte foi ampliado para 180 s e o smoke real terminou com handshake. O artefato de uma tentativa concluída teve run-card inicialmente desatualizado; foi corrigido a partir de `session/manifest.json` e `session/events.jsonl`, com trilha em `run-card-correction.json`, e o teste cobre regressão. O stream de frames permanece fora do escopo funcional e é mostrado como indisponível. Rollback reverte scaffold/código PG-05 e mantém dados `.local/`.
