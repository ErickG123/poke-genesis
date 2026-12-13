# Backup e restore local PG-31

## Escopo

O utilitário arquiva uma única pasta explicitamente selecionada sob `.local/` em `.local/backups/`. Não percorre toda a `.local/`, não usa rede, não substitui destinos existentes e não apaga dados. O manifesto lista caminhos relativos, tamanhos e SHA-256. SHA-256 detecta corrupção acidental; não autentica autoria.

ROM, BIOS, saves, savestates e dumps são recusados por extensão. Symlinks/junctions, traversal, ZIPs comprimidos, duplicatas e arquivos acima dos limites também são recusados. O ZIP **não é criptografado** e deve permanecer em diretório privado protegido pelo usuário. Esta fase não cria backup dos dados locais atuais.

## Criar um backup

Escolha deliberadamente uma pasta de run ou artefato sob `.local/`. Exemplos abaixo usam identificadores fictícios:

```powershell
$runId = "run-a-escolhida"
$backupId = "backup-2026-12-13-a"
python scripts/pg31_backup.py create `
  --source ".local/runs/$runId" `
  --output ".local/backups/$backupId.zip" `
  --backup-id $backupId
```

O comando falha se o ID/output já existir ou se a fonte não for uma pasta privada explícita. Falhas podem deixar um arquivo parcial para inspeção; ele nunca é removido automaticamente.

## Verificar e restaurar

```powershell
python scripts/pg31_backup.py verify ".local/backups/backup-2026-12-13-a.zip"
python scripts/pg31_backup.py restore `
  ".local/backups/backup-2026-12-13-a.zip" `
  --destination ".local/backups/restore-2026-12-13-a"
```

Restore verifica manifesto e hashes antes de gravar. O destino precisa ser novo ou vazio e fica dentro de `.local/backups/`; nunca escolha a pasta original de uma run. Se houver falha durante gravação, o estado parcial é preservado para auditoria. Revise o resultado antes de copiar manualmente dados recuperados para outro lugar.

## Limites

- Sem criptografia, assinatura, retenção automática, rotação, upload, snapshots consistentes com writers ativos ou teste contra falha física de disco.
- Não é uma ferramenta de migração do EventStore e não aplica migrations.
- O teste de round-trip PG-31 usa apenas fixtures sintéticas em diretório temporário; ainda não valida a restauração de dados privados reais.
