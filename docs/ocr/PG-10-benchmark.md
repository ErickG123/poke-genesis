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

## Smoke OCR em capturas reais — 2026-12-12

Depois de PG-09 PASS, dois PNGs reais correlacionados da tela title foram submetidos ao Tesseract 5.5.3.20260724, `eng`, PSM 6, upscale 3, `simulated=false`. A primeira captura produziu tokens ruidosos e incluiu `FIRERED`; a segunda produziu outra sequência ruidosa sem essa mesma leitura. Os resultados não têm transcrição humana independente e não entram em matriz, CER/WER, benchmark de acurácia ou avaliação. O classificador de telas segue fail-closed/`unknown` sem perfil calibrado; o resultado está preservado em `.local/runs/run-pg10-real-20261212/ocr-0.json` e `ocr-1.json`.

## Sensibilidade a idioma e PSM — 2026-12-13

Dois frames title do mesmo dataset privado `train` foram processados em quatro configurações (Tesseract `eng`/PSM 6, `por`/PSM 6, `eng+por`/PSM 6 e `eng`/PSM 11; upscale 3). As oito execuções reais saíram com código 0. As quatro saídas normalizadas diferiram em cada frame. Isto é desacordo entre configurações, sem base para escolher a correta: não há transcrição humana independente, CER/WER, conjunto holdout ou estimativa de acurácia. Não misturar este estudo com benchmark ou matriz de confusão de jogo. Consulte o [run card](PG-10-config-study-run.md); outputs e manifesto completos são privados em `.local/runs/run-pg10-ocr-config-study-retry1-20261213/`.

## Exploração visual e de comandos — 2026-12-12

Comandos START/A e frames neutros foram entregues via mGBA real com contagens exatas; resets privados amostraram boot/animações e demonstração automática. As mudanças entre quadros também ocorreram em runs neutros, e não há transição de menu/cursor atribuível ao comando. Esses quadros permanecem evidência de diagnóstico privada, sem labels independentes e sem métricas de reconhecimento; o agregador é `.local/runs/run-pg10-navigation-20261212/navigation-evidence.json`.
