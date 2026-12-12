# Benchmark OCR e tela PG-10

## Protocolo

Texto digital rasterizado com Arial regular 40 px em fundo branco, `POKEMON BAG`, PNG RGB 480×100. Tesseract local, `eng`, PSM 6, upscale 1. Referência independente é o texto fornecido pelo gerador da fixture; isso só mede o caminho OCR sobre fonte de sistema e não mede reconhecimento de telas do jogo. A única observação é marcada `simulated=true`, `source=synthetic_fixture`.

## Resultado observado

O smoke real do binário local produziu `POKEMON BAG`, dois tokens TSV e CER/WER 0 nessa amostra sintética. O resultado é um sanity check de API/serialização e não um benchmark comparativo nem estimativa de generalização.

| Medida | Valor nesta fixture |
|---|---:|
| Frames sintéticos | 1 |
| CER | 0.0 |
| WER | 0.0 |
| Palavras TSV | 2 |
| Confiança por caractere | unavailable (`null`) |
| Classe de tela | `unknown` |

Não existe split holdout de jogo. Não há métricas por idioma ou variante, nem baseline alternativo comparado. Não foram calculados valores de duração/fps como desempenho científico.

## Estado dos gates reais

Sem tela FireRed real e anotação humana separada: precisão/recall/F1 por tela real, unknown real, CER/WER FireRed, animação, cursor, opções, paginação, HP, número de batalha e navegação em sessão permanecem **BLOCKED**. Não há thresholds calibrados de produção. Para retomada: selecionar/importar frame privado com provenance/run/frame, validar idioma contra a imagem sem atlas/oráculo, criar anotações humanas independentes, separar grupos train/calibration/test, revisar erros e testar seleção via duas capturas reais por opção/cursor.
