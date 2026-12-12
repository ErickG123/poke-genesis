# PokéGenesis Desktop

Desktop local com Tauri 2 + Angular 22. A interface chama um subprocesso Python privado por JSON-RPC/NDJSON em stdin/stdout. A pasta `.local/` mantém runs, sessões, capturas e scripts Lua; os arquivos são ignorados pelo Git.

## Executar

No diretório `apps/desktop/`:

```powershell
npm ci
npm run tauri:dev
```

O app continua executável sem mGBA, mostrando o backend e o emulador como desconectados. A opção `npm start` serve apenas para desenvolver a UI em navegador; IPC Tauri não fica habilitado fora do desktop.

## Sessão mGBA

1. Abra a rota **Sessão de jogo** e escolha **Iniciar sessão**.
2. A UI apresenta o caminho absoluto do `mgba_bridge.lua` gerado para aquela execução e aguarda até 180 s. O formato é `.local/runs/<run-id>/backend/mgba_bridge.lua`.
3. No mGBA, use **Ferramentas > Scripting > Arquivo > Carregar script...**. No seletor, navegue pela barra de endereço (Ctrl+L) e cole o caminho completo exibido pela UI; confirme que o nome termina em `backend\mgba_bridge.lua` e que `<run-id>` é o da execução que acabou de iniciar. Não cole o caminho no campo **Nome do arquivo** nem selecione um Lua de uma execução anterior: cada script usa uma porta temporária própria.
4. O estado só muda para conectado após handshake real. Use **Encerrar sessão** para fechar a sessão; nenhuma ação de jogo é enviada ao iniciar/parar.

As capturas são privadas e locais; nesta fase a prévia de frame na UI informa que não está disponível.

## Validações locais

```powershell
npm test -- --watch=false
npm run lint
npm run format:check
npm run build
npm run test:e2e
npm run tauri:build
```

`npm run tauri:build` compila o app sem criar instalador (`--no-bundle`). A licença de distribuição do produto ainda não foi declarada na raiz do repositório.
