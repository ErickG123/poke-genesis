# SPEC-0007 — Atlas de referência FireRed

- **Fase:** PG-07
- **Status:** PASS
- **Data:** 2026-12-12
- **Base:** PG-06 PASS, commit `99cb878416a67f7a45afe7f9e63beed028af7f68`; workspace `main` limpo e sincronizado antes do início.
- **Dependências:** PG-01, PG-04 e PG-06 satisfeitas.

## Diagnóstico antes da implementação

- Python 3.12.3 e SQLite runtime 3.45.1 disponíveis; EventStore v1 usa `sqlite3` stdlib e diretórios privados são inicializados por `.local/atlas/reference` e `.local/atlas/observed`.
- PG-06 fornece ACL por namespace/papel e handles para abrir `reference_atlas`; porém o roteador privado aponta para uma árvore separada e EventStore ainda não tem busca de registros. A fase adicionará busca no EventStore e integrará o roteador ao layout privado já reservado em `.local/atlas`.
- Os diretórios `.local/atlas/reference` e `.local/atlas/observed` estavam vazios. Nenhum conteúdo de `.local/oracle`, ROM, save, captura ou dataset foi aberto. O registro técnico da ROM em [cobertura](../game/cobertura.md) está `unknown/unmatched`, portanto não se pode afirmar correspondência com o source profile.
- Fonte pública verificada: `pret/pokefirered`, branch `master`, HEAD `ce6406d8c2eaf46d543c8a2606de0c3cb1951982` (metadados obtidos por `git ls-remote` e páginas fixadas nesse commit; conferido em 2026-12-12). O README identifica uma descompilação inglesa FireRed/LeafGreen. GitHub API retorna `license: null`; nenhuma licença explícita foi identificada, logo não haverá clone nem importação/publicação em massa. Serão mantidos apenas poucos metadados factuais estruturais, com atribuição e linhas-fonte.
- As fontes fixadas verificam IDs/tipos/conexões do mapa Pallet Town, Route 1 e Viridian City. Esses fatos descrevem o source referenciado e ainda não foram verificados contra a ROM local.

## Escopo e limites

Entregar schema versionado, catálogo inicial pequeno e atribuído, import idempotente para o EventStore privado `reference_atlas`, busca textual, cobertura por categoria com denominador `unknown`, Markdown navegável reproduzível e testes de autorização/isolamento. A fase cria infraestrutura e inicia a referência técnica em três mapas/conexões estruturais, não mapeia FireRed completo.

Não importar código, assets, tiles, textos/diálogos, dados de batalha ou arquivos completos da descompilação. Não baixar o projeto fonte. Não vincular fatos a uma revisão real da ROM do usuário. Não escrever em `observed_atlas`, `agent_knowledge` ou `oracle_eval`; o agente continua sem acesso ao namespace `reference_atlas`.

## Plano

1. Versionar schema de MapEntry/conexões, perfil da fonte e pequenos registros de referência com `source_id`, commit, arquivo/linhas, licença declarada/ausente, escopo, status e confidence method.
2. Integrar roteador privado PG-06 ao layout reservado `.local/atlas/{reference,observed}`, mantendo diretórios/DBs distintos e ACL.
3. Adicionar consulta bounded de registros ao EventStore e API `reference_atlas` com `sync`, `search`, `coverage` e geração Markdown.
4. Registrar fatos de três mapas iniciais e as conexões verificadas diretamente nas fontes fixadas; manter denominadores de cobertura desconhecidos.
5. Testar schema, busca, cobertura, import idempotente, integridade/reopen do SQLite, negação ao agente e ausência de dado de atlas em payload de agente.
6. Atualizar cobertura geral, índices, ADR, status e relatório; validar a fase e parar.

## Critérios de aceite

| ID | Critério | Evidência |
|---|---|---|
| ATLAS-01 | Schema e entradas versionadas distinguem referência, variante/source profile, categoria, status, fonte e confiança | schema, validador e fixtures |
| ATLAS-02 | Catálogo privado persistente, import repetível e busca/cobertura por categoria | integração EventStore, CLI e testes |
| ATLAS-03 | Fatos iniciais possuem fonte, commit e linhas conferíveis; ROM desconhecida fica sem vínculo | source lock, atlas navegável e relatório |
| ATLAS-04 | Agente não lê atlas nem recebe records por projeção; dados não distribuem assets protegidos | teste ACL/payload e revisão dos artefatos versionados |
| ATLAS-05 | Lacunas/denominadores não confirmados aparecem como `unknown`; sem alegar mapeamento total | matriz/relatório e consulta de cobertura |

## Riscos e rollback

- Licença de `pret/pokefirered` não declarada nos metadados GitHub (`null`); não copiar source tree ou expressões protegidas. Reavaliar antes de qualquer ampliação/importação.
- Source profile cobre variante inglesa do projeto, enquanto a ROM local não foi identificada; erros de compatibilidade permanecem possíveis e são evitados por namespace/profile segregado.
- A ACL da aplicação não é segurança de SO contra processo do mesmo usuário; threat model PG-06 permanece vigente.
- Rollback remove apenas schema/código/docs PG-07. Não apaga nem substitui `.local/atlas`, conteúdos eventualmente gerados ou dados de usuário.

## Histórico

- 2026-12-12: diagnóstico local, HEAD limpo, disponibilidade do EventStore, diretórios de atlas vazios, ROM desconhecida e fonte upstream/commit/licença examinados. Nenhum dado privado foi usado.
- 2026-12-12: schema, bundle curado de sete fatos, EventStore privado, CLI, ACL pesquisável somente por researcher, Markdown reproduzível, integração com cobertura e evidências concluídos. `scripts/pg.ps1 test`: 90 testes passaram, 1 skip; validação de contrato, catálogo e EventStore PASS. Nenhum dado foi associado à ROM local.
