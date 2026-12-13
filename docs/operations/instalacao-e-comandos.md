# Instalação e comandos locais

## Requisitos da fundação

- Windows PowerShell 5.1+ ou PowerShell 7, Python 3.12+, Git.
- Node/npm e Rust/Cargo são diagnosticados para trabalho futuro; o bootstrap PG-00 não os instala.
- Não é necessária rede, conta, chave ou serviço pago para os comandos PG-00.

## Comandos

Na raiz do repositório:

```powershell
pwsh -File scripts/pg.ps1 doctor
pwsh -File scripts/pg.ps1 bootstrap
pwsh -File scripts/pg.ps1 rom inspect "C:\caminho com espaços\firered.gba"
pwsh -File scripts/pg.ps1 rom register "C:\caminho com espaços\firered.gba" --origin-declared "fornecida localmente pelo usuário"
pwsh -File scripts/pg.ps1 rom list
pwsh -File scripts/pg.ps1 rom verify
pwsh -File scripts/pg.ps1 test
```

`doctor` mostra ferramentas detectadas e status opcional. `bootstrap` cria `.local/` e, se houver exatamente um `.gba` na raiz, grava inventário PG-00 sem substituir manifesto de mesmo hash. Com múltiplos arquivos, não seleciona nenhum. `rom inspect PATH` lê o arquivo sem registrá-lo; `rom register PATH --origin-declared TEXTO` grava somente no registry privado; `rom list` omite paths; `rom verify [ROM_ID|PATH]` compara hash/header com o registro. Registro exige origem declarada pelo usuário e não infere legalidade. Apenas `.gba` descompactado é aceito; archives não são autoextraídos. A ROM é aberta para leitura e não é copiada. `test` usa fixtures sintéticas.

Backup privado seletivo exige uma pasta escolhida sob `.local/`; detalhes e limites em [backup/restore PG-31](backup-restore-pg31.md):

```powershell
$runId = "run-a-escolhida"
$backupId = "backup-2026-12-13-a"
python scripts/pg31_backup.py create --source ".local/runs/$runId" --output ".local/backups/$backupId.zip" --backup-id $backupId
python scripts/pg31_backup.py verify ".local/backups/$backupId.zip"
python scripts/pg31_backup.py restore ".local/backups/$backupId.zip" --destination ".local/backups/restore-$backupId"
```

## Segurança de dados

Confirme `git check-ignore -v <arquivo>` para qualquer ROM/save/state novo. `.local/`, ROMs, BIOS, dumps e resultados privados estão ignorados. O Gitignore evita novos arquivos, não remove itens rastreados nem apaga histórico. Não use cloud/upload para conteúdo do jogo.

## Limitações

PG-00 não instala dependências, constrói UI ou valida mGBA. Instalação e lockfiles de aplicação serão definidos por fase, com versões/licenças confirmadas e sem instalação global.
