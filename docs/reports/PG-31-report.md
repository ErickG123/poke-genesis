# Relatório PG-31 — Auditoria, backup e release

- **Status:** PARTIAL; release pública BLOCKED.
- **Data:** 2026-12-13.
- **Base:** commit PG-30 `0ff7dd2ae0be26409ad2a9695f22ecf771288962`; alterações PG-31 foram desenvolvidas após essa base.
- **SPEC/ADR:** [SPEC-0031](../specifications/SPEC-0031-auditoria-release.md), [ADR-0030](../adr/ADR-0030-local-selective-backup.md).
- **Evidências:** [run card](../security/PG-31-audit-run-card.md), [auditoria](../security/PG-31-audit.md), [release checklist](../security/PG-31-release-checklist.md), [SBOM](../security/sbom-local.cdx.json).
- **Run ID:** `run-pg31-audit-20261213`.

## Diagnóstico

Antes da fase havia `.gitignore` defensivo e lockfiles por componente, mas não havia backup seletivo, restore, CI versionado, SBOM, checklist de release ou manual de usuário atualizado. O `README.md` descrevia apenas a fundação PG-00 apesar de já haver aplicação desktop e 30 relatórios.

`firered.gba` e `firered.sav` estão presentes na raiz, mas `git ls-files` não os rastreia e as regras de ignore cobrem ROM/save/state/BIOS/dump. Esta fase leu somente nomes de paths via Git e não abriu nem copiou conteúdo desses arquivos. Nenhuma run real ou dado de jogo foi objeto de backup.

## Mudanças

- `python/pokegenesis/backups.py`, `scripts/pg31_backup.py` e schema `pg31-backup-manifest.schema.json`: archive ZIP local para uma pasta escolhida explicitamente sob `.local/`, manifesto com IDs/UTC/paths relativos/tamanhos/SHA-256, verificação integral e restore apenas em workspace novo/vazio; sem overwrite, expurgo ou rede. ROM, save, BIOS, savestate, dump, symlink/junction, path traversal, colisões, ZIP comprimido, membros duplicados e tamanhos acima dos limites são recusados.
- `scripts/pg31_audit.py` verifica paths rastreados/históricos e sete probes de `.gitignore` sem ler conteúdos privados.
- `.github/workflows/ci.yml` configura jobs Windows para Ruff/testes/auditor de paths/Gitleaks, npm audit/formatação/lint/Vitest/build/Playwright e Rust fmt/clippy/test/build Tauri sem bundle. Sem upload de artifacts; resultados remotos aguardam push.
- `scripts/pg31_sbom.py` gera CycloneDX 1.5 dos lockfiles npm/Cargo/Python. O snapshot atual possui 951 componentes: 537 npm, 407 Cargo e 7 Python; 9 metadados de licença não declarados (2 crates internos e 7 pacotes Python). Os hashes dos cinco lockfiles são calculados após normalizar finais de linha para checkouts Windows CRLF e Unix LF. Snapshot após as correções de lockfile: SHA-256 `335544b15e8df605fd70a33ffbd78a6c5c84cc5c9186c1f978e535eba40e174b`.
- `typescript-eslint` foi atualizado de 8.72.2 para 8.75.0 após `npm audit` inicial detectar 7 advisories moderados em dependências `minimatch`. A auditoria npm completa após a atualização reportou zero vulnerabilidades.
- O Ruff global apontou 51 diagnósticos anteriores em 16 arquivos. Foram corrigidos imports/style e tipos; exceções amplas de cleanup/falha foram mantidas com justificativa inline. Testes de regressão passaram.
- README, manual de usuário, guia de pesquisa, guia backup/restore, release checklist, threat audit, índices, status e cobertura foram atualizados.

## Validação executada

Windows 11, Python 3.12.3, Node 24.18.0/npm 11.5.2, Ruff 0.16.0 e Rust/Cargo 1.98.1:

| Comando | Resultado |
|---|---|
| `python scripts/pg.py test` | execução inicial: 333 testes, 2 skips; reteste final numa venv com locks: 341 testes, 1 skip, exit 0; 17,845 s |
| `ruff check python scripts tests` | exit 0, sem diagnósticos |
| `python -m compileall -q python scripts tests` | exit 0 |
| 14 testes focados PG-31 | incluídos na suíte completa; backup/restore, integridade, paths, schema e SBOM |
| `python scripts/pg31_audit.py` | PASS; 515 paths versionados, 797 ocorrências históricas, 0 paths privados; 7/7 ignore probes |
| `npm audit --audit-level=moderate` | exit 0, zero vulnerabilidades após atualização |
| Prettier, Angular lint, Vitest | exit 0; 12 testes unitários passaram |
| Angular build | exit 0; bundle 303,40 kB raw inicial |
| Playwright Chromium E2E | exit 0; 6/6 passaram |
| Cargo fmt e clippy (Tauri + `pg-logging`) | exit 0 |
| Cargo tests | exit 0; Tauri 0 testes, `pg-logging` 2 testes |
| `cargo build --locked --release` | exit 0; warning não fatal do linker sobre `.lib/.exp` em stdout |
| `npm run tauri:build` | exit 0; `.exe` release sem bundle produzido; sem installer |
| `python scripts/pg31_sbom.py` | exit 0; 951 componentes, 9 licenças ausentes; hashes portáveis LF/CRLF |
| backup → verify → restore em fixtures | passou em diretório temporário; origem `synthetic`, nenhum dado privado real |
| catálogo PG-29 | regenerado após incluir documentação de operações, pesquisa e PG-31; check local e E2E 6/6 do snapshot final validados nesta fase |

