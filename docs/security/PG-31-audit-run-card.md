# Run card PG-31 — auditoria local e backup sintético

- **Run ID:** `run-pg31-audit-20261213`.
- **Data:** 2026-12-13; consolidação inicial às 07:25 UTC, depois retestes de portabilidade, CI e dependências.
- **Checkout base:** `0ff7dd2ae0be26409ad2a9695f22ecf771288962` (PG-30); alterações PG-31 ainda não commitadas no preflight.
- **Ambiente:** Windows 11, Python 3.12.3, Node 24.18.0/npm 11.5.2, Ruff 0.16.0, Rust/Cargo 1.98.1, Chromium/Playwright local.
- **Dados do jogo:** ROM/save não lidos, copiados, abertos, empacotados ou enviados. Testes de backup usaram fixtures `synthetic` em diretório temporário e o runner limpou a fixture temporária de teste.

## Execuções e resultados

| Comando / ação | Exit | Duração / resultado |
|---|---:|---|
| `npm audit` antes da atualização (`apps/desktop/`) | 1 | 7 advisories moderados na cadeia `typescript-eslint` → `minimatch`; resultado negativo preservado na auditoria |
| `npm install --save-dev --save-exact typescript-eslint@8.75.0` | 0 | 3,5 s; atualizou dependência existente/lockfile; instalador reportou 35 pacotes removidos, 4 alterados e 551 auditados |
| `npm audit --audit-level=moderate` após atualização | 0 | zero vulnerabilidades; confirmação JSON final total=0 |
| `npm run docs:catalog:check` (`apps/desktop/`) | 0 | 179 documentos; hash final registrado no run card PG-29 |
| `ruff check python scripts tests` | 0 | 51 avisos preexistentes foram corrigidos em 16 arquivos; 6 capturas amplas preservadas com racional; saída final limpa |
| `python -m compileall -q python scripts tests` | 0 | compilação sintática de pacotes, scripts e testes |
| `python scripts/pg.py test` (antes do push inicial) | 0 | 333 testes, 2 skips, 10,513 s; fixtures/suítes locais, sem ROM |
| `python -m unittest tests.test_pg31_backup tests.test_pg31_audit tests.test_pg31_sbom -v` | — | 14 testes focados fazem parte da suíte final; round-trip, checksum, traversal, duplicatas, colisões, paths privados, schema e SBOM |
| `npm run format:check` | 0 | 5 arquivos preexistentes formatados; todos os alvos passaram |
| `npm run lint` / `npm test -- --watch=false` | 0 / 0 | lint passou; 5 arquivos e 12 testes passaram em 2,19 s |
| `npm run build` | 0 | bundle UI completo; chunk principal 303,40 kB; documentação lazy 17,64 kB |
| `npx playwright install chromium` / `npm run test:e2e` | 0 / 0 | Chromium local disponível; execução final 6/6 em 6,3 s |
| Cargo fmt / clippy desktop e `pg-logging` | 0 | formatação e lints sem erro com toolchain pinada |
| `cargo test` desktop e `pg-logging` | 0 | desktop: 0 testes Rust; logging: 2 testes passaram |
| `cargo build --locked --release` / `npm run tauri:build` | 0 / 0 | executável Windows sem bundle produzido; linker emitiu aviso stdout não fatal; nenhum installer foi criado |
| `python scripts/pg31_sbom.py` (snapshot inicial) | 0 | CycloneDX 1.5, 948 componentes, 5 lockfiles, 9 licenças não declaradas; artefato SHA-256 `97064ebd8b6dc541868c2eb208422d1a6a508b27800638f33351c429cece26c2` |
| `python scripts/pg31_audit.py` | 0 | 515 paths no índice staged, 729 ocorrências de paths na história pré-commit; 0 paths privados e 7/7 probes de ignore aprovados; não lê conteúdos |
| `npm run docs:catalog` / `npm run docs:catalog:check` (`apps/desktop/`) | 0 / 0 | 179 documentos; snapshot regenerado e check posterior passou |
| `python scripts/pg31_backup.py` API em testes unitários | 0 | backup → verificação → restore íntegro em workspace sintético temporário; não exercita dados privados atuais |

O SBOM agrega 534 componentes npm, 407 Cargo e 7 Python. Duas crates locais e sete entradas Python não declaram licença nos metadados usados. Cargo metadata não estava disponível offline inicialmente e baixou oito crates fixados no lockfile; dados de jogo não foram enviados.

## Falhas e correções preservadas

