# Relatório E2E PG-29

- **Execução final:** 2026-12-13, Chromium Playwright 1.66.0 no Windows 11, Node 24.18.0/npm 11.5.2.
- **Comando:** `npm run test:e2e` em `apps/desktop/`.
- **Resultado final:** 6 testes passaram em 6,4 s; exit 0.

| Caso | Evidência |
|---|---|
| Navegador sem IPC e navegação para Training Arena | browser mode continua claro; gate PG-15 aparece como bloqueado |
| Atalho de teclado existente | `Ctrl+Shift+2` abre Gameplay |
| Pesquisa de documento | pesquisa por SPEC-0029 encontra e abre a fonte local |
| Separação de atlas | títulos e banner distintos para referência e cobertura observada |
| Exportação | Playwright recebe `pokegenesis-document-index.json` da lista filtrada |
| Viewport estreito | 390×844 sem overflow horizontal da página e campo de busca visível |

## Falhas preservadas e correções

A primeira execução PG-29 do E2E encontrou duas falhas reais de teste/layout. Um locator esperava o aviso de bloqueio como heading, mas ele é `<strong>` dentro de uma região `role=note`; o E2E foi corrigido para consultar a região sem alterar o produto. Um teste em 390 px detectou scroll horizontal até 839 px; a barra de navegação mobile foi limitada ao container e recebeu overflow horizontal próprio, e grid/colunas ganharam `min-width: 0`. A execução final repetiu os seis casos com sucesso.

O relatório E2E deriva somente comportamento de interface e catálogo local. Não demonstra conectividade Tauri, gameplay, validade de dados de jogo ou testes com leitor de tela.
