# Inventário de UI — PG-05

## Navegação

Aplicação local Tauri 2 + Angular 22, zoneless e Signals. As rotas são independentes e carregadas sob demanda: `overview`, `gameplay`, `vision`, `atlas`, `knowledge`, `experiments`, `training`, `replays`, `logs` e `settings`.

| Área | Estado nesta fase | Evidência mostrada |
|---|---|---|
| Visão geral | Estado real do subprocesso e da sessão | health Python, mGBA conectado/desconectado, ID da sessão ou `unknown` |
| Sessão de jogo | Controle manual por IPC para mGBA Lua | Iniciar/pausar/retomar/parar; script privado enquanto aguarda; caminho `.local/runs/<run-id>/backend/mgba_bridge.lua` com instrução para colar pela barra de endereço do seletor; só controles A/B/d-pad explícitos |
| Visão, atlas, conhecimento | Sem pipeline nesta fase | Estado vazio; sem dados inventados |
| Experimentos, treinamento, replays | Sem execuções/modelos nesta fase | Estado vazio; sem métricas fictícias |
| Logs | Eventos estruturados recebidos no processo UI atual | lista vazia ou eventos reais recebidos; nenhum frame serializado como log |
| Configurações | Preferências locais | idioma PT-BR/EN, tema claro/escuro persistidos em localStorage |

## PG-29 — documentação navegável

O catálogo local estático é gerado por `scripts/pg29_docs_catalog.py` a partir de allowlist de Markdown em `docs/`, com denylist de ROM identity/inventário local; nunca lê `.local/`. Document Explorer em `/documentation` permite busca, categorias, paginação e links internos. `/atlas` apresenta referências e cobertura observada em seções separadas. `/experiments` e `/replays` indexam documentos permitidos pelo tipo/ID; não carregam métricas nem sessões reais de EventStore. Exporta somente metadados do índice. Ver [SPEC-0029](../specifications/SPEC-0029-laboratorio-desktop.md), [auditoria UX](PG-29-ux-audit.md) e [relatório PG-29](../reports/PG-29-report.md).

No navegador fora do Tauri, UI avisa que IPC está indisponível. A prévia de frame permanece visivelmente indisponível; a captura binária já existe no backend de sessão, mas canal de frame não foi implementado na interface.

## Acessibilidade e teclado

- Link “Pular para o conteúdo”, regiões `<nav>`/`<main>`, hierarquia de títulos por página, nomes acessíveis para controles de gameplay/tema/idioma e `aria-live` para logs/estados.
- Foco visível de 3 px em navegação/controles, layout responsivo e regra `prefers-reduced-motion`.
- Atalhos globais de navegação: `Ctrl+Shift+1` visão geral, `…+2` sessão de jogo, `…+3` visão, `…+4` atlas, `…+5` conhecimento, `…+6` experimentos, `…+7` treinamento, `…+8` replays, `…+9` logs e `…+0` configurações. Atalhos são ignorados em `input`, `select`, `textarea` e conteúdo editável.
- Vitest testa o shell/acessibilidade e o atalho; Playwright cobre estado de navegador, tela vazia e atalho em Chromium.

## Segurança e observabilidade da interface

Tauri capability da janela principal concede somente `core:default`; sem plugins shell/filesystem. UI não aceita comandos ou caminhos arbitrários. Sessões ficam em `.local/runs/`. O caminho Lua é apresentado só no estado `WAITING_FOR_SCRIPT`; o campo não é enviado a serviço externo. Textos de status derivam do backend; vazios/erros ficam explícitos.
