# SPEC-0010 — Reconhecimento de telas, OCR e menus

- **Fase:** PG-10
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-09 `9976487`; `main` sincronizada e workspace limpo.
- **Dependências:** PG-09 PASS (infraestrutura, dataset privado e paridade OpenCV verificadas; apenas duas capturas correlacionadas de tela título, sem labels).

## Diagnóstico anterior à implementação

- Prompt PG-10 e contratos, gates, SPEC/relatório PG-09 foram lidos. PG-09 fornece `RGBFrame`, PNG RGB8, crop/zoom nearest e datasets privados. Nenhuma captura real, screenshot ou anotação humana foi selecionada; a ROM e o save permanecem intocados.
- Ambiente observado em PowerShell: Windows, Python 3.12.3; Tesseract CLI `5.5.3.20260724`, Leptonica 1.87.0, disponível em `C:\Program Files\Tesseract-OCR\tesseract.exe`; idiomas instalados: `eng`, `jpn`, `jpn_vert`, `osd`, `por`. Pillow/NumPy estão disponíveis conforme PG-09; sem `pytesseract`, OpenCV ou `pyproject.toml` no root. Nenhuma dependência será instalada.
- A documentação oficial do Tesseract documenta a CLI, `--psm`, e saída TSV com `left/top/width/height/conf/text`; a granularidade de confiança exposta ali é por palavra, não por caractere. Fontes: https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html e https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE. Licença do engine: Apache-2.0; versão do binário registrada acima. API será confirmada por execução local real com input sintético.
- O classificador de tela não terá catálogo real inicial: não há amostras FireRed para template/color baseline nem thresholds calibráveis. Templates serão dados humanos/visuais privados versionados, e classificador falhará para `unknown` sem template validado. Scores heuristicamente calculados não serão apresentados como probabilidades.
- Riscos de PG-08 (ROM `unknown/unmatched`) e PG-09 (sem captura real) impedem validar idioma, telas, menus ou navegação em jogo. Operação será VISION_ONLY, offline, sem atlas/oráculo e sem acesso privilegiado.

## Retomada de validação — 2026-12-12

