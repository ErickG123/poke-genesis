# ADR-0004 — IPC do desktop e supervisor do backend

- **Status:** Aceita e validada em PG-05.
- **Data:** 2026-12-12
- **Contexto:** o desktop Tauri precisa controlar um backend Python de pesquisa sem expor shell, criar listener desktop externo ou misturar streaming de imagem ao canal de controle.

## Decisão

- Frontend Angular chama comandos Tauri tipados (`invoke`) para operações síncronas/curtas do control plane.
- Tauri Rust supervisiona um único subprocesso Python sem shell, com executable/args fixos, diretório raiz permitido e stdin/stdout pipes.
- Rust ↔ Python usa JSON-RPC 2.0 sobre NDJSON, com `protocol_version=1.0.0`, IDs correlacionáveis, respostas tipadas, notificações de health/logs e esquema JSON versionado em `packages/contracts/schemas/v1/desktop-ipc.schema.json`.
- `system.heartbeat` é chamado pela UI a cada 5 s; mede responsividade do subprocesso e não substitui o estado real do emulador. O timeout Rust é 20 s, o limite é 1 MiB por linha e a fila aceita até 16 comandos pendentes.
- `system.shutdown` tenta parar sessão e aguardar flush/exit; timeout termina subprocesso e registra encerramento forçado. Não há shell arbitrário, comando fornecido pela UI ou listener externo do desktop. A ponte mGBA existente do PG-02 continua usando TCP efêmero ligado exclusivamente a `127.0.0.1`; nenhuma porta externa é publicada.
- Commands/eventos JSON carregam controle e estado. Bytes de frames, se enviados, usam Tauri Channel binário separado com backpressure/cancelamento, nunca payload JSON repetido.
- Tauri capability é restrita à janela principal e só às permissões core necessárias; nenhuma permissão filesystem/shell plugin ampla nesta fase. O backend só grava sob `.local/runs/`; o caminho do interpretador é configurável por `POKEGENESIS_PYTHON`, sem shell ou argumentos controlados pela UI.

## Alternativas

1. Subprocesso Python por comando: evita processo persistente, mas não suporta sessão contínua/control streaming; rejeitado.
2. Socket TCP local: exigiria porta, bind/ACL e tratamento de exposição; stdio é privado ao processo e elimina socket.
3. Tauri events para stream de frames: docs Tauri indicam eventos para pequenos payloads, não alto throughput; Channels são apropriados para stream ordenado.
4. Todas as rotinas no Rust: duplicaria lógica científica/sessões PG-03; Python permanece fonte operacional nesta fase.

## Consequências e rollback

Há duas fronteiras: WebView↔Tauri e Tauri↔Python. O JSON é inspecionável e testável; stdout é reservado ao protocolo, logs ficam em stderr. O supervisor deve descartar/rotular mensagens incompatíveis e nunca interpretar logs como respostas. A carga manual da ponte pode levar tempo; PG-05 usa timeout limitado de 180 s e registra falhas, enquanto o timeout RPC Rust permanece em 20 s. Reverter em ADR posterior sem remover sessões/logs locais; a API Python PG-03 permanece utilizável pela CLI.

## Validação PG-05

- Build/dev Tauri real abriu janela no Windows e obteve health do subprocesso Python real.
- Run `run-pg05-desktop-20261212T183844Z-0670bed9` aceitou handshake Lua versão 1, game code observado `AGB-BPRE`, captura RGB8 240×160, sessão manual `simulated=false` e encerramento registrado por `SessionManager`.
- O hash/revisão da ROM permanecem `unknown`; o handshake não altera a identidade técnica registrada nem preenche conhecimento/cobertura do jogo.

## Fontes verificadas

- Tauri commands/JSON-RPC style: https://v2.tauri.app/concept/inter-process-communication/ (docs oficiais consultadas em 2026-12-12; Tauri 2; licença MIT OR Apache-2.0).
- Tauri events vs channels: https://v2.tauri.app/develop/calling-frontend/ (docs oficiais consultadas em 2026-12-12; eventos pequenos e channels para streaming eficiente).
- Tauri capabilities: https://v2.tauri.app/security/capabilities/ (docs oficiais consultadas em 2026-12-12).
