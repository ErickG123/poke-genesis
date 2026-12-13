# Card do engine — PG-10

## Identidade

- Engine invocado: Tesseract OCR CLI.
- Versão executada localmente: `tesseract v5.5.3.20260724`; Leptonica `1.87.0`.
- Idiomas observados em `tesseract --list-langs`: `eng`, `jpn`, `jpn_vert`, `osd`, `por`.
- Embalagem/weights: instalados no host em `C:\Program Files\Tesseract-OCR`; origem e hashes dos arquivos `traineddata` não foram auditados. O software pode carregar outros pacotes; PG-10 não valida a origem desses arquivos.
- Licença do repositório/engine Tesseract: Apache-2.0, conforme [licença oficial](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE). Isso não atribui uma licença aos arquivos `traineddata` instalados nem os autoriza para redistribuição.
- Referência da saída TSV/API: [Command-Line Usage oficial](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html); documentação consultada em 2026-12-12. O smoke local verificou a saída da versão instalada.

## Uso e limites

- Chamado em processo filho local, sem shell, pela entrada PNG em stdin e stdout TSV, com idioma/PSM explícitos e timeout.
- TSV observado oferece bbox e confiança por palavra. Este adaptador não infere confiança por caractere.
- Nenhum treino, fine-tune, transferência para servidor ou instalação ocorreu nesta fase.
- Modelos/pacotes locais podem ter priors; não há alegação de conhecimento zero.
- Nenhum resultado em FireRed está validado. Idioma/revisão da ROM são unknown/unmatched.
- Smoke posterior em duas capturas reais title-screen (`eng`, PSM 6, upscale 3) produziu tokens divergentes e ruidosos; saída detalhada em `.local/runs/run-pg10-real-20261212/`. Sem transcrição independente não há conclusão de acurácia; os resultados contam somente como execução real do engine.
- O smoke usa imagem de texto rasterizada sinteticamente e não representa a fonte pixel art/cores/outline do jogo.