- PG-09 foi concluída como PASS. `.local/datasets/firered-visual-20261212` contém duas capturas reais mGBA 240×160 RGB8 da tela de título, mesma sessão/variante e split train; nenhum label foi criado. Evidência/provenance e limites em `docs/datasets/PG-09-data-lineage.md` e `.local/runs/run-pg09-real-20261212/validation-manifest.json`.
- Revalidar Tesseract CLI/Leptonica/idiomas e dependências do `.venv`; nenhum novo pacote deve ser instalado se a API local basta. Executar OCR local nos dois frames em VISION_ONLY, com idioma/PSM/upscale explícitos; guardar as saídas somente em `.local/runs/run-pg10-real-20261212/`. O nome dos arquivos e manifesto de origem não serão oferecidos ao OCR.
- O teste mede execução e estabilidade/saída observada do OCR; sem anotação independente não calcular CER/WER nem marcar texto como correto. Não estabelecer template/threshold de produção a partir de duas capturas correlacionadas. Verificar que o classificador fail-closed retorna unknown sem perfil calibrado. Nenhuma ação de menu ou navegação será declarada sem sessão real instrumentada de cursor/ação.
- Plano: registrar preflight e logs; executar OCR real local em ambos os PNGs; registrar tokens/confidências como saída observada sem transformá-los em referência; rodar testes de contrato/UI/CLI, revisar schema e atualizar benchmark, confusion card, cobertura, SPEC e relatório. Manter GAME-01 PARTIAL/BLOCKED se faltarem rótulos humanos e navegação verificada.
- Critério de conclusão da fase não é substituído pela disponibilidade de capturas: UI-01/OCR-01..03/EVT-01/EVA-01/REV-01 devem estar validados e GAME-01 só passa com telas reais, rótulos independentes/métricas e controle de menu real verificável. Se o gate final continuar sem suporte, registrar PARTIAL com passos de retomada concretos.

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
- 2026-12-12: retomada após PG-09 PASS; duas capturas reais title-screen foram submetidas a Tesseract local `eng`, PSM 6, upscale 3. OCR retornou tokens divergentes/ruidosos; sem referência humana não se calculou CER/WER ou matriz real. GAME-01 permanece BLOCKED.
- 2026-12-12: exploração adicional via ponte real mGBA testou START/A em intervalos exatos, neutral follow-ups e reset/boot na cópia privada; nenhum menu/cursor/transição controlada foi verificado. `pg10_real_start_smoke.py` separa entrega exata de comando e mudança visual, sem inferir navegação.
- 2026-12-12: probes contínuos após reset em 700/730/760/900 frames documentaram frames de boot, logo, floresta e batalha de demonstração; START continuou sem transição de menu verificável.
- 2026-12-13: uma caixa de diálogo introdutória foi capturada em RGB8 real via neutral frame. Tesseract `por`/PSM 6/upscale 3 processou dois frames, mas errou palavras/acentos. Não há transcrição independente; nenhuma métrica, label ou classe calibrada foi produzida. `GAME-01` permanece BLOCKED.
- 2026-12-13: dois frames de páginas distintas de diálogo, antes/depois de uma ação A autorizada em missão PG-26 real, foram processados pelo CLI OCR local (por/PSM 6/upscale 3; ambos exit 0). Outputs, hashes e duração: `.local/runs/run-pg10-dialogue-pages-ocr-20261213/ocr-run.json`. Saída observavelmente ruidosa (`aquadando`, `Az vezes`, `=w`); revisão visual do agente não equivale a label humana. Sem CER/WER ou promoção de texto; `GAME-01` segue BLOCKED.
- 2026-12-13: estudo privado de sensibilidade em dois frames title, quatro configurações Tesseract (eng/por/eng+por, PSM 6/11, upscale 3), oito execuções exit 0; cada frame produziu quatro hipóteses distintas. Não há ground truth ou inferência de acurácia. Primeira tentativa de serialização de manifesto falhou após as chamadas OCR e foi preservada; repetição corrigida validou os artefatos. Run card `../ocr/PG-10-config-study-run.md`; detalhes privados permanecem em `.local/runs/`.

## Evidência real complementar — 2026-12-12

Run privado `run-pg10-real-20261212` processou os dois frames PG-09 (`simulated=false`) com Tesseract 5.5.3.20260724/Leptonica 1.87.0, idioma `eng`, PSM 6, upscale 3. O primeiro output incluiu `FIRERED` junto a tokens espúrios e baixa confiança em vários tokens; o segundo gerou texto diferente/ruidoso e não reconheceu o mesmo token. Os JSON completos e duração ficam em `.local/runs/run-pg10-real-20261212/`. Isso comprova apenas execução real do caminho OCR e resultado instável nestes frames; não é avaliação de acurácia. Os frames são duas capturas correlacionadas da mesma tela/sessão e não têm ground truth independente.

| Gate | Resultado na retomada | Evidência/limite |
|---|---|---|
| OCR-01 | PASS como smoke em entrada real | ambos processados localmente, `simulated=false`; leitura de texto não validada contra transcrição humana |
| OCR-02 | PASS contrato, observado em execução | raw/NFC, word confidence, bbox; character confidence `null` |
| OCR-03 | PARTIAL | idioma/PSM/upscale explícitos; idioma não detectado e animação/consistência temporal não implementadas |
| UI-01 | PASS como fail-closed | nenhuma calibração real independente; classe de tela de produção continua `unknown` |
| EVA-01 | PARTIAL para jogo | avaliador sintético é reproduzível; sem anotação humana, CER/WER, F1 e matriz real não são calculáveis |
| GAME-01 | BLOCKED | só tela título, sem rótulo independente nem navegação/cursor de menu comprovados |
