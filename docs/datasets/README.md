# Dataset studio local

Os comandos abaixo escrevem somente em `.local/datasets/<dataset_id>` e nunca enviam frames à rede. O input PNG é lido localmente; confira a origem/licença e use IDs opacos para os grupos. O padrão de licença é `unknown` e o acesso é `private`.

```powershell
python scripts/pg.py dataset create firered-observations
python scripts/pg.py dataset import-png firered-observations "C:\caminho\captura.png" --session-id session-opaque --variant-id variant-opaque
python scripts/pg.py dataset preview firered-observations frame-id
python scripts/pg.py dataset annotate firered-observations frame-id --class-name unknown --annotator manual --review-state unreviewed
python scripts/pg.py dataset audit firered-observations
python scripts/pg.py dataset verify firered-observations
python scripts/pg.py dataset export firered-observations --format coco
```

`import-png` aceita labels manuais opcionais e bbox opcional; sem classe/certeza, mantenha `unknown`. Anotações são append-only com origem/confiança/evidência. Labels oracle exigem capability `ClosedEpisode`, IDs do run/episode e captura de oráculo; PG-08 ainda não tem perfil real habilitado. Exports exigem uma nova pasta dentro do dataset e guardam formato, licença/acesso e split.

O Zoom usa nearest-neighbor inteiro. Preview é derivado e nunca substitui os blobs RGB8 brutos. Não use screenshots de jogo como fixtures versionadas.
