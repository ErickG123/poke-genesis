# Run card PG-29 — Catálogo documental local

- **Run ID:** `pg29-doc-catalog-final-20261213`.
- **Propósito:** gerar a projeção navegável e revisável das fontes documentais públicas do repositório.
- **Comando:** `npm run docs:catalog` em `apps/desktop/` (delegado ao script versionado `scripts/pg29_docs_catalog.py`).
- **Ambiente:** Windows 11, Python 3.12.3, Node 24.18.0, npm 11.5.2; sem chamadas de rede.
- **Gerado em:** `2026-12-13T06:46:33.253341Z` (snapshot atualizado ao incluir os documentos PG-30).
- **Entrada:** allowlist de Markdown versionado sob `docs/`; exclui `game/rom-identity.md`, `reports/PG-01-report.md` e `operations/inventario-ambiente.md`; valores de fingerprint privado são redigidos nos documentos incluídos.
- **Saída:** `apps/desktop/public/docs/catalog.json`, `schema_version=1.0.0`, 165 documentos; `catalog_sha256=82660dfed59653859da6b74c9bb5cf3ec704c4c49ac90b1f125d4e4b9b54509a`.
- **Validação:** `python scripts/pg29_docs_catalog.py --root . --output apps/desktop/public/docs/catalog.json --check` exit 0; duas execuções de teste com timestamp fixo geraram igualdade exata; 2 testes de catálogo passaram. Geração final: exit 0 em 0,783 s.
- **Privacidade:** nenhum arquivo de `.local/`, ROM, save, screenshot, dump, dataset ou modelo foi lido. O export da UI inclui somente metadados filtrados; não inclui conteúdo documental nem binários.
- **Limites:** catálogo é snapshot do repositório no momento da geração. Após alterações em documentos permitidos, rode `npm run docs:catalog`; `docs:catalog:check` detecta fonte desatualizada.
