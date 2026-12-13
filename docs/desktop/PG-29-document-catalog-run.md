# Run card PG-29 — Catálogo documental local

- **Run ID:** `pg29-doc-catalog-final-20261213`.
- **Propósito:** gerar a projeção navegável e revisável das fontes documentais públicas do repositório.
- **Comando:** `npm run docs:catalog` em `apps/desktop/` (delegado ao script versionado `scripts/pg29_docs_catalog.py`).
- **Ambiente:** Windows 11, Python 3.12.3, Node 24.18.0, npm 11.5.2; sem chamadas de rede.
- **Gerado em:** `2026-12-13T07:27:22.218954Z` (snapshot atualizado para incluir documentos PG-30/31, operações e pesquisa).
- **Entrada:** allowlist de Markdown versionado sob `docs/`; inclui guias allowlisted de `operations/` e `research/`; exclui `game/rom-identity.md`, `reports/PG-01-report.md` e `operations/inventario-ambiente.md`; valores de fingerprint privado são redigidos nos documentos incluídos.
- **Saída:** `apps/desktop/public/docs/catalog.json`, `schema_version=1.0.0`, 179 documentos; `catalog_sha256=b0f47e5d6c57ef1a19214ea15e92477a92d36a85068231f18c0645f1f34ba6f7`.
- **Validação:** `npm run docs:catalog:check` exit 0 no snapshot final; duas execuções com timestamp fixo geraram igualdade exata; 2 testes de catálogo passaram dentro da suíte. Geração PG-31 final: exit 0 em 0,7 s.
- **Privacidade:** nenhum arquivo de `.local/`, ROM, save, screenshot, dump, dataset ou modelo foi lido. O export da UI inclui somente metadados filtrados; não inclui conteúdo documental nem binários.
- **Limites:** catálogo é snapshot do repositório no momento da geração. Após alterações em documentos permitidos, rode `npm run docs:catalog`; `docs:catalog:check` detecta fonte desatualizada.