- A primeira busca presumiu um nome incorreto de prompt PG-31; o índice indicou `prompts/PG-31-auditoria-release.md` e o prompt correto foi lido antes da implementação.
- Caminhos de docs/README e `pyproject.toml` inexistente foram tentados durante inventário; corrigidos após inspecionar os caminhos existentes.
- Ruff global inicial reportou 51 problemas; uma correção automática removeu/ordenou importações e os casos restantes foram corrigidos ou documentados como captura intencional. A suíte completa passou depois.
- `py_compile` recebeu glob no formato Unix que PowerShell não expande; substituído por `compileall`.
- O primeiro SBOM não encontrou o shim `npm` pelo nome usado em `subprocess`; ajustado para `npm.cmd` no Windows e geração passou.
- A primeira leitura de `pip inspect` falhou por codificação cp1252 em metadado Unicode; repetida com saída UTF-8. Uma consulta posterior apontou caminho de trabalho errado e não alterou arquivos.
- Prettier inicial reportou cinco arquivos; todos foram formatados e a checagem final passou.
- Uma guarda PowerShell de paths staged leu `$LASTEXITCODE` residual após `Select-String` e sinalizou falsamente um path privado; a inspeção direta não mostrou correspondências e a repetição por contagem da coleção confirmou zero.
- Cargo metadata offline falhou por crates ausentes no cache; a chamada online respeitou lockfile e completou o inventário. Auditoria npm inicial encontrou advisories e foi corrigida.

## Reteste remoto de portabilidade — commit inicial `2a4710c`

O push inicial iniciou a execução GitHub Actions `49081821340`. A API pública mostrou `python` e `desktop` com falha; `rust` seguia `in_progress` na última consulta. A interface pública exige login para abrir os logs e o endpoint de download respondeu HTTP 403 (`Must have admin rights to Repository`), então as mensagens detalhadas não foram obtidas.

Reprodução sem `.git` em uma extração temporária de `git archive` identificou que o teste de ignore falha ali por falta do repositório Git (exit 128; não representa checkout de CI) e encontrou três falhas reais no teste do SBOM: os hashes dos cinco lockfiles foram calculados a partir dos bytes originais, sensíveis à conversão CRLF/LF do checkout Windows. A correção normaliza finais de linha para LF antes de gerar/verificar o hash. O novo teste cobre equivalência LF/CRLF.

| Comando / ação | Exit | Resultado |
|---|---:|---|
| `npm ci` em extração temporária limpa; Node 24.18.0/npm 11.5.2 | 0 | 550 pacotes instalados, zero vulnerabilidades; falha remota não reproduzida localmente, provável dependência de rede/runner ainda não confirmada |
| `python -m unittest tests.test_pg31_sbom -v` | 0 | 2 testes passaram, incluindo estabilidade entre finais LF/CRLF |
| `python scripts/pg.py test` | 0 | 334 testes, 2 skips, 16,607 s; fixtures e validação local, sem ROM |
| `ruff check python scripts tests` | 0 | sem diagnósticos |
| `python scripts/pg31_audit.py` | 0 | PASS; 515 paths versionados, 780 ocorrências históricas, 0 paths privados, 7/7 probes |
| `python scripts/pg31_sbom.py` | 0 | 948 componentes, 5 lockfiles, 9 licenças ausentes; novo snapshot SHA-256 `c638ec8731716829a367f79516eb72de6133b0d834dc6a1fa52ff1e792bffa1f` |

O snapshot foi regenerado após a correção. A repetição remota do workflow no commit de correção é necessária para confirmar a hipótese de CRLF e reavaliar o erro de rede em `npm ci`.

Como o reteste do commit `74e87b8` voltou a falhar nos mesmos passos e os logs continuam sem detalhe acessível pela API pública, o workflow agora emite anotações sanitizadas com nomes de casos Python `FAIL/ERROR` e códigos/diagnósticos `npm error`; workspace e URLs são removidos das anotações. As saídas completas não são enviadas como artefato. Este é um mecanismo de diagnóstico; a causa remota ainda não está confirmada.

O terceiro run `49083439701` mostrou os casos Python afetados: módulo de demonstrações PG-16, atlas PG-07 e backup PG-31. O host local já tinha NumPy, mas o job Python instalava apenas Ruff. Uma venv mínima de CI reproduziu exatamente `ModuleNotFoundError: No module named 'numpy'`; uma venv temporária com os dois lockfiles existentes (`requirements-pg09.lock` e `requirements-pg14.lock`) passou a suíte limpa.

| Comando / ação | Exit | Resultado |
|---|---:|---|
| venv temporária mínima: Ruff `0.16.0` + `python scripts/pg.py test` | 1 esperado | 326 testes executados, 2 skips; erro de importação PG-16 por NumPy ausente |
| venv temporária com `-r requirements-pg09.lock -r requirements-pg14.lock`, Ruff `0.16.0`, `python scripts/pg.py test` | 0 | 340 testes, 1 skip, 12,132 s; Windows, sem dependência do `.venv` global |
| Instalação dos dois lockfiles na venv temporária | 0 | NumPy 2.5.5, OpenCV headless 5.1.0.95, Gymnasium 1.4.0 e dependências fixadas instalados localmente na venv; sem instalação global |

