# SPEC-0010 — Reconhecimento de telas, OCR e menus

- **Fase:** PG-10
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-09 `9976487`; `main` sincronizada e workspace limpo.
- **Dependências:** PG-09 PARTIAL (infraestrutura API local disponível; captura real/OpenCV bloqueados).

## Diagnóstico anterior à implementação

- Prompt PG-10 e contratos, gates, SPEC/relatório PG-09 foram lidos. PG-09 fornece `RGBFrame`, PNG RGB8, crop/zoom nearest e datasets privados. Nenhuma captura real, screenshot ou anotação humana foi selecionada; a ROM e o save permanecem intocados.
- Ambiente observado em PowerShell: Windows, Python 3.12.3; Tesseract CLI `5.5.3.20260724`, Leptonica 1.87.0, disponível em `C:\Program Files\Tesseract-OCR\tesseract.exe`; idiomas instalados: `eng`, `jpn`, `jpn_vert`, `osd`, `por`. Pillow/NumPy estão disponíveis conforme PG-09; sem `pytesseract`, OpenCV ou `pyproject.toml` no root. Nenhuma dependência será instalada.
- A documentação oficial do Tesseract documenta a CLI, `--psm`, e saída TSV com `left/top/width/height/conf/text`; a granularidade de confiança exposta ali é por palavra, não por caractere. Fontes: https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html e https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE. Licença do engine: Apache-2.0; versão do binário registrada acima. API será confirmada por execução local real com input sintético.
- O classificador de tela não terá catálogo real inicial: não há amostras FireRed para template/color baseline nem thresholds calibráveis. Templates serão dados humanos/visuais privados versionados, e classificador falhará para `unknown` sem template validado. Scores heuristicamente calculados não serão apresentados como probabilidades.
- Riscos de PG-08 (ROM `unknown/unmatched`) e PG-09 (sem captura real) impedem validar idioma, telas, menus ou navegação em jogo. Operação será VISION_ONLY, offline, sem atlas/oráculo e sem acesso privilegiado.

## Escopo e plano

1. Implementar wrapper local de Tesseract via subprocess, entrada PNG em stdin, timeout/limites, allowlist de idioma/PSM, TSV parser, bounding boxes, confiança por palavra, texto bruto/Unicode NFC normalizado e confiança por caractere explicitamente `null` (não derivável da TSV).
2. Reusar RGB8/PNG e crop/nearest-neighbor do PG-09; adicionar detecção de linha/contagem de frames com imagem textual variando somente se existirem observações sequenciais. Sem completar texto com conhecimento externo.
3. Criar catálogo de estados (boot/title, overworld, dialogue, menu, party, bag, Pokédex, battle, move_selection, transition, fade, unknown) e baseline local de matching/cores. Requer template rotulado/revisado e threshold explicitamente validado; empate, ausência de perfil ou baixa similaridade produzem `unknown`.
4. Definir registros/eventos versionados `screen_changed`, `dialogue_observed`, `menu_cursor_moved`, `text_uncertain`; cursor só pode mudar mediante observação/correção visual ou humana explícita, não por OCR textual.
5. Implementar avaliação reproduzível contra rótulos/anotações humanas fornecidos separadamente: confusion matrix, precision/recall/F1 por estado, CER/WER, taxa unknown e export privado de itens incertos/erros; revisão humana append-only marcada como intervention.
6. Criar model/engine card e protocolo/benchmark com tabela de confusão sintética/inicial vazia real; teste de contrato e smoke Tesseract com texto rasterizado sintético, com artefatos privados identificados como sintéticos. Não misturar fixtures com avaliação do jogo.
7. Validar lint, sintaxe, suíte do projeto, schema e higiene Git; salvar logs/metadados no `.local/runs` sem dados proprietários; atualizar SPEC, ADR, cobertura, índices, status e relatório com cada limitação.
8. Integrar página local de revisão JSON/PNG e importação das correções para histórico privado append-only, mantendo autoria e provenance como intervenção.

