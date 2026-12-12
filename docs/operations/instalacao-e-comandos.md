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
pwsh -File scripts/pg.ps1 rom-inspect
pwsh -File scripts/pg.ps1 test
```

`doctor` mostra ferramentas detectadas e status opcional. `bootstrap` cria a estrutura privada `.local/` e, se houver exatamente um `.gba` na raiz, registra um manifesto privado de inventário. Com múltiplos arquivos, não seleciona nenhum. `rom-inspect` requer exatamente um candidato na raiz e grava/regrava atomicamente apenas o manifesto; o original não é escrito. `test` usa exclusivamente fixtures sintéticas.

## Segurança de dados

Confirme `git check-ignore -v <arquivo>` para qualquer ROM/save/state novo. `.local/`, ROMs, BIOS, dumps e resultados privados estão ignorados. O Gitignore evita novos arquivos, não remove itens rastreados nem apaga histórico. Não use cloud/upload para conteúdo do jogo.

## Limitações

PG-00 não instala dependências, constrói UI ou valida mGBA. Instalação e lockfiles de aplicação serão definidos por fase, com versões/licenças confirmadas e sem instalação global.
