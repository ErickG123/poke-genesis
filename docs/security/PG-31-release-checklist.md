# Checklist de release — PG-31

Esta lista governa um candidato de distribuição; publicação/tag/installer não são automáticos. Marque cada item somente com evidência revisável.

| Gate | Estado nesta auditoria | Evidência / lacuna |
|---|---|---|
| Fases aplicáveis com critérios completos | BLOCKED | PG-08, PG-10 a PG-30 têm status PARTIAL; benchmarks reais e coverage de gameplay não existem |
| Árvore/histórico sem ROM, save, BIOS, dump, segredo ou artefato privado | PARTIAL | auditor de paths e Gitleaks v8.30.0 não encontraram violações/leaks nos 56 commits e refs locais; varredura cobre regras detectáveis, não substitui revisão independente |
| Auditoria de dependências npm | PASS na data do relatório | `npm audit`; zero vulnerabilidades após atualizar `typescript-eslint` e lockfile |
| Auditoria de advisories Python/Rust | PARTIAL | `pip-audit` sem findings após correção de pip; `cargo-audit` sem vulnerabilidades mas mantém warning de crate não mantida; ver `PG-31-dependency-audit.json` |
| SBOM e licenças | PARTIAL | SBOM CycloneDX local; duas crates internas sem licença declarada e metadados de licença Python incompletos |
| Varredura de segredos em conteúdo Git | PASS (Gitleaks local) | Gitleaks v8.30.0 passou fixture sintético positivo e não encontrou leaks em 56 commits/refs no checkout local; CI passa a repetir a varredura |
| Workflow CI Windows | PASS | Run `49091312805` no commit `34664b2`: três jobs passaram, incluindo verificações Python/Rust/desktop, dependências, E2E e build Tauri sem bundle |
| Suite de testes Python, UI e Rust | PASS local e no CI | Python 342/1 skip, UI 12, Chromium E2E 6 e build Tauri; run `49091312805` passou nos três jobs; ver run card PG-31 |
| Build Windows/installer offline, permissões e desinstalação preservando `.local/` | BLOCKED | somente build sem bundle foi projetado; verificar build real e instalador antes de distribuir |
| Backup e restore | PARTIAL | round-trip sintético em diretório temporário; sem restore de dados reais, criptografia ou recuperação de desastre |
| Threat model/IPC/storage/migrations | PARTIAL | revisão documental e testes de contrato; sem AppContainer/ACL OS, evaluator real ou stress/crash físico |
| Licença própria e direitos de assets | BLOCKED | não há `LICENSE` na raiz; não escolher licença automaticamente; conferir origem/atribuição dos ícones e materiais |
| Marca, avisos e afiliação | PARTIAL | README declara projeto independente e sem afiliação; revisão jurídica/branding não feita |
| Versão, changelog e notas de release | BLOCKED | `package.json` está em `0.0.0`, Tauri em `0.1.0`; não há changelog/release notes validados |
| Aprovação final de publicação | BLOCKED | não publicar tag, release ou pacote enquanto gates acima estiverem BLOCKED/PARTIAL |

## Resultado

PG-31 pode produzir evidências de auditoria e backup local, mas o projeto não é candidato de release pública nesta execução. Não foi criada tag nem release. Reavalie cada gate quando as dependências e direitos forem resolvidos; não converta estado PARTIAL em PASS por documentação.
