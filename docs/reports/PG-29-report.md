# Relatório PG-29 — Laboratório desktop e documentação navegável

- **Status:** PARTIAL.
- **Data:** 2026-12-13.
- **SPEC/ADR:** [SPEC-0029](../specifications/SPEC-0029-laboratorio-desktop.md), [ADR-0028](../adr/ADR-0028-local-document-catalog.md).
- **Evidências de UI:** [auditoria UX](../desktop/PG-29-ux-audit.md), [relatório E2E](PG-29-e2e-report.md), [run card do catálogo](../desktop/PG-29-document-catalog-run.md).
- **Dependências:** PG-05 PASS; PG-07/18/20/28 PARTIAL. As rotas documentais não vencem gates de jogo/treinamento dessas dependências.

## Diagnóstico e decisão

O inventário PG-05 mostrava `atlas`, `experiments` e `replays` em `EmptyFeaturePage`. Havia documentação versionada, mas sem busca integrada; Knowledge mostrava lineage PG-27 e Training importava relatórios PG-28. A UI não tem um adapter read-only consolidado para consultar EventStore, runs ou blobs privados. ADR-0028 escolheu gerar um asset estático a partir de diretórios allowlisted, sem conceder filesystem amplo à WebView.

A primeira leitura do prompt usou nome incorreto; `prompts/PG-29-laboratorio-ui.md` foi identificado e lido antes de qualquer implementação. Uma tentativa inicial de gerar o catálogo direcionou a saída para `public/docs/` na raiz por resolução incorreta do output relativo; o arquivo criado pelo próprio processo foi removido após conferir o path e a cópia oficial foi gerada sob `apps/desktop/public/docs/`. Nenhum arquivo do usuário foi removido.

## Entrega

- `scripts/pg29_docs_catalog.py` lê 24 categorias allowlisted sob `docs/`, ignora links que não resolvem para outra fonte allowlisted, atribui hash/fonte/namespace/status, exclui `game/rom-identity.md`, `reports/PG-01-report.md` e `operations/inventario-ambiente.md`, e nunca percorre `.local/`. Extrai fingerprint local do relatório PG-01 apenas para redigir os valores exatos de SHA-256/SHA-1/CRC-32/IDs em outros documentos incluídos.
- `apps/desktop/public/docs/catalog.json` contém o snapshot local dos documentos versionados. Para atualizar após editar documentos, executar `npm run docs:catalog` em `apps/desktop/`; `npm run docs:catalog:check` encontra snapshot desatualizado.
- `DocumentationPage` fornece busca em título/caminho/conteúdo, filtros de categoria, paginação de 10, status/source/hash, estado de carregamento/erro/vazio e navegação entre links Markdown locais. Markdown e referências são interpolados como texto seguro; sem HTML arbitrário ou requests de links externos.
- Nenhuma ROM, save, screenshot, dump, dataset ou modelo foi lido. A UI exporta apenas metadados filtrados; não exporta conteúdo documental nem binários.
- `/atlas` separa visualmente `reference_atlas` e `observed_atlas`; `/experiments` e `/replays` filtram documentação por categoria/ID; `/documentation` é o índice geral. Export local de JSON inclui somente metadados/hash/status/referências, sem conteúdo do documento nem binários.
- A navegação de mobile foi ajustada depois de E2E detectar overflow horizontal. Idiomas PT-BR/EN preservados; foi adicionada navegação de documentação ao shell.
- Não foram implementados mapa geométrico, charts, comparador de runs, viewer de frames/replay, export de conteúdo completo, gerador automático de relatório por entidade privada nem settings de storage/backup. Estados de experimento e jogo continuam dependentes de dados elegíveis reais.

## Execução do catálogo

- **Run ID:** `pg29-doc-catalog-final-20261213`; consulte hash e manifesto no [run card](../desktop/PG-29-document-catalog-run.md).
- **Comando:** `npm run docs:catalog`; exit 0; 158 documentos versionados e allowlisted no catálogo final.
- **Validação:** `python scripts/pg29_docs_catalog.py --root . --output apps/desktop/public/docs/catalog.json --check`; exit 0 no snapshot validado. Teste reproduzível com timestamp fixo confirma igualdade de saída.
- **Testes específicos:** `python -m unittest tests.test_pg29_docs_catalog -v`; 2/2, exit 0. Parse sintático JSON do catálogo e schema passou. `jsonschema` não está instalado, então o metaschema não foi executado.