O job agora instalará esses lockfiles antes da suíte. A venv completa também passou nos testes de backup e atlas que tinham aparecido entre as falhas remotas; a causa desses casos no runner GitHub ainda requer reteste.

## Reteste completo de CI Windows — run `49084173415`

As anotações sanitizadas mostraram os detalhes que faltavam:

- O job Python não instalava NumPy; os erros de backup/atlas vinham do caminho temporário em forma curta `C:\Users\RUNNER~1` produzido por `Path.resolve()`, comparado ao caminho longo `C:\Users\runneradmin`. A contenção agora canonicaliza os dois caminhos e a verificação de symlink continua inspecionando a cadeia lexical; o teste PG-07 compara paths resolvidos.
- O npm do host local tinha `legacy-peer-deps=true`; isso ocultava a ausência dos peers `@emnapi/core/runtime@1.11.3` e `@emnapi/wasi-threads@1.2.3` exigidos por `@napi-rs/wasm-runtime`. O app agora fixa `legacy-peer-deps=false` e declara `@emnapi/core`/`@emnapi/runtime` 1.11.3 como dev dependencies; o lockfile foi regenerado sob a configuração estrita.
- A execução `49084173415` ocorreu antes dessas correções; Python, `npm ci` e o segundo `npm ci` no job Rust falharam. Um novo workflow deve validar o commit que inclui as correções.

| Comando / ação | Exit | Resultado |
|---|---:|---|
| suíte completa numa venv temporária com os locks PG-09/PG-14 | 0 | 341 testes, 1 skip, 17,845 s; sem dependências do Python global |
| `ruff check python scripts tests` | 0 | sem diagnósticos após ordenação dos imports |
| backup e atlas focados no Windows | 0 | 12 testes de backup e 5 de atlas passaram; teste de alias curto Windows executou e passou |
| `npm ci` com `.npmrc` `legacy-peer-deps=false` | 0 | 553 pacotes, 0 vulnerabilidades |
| `npm audit --audit-level=moderate` | 0 | zero vulnerabilidades |
| `npm run format:check`, lint, Vitest e build | 0 | formatação/lint passaram, 12 testes e build Angular passaram |
| `npm run test:e2e` | 0 | 6/6 testes Chromium passaram em 10,2 s |
| `python scripts/pg31_sbom.py` | 0 | CycloneDX 1.5, 951 componentes, 5 lockfiles, 9 licenças ausentes; SHA-256 `335544b15e8df605fd70a33ffbd78a6c5c84cc5c9186c1f978e535eba40e174b` |
| `pip-audit` 2.10.1: locks + ambiente isolado | 0 após correção | 12 linhas/6 IDs em pip 24.0; atualização para 26.3.1; zero findings na nova análise dos locks e dos 35 pacotes da venv |
| `cargo-audit` 0.23.0: dois Cargo locks | 0 | 0 vulnerabilidades; alerta `RUSTSEC-2026-0543` de manutenção no lock Tauri; relatório/hash em `PG-31-dependency-audit.json` |
| `python scripts/pg31_sbom.py` após atualização do pin pip | 0 | 951 componentes, 5 lockfiles, 9 licenças ausentes; SHA-256 `7d5ac828779c1d412e73bc206d261b1e759f609388c99d0b5871132baf55cd7e` |
| `python scripts/pg31_audit.py` no índice candidato | 0 | 520 paths staged, 838 ocorrências históricas até `c0189ae`, 0 paths privados, 7/7 probes; `contents_read=false` |
| Reteste completo `python scripts/pg.py test` em venv temporária atualizada | 0 | 341 testes, 1 skip, 17,759 s |
| Prettier CRLF após `endOfLine:auto` | 0 | CLI Prettier do app, worktree temporária com CRLF; todos os alvos passaram |
| `npm run tauri:build` com source model presente | 0 | `.exe` release sem bundle construído localmente em 37,99 s; warning não fatal do linker |
| suíte Python após regressão do ignore | 0 | 342 testes, 1 skip, 10,845 s na venv temporária com locks |
| `npm run format:check`, lint e Vitest | 0 | Prettier/lint limpos; 12 testes passaram; Vitest repetido 5 vezes com 12/12 em cada execução |
| Parse YAML workflow / `git diff --check` | 0 | ambos passaram localmente |

Naquele momento, o workflow remoto para o commit de correção ainda não havia sido observado. O estado PG-31/CI permaneceu PARTIAL até o reteste remoto; a suíte local não substitui a execução no runner GitHub.

## Reteste de CI Windows — run `49085890717`

