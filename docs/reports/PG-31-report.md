# Relatório PG-31 — Auditoria, backup e release

- **Status:** PARTIAL; release pública BLOCKED.
- **Data:** 2026-12-13.
- **Base:** commit PG-30 `0ff7dd2ae0be26409ad2a9695f22ecf771288962`; auditoria de CI atualizada após `0be0868`.
- **SPEC/ADR:** [SPEC-0031](../specifications/SPEC-0031-auditoria-release.md), [ADR-0030](../adr/ADR-0030-local-selective-backup.md).
- **Evidências:** [run card](../security/PG-31-audit-run-card.md), [auditoria](../security/PG-31-audit.md), [auditoria de dependências](../security/PG-31-dependency-audit.json), [release checklist](../security/PG-31-release-checklist.md), [SBOM](../security/sbom-local.cdx.json).
- **Run ID:** `run-pg31-audit-20261213`.

## Diagnóstico

Antes da fase havia `.gitignore` defensivo e lockfiles por componente, mas não havia backup seletivo, restore, CI versionado, SBOM, checklist de release ou manual de usuário atualizado. O `README.md` descrevia apenas a fundação PG-00 apesar de já haver aplicação desktop e 30 relatórios.

`firered.gba` e `firered.sav` estão presentes na raiz, mas `git ls-files` não os rastreia e as regras de ignore cobrem ROM/save/state/BIOS/dump. Esta fase leu somente nomes de paths via Git e não abriu nem copiou conteúdo desses arquivos. Nenhuma run real ou dado de jogo foi objeto de backup.

## Mudanças

- `python/pokegenesis/backups.py`, `scripts/pg31_backup.py` e schema `pg31-backup-manifest.schema.json`: archive ZIP local para uma pasta escolhida explicitamente sob `.local/`, manifesto com IDs/UTC/paths relativos/tamanhos/SHA-256, verificação integral e restore apenas em workspace novo/vazio; sem overwrite, expurgo ou rede. ROM, save, BIOS, savestate, dump, symlink/junction, path traversal, colisões, ZIP comprimido, membros duplicados e tamanhos acima dos limites são recusados.
- `scripts/pg31_audit.py` verifica paths rastreados/históricos e sete probes de `.gitignore` sem ler conteúdos privados.
- `.github/workflows/ci.yml` configura jobs Windows para Ruff/testes/auditor de paths/Gitleaks/pip-audit, npm audit/formatação/lint/Vitest/build/Playwright e Rust cargo-audit/fmt/clippy/test/build Tauri sem bundle. Não envia artefatos. No run `49089675653`, Python e seus scanners passaram; o job Rust passou cargo-audit/fmt/clippy/testes mas build Angular/Tauri falhou porque `backend.model.ts` não estava versionado; desktop passou Prettier/lint, mas Vitest falhou sem diagnóstico público. A exceção de `.gitignore` e o contrato fonte foram corrigidos localmente; novo CI pendente.
- `scripts/pg31_sbom.py` gera CycloneDX 1.5 dos lockfiles npm/Cargo/Python. O snapshot atual possui 951 componentes: 537 npm, 407 Cargo e 7 Python; 9 metadados de licença não declarados (2 crates internos e 7 pacotes Python). Os hashes dos cinco lockfiles são calculados após normalizar finais de linha para checkouts Windows CRLF e Unix LF. Snapshot gerado após atualizar o pin Python: SHA-256 `7d5ac828779c1d412e73bc206d261b1e759f609388c99d0b5871132baf55cd7e`.
- `pip-audit` 2.10.1 encontrou 12 linhas de advisories (6 IDs únicos) em `pip==24.0`, atualizado para `pip==26.3.1`; nova auditoria dos lockfiles e da venv temporária reportou zero vulnerabilidades. `cargo-audit` 0.23.0 reportou zero vulnerabilidades nos dois Cargo locks e um alerta de crate não mantida (`RUSTSEC-2026-0543`, chrono 0.4.46) no lock Tauri. Ver [`PG-31-dependency-audit.json`](../security/PG-31-dependency-audit.json).
- A análise do run `49089675653` identificou que `backend.service.ts` importa `src/app/core/models/backend.model.ts`, mas esse arquivo de interfaces TypeScript estava ignorado por `**/models/` e nunca fora commitado. O arquivo já existia no checkout local, explicando a divergência local/CI. O `.gitignore` agora permite esse contrato fonte e um teste de regressão verifica que ele não volte a ser ignorado.
- `typescript-eslint` foi atualizado de 8.72.2 para 8.75.0 após `npm audit` inicial detectar 7 advisories moderados em dependências `minimatch`. A auditoria npm completa após a atualização reportou zero vulnerabilidades.
- O Ruff global apontou 51 diagnósticos anteriores em 16 arquivos. Foram corrigidos imports/style e tipos; exceções amplas de cleanup/falha foram mantidas com justificativa inline. Testes de regressão passaram.
- README, manual de usuário, guia de pesquisa, guia backup/restore, release checklist, threat audit, índices, status e cobertura foram atualizados.