O inventário npm e metadata Cargo consultam registries para advisories/pacotes fixados; nenhum dado do jogo foi enviado. A chamada Cargo offline inicial falhou porque oito crates não estavam em cache; a repetição respeitou `Cargo.lock`. Na auditoria inicial, Gitleaks, `cargo-audit` e `pip-audit` não estavam disponíveis; posteriormente Gitleaks v8.30.0 foi executado em cache Go temporário e passou, enquanto `cargo-audit` e `pip-audit` ainda não foram executados. A inspeção de paths isoladamente não varre conteúdo/segredos.

## Gates e cobertura

| Gate | Estado | Evidência / limite |
|---|---|---|
| AUD-01 árvore e história sem artefatos privados | PARTIAL | zero paths privados e Gitleaks sem findings em 56 commits/refs; varredura automatizada não substitui revisão independente nem cobre `.local`/binários |
| AUD-02 dependências/licenças/arquitetura | PARTIAL | npm audit PASS e SBOM gerado; 9 licenças ausentes, sem scanner advisory para Rust/Python |
| BKP-01/BKP-02/BKP-03 contrato software | PASS (fixtures) | checksums/restore/fail-closed exercitados; sem restore real nem recuperação física |
| SEC-31-10 | PASS (scan automatizado) | Gitleaks v8.30.0 validado com fixture positivo (1 finding sintético) e sem findings em 56 commits/refs; metadados e hash do relatório redacted versionados; escopo limitado a patches Git |
| CI-01 | PARTIAL | run `49085890717`: Python falhou no mock de symlink com alias 8.3; desktop falhou em Prettier; Rust passou fmt/clippy/testes mas falhou no build Tauri Windows. Mock corrigido; Prettier reproduzido localmente; novo workflow inclui Gitleaks e diagnósticos de Prettier/Tauri |
| REL-01 | PASS como gate fail-closed | checklist não autoriza release com gates de gameplay/licença/versionamento em aberto |
| DOC-01 | PASS | manual, guias, ADR/SPEC, cobertura, relatório e run card criados |

Cobertura observada antes/depois: permanece `0/unknown`. A fase não acessou emulador, agente, ROM, save, frames, dataset ou oracle. Backup sintético não gera evento/observação de jogo.

## Bloqueios para release e retomada

- PG-08 e PG-10 a PG-30 seguem PARTIAL; benchmark, holdout, agente e progresso real não foram demonstrados.
- Não existe licença própria do projeto; dois crates internos e sete componentes Python não declaram licença; revisar assets/branding e notices.
- Gitleaks local não encontrou findings nos 56 commits/refs; o CI passa a repetir a verificação. Cobertura é limitada aos padrões e patches Git conhecidos.
- Versões divergentes (`apps/desktop/package.json=0.0.0`, Tauri `0.1.0`), changelog/notas de release ausentes, installer offline e desinstalação preservando `.local/` não validados.
- Backup não é criptografado, não tem assinatura/rotação, e round-trip real de dados privados não foi executado.
- Threat model permanece na fronteira da aplicação/conta local; AppContainer/ACL OS e sandbox de processo não foram verificados.
- O CI remoto do último push, incluindo a nova etapa Gitleaks, deve ser revisado; nenhum sucesso remoto foi alegado. Não foi criada tag nem release.

## Reteste da CI remota

As execuções remotas `49081821340`–`49084173415` foram consultadas pela API pública. O run `49084173415` expôs, via anotações sanitizadas, ausência de NumPy, diferenças entre paths Windows longos/8.3 e divergência de peers npm escondida pela configuração global local `legacy-peer-deps=true`. Workflow, guards e lockfile foram corrigidos; a suíte local completa (341/1 skip), backup/atlas focados, `npm ci`, audit, formatação, lint, Vitest (12), build e E2E (6/6) passaram. O run remoto `49085890717` confirmou instalação Python/npm, audit npm e locks, mas falhou no teste mock `test_symlink_inside_source_is_rejected`, cuja comparação de path não normalizava o alias 8.3, e no Prettier sem anotação de arquivo. O mock agora compara paths resolvidos; o comando de formatação passou numa worktree Windows LF com os mesmos arquivos e versão local do Prettier, e o workflow foi ampliado para publicar os paths divergentes no próximo erro. Reteste remoto pendente; CI-01 permanece PARTIAL. O SBOM atualizado tem 951 componentes e 9 licenças ausentes.

PG-31 termina **PARTIAL** com auditoria, CI, SBOM e backup de software exercitados em fixtures; produto e release permanecem bloqueados pelos gates acima. Nenhum resultado de gameplay, treino ou benchmark foi simulado.
