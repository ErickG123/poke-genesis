# Checklist de release — PG-31

Esta lista governa um candidato de distribuição; publicação/tag/installer não são automáticos. Marque cada item somente com evidência revisável.

| Gate | Estado nesta auditoria | Evidência / lacuna |
|---|---|---|
| Fases aplicáveis com critérios completos | BLOCKED | PG-08, PG-10 a PG-30 têm status PARTIAL; benchmarks reais e coverage de gameplay não existem |
| Árvore/histórico sem ROM, save, BIOS, dump, segredo ou artefato privado | PARTIAL | nenhum path proibido foi encontrado no Git rastreado/histórico inspecionado; manter verificação no CI; revisão independente pendente |
| Auditoria de dependências npm | PASS na data do relatório | `npm audit`; zero vulnerabilidades após atualizar `typescript-eslint` e lockfile |
| SBOM e licenças | PARTIAL | SBOM CycloneDX local; duas crates internas sem licença declarada e metadados de licença Python incompletos |
| Varredura de segredos em conteúdo Git | BLOCKED | Gitleaks/secret scanner não instalado; auditoria PG-31 verificou paths e ignore rules, não procura credenciais em bytes do histórico |
| Suite de testes Python, UI e Rust | PASS no checkout local | Python 333/2 skips, UI 12, Chromium E2E 6, Rust logging 2; veja run card PG-31 |
| Build Windows/installer offline, permissões e desinstalação preservando `.local/` | BLOCKED | somente build sem bundle foi projetado; verificar build real e instalador antes de distribuir |
| Backup e restore | PARTIAL | round-trip sintético em diretório temporário; sem restore de dados reais, criptografia ou recuperação de desastre |
| Threat model/IPC/storage/migrations | PARTIAL | revisão documental e testes de contrato; sem AppContainer/ACL OS, evaluator real ou stress/crash físico |
| Licença própria e direitos de assets | BLOCKED | não há `LICENSE` na raiz; não escolher licença automaticamente; conferir origem/atribuição dos ícones e materiais |
| Marca, avisos e afiliação | PARTIAL | README declara projeto independente e sem afiliação; revisão jurídica/branding não feita |
| Versão, changelog e notas de release | BLOCKED | `package.json` está em `0.0.0`, Tauri em `0.1.0`; não há changelog/release notes validados |
| Aprovação final de publicação | BLOCKED | não publicar tag, release ou pacote enquanto gates acima estiverem BLOCKED/PARTIAL |

## Resultado

PG-31 pode produzir evidências de auditoria e backup local, mas o projeto não é candidato de release pública nesta execução. Não foi criada tag nem release. Reavalie cada gate quando as dependências e direitos forem resolvidos; não converta estado PARTIAL em PASS por documentação.