## Validação executada

Windows 11, Python 3.12.3, Node 24.18.0/npm 11.5.2, Ruff 0.16.0 e Rust/Cargo 1.98.1:

| Comando | Resultado |
|---|---|
| `python scripts/pg.py test` | execução inicial: 333 testes, 2 skips; reteste atualizado numa venv com locks: 342 testes, 1 skip, exit 0; 10,845 s |
| Reteste desta consolidação, venv temporária com locks PG-09/PG-14 | exit 0; 341 testes, 1 skip, 17,759 s |
| `ruff check python scripts tests` | exit 0, sem diagnósticos |
| `python -m compileall -q python scripts tests` | exit 0 |
| 14 testes focados PG-31 | incluídos na suíte completa; backup/restore, integridade, paths, schema e SBOM |
| `python scripts/pg31_audit.py` no índice candidato | PASS; contagens do índice/histórico atualizadas no run card; 0 paths privados; 7/7 ignore probes |
| `npm audit --audit-level=moderate` | exit 0, zero vulnerabilidades após atualização |
| Prettier, Angular lint, Vitest | exit 0; 12 testes unitários passaram |
| Angular build | exit 0; bundle 303,40 kB raw inicial |
| Playwright Chromium E2E | exit 0; 6/6 passaram |
| Cargo fmt e clippy (Tauri + `pg-logging`) | exit 0 |
| Cargo tests | exit 0; Tauri 0 testes, `pg-logging` 2 testes |
| `cargo build --locked --release` | exit 0; warning não fatal do linker sobre `.lib/.exp` em stdout |
| `npm run tauri:build` | exit 0; `.exe` release sem bundle produzido; sem installer |
| `python scripts/pg31_sbom.py` | exit 0; 951 componentes, 9 licenças ausentes; SHA-256 `7d5ac828779c1d412e73bc206d261b1e759f609388c99d0b5871132baf55cd7e` |
| `pip-audit` 2.10.1 — locks e ambiente temporário | exit 0 após pip 24.0 → 26.3.1; zero advisories conhecidos |
| `cargo-audit` 0.23.0 — dois Cargo locks | exit 0; zero vulnerabilidades e um warning de manutenção |
| Prettier com `endOfLine:auto` em worktree LF e CRLF | exit 0 em ambas |
| `npm run build` / E2E após npm ci limpo | exit 0; bundle 303,40 kB e Chromium 6/6 |
| `git check-ignore --no-index -q apps/desktop/src/app/core/models/backend.model.ts` | exit 1 esperado; teste PG-31 cobre a exceção de código fonte |
| `npm run tauri:build` após tornar o contrato TypeScript versionável | exit 0; executável Windows sem bundle, release 37,99 s; warning do linker não fatal |
| backup → verify → restore em fixtures | passou em diretório temporário; origem `synthetic`, nenhum dado privado real |
| catálogo PG-29 | regenerado após incluir documentação de operações, pesquisa e PG-31; check local e E2E 6/6 do snapshot final validados nesta fase |

