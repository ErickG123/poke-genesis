# SPEC-0029 — Laboratório desktop e documentação navegável

- **Status/data:** PARTIAL / 2026-12-13.
- **Dependências:** PG-05 PASS; PG-07, PG-18, PG-20 e PG-28 PARTIAL. Esta fase pode entregar navegação e observabilidade documental sem afirmar ausência de dados privados não exportados.
- **Diagnóstico inicial:** shell Angular 22/Tauri 2 tem rotas Overview, Gameplay, Vision, Knowledge, Training, Logs e Settings; Atlas, Experiments e Replays ainda carregam `EmptyFeaturePage`. A página Knowledge cobre lineage PG-27 e Training lê resumo local PG-28. Documentos científicos versionados existem em `docs/`, mas não há catálogo pesquisável nem caminhos de descoberta na UI. Chromium E2E usa Playwright 1.66.0; dependências locais do workspace estão instaladas.
- **Falha de inspeção registrada:** a primeira leitura tentou `prompts/PG-29-laboratorio-desktop.md`, que não existe. O prompt correto é `prompts/PG-29-laboratorio-ui.md`; nenhuma edição ocorreu antes da correção.
- **Plano:** gerar catálogo documental determinístico e redigido a partir de uma allowlist; validar IDs e links; construir Document Explorer com busca, filtro, paginação e navegação por referências locais; substituir telas vazias de Atlas/Experimentos/Replays por visões documentais com fontes e namespaces separados; registrar auditoria UX e E2E com catálogo sintético; atualizar o inventário/status/cobertura.
- **Escopo desta entrega:** documentação local em Markdown e referência navegável entre arquivos permitidos. Não acessar `.local/`, banco privado, ROM/save, oracle nem serviço externo. Não desenhar mapa geométrico ou curvas sem dados reais. Sessão de jogo, streaming RGB, backup/restore, settings de storage, comparação de métricas e painéis de registros de artefatos continuam dependentes de APIs/execuções próprias.

## Critérios de aceite

| ID | Critério | Evidência prevista |
|---|---|---|
| DOC-01 | Catálogo gerado idempotentemente, com allowlist, IDs estáveis, origem/namespace e links resolvidos; dados privados excluídos | teste CLI e manifest catalog |
| NAV-01 | busca textual, filtros, paginação, seleção de documento e referências internas navegáveis | Vitest e Playwright |
| SEP-01 | atlas de referência separado de cobertura observada; claims/hipóteses não elevados | estrutura, UI e testes |
| STATE-01 | loading/error/empty e status/fonte expostos sem métricas fabricadas | testes de componente/E2E |
| A11Y-01 | navegação por teclado, labels, foco e PT/EN; revisão de contraste e viewport | auditoria UX + E2E |
| BUILD-01 | build e regressão desktop passam | logs de comandos |
| DATA-01 | regeneração local idempotente/redigida e catálogo sem referências externas inline convertidas em navegação local | hash e validador |

## Estado dos gates

| Gate | Estado | Evidência |
|---|---|---|
| DOC-01 | PASS (catálogo allowlisted) | 157 docs gerados; fingerprints da ROM redigidos, relatório de identidade/inventário local excluídos; links internos resolvidos no catálogo; 2 testes Python |
| NAV-01 | PASS (Document Explorer) | busca, categorias, 10 por página, detalhe, links relativos; 2 Vitest e E2E |
| SEP-01 | PASS (índice) | grupo reference_atlas separado de observed_atlas; nenhum bundle de oracle de execução; E2E confirma os dois grupos |
| STATE-01 | PASS (catálogo documental) | loading, erro, retry, vazio de filtro, namespace/status/source visíveis; estados de datasets/runs reais ainda dependem de adapter |
| A11Y-01 | PARTIAL | teclado semântico, foco e viewport mobile verificados; sem leitor de tela, medição de contraste ou axe |
| BUILD-01 | PASS | 312 testes Python/2 skips, 12 Vitest, 6 Chromium E2E, build e lint passam |
| DATA-01 | PASS (escopo allowlist) | script determinístico, hash e `--check`; export da UI somente metadata; sem rede/filesystem arbitrário |

**Estado final:** PARTIAL. A documentação do repositório está navegável; atlas geométrico, consultas a runs/datasets/modelos/frames privados, hipótese/experimento com dados reais, viewer de replay, settings de storage/backup, comparação de métricas, stress de alto volume e auditoria formal de acessibilidade não foram integrados. Não há evidência nova de gameplay ou cobertura observada.

## Riscos e limites

- Bundle documental contém somente arquivos de allowlist sob `docs/`; nunca varre `.local/` e exclui inventário com caminhos pessoais e identidade/hash privado da ROM.
- Conteúdo Markdown é exibido como texto escapado pelo Angular. Links HTTP(S) ficam como texto da fonte; referências relativas locais só abrem se o destino também estiver no catálogo.
- Status de fase significa estado documental do projeto, não estado de experimento ou progresso de jogo.
- Sem adapter read-only do EventStore, documentação pode apontar para IDs/artefatos privados, mas não mostrar frames ou registros privados automaticamente.
