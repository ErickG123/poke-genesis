# SPEC-0031 — Auditoria, backup e release candidate

- **Status/data:** PARTIAL / 2026-12-13.
- **Dependências:** todas as fases; várias anteriores permanecem PARTIAL e impedem release de produto completo.
- **Diagnóstico inicial:** há `.gitignore` para artefatos privados e checks locais por fase, porém não existe backup/restore operacional, workflow CI consolidado, inventário SBOM/licenças, release checklist ou procedimento único de auditoria. O app informa `0.0.0`, o README inicial está obsoleto e o desktop publica catálogo documental. ROM e save existem na raiz e não podem ser incluídos em testes/backup/pacote.
- **Auditoria do checkout:** `firered.gba` e `firered.sav` não são rastreados; ambos são ignorados. A fase não os lerá, copiará ou abrirá.

## Plano

1. Auditar composição Git, dependências/lockfiles, CI, build, installer, logs, migrations, isolamento e afirmações de README; documentar cobertura e lacunas sem inspecionar conteúdo ROM/save.
2. Implementar backup local seletivo de um diretório privado explícito, manifesto versionado com tamanho/SHA-256 e restore sem sobrescrita para workspace vazio; bloquear symlinks, traversal e extensões ROM/BIOS/save/dump; validar exclusivamente com fixture sintética.
3. Adicionar testes de corrupção, traversal, duplicidade, symlink, extensões bloqueadas, restore íntegro, não sobrescrita e contenção entre caminhos Windows longos/8.3; não criar backup dos dados existentes do usuário.
4. Adicionar pipeline CI público sem dados de jogo, instalar os lockfiles de dependências necessários à suíte, inventário local de dependências/licenças com limites e checklist de release; sem publicar release/tag.
5. Atualizar README e guias de operação/segurança, índice de SPEC/ADR, status, cobertura, relatório PG-31 e run card de auditoria.
6. Rodar suíte e builds locais pertinentes; registrar falhas/limitações e gate de release. Commit/push da fase foram autorizados pelo usuário.

## Requisitos e critérios

| ID | Critério | Evidência esperada |
|---|---|---|
| AUD-01 | PARTIAL | Árvore e nomes de paths da história não têm artefatos privados; Gitleaks local/CI limitado a patch history, sem varrer `.local` ou assets binários |
| AUD-02 | PARTIAL | Inventário/SBOM e pip-audit/cargo-audit executados; 9 licenças ausentes e um warning de manutenção Rust permanecem |
| BKP-01 | PASS (software) | CLI exige diretório privado explícito, manifesto SHA-256 validado por fixture |
| BKP-02 | PASS (software) | testes round-trip, corruption, traversal, duplicata, colisão, symlink mockado e destino ocupado; sem dados reais |
| BKP-03 | PASS (software) | extensões de jogo bloqueadas, sem overwrite/delete; inspeção do código/testes |
| CI-01 | PASS | run Windows `49091312805` no commit `34664b2` aprovou os jobs Python, desktop e Rust, incluindo auditorias, testes, E2E e build Tauri sem bundle |
| REL-01 | PASS (gate fail-closed) | release checklist mantém publicação bloqueada por status, licença, versionamento e installer |
| DOC-01 | PASS | README, manual, guia pesquisa, backup, auditoria, checklist e run card presentes |

**Estado final:** PARTIAL; release pública BLOCKED.

## Reteste de CI Windows — 2026-12-13

As primeiras execuções remotas mostraram três diferenças do host local: o job Python não instalava NumPy/Gymnasium fixados pelos lockfiles; `Path.resolve()` produzia o alias curto Windows (`RUNNER~1`) enquanto validações usavam o caminho longo; e o npm local tinha `legacy-peer-deps=true`, ocultando peers opcionais ausentes no lockfile. O workflow agora instala `requirements-pg09.lock` e `requirements-pg14.lock`; a contenção de backup compara caminhos canônicos e percorre os componentes lexicais para continuar rejeitando symlinks; o teste PG-07 compara paths resolvidos. O desktop fixa `legacy-peer-deps=false` e as versões peer `@emnapi/core/runtime` 1.11.3 para manter o runtime wasm consistente.

Evidência local após as correções: suíte Python completa com 341 testes e 1 skip; teste de backup com alias curto Windows passou. `npm ci`, `npm audit`, Prettier, lint, 12 testes unitários, build Angular e E2E 6/6 passaram. A CI remota destes commits de correção ainda deve ser executada para avaliar o runner; status permanece PARTIAL até lá.

O run remoto `49089675653` passou Python/scanners e verificações iniciais Rust/desktop, mas Vitest falhou e o build Tauri reportou TS2307 para `backend.model.ts`. A causa foi `**/models/` ocultando um arquivo TypeScript já usado pelo serviço. Exceção específica no `.gitignore`, arquivo versionado e teste de regressão corrigiram a causa; o run `49091312805` aprovou Python, desktop e Rust integralmente.

Gitleaks v8.30.0 foi executado via `go run` com cache Go temporário, validado por fixture positivo sintético e aplicado a 56 commits/refs locais com redaction 100%; exit 0, zero findings. Evidência estruturada: `docs/security/PG-31-gitleaks-scan.json`; o workflow fixa Go 1.24.0 e Gitleaks v8.30.0 para repetir o scan. Este resultado limitado a patches Git não fecha revisão independente nem os demais gates de release.

`pip-audit` 2.10.1 encontrou seis advisory IDs para pip 24.0 em requirements PG-14. Após atualizar para 26.3.1, reauditoria dos dois locks e venv isolada reportou zero findings. `cargo-audit` 0.23.0 encontrou zero vulnerabilidades nos dois Cargo locks e warning `RUSTSEC-2026-0543` para chrono 0.4.46 não mantido no lock Tauri. Os resultados e hashes estão em `docs/security/PG-31-dependency-audit.json`; novas etapas CI ainda aguardam execução remota.

## Riscos e limites

- SHA-256 detecta corrupção acidental, não autenticidade nem alteração deliberada do manifesto.
- Backup ZIP não é criptografado. Permissões do usuário/sistema de arquivos protegem os arquivos em repouso; não guardar em local compartilhado. Criptografia de arquivo não será alegada.
- ACLs Python e processos da mesma conta Windows não constituem sandbox contra processo malicioso com a conta do usuário.
- Testes sintéticos verificam formato/código, não recuperabilidade dos dados privados atuais nem falha física de disco.
- Não emitir tag, release, installer distribuível ou claim de produto concluído se os gates de gameplay, benchmark, segurança e dependências permanecerem BLOCKED/PARTIAL.

## Estado final

**Estado: PARTIAL; release pública BLOCKED.** Validações locais e CI Windows `49091312805` passaram. Os gates de backup real/desastre, licenças/notices, installer/desinstalação, sandbox OS, benchmark e fases científicas permanecem PARTIAL/BLOCKED. Não há tag, release ou pacote distribuído.