O inventário npm e os scanners de advisory consultam registries/DBs públicos; nenhum dado do jogo foi enviado. A chamada Cargo offline inicial falhou porque oito crates não estavam em cache; a repetição respeitou `Cargo.lock`. `pip-audit` e `cargo-audit` foram instalados somente em ambientes/cache temporários; detalhes e hashes dos relatórios estão no registro estruturado. A inspeção de paths isoladamente não varre conteúdo/segredos.

## Gates e cobertura

| Gate | Estado | Evidência / limite |
|---|---|---|
| AUD-01 árvore e história sem artefatos privados | PARTIAL | zero paths privados e Gitleaks sem findings em 56 commits/refs; varredura automatizada não substitui revisão independente nem cobre `.local`/binários |
| AUD-02 dependências/licenças/arquitetura | PARTIAL | npm/pip sem vulnerabilidades conhecidas após correção; cargo sem vulnerabilidades e com 1 warning de manutenção; 9 licenças ausentes |
| BKP-01/BKP-02/BKP-03 contrato software | PASS (fixtures) | checksums/restore/fail-closed exercitados; sem restore real nem recuperação física |
| SEC-31-10 | PASS (scan automatizado) | Gitleaks v8.30.0 validado com fixture positivo (1 finding sintético) e sem findings em 56 commits/refs; metadados e hash do relatório redacted versionados; escopo limitado a patches Git |
| CI-01 | PARTIAL | run `49089675653`: Python/scanners, Rust cargo-audit/fmt/clippy/testes, Prettier e lint PASS; Vitest falhou sem log público e build Tauri apontou TS2307 por modelo fonte ignorado. Exceção e commit de correção aguardam novo run |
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
- O CI remoto `49089675653` aprovou Python com pip-audit/path audit/Gitleaks e o cargo-audit/fmt/clippy/testes Rust; desktop passou Prettier e lint. Vitest falhou sem diagnóstico público. O build Tauri revelou TS2307 para `../models/backend.model`, arquivo existente localmente mas ignorado por `**/models/`. O `.gitignore` agora tem exceção específica e regressão automatizada; o arquivo será versionado. Localmente, suíte Python passou 342/1 skip, Vitest 12/12 e `npm run tauri:build` produziu o executável sem bundle. Novo run deve confirmar os resultados; não foi criada tag nem release.

## Reteste da CI remota

As execuções remotas `49081821340`–`49084173415` foram consultadas pela API pública. O run `49084173415` expôs ausência de NumPy, alias 8.3 em paths Windows e peers npm ocultados por configuração global local. As correções locais passaram a suíte completa (341/1 skip), testes focados, `npm ci`, audit, formatação, lint, Vitest (12), build e E2E (6/6). O run `49085890717` encontrou fragilidade no mock de symlink, corrigida em seguida. O run `49087381956` aprovou o job Python, incluindo path audit e Gitleaks, mas mostrou 49 arquivos com formatação divergente no desktop e falha no build Tauri. A reprodução em worktree CRLF local confirmou que o Prettier seguia os finais Windows; `endOfLine:auto` agora passou em worktrees LF e CRLF. O workflow também captura diagnóstico Tauri sanitizado. Reteste remoto destas alterações pendente; CI-01 permanece PARTIAL.

## Auditorias Python e Rust de dependências — 2026-12-13

`pip-audit` 2.10.1 encontrou 12 linhas referentes a seis IDs de advisory no pin `pip==24.0`. O lock foi atualizado a `pip==26.3.1`; reauditoria dos dois requirements locks e da venv temporária reportou zero vulnerabilidades conhecidas, e o job remoto também passou. `cargo-audit` 0.23.0 verificou 407 pacotes no lock Tauri e um em `pg-logging`: zero vulnerabilidades, com warning de manutenção `RUSTSEC-2026-0543` para `chrono 0.4.46` no lock Tauri; ambos os scans passaram no runner. O banco consultado estava atualizado em 2026-12-11; a análise do grafo ativo não encontrou chrono como dependência normal. Relatórios locais e hashes estão em `docs/security/PG-31-dependency-audit.json`.

PG-31 termina **PARTIAL** com auditoria, CI, SBOM e backup de software exercitados em fixtures; produto e release permanecem bloqueados pelos gates acima. Nenhum resultado de gameplay, treino ou benchmark foi simulado.
