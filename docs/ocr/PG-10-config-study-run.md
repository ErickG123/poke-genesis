# Run card — sensibilidade de configuração OCR PG-10

- **Run bem-sucedido:** `run-pg10-ocr-config-study-retry1-20261213`.
- **Run de tentativa falha preservada:** `run-pg10-ocr-config-study-20261213`.
- **Data:** 2026-12-13; Windows PowerShell; Python 3.12.3; Tesseract CLI `5.5.3.20260724`.
- **Modo/execução:** `VISION_ONLY`, `real_private_frame_robustness_study`, `simulated=false`, local/offline.
- **Entrada:** frames privados existentes `pg18-title-capture-0` e `pg18-title-capture-1`, ambos `train`, mesma sessão/variante. Nenhum arquivo foi adicionado ao dataset.
- **Proteções:** OCR recebeu apenas paths dos PNGs; ROM, save, memória, atlas e oráculo não foram lidos pelo processo. Sem chamadas de rede ou exportação.

## Configurações e resultado observado

Cada frame foi submetido às quatro configurações abaixo, todas com upscale 3; foram oito chamadas e oito `exit_code=0`:

| Idioma | PSM | Escala |
|---|---:|---:|
| `eng` | 6 | 3× |
| `por` | 6 | 3× |
| `eng+por` | 6 | 3× |
| `eng` | 11 | 3× |

As quatro hipóteses normalizadas divergiram em cada frame. “Uma coincidência com baseline” significa somente que a configuração baseline coincide consigo mesma. Sem anotação humana não se identifica a hipótese correta; nenhuma métrica de acurácia, calibração ou desempenho é inferida. Não foram calculados CER, WER, precision, recall, F1 ou matriz real. Contagens de palavras e confidence média são saídas brutas do Tesseract, não métricas validadas.

## Artefatos e integridade

Todos os arquivos listados estão sob `.local/runs/` e são ignorados pelo Git:

- `run-pg10-ocr-config-study-retry1-20261213/manifest.json` — SHA-256 `f985295a3e87f9b3bb108eef7e6355fc696f8bc969de6ef2bf16fa9b2418d7ef`.
- `run-pg10-ocr-config-study-retry1-20261213/analysis.json` — SHA-256 `489ab6c719e6d7b9b99a13e511ffc0b00b71ceb7a910047bedb2be1bb051fcd4`.
- `commands.jsonl` registra comandos/configuração, durações e exit codes; cada um dos oito JSONs de OCR tem SHA-256 no manifesto.
- Tentativa inicial: `run-pg10-ocr-config-study-20261213/failed-attempt.json` — SHA-256 `58e1b0a98724c524558f6326a5452dfda6ada1f0d139b99677b1d532f8e4ef30`.

A tentativa inicial executou oito subprocessos OCR com exit 0, mas falhou (exit 1) ao montar/serializar o manifesto porque a expressão PowerShell usou `false` em vez de `$false`. Os outputs concluídos foram preservados. A repetição gerou manifesto e análise parseáveis; a falha documental original não foi ocultada nem sobrescrita.

## Limites e decisão

Somente dois frames correlacionados do split `train`; zero labels humanos independentes e nenhum holdout. Divergência não é evidência de que um idioma/PSM é melhor, e confiança do engine não foi calibrada. Nenhum estado/texto foi promovido a `observed`, memória ou referência. `EVA-01` permanece PARTIAL e `GAME-01` BLOCKED; PG-10 continua PARTIAL.