O CI confirmou que `npm ci`, `npm audit` e a instalação Python avançaram. O job Python falhou em `test_symlink_inside_source_is_rejected`: o mock comparava `Path` por igualdade lexical, incompatível com aliases 8.3 do runner; o teste agora compara os caminhos resolvidos. O desktop falhou em `npm run format:check`, sem que o workflow antigo expusesse o arquivo. Repeti localmente o comando equivalente em worktree Windows com arquivos LF e o mesmo Prettier instalado, com exit 0. O job Rust passou fmt/clippy/testes, mas falhou no build do Tauri Windows; a saída detalhada não foi exposta. Os novos steps publicam arquivos Prettier divergentes e diagnósticos sanitizados de erro do build Tauri. Testes focados de backup passaram 12/12 depois do ajuste; novo CI remoto ainda pendente.

## Varredura local do histórico Git — 2026-12-13

| Comando / ação | Exit | Resultado |
|---|---:|---|
| `go run github.com/zricethezav/gitleaks/v8@v8.30.0 --version` com `GOMODCACHE` e `GOCACHE` temporários | 0 | dependências/cache isolados em `%TEMP%`; sem instalação global |
| fixture Git sintética com token descartável conhecido | 1 esperado | 1 finding, provando detecção; nenhum valor sintético foi registrado na evidência |
| `gitleaks git --redact=100 --report-format json --report-path <.local> --log-opts=--all <repo>` | 0 | 56 commits, ~4.470.804 bytes de patches, 1,4 s de scan, zero findings |

Metadados verificáveis: [`PG-31-gitleaks-scan.json`](PG-31-gitleaks-scan.json). O relatório bruto redacted permanece privado em `.local/runs/run-pg31-gitleaks-history-a768786/`; seu SHA-256 é `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` e contém zero findings. A CI foi atualizada para repetir a varredura com versão fixada. Gitleaks inspeciona patches Git e padrões conhecidos; não varreu `.local`, arquivos untracked nem bytes de assets binários, e não substitui revisão humana.

## Artefatos e limites

- SBOM versionado: [`sbom-local.cdx.json`](sbom-local.cdx.json), vinculado pelos hashes dos cinco lockfiles.
- Diagnóstico Ruff inicial e pós-correção: `.local/runs/run-pg31-audit-20261213/ruff-initial.json` e `ruff-after-auto.json` (privados/ignorados pelo Git).
- O runner unittest usa diretórios sintéticos temporários removidos ao terminar; não existe backup de usuário persistido.
- Gitleaks local e remoto, pip-audit e cargo-audit passaram em scans locais/remotos. Licença própria, installer, restore de dados reais e release continuam pendentes. `cargo-audit` também registrou warning de crate não mantida.

## Atualização remota e advisories — 2026-12-13

O run GitHub Actions `49087381956` (commit `0be0868`) aprovou o job Python incluindo Gitleaks. Desktop falhou em Prettier para 49 arquivos porque o checkout Windows foi convertido a CRLF; isso foi reproduzido em worktree própria e corrigido com `endOfLine:auto`, com `format:check` passando tanto no checkout principal quanto na worktree CRLF. Rust falhou no build Tauri e o log antigo não expôs diagnóstico; o workflow local foi alterado para emitir erros sanitizados e tail limitado no próximo run. Portanto, o CI remoto segue PARTIAL.

No run `49089675653` (`c0189ae`), Python/pip-audit/path audit/Gitleaks passaram. Rust passou cargo-audit, fmt, clippy e testes; desktop passou Prettier e lint, mas Vitest falhou apenas com exit code público. Tauri emitiu anotação `TS2307` para `../models/backend.model`: `**/models/` ignorava o arquivo de interfaces presente no checkout local. Exceção `.gitignore` restrita e regressão foram commitadas com o contrato em `34664b2`. Localmente passaram 342/1 skip Python, Vitest 12/12, E2E 6/6 e build Tauri.

O run remoto `49091312805` no commit `34664b2` passou nos três jobs: Python (2m32s), desktop (1m34s) e Rust (16m19s), sem falhas. Assim, CI-01 está PASS. O job Python confirmou os passos pip-audit, testes, path audit e Gitleaks; desktop confirmou npm audit, Prettier, lint, Vitest, Angular build e E2E; Rust confirmou cargo-audit, fmt, clippy, testes e build Tauri sem bundle.

`pip-audit` e `cargo-audit` foram executados localmente em ambientes temporários, sem instalação global. A evidência estruturada [`PG-31-dependency-audit.json`](PG-31-dependency-audit.json) registra versões, contagens, advisory, paths privados e SHA-256. Os scanners agora estão no workflow, mas não há resultado remoto pós-alteração. A atualização de `requirements-pg14.lock` foi seguida de regeneração do SBOM; o hash verificado é `7d5ac828779c1d412e73bc206d261b1e759f609388c99d0b5871132baf55cd7e`.
