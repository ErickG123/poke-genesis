# ADR-0028 — Catálogo documental estático e allowlisted

- **Status:** Aceita para PG-29.
- **Data:** 2026-12-13.

## Contexto

A UI Tauri não concede acesso amplo ao filesystem e não deve consultar namespaces privados/oráculo. O repositório tem documentação curada em Markdown, mas três rotas de pesquisa estão vazias. Abrir paths arbitrários do filesystem na WebView ampliaria a fronteira de segurança e não permitiria busca e navegação reproduzíveis.

## Decisão

Um script Python local lê uma lista de diretórios documentais versionados e uma denylist de arquivos sensíveis; produz `apps/desktop/public/docs/catalog.json` ordenado, com `schema_version`, timestamp de geração UTC, hash do conteúdo, metadados de namespace/fonte e links internos resolvidos. A UI carrega apenas esse asset estático, oferece busca, filtro e paginação e renderiza Markdown como texto. Regenerar catálogo é uma operação explícita; o bundle nunca lê `.local/`, paths informados pelo usuário, banco de dados, ROM, saves ou dados do atlas/oráculo privado. O script extrai localmente SHA-256, SHA-1, CRC-32, `rom_id` e `variant_id` do relatório PG-01 para substituí-los por marcador de redaction em todos os documentos incluídos; o relatório de identidade detalhado de PG-01 é excluído.

Atlas de referência (`reference_atlas`) e cobertura/observações (`observed_atlas`) são categorias separadas em índice e na página. O leitor de arquivos usa allowlist e tamanho máximo; destinos relativos fora do catálogo são tratados como referências não navegáveis.

## Alternativas

- Plugin filesystem Tauri: rejeitado nesta fase por conceder leitura ampla a conteúdo privado.
- Markdown renderer com HTML/plugins remotos: rejeitado; adiciona superfície e não é necessário para texto e refs internas.
- Ler diretamente os relatórios de execução privados: bloqueado por separação de namespaces e ausência de API read-only consolidada.

## Consequências e rollback

Build inclui uma cópia estática, versionada e revisável das fontes allowlisted. Ao atualizar documentos, o operador deve rodar o gerador novamente. Catálogo ausente/corrompido resulta em estado explícito de erro/empty. Um adapter IPC futuro poderá acrescentar consultas restritas sob outro contrato; não deve ampliar este catálogo silenciosamente. Rollback remove a rota e o gerador sem alterar documentos-fonte.

## Fontes técnicas

- Angular template interpolation, escaping padrão da plataforma: https://angular.dev/best-practices/security (Angular 22, consultado em 2026-12-13; MIT).
- A decisão não adiciona dependências de UI, parser Markdown, ícones ou serviços de terceiros.
