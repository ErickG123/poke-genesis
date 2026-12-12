# Relatório PG-07 — Atlas de referência FireRed

- **Status:** PASS para infraestrutura de curadoria, armazenamento, busca, cobertura e rastreabilidade inicial.
- **Data:** 2026-12-12.
- **Commit-base:** `99cb878416a67f7a45afe7f9e63beed028af7f68` (PG-06).
- **Ambiente observado:** Windows PowerShell; Python 3.12.3; SQLite runtime 3.45.1; `jsonschema` indisponível. A validação executável é feita pelo validador fechado do projeto e pelos testes, sem alegar uso de JSON Schema externo.

## Resultado

Foi criado schema versionado para registros do atlas, catálogo JSON com sete fatos estruturais atribuídos e revisão upstream pinada, persistência privada em `.local/atlas/reference`, CLI de sync/busca/cobertura/verificação/renderização, Markdown navegável e integração com a matriz de cobertura. O papel `researcher` acessa o atlas de referência; a ACL de PG-06 continua negando acesso ao papel `agent` e sua projeção não recebe os registros.

Os sete fatos são três IDs/tipos de mapa (Pallet Town, Route 1 e Viridian City) e quatro conexões dirigidas, conferidos no repositório `pret/pokefirered`, commit `ce6406d8c2eaf46d543c8a2606de0c3cb1951982`. O metadado GitHub consultado retornou `license: null`; nenhum clone ou arquivo upstream foi importado. Apenas metadados factuais mínimos, atribuição e referências com linhas foram catalogados. A identidade/revisão da ROM local permanece `unknown/unmatched`; compatibilidade com o source profile não foi verificada. Nenhum conteúdo da ROM, save, dump, captura, dataset ou namespace oracle foi aberto nesta fase.

## Validações executadas

| Comando/ação | Resultado | Duração/evidência |
|---|---|---|
| `pwsh -NoProfile -File scripts/pg.ps1 test` | exit 0; **90 testes passaram, 1 skip** | 3,88 s; suíte integral do projeto |
| `pwsh -NoProfile -File scripts/pg.ps1 atlas sync` (primeira execução) | exit 0; 7 versões novas, 0 idempotentes | catálogo SHA-256 `32dea980c4fb31b6d9e235ca255631f9176d8f5f6af2f0c14705d48a66f61397` |
| `pwsh -NoProfile -File scripts/pg.ps1 atlas sync` (reexecução) | exit 0; 0 novas, 7 idempotentes | idempotência comprovada sem incremento de versões |
| `pwsh -NoProfile -File scripts/pg.ps1 atlas coverage` | exit 0 | 3 mapas e 4 conexões; denominadores `unknown`, sem frações |
| `pwsh -NoProfile -File scripts/pg.ps1 atlas search pallet` | exit 0 | registros atribuídos retornados no namespace `reference_atlas` |
| `pwsh -NoProfile -File scripts/pg.ps1 atlas verify` | exit 0; `PASS` | SQLite integrity PASS; 7/7 IDs; nenhum ausente |
| `pwsh -NoProfile -File scripts/pg.ps1 atlas render` | exit 0 | `docs/game/reference-atlas.md`, SHA-256 `4fe21c5484fb94a5415272c46da05842f1452925c5708de2157d12d28866b1e9`, 2962 bytes |
| Ruff focado nos módulos/ferramentas/testes PG-07 | exit 0; `All checks passed!` | `ruff check --output-format concise python/pokegenesis/reference_atlas.py python/pokegenesis/isolation.py scripts/pg.py tests/test_pg07_reference_atlas.py tests/test_pg06_isolation.py` |
| `python -m py_compile ...` nos arquivos Python alterados | exit 0 | compilação sintática local |
| Parse PowerShell dos JSON de bundle e schema; `git diff --check` | exit 0 | JSON válido; sem whitespace errors (Git reportou apenas avisos de conversão LF/CRLF no working copy) |

Uma execução inicial de Ruff sobre todos os arquivos alterados identificou advertências legadas em `event_store.py` e `tests/test_event_store.py`, além de ordenação de imports nos novos arquivos. A ordenação dos imports novos foi corrigida; a verificação focada acima passou. Os avisos legados não foram ampliados para uma refatoração alheia ao escopo.

Durante a implementação, testes focados expuseram leitura usando papel de escrita, expectativa de layout antiga do PG-06, idioma da asserção Markdown, comparação de idempotência e busca da conexão bidirecional. Cada falha foi corrigida; a suíte final completa passou. Não houve experimento de jogo nem treinamento.

## Limitações e próximo gate

- O atlas é parcial e descreve exclusivamente o source profile upstream; não confirma compatibilidade com a ROM do usuário.
- Licença upstream não declarada; ampliação de dados derivados depende de rever permissão/licença e manter o escopo factual mínimo.
- Denominadores de todas as categorias são desconhecidos. Não há percentuais, alegação de cobertura total ou registros em observed/agent/oracle.
- A ACL permanece boundary de aplicação, não isolamento de sistema operacional, conforme threat model PG-06.
- Próxima fase elegível: **PG-08 — Oráculo técnico de avaliação**, dependente de PG-01, PG-06 e PG-07. Manter o oráculo separado do agente e aplicar os gates de isolamento antes de qualquer avaliação.

## Artefatos

- Contrato: `packages/contracts/schemas/v1/reference-atlas-entry.schema.json`.
- Bundle atribuído: `data/reference-atlas/firered-en-initial-v1.json`.
- Implementação: `python/pokegenesis/reference_atlas.py` e integração em `python/pokegenesis/isolation.py`, `python/pokegenesis/event_store.py`, `scripts/pg.py` e `scripts/pg.ps1`.
- Testes: `tests/test_pg07_reference_atlas.py`, `tests/test_event_store.py`, `tests/test_pg06_isolation.py`.
- ADR/SPEC: `docs/adr/ADR-0006-curadoria-atlas-referencia.md`, `docs/specifications/SPEC-0007-atlas-referencia.md`.
- Saída navegável: `docs/game/reference-atlas.md`; matriz: `docs/game/cobertura.md`.
- Banco SQLite real fica apenas em `.local/atlas/reference` e não é versionado.
