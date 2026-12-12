# Relatório PG-10 — Reconhecimento de telas, OCR e menus

- **SPEC:** [SPEC-0010](../specifications/SPEC-0010-ocr-menus.md)
- **ADR:** [ADR-0009](../adr/ADR-0009-ocr-local.md)
- **Status:** PARTIAL. Infraestrutura local OCR, classificação fail-closed, avaliação reproduzível e revisão humana foram implementadas. Aceite de FireRed real permanece BLOCKED.
- **Data:** 2026-12-12.
- **Base:** `9976487` (PG-09); branch `main`, limpa antes do início da PG-10.
- **Run:** `run-pg10-validation-20261212` (`execution_kind=software_validation`, `simulated=true`). Manifest/logs e PNG sintético ficam privados em `.local/runs/run-pg10-validation-20261212/`.
- **Privacidade:** ROM/save não foram abertos, copiados, alterados ou usados para calibrar. Não foi acessado atlas/oráculo. Nenhum asset de jogo foi exportado.

## Diagnóstico e decisão

Windows/Python 3.12.3; binário Tesseract CLI v5.5.3.20260724 e Leptonica 1.87.0 já disponíveis. Idiomas vistos no host: `eng`, `jpn`, `jpn_vert`, `osd`, `por`. `cv2` e `pytesseract` não fazem parte do ambiente Python do projeto e nenhum pacote foi instalado. A saída TSV local confirmou palavras, confidence e bboxes.

A documentação oficial do Tesseract declara TSV por palavra e sua confiança; portanto a confiança por caractere permanece null. A documentação descreve uso CLI/PSM/TSV em [Command-Line Usage](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html); a licença do engine é Apache-2.0 conforme [LICENSE oficial](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE). Os arquivos `traineddata` locais não tiveram origem/hash/licença auditados, então não se atribuiu a eles licença nem redistribuição.

PG-09 PARTIAL fornece pipeline RGB8/PNG, mas não houve screenshot real selecionada/importada. A ROM segue `unknown/unmatched`, idioma e revisão desconhecidos. Sem amostras e rótulos FireRed não há thresholds de tela, corpus OCR ou holdout real; a classificação retorna `unknown` sem perfil validado.

## Implementação entregue

- `python/pokegenesis/ocr.py`: chamada Tesseract local via subprocess sem shell, input PNG stdin, validação de limites/timeout/idioma/PSM, parser TSV, bbox palavra convertida de volta para coordenadas originais ROI/upscale, texto raw e NFC normalizado, versão/confiança/proveniência. `character_confidences=null` e idioma não é inferido.
- Classificador RGB8 por erro absoluto médio normalizado contra template com origem humana/visual, evidências e refs de calibração separadas. Score não é probabilidade. Sem calibração, acima do threshold ou empate => `unknown`.
- Contrato de 12 estados, eventos `screen_changed`, `dialogue_observed`, `menu_cursor_moved`, `text_uncertain` validados por EventEnvelope; cursor precisa de duas observações referenciadas e estado menu.
- `evaluate_ocr`: CER/WER e P/R/F1/confusão/unknown em labels alinhadas, exige split `validation`/`test`, fonte explicitada e impede interseção com IDs de templates de treino/calibração que o caller informar.
- Fila privada de erros e histórico JSONL humano append-only com intervenção versionada. CLI: `vision ocr-png`, `vision evaluate`, `vision review-import`.
- Página desktop Visão: carrega fila JSON selecionada, permite anexar PNG local temporário, revisar texto/classe e exportar correções humanas; nenhum upload. Testes para importação e export.
- Schema OCR versionado; engine card, dataset card, benchmark/protocolo e matriz de confusão sintética.

## Resultado de execução sintética

Um PNG criado localmente, 480×100, com o texto de sistema Arial “POKEMON BAG” foi processado no engine real já instalado, `eng`, PSM 6, upscale 1. Saída OCR exata: `POKEMON BAG`, dois tokens TSV. A referência do gerador foi passada como `synthetic_fixture` para validar avaliador/CLI: n=1, CER=0, WER=0, classe `unknown`, matriz `unknown → unknown = 1`. É um sanity check de engine e caminho do avaliador em texto tipográfico limpo, não uma amostra de FireRed ou medida de generalização.

Artefatos privados: `synthetic-ocr-input.png`, `ocr-result.json`, `synthetic-evaluation.json`, `references.json`, `predictions.json`, logs por comando e `validation-run.json` em `.local/runs/run-pg10-validation-20261212/`. Os logs dão comando completo, versão/ambiente, exit code e duração.

## Aceite e validação

| Critério | Resultado |
|---|---|
| UI-01 — estados e classificador unknown/template | PASS para contrato e fixtures; nenhum template FireRed de produção |
| OCR-01/02 — engine local, TSV, texto, bbox e confiança | PASS somente no PNG sintético; confiança por caractere indisponível e corretamente null |
| OCR-03 — idioma, animação, uncertain | PARTIAL; idioma/PSM explícitos e uncertainty cobertos; detector de idioma e tracker temporal não implementados |
| EVT-01 — eventos visuais | PASS de contrato unitário; nenhuma sequência real de jogo |
| EVA-01 — métricas reprodutíveis/holdout | PASS de avaliador sintético e gate de split; avaliação humana real indisponível |
| REV-01 — UI/revisão/export/intervenção | PASS de infraestrutura, build, lint e testes; aceite visual manual do desktop não realizado |
| GAME-01 — telas/menus FireRed reais e navegação verificada | BLOCKED: zero capturas/anotações humanas FireRed |

Execução final: 119 testes Python passaram e 1 foi ignorado; 7 testes PG-10 focados; desktop build e lint passaram; testes UI: 4 passaram em 2 arquivos; Ruff focado, `py_compile`, parse JSON do schema, OCR CLI real em fixture e `git diff --check` saíram 0. Durações detalhadas e logs ficam no run card privado.

Durante desenvolvimento foram observados e corrigidos: acesso a `.words` com OCR ausente; expectativa errada de ordem do evento `text_uncertain`; primeiro smoke sem `python/` no `sys.path`; propriedades de index signature estritas TypeScript; teste Angular chamado com opção `--run` desconhecida; matcher/CLI ajustados e os comandos corretos reexecutados. Um aviso ESLint de `OnDestroy` também foi corrigido. A primeira verificação de whitespace encontrou uma linha vazia extra em `docs/STATUS.md`; removida e `git diff --check` repetido com exit 0. Resultados intermediários não substituem a execução final de exit 0.

## Cobertura, limitações e próximos gates

Contagem de jogo antes/depois continua `reference_atlas=7 (source-only)`, `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0`. Nenhuma tela real adicionada. A fixture e os testes não alteram cobertura. Não há OCR de glyph template pixel-art, comparação de outros engines locais, identificação de idioma/script, tracking de animação, cursor automático, opção/página/número/HP ou ação de navegação confirmada. A página permite corrigir estado/texto, mas labels reais continuam vazios.

Para desbloquear GAME-01: selecionar captura real via sessão mGBA/PNG local, importar sob dataset privado com source/run/variant, criar rótulos humanos independentes e refs de calibração, montar split agrupado por sessão/checkpoint, medir classes/CER/WER por idioma e variante, analisar matriz/desconhecidos e realizar navegação curta com cursor observado e cada ação verificada. Só então decidir thresholds de produção. Não houve treino.

## Referências

- Tesseract Command Line Usage (CLI/TSV/PSM), consultado em 2026-12-12: https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html
- Tesseract LICENSE Apache-2.0, consultada em 2026-12-12: https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE
- Evidência e métricas somente no run privado citado acima.