## Validação executada

Ambiente: Windows 11, Python 3.12.3, Node 24.18.0, npm 11.5.2, Angular 22.3.1 local, Playwright 1.66.0, Chromium local. Nenhum pacote foi instalado.

| Comando | Resultado |
|---|---|
| `python scripts/pg.py test` | 312 testes, 2 skips, exit 0; 20,249 s |
| `python -m unittest tests.test_pg29_docs_catalog -v` | 2 testes, exit 0; aproximadamente 0,3 s |
| `npm test -- --watch=false` (`apps/desktop/`) | 5 arquivos, 12 testes, exit 0; 2,17 s |
| `npm run test:e2e` (`apps/desktop/`) | 6/6 Chromium E2E, exit 0; 6,4 s na execução final |
| `npm run build` (`apps/desktop/`) | exit 0; build inicial 303,40 kB; chunk documentação lazy 17,64 kB; 2,711 s |
| `npm run lint` (`apps/desktop/`) | exit 0; 4,265 s |
| `npm run docs:catalog` / `docs:catalog:check` (`apps/desktop/`) | exit 0; 157 fontes allowlisted; geração 0,783 s; hash SHA-256 no run card |
| parse JSON catálogo + schema | exit 0; validação de metaschema não executada |
| `npm run format:check` (`apps/desktop/`) | exit 1; 1,467 s; quatro arquivos anteriores a PG-29 continuam fora do formato Prettier: `knowledge/generations.page.html` e três arquivos de Vision |

Uma primeira execução de unit tests falhou porque o shell tinha a contagem fixa de 10 links de navegação; atualizada para 11 com a entrada de Documentação. O primeiro E2E usou role incorreto para o aviso (`heading` em vez de região `note`), corrigido no teste. O teste de viewport estreito falhou primeiro com `scrollWidth=839` em 390 px; o shell mobile foi corrigido e a execução final passou. Uma chamada inicial do Prettier incluiu o glob inexistente `apps-not-found`; o formatter reportou esse argumento inválido, e os arquivos tocados foram formatados com paths válidos depois. Os resultados negativos são documentados, não contam como sucesso final.

Uma verificação de pacote também foi chamada por engano na raiz do repositório e recebeu `npm ERR! ENOENT` porque `package.json` está em `apps/desktop/`; os mesmos checks foram repetidos no diretório correto e passaram.

## Cobertura e gates

- Antes/depois: cobertura do jogo continua `observed=0/unknown`; nenhum episódio, frame ou fato do jogo foi adicionado. Documentos de referência preservam status `reference_atlas`; cobertura e protocolo do agente têm namespaces distintos.
- DOC-01, NAV-01, SEP-01, STATE-01 e DATA-01: PASS no âmbito do catálogo documental estático e allowlisted.
- A11Y-01: PARTIAL; sem screen reader, medição automatizada de contraste ou axe.
- Integração de Game Lab/RGB, mapa com camadas, Knowledge/Hypothesis Board sobre store real, Experiment Tree com run, comparação/curvas reais, Model/Dataset Registry dinâmico, logs persistentes, settings/backup e E2E de dados reais: BLOCKED/PARTIAL por APIs/dados ausentes.

## Segurança, rollback e retomada

Bundle inclui conteúdo documental público versionado, por isso revisar o catálogo/hash antes de release. Não inclui ROM hash/identidade, inventário com paths locais, `.local/`, imagem, save, oracle, modelo ou dataset privado. Export da UI é metadata-only. Rollback remove rota/catalog builder, sem remover documentos ou evidências locais. Para completar integração: prover consultas read-only por namespace com ACL testada, schema de export redigido, frame channel com backpressure, notas de acessibilidade formal e stress com volume real sintético permitido.

PG-29 permanece **PARTIAL**. Sem navegação comprovada de observação/frame/execução privada, não declarar o critério de aceite integral como PASS.
