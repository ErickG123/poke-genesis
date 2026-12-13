# Manual do usuário

## O que o app faz hoje

PokéGenesis é um laboratório local em desenvolvimento. O desktop atual navega documentação versionada, permite busca e mostra referências documentais separando atlas de referência e cobertura observada. Ele não oferece ainda um fluxo completo de gameplay, backup pela interface, treinamento, benchmark ou restauração de sessões reais.

O estado de cada fase e os limites observados estão em [`docs/STATUS.md`](../STATUS.md). `PARTIAL` e `BLOCKED` são estados reais, não promessas de execução.

## Preparar e validar

Na raiz do projeto, em PowerShell:

```powershell
python scripts/pg.py doctor
python scripts/pg.py test
```

Para executar a UI de desenvolvimento, use a pasta `apps/desktop/`:

```powershell
npm ci
npm run start -- --host 127.0.0.1
```

Para compilar a UI: `npm run build`. Para abrir o desktop Tauri, consulte [`instalacao-e-comandos.md`](instalacao-e-comandos.md) e confira os pré-requisitos Rust/WebView2.

## ROM e saves

Não mova nem substitua `firered.gba` ou `firered.sav`. O registro PG-01 mantém identificadores privados em `.local/rom-registry/`; o catálogo público redige fingerprints privados. Confirme `git check-ignore -v firered.gba firered.sav` antes de criar arquivos semelhantes. O fluxo de emulação documentado requer iniciar mGBA manualmente e usa uma cópia/runtime privado quando a fase assim especifica.

## Dados privados e backup

Runs, eventos, datasets, modelos e outros dados locais ficam sob `.local/`. Para copiar uma pasta escolhida, siga [`backup-restore-pg31.md`](backup-restore-pg31.md). O arquivo ZIP não é criptografado e o programa não apaga origens, backups anteriores ou runs. A validação executada na fase PG-31 usou somente fixtures sintéticas temporárias.

## Reportar problemas

Registre fase, comando exato, exit code e mensagem sem anexar ROM, save, screenshot, logs privados, secrets ou conteúdo de `.local/`. Falhas e resultados negativos são evidências úteis e devem ser preservados.
