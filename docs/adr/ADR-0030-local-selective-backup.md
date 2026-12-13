# ADR-0030 — Backup local seletivo e restore fail-closed

- **Status:** aceita para PG-31.
- **Contexto:** os dados do EventStore e experimentos são privados, não há backup versionado e os contratos proíbem remoção automática. Testar com dados atuais arriscaria incluir ROM/save ou identificadores locais; não existe chave de criptografia gerida pelo app.
- **Opções:** copiar toda a `.local`; zip indiscriminado; arquivo seletivo com manifesto e validação antes de restore; delegar para ferramenta externa.
- **Decisão:** oferecer CLI local que aceita uma fonte explicitamente escolhida dentro de `.local/` e destino explicitamente escolhido dentro de `.local/backups/`. O ZIP contém apenas arquivos regulares sob a fonte, caminhos relativos e manifesto versionado com tamanho e SHA-256. ROM/BIOS/save/state/dump, symlinks, traversal e membros duplicados são rejeitados. O restore verifica o arquivo inteiro antes de materializar e exige pasta nova ou vazia; jamais substitui arquivo existente.
- **Consequências:** não há default recursivo, retenção ou exclusão; o usuário escolhe os dados a copiar. O archive não é criptografado e hashes não autenticam autoria. A validação desta fase usa apenas fixtures sintéticas em diretório temporário, sem ler conteúdo existente em `.local/`.
- **Alternativas rejeitadas:** backup automático de `.local/` poderia copiar ROM, saves, credenciais ou oráculo; overwrite/restore merge poderia destruir evidências. Criptografia própria sem gestão de chave segura criaria falsa garantia.
- **Rollback:** remover CLI, testes e documentação não toca backups nem dados de origem; manter os arquivos já criados.
