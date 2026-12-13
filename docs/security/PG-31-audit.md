# Auditoria PG-31 — escopo e achados

## Escopo executado

Auditoria local de composição Git/histórico, dependências e lockfiles, npm advisories, toolchains, arquitetura e IPC desktop, storage/migrations, isolamento científico, organização de código, testes, configuração Tauri e ausência de workflows CI prévios. Nenhum conteúdo da ROM/save foi lido ou enviado. A ROM e save da raiz não aparecem em `git ls-files` e seguem cobertos pelo `.gitignore`.

## Achados

| ID | Severidade | Achado | Ação/evidência |
|---|---|---|---|
| SEC-31-01 | Alta | O status não suporta release completa: PG-08, PG-10..PG-30 parciais e gameplay observado `0/unknown` | Release bloqueada; [checklist](PG-31-release-checklist.md) |
| SEC-31-02 | Alta | Não havia backup/restore seletivo | CLI PG-31 e teste sintético round-trip; sem backup de dados reais |
| SEC-31-03 | Alta | Não havia workflow CI no repositório | `.github/workflows/ci.yml` executa Python, auditor de paths, Gitleaks/pip-audit, UI/E2E, npm audit, lint/build e cargo-audit/Rust; run `49089675653` passou as auditorias, lint e testes Rust; Vitest e build Tauri ainda falharam |
| SEC-31-04 | Média | Auditoria npm inicial encontrou 7 advisories moderados em dependência transitiva `minimatch` | `typescript-eslint` atualizado de 8.72.2 para 8.75.0; `npm audit` final reportou 0 vulnerabilidades |
| SEC-31-05 | Média | Não há licença própria da aplicação e há dois crates internos sem campo license | sem decisão legal presumida; distribuição bloqueada |
| SEC-31-06 | Média | SBOMs/lockfiles Python não registram hashes; licença não é declarada em parte dos metadados Python | rastrear versões por lockfile; revisão manual antes de release |
| SEC-31-07 | Média | `0.0.0` no `package.json` diverge de `0.1.0` em Tauri; falta changelog | manter bloqueio de versionamento até decisão de release |
| SEC-31-08 | Média | Isolamento atual é ACL da aplicação/processos na mesma conta; CSP permite `style-src 'unsafe-inline'`; não há AppContainer | limite consta no threat model; revisão de IPC/capabilities e sandbox OS pendente |
| SEC-31-09 | Baixa | Formatter e Ruff global acusaram arquivos preexistentes fora do padrão | 5 arquivos Prettier e 51 diagnósticos Ruff em 16 arquivos corrigidos; lint/revisão completa passou após testes de regressão |
| SEC-31-10 | Média | Nenhum scanner de segredos havia sido executado na auditoria inicial | Gitleaks v8.30.0 validado em fixture sintético e executado com redaction 100% sobre 56 commits/refs locais; zero leaks detectados; CI agora repete a varredura. Detectores têm cobertura limitada e não substituem revisão independente |

## Componentes e fronteiras revisados

- Tauri IPC está restrito ao capability `core:default`; CSP limita scripts e conexões a IPC/loopback, mas estilos inline continuam permitidos.
- Migrations SQL são append-only por triggers em tabelas de eventos/artefatos; testes cobrem reabertura, integridade, rollback, hash/corrupção e blobs órfãos. Migração em bases de usuário e falha física continuam sem teste de restauração.
- `.local/` é ignorado; ROM/save e extensões de dumps/savestates possuem regras globais. `.gitignore` não remove itens já rastreados nem limpa história.
- `apps/desktop/package-lock.json`, dois Cargo locks e dois requirements locks fixam dependências em seus escopos. Não há pyproject/lockfile único que cubra todos os módulos Python.
- Testes usam fixtures sintéticas; nenhum conteúdo real de jogo foi necessário para a auditoria PG-31.

## Dependências e licenças

O snapshot [CycloneDX](sbom-local.cdx.json) inclui atualmente 951 componentes deduplicados de cinco lockfiles: 537 npm, 407 Cargo e 7 Python. O hash do artefato está no run card PG-31. Nove componentes não declaram licença (dois crates internos próprios e sete componentes dos locks Python). `npm audit` inicial encontrou 7 advisories moderados na cadeia transitiva de `minimatch`; após atualizar `typescript-eslint` de 8.72.2 para 8.75.0, a auditoria completa reportou zero vulnerabilidades. `pip-audit` 2.10.1 encontrou 12 entradas de seis IDs ligados a `pip==24.0`; o pin foi atualizado para 26.3.1, e a auditoria subsequente dos locks e da venv temporária reportou zero vulnerabilidades conhecidas. `cargo-audit` 0.23.0 encontrou zero vulnerabilidades nos dois locks, com warning `RUSTSEC-2026-0543` de crate não mantida para `chrono 0.4.46` no lock Tauri. O registro estruturado é [`PG-31-dependency-audit.json`](PG-31-dependency-audit.json); relatórios brutos permanecem em `.local`. `cargo metadata --locked` identifica 407 packages, mas dois crates próprios não declaram licença. Requirements Python não fixam hashes. O SBOM é snapshot e não substitui análise de notices nem parecer de redistribuição.

A varredura [`pg31_audit.py`](../../scripts/pg31_audit.py) lê somente nomes de caminhos Git, não conteúdos: no índice candidato encontrou zero caminhos privados e confirmou sete probes `.gitignore`. Foram 520 paths staged e 838 ocorrências históricas até `c0189ae`. Gitleaks v8.30.0 passou fixture positivo sintético e, com redaction 100%, verificou todas as refs locais em 56 commits (~4,47 MB de patches), sem leaks detectados; relatório redigido está em `.local/runs/run-pg31-gitleaks-history-a768786/`. O CI fixa Gitleaks v8.30.0 e Go 1.24.0 para repetir a busca. Detectores cobrem padrões conhecidos, não garantem ausência absoluta de credenciais.

## Descoberta de código fonte ocultado pelo ignore

O run `49089675653` revelou `TS2307` no build Tauri: import `../models/backend.model` não resolvido. A inspeção local mostrou que `apps/desktop/src/app/core/models/backend.model.ts` existia e era importado pelo `BackendService`, mas a regra ampla `**/models/` do `.gitignore` o mantinha fora do Git. Foi adicionada exceção somente para esse diretório de contratos e arquivos `*.model.ts`; artefatos de modelos treinados continuam ignorados. Um teste em `tests/test_pg31_audit.py` chama `git check-ignore --no-index -q` e exige que o contrato não seja ignorado. O arquivo e o teste serão incluídos no commit de correção. Builds locais passam porque o arquivo existia no checkout; o resultado remoto do build após inclusão ainda é necessário.

No mesmo run, cargo-audit, Rust fmt/clippy/tests, Python/pip-audit/path audit/Gitleaks, Prettier e lint passaram. Vitest falhou no job desktop, mas o endpoint público de annotations expôs somente exit code 1, e logs brutos retornam HTTP 403. Após `npm ci` limpo, uma execução Vitest passou e cinco repetições consecutivas passaram (12 testes cada); Angular build e E2E também passaram. A causa específica do erro de Vitest no runner não foi observada; novo run deverá confirmar.

## Próximo gate

Executar o CI remoto após push e revisar seus resultados; reavaliar warning de manutenção do Chrono, fechar licença/branding, decidir versão/changelog, validar instalador offline e desinstalação preservando `.local/`, exercitar restore com conjunto de dados permitido e threat model OS. Enquanto gameplay/benchmark/holdouts e dependências científicas estiverem incompletos, a release permanece BLOCKED.