## Critérios de aceite

| ID | Critério | Alvo de verificação |
|---|---|---|
| UI-01 | Estado de tela catalogado, default `unknown`, template matching/cores com gate de threshold calibrado | testes sintéticos de match, ambiguidade, threshold e catálogo ausente |
| OCR-01 | Engine local real e API verificada; TSV parsed com bboxes e word confidence | smoke subprocess do binário instalado em PNG sintético |
| OCR-02 | Texto bruto/normalizado preservados; confidence por caractere honesta | contrato serializado; character confidence `null` para TSV word-level |
| OCR-03 | idioma explícito, unknown/uncertain e limite de caracteres não completados | testes de idioma ausente, timeout/error, PSM/lang e estado uncertain |
| EVT-01 | Eventos versionados e conformes EventEnvelope | validação com contract existente; cursor requer evidência visual/manual |
| EVA-01 | CER/WER, confusion, P/R/F1 e unknown reproduzíveis contra anotações separadas | testes com rótulos sintéticos e protocolo sem holdout real alegado |
| REV-01 | Itens incertos revisáveis e exportáveis em UI local; correção humana versionada como intervenção | UI importa fila/exporta correções; teste Python do histórico append-only e testes UI; nenhuma correção vira descoberta |
| GAME-01 | Telas reais métricas e navegação de menu comprovadas em sessão real | BLOCKED até captura e anotação humana reais, identidade/variante/contexto e controle de cursor verificados |

## Aceite observado

| ID | Status | Evidência |
|---|---|---|
| UI-01 | PASS (contrato sintético) | 12 estados; MAE RGB8, ausência/threshold/empate => `unknown`; thresholds aprovados exigem refs separadas de calibração. Sem template FireRed de produção. |
| OCR-01 | PASS (smoke sintético com engine real) | Tesseract 5.5.3 executou PNG RGB gerado localmente e devolveu TSV palavra/bbox; texto `POKEMON BAG`. Não é tela do jogo. |
| OCR-02 | PASS | raw e NFC normalizado separados; bbox volta de upscale/ROI; confidence por palavra; confiança por caractere explícita `null`. |
| OCR-03 | PARTIAL | Idioma/PSM explícitos, erro/unknown e saída incerta; detecção de idioma e seguimento de animação não implementados. |
| EVT-01 | PASS (contrato) | Eventos validados via `validate_event`; `menu_cursor_moved` requer estado menu, observações explícitas e refs. |
| EVA-01 | PASS (avaliador sintético) | CER/WER, P/R/F1 por estado, matriz e unknown; apenas split validation/test; rejeita IDs de treino fornecidos. Sem labels reais e holdout real. |
| REV-01 | PASS (UI/API local) | UI importa fila, permite PNG selecionado localmente, correção humana e export; JSONL append-only versionado. Build/lint e testes UI passaram. Nenhum app foi aberto para aceite visual manual. |
| GAME-01 | BLOCKED | Não existe captura real selecionada/label humano; telas, idioma da ROM e navegação/cursor em sessão real não validados. |

## Saída, privacidade e condições de retomada

Capturas, OCR raw, exports e anotações só em `.local/`/path local configurado. Nenhuma saída enviada a serviço externo ou incluída no Git. Tesseract funciona em subprocess local; versão/idioma ficam no output. Real OCR depende de imagem fornecida/capturada e revisão humana; nenhuma imagem do root será descoberta/aberta automaticamente nesta fase.

## Histórico

- 2026-12-12: inventário/diagnóstico registrado antes da implementação; binário e idiomas observados; docs oficiais consultadas; ROM/save não acessados.
- 2026-12-12: Tesseract CLI, parser TSV, contrato OCR, template MAE com gate de calibração, métricas com split holdout/leakage guard, eventos, fila privada/intervenções e UI de revisão import/export implementados. Smoke no raster sintético obteve texto exato; nenhuma captura FireRed usada.
