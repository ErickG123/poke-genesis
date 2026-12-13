# Relatório PG-10 — Reconhecimento de telas, OCR e menus

- **SPEC:** [SPEC-0010](../specifications/SPEC-0010-ocr-menus.md)
- **ADR:** [ADR-0009](../adr/ADR-0009-ocr-local.md)
- **Status:** PARTIAL. Infraestrutura local OCR, classificação fail-closed, avaliação reproduzível e revisão humana foram implementadas e o engine real foi executado nas capturas PG-09; aceitação de texto/telas e menu FireRed continua BLOCKED.
- **Data:** 2026-12-12.
- **Base:** `9976487` (PG-09); branch `main`, limpa antes do início da PG-10.
- **Run:** `run-pg10-validation-20261212` (`execution_kind=software_validation`, `simulated=true`). Manifest/logs e PNG sintético ficam privados em `.local/runs/run-pg10-validation-20261212/`.
- **Privacidade:** ROM/save não foram abertos, copiados, alterados ou usados para calibrar. Não foi acessado atlas/oráculo. Nenhum asset de jogo foi exportado.

## Diagnóstico e decisão

Windows/Python 3.12.3; binário Tesseract CLI v5.5.3.20260724 e Leptonica 1.87.0 já disponíveis. Idiomas vistos no host: `eng`, `jpn`, `jpn_vert`, `osd`, `por`. `cv2` e `pytesseract` não fazem parte do ambiente Python do projeto e nenhum pacote foi instalado. A saída TSV local confirmou palavras, confidence e bboxes.

A documentação oficial do Tesseract declara TSV por palavra e sua confiança; portanto a confiança por caractere permanece null. A documentação descreve uso CLI/PSM/TSV em [Command-Line Usage](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html); a licença do engine é Apache-2.0 conforme [LICENSE oficial](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE). Os arquivos `traineddata` locais não tiveram origem/hash/licença auditados, então não se atribuiu a eles licença nem redistribuição.

Na implementação inicial, PG-09 ainda era PARTIAL e não havia screenshot real selecionada/importada. Na retomada de 2026-12-12, PG-09 fechou como PASS e duas capturas correlacionadas de título foram processadas. A ROM segue `unknown/unmatched`, idioma e revisão desconhecidos. Sem rótulos independentes não há thresholds de tela, corpus OCR validado ou holdout; a classificação continua `unknown` sem perfil validado.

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

## Retomada: OCR local em duas capturas reais

Run `run-pg10-real-20261212` leu os PNGs `pg18-title-capture-0` e `pg18-title-capture-1` do dataset privado PG-09, `simulated=false`, modo `VISION_ONLY`, Tesseract `5.5.3.20260724`, idioma `eng`, PSM 6 e upscale 3. Os JSONs completos, hashes, chamadas/versões e duração estão em `.local/runs/run-pg10-real-20261212/validation-manifest.json`, `ocr-0.json` e `ocr-1.json`.

A primeira captura produziu sete tokens ruidosos, entre eles `FIRERED`; a segunda produziu cinco tokens diferentes e não reproduziu `FIRERED`. A saída por palavra continua com bboxes e confiança do engine; confiança por caractere permaneceu `null`. Não havia referência humana independente, logo não foram calculados CER/WER/F1 nem matriz de confusão real. O segundo frame foi inicialmente executado com `frame_index=0`; essa saída foi preservada em `ocr-1-initial-index0.json` e o comando foi repetido com índice correto 1. A repetição manteve a leitura ruidosa. O resultado é um achado negativo de smoke/estabilidade, não uma medição de acurácia.

## Aceite e validação

| Critério | Resultado |
|---|---|
| UI-01 — estados e classificador unknown/template | PASS para contrato e fixtures; nenhum template FireRed de produção |
| OCR-01/02 — engine local, TSV, texto, bbox e confiança | PASS no contrato/smoke sintético e execução real; as capturas reais geraram texto ruidoso sem validação por referência; confiança por caractere corretamente null |
| OCR-03 — idioma, animação, uncertain | PARTIAL; idioma/PSM explícitos e uncertainty cobertos; detector de idioma e tracker temporal não implementados |
| EVT-01 — eventos visuais | PASS de contrato unitário; nenhuma sequência real de jogo |
| EVA-01 — métricas reprodutíveis/holdout | PARTIAL: avaliador sintético e gate de split passam; avaliação humana real/CER/WER e matriz real indisponíveis |
| REV-01 — UI/revisão/export/intervenção | PASS de infraestrutura, build, lint e testes; aceite visual manual do desktop não realizado |
| GAME-01 — telas/menus FireRed reais e navegação verificada | BLOCKED: duas capturas title-screen foram processadas, mas há zero labels independentes e nenhuma navegação/cursor verificado |

Execução final: 119 testes Python passaram e 1 foi ignorado; 7 testes PG-10 focados; desktop build e lint passaram; testes UI: 4 passaram em 2 arquivos; Ruff focado, `py_compile`, parse JSON do schema, OCR CLI real em fixture e `git diff --check` saíram 0. Durações detalhadas e logs ficam no run card privado.

Na retomada real, `python -m unittest tests.test_pg10_ocr_menus -v` passou 7/7 (0,200 s wall); `py_compile` do módulo/CLI/teste passou (0,101 s); Ruff passou (0,034 s); dois subprocessos OCR nas capturas reais saíram 0 (0,483 s e 0,490 s wall); os SHA-256 e frame indices 0/1 foram conferidos contra a fonte PG-18. O manifesto e os outputs estão no run privado citado. Não houve novo build da UI porque o código desktop não mudou nesta retomada.

Durante desenvolvimento foram observados e corrigidos: acesso a `.words` com OCR ausente; expectativa errada de ordem do evento `text_uncertain`; primeiro smoke sem `python/` no `sys.path`; propriedades de index signature estritas TypeScript; teste Angular chamado com opção `--run` desconhecida; matcher/CLI ajustados e os comandos corretos reexecutados. Um aviso ESLint de `OnDestroy` também foi corrigido. A primeira verificação de whitespace encontrou uma linha vazia extra em `docs/STATUS.md`; removida e `git diff --check` repetido com exit 0. Resultados intermediários não substituem a execução final de exit 0.

## Cobertura, limitações e próximos gates

Contagem de entidades estruturadas antes/depois continua `reference_atlas=7 (source-only)`, `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0`. Duas screenshots reais da tela de título foram processadas, mas nenhuma entidade/label de tela foi revisada ou registrada; a fixture sintética não altera cobertura. Não há OCR específico para glyphs pixel-art, comparação multi-engine, identificação de idioma/script, tracking de animação, cursor automático, opção/página/número/HP ou ação de navegação confirmada. A página permite corrigir estado/texto, mas labels reais continuam vazios.

Para desbloquear GAME-01: criar capturas diversas de title, diálogo/menu e gameplay por sessões independentes, obter rótulos humanos separados para estado/texto/cursor, preparar refs de calibração e splits por sessão/checkpoint/variant, medir classes/CER/WER por idioma/variante, revisar matriz/unknown e realizar navegação curta com cursor observado e cada ação verificada. As duas capturas title atuais não são amostra de teste. Só então decidir thresholds de produção. Não houve treino.

## Exploração interativa real — 2026-12-12

Para tentar eliminar a dependência de uma ação manual, foi usado `scripts/pg10_real_start_smoke.py` contra a cópia privada de runtime `firered-runtime.gba`, pelo Lua TCP loopback mGBA 0.10.5 (`simulated=false`, `VISION_ONLY`, game code observado `AGB-BPRE`). A ROM original `firered.gba` permaneceu com SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; a cópia runtime tinha o mesmo hash. Nenhum save foi carregado ou escrito.

O smoke foi ajustado para distinguir entrega exata do comando de alteração visual: `accepted` agora significa que o intervalo STEP e a liberação foram entregues com as contagens pedidas. `pixels_changed_after_start` é um sinal separado, não prova navegação; `screen_transition_observed` fica null até inspeção independente. O teste suporta reset da sessão em memória e hold de 1–120 frames (neutral até 1.200) para observar boot sem depender da velocidade externa do frontend.

Runs e resultados privados estão em `.local/runs/run-pg10-navigation-20261212/navigation-evidence.json`, com frames PNG, hashes, `events.jsonl` e relatórios por run:

| Run | Ação real | Resultado observado |
|---|---|---|
| `run-pg10-navigation-20261212` | START ×1 | Entrega exata; título continuou, sem transição observada. |
| `run-pg10-dialogue-20261212` | A ×1 | Tentativa inicial expirou porque o script foi carregado depois do timeout do host; preservada como falha de procedimento. |
| `run-pg10-dialogue-retry-20261212` | A ×1 | Bridge real e STEP exato; hash de pixels no frame da ação igual ao anterior; código antigo marcou `accepted=false` porque confundia alteração visual com entrega. |
| `run-pg10-dialogue-held-20261212` | A ×15 | STEP exato; imagem passou pela tela azul/fade; isso isoladamente não prova avanço de diálogo. |
| `run-pg10-dialogue-followup-20261212` | NONE ×60 | Demonstração automática exibiu outra página de instruções de controles; não houve cursor/menu controlado verificado. |
| `run-pg10-demo-start-20261212` | START ×15 | Entrega exata durante a demonstração; tela azul/fade, sem menu ou cursor observável. |
| `run-pg10-demo-start-followup-20261212` | NONE ×60 | A demonstração continuou a exibir a página de controles; nenhuma navegação confirmada. |
| `run-pg10-reset-start-20261212` | reset, NONE ×600, START ×15 | Após 600 frames ainda havia logo de boot; START ocorreu antes do título. |
| `run-pg10-reset-boot-followup-20261212` | NONE ×900 | Logo/intro avançou; 900 frames não resultaram em título estável. |
| `run-pg10-boot-title-20261212` | NONE ×1.200 | O frame inicial da captura alcançou a tela title; a janela de 20 s avançou até a demonstração automática. |
| `run-pg10-reset-title-start-20261212` | reset, NONE ×900, START ×15 | A captura inicial já estava na cena de demonstração; START não provou navegação. |
| `run-pg10-reset-title-start-700-20261212` | reset, NONE ×700, START ×15 | A captura ficou na sequência de intro/logotipo; sem título, menu ou cursor verificados. |
| `run-pg10-reset-title-start-760-20261212` | reset, NONE ×760, START ×15 | A captura inicial estava na demonstração de batalha; sequência de intro continuou, sem menu. |
| `run-pg10-reset-title-start-730-20261212` | reset, NONE ×730, START ×15 | A captura inicial estava na animação de floresta/logotipo; nenhum menu ou cursor apareceu. |

As ações foram aceitas no protocolo quando os intervalos exatos aparecem em `events.jsonl`; mudança de pixels ocorreu também por animações, fades e demonstração temporal. Nenhum desses runs fornece rótulos humanos independentes, CER/WER, classificação validada ou transição de menu reproduzível. O resultado negativo preserva a fase como PARTIAL e GAME-01 como BLOCKED. A tentativa inicial tardia e o antigo critério que acoplava aceitação a mudança de pixels foram documentados, não ocultados.

Verificação final desta retomada (run privado `.local/runs/run-pg10-finalized-20261212/validation-manifest.json`): `scripts/pg.py test` passou com 190 testes e 1 skip (suite 7,457 ms); `tests.test_pg10_ocr_menus` passou 7/7 (40 ms); Ruff 0.16.0, `py_compile`, `pip check`, `--help`, validação de argumento inválido (exit 2 esperado) e `git diff --check` passaram. Python 3.12.3, Tesseract 5.5.3.20260724, mGBA 0.10.5. Um primeiro caminho tentado para Ruff dentro de `.venv` não existia; a execução foi refeita com o Ruff local do usuário e passou. Avisos LF/CRLF do Git persistem, sem erro de whitespace. A ROM original e a cópia runtime continuam com o mesmo SHA-256 registrado acima.

## Referências

- Tesseract Command Line Usage (CLI/TSV/PSM), consultado em 2026-12-12: https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html
- Tesseract LICENSE Apache-2.0, consultada em 2026-12-12: https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE
- Evidência e métricas somente no run privado citado acima.

## Captura real de diálogo introdutório — 2026-12-13

No run privado `run-pg10-dialogue-neutral-capture-20261213`, a ponte real mGBA 0.10.5 entregou um frame neutro e sua liberação exata, sem botão de jogo. A imagem inicial `before.png` (`frame_index=143575`, RGB8 240×160, SHA-256 `e44a79da14b0fbc3f14f0887c2ca4c0c5a740a77aa16259c11c86db7b22e52b2`, `simulated=false`) mostra caixa de diálogo com texto em português; hash da ROM observado permaneceu o registrado em PG-01. O OCR usou Tesseract CLI 5.5.3.20260724, idioma `por`, PSM 6 e upscale 3 em dois frames reais (`ocr-before.json`, `ocr-after-release.json`), com exit code 0 e 39 palavras em cada saída.

Saída observada inclui `No mundo que voc� est� prestes a entrar...` e `Fala com os pessoas...`; a revisão visual do PNG mostra acentos e palavras que o OCR confundiu, além de um token espúrio no fim. A execução comprova que o pipeline local processa essa captura real e documenta falhas concretas; não há transcrição independente, CER/WER, label humano, classe calibrada nem threshold de produção. Não se promoveu o texto a memória, `observed` ou referência. Logs de comando, duração, JSON bruto e imagens permanecem privados em `.local/runs/run-pg10-dialogue-neutral-capture-20261213/`.

| Gate | Resultado desta captura | Limite |
|---|---|---|
| OCR-01/02 | PASS de execução real local; TSV, bboxes e confiança por palavra registrados | Texto tem erros visíveis; confiança por caractere null |
| OCR-03 | PARTIAL; idioma `por` explícito | Idioma não foi detectado automaticamente; estabilidade temporal não foi avaliada |
| UI-01 / EVA-01 | Sem promoção de estado/template ou métrica | Uma cena; sem label independente ou calibração |
| GAME-01 | PARTIAL de observação; gate continua BLOCKED | Diálogo real capturado, mas menu/cursor ainda sem navegação verificada |

Validação documental posterior, run privado `.local/runs/run-pg-document-reconciliation-validation-20261213/validation.json`: `python -m unittest tests.test_pg10_ocr_menus -v` exit 0 (7 testes; 182 ms); `python scripts/pg.py test` exit 0 (284 testes, 2 skips; 13.097 s), Python 3.12.3. Logs completos acompanham o manifesto. A suíte valida o código existente e não muda o estado PARTIAL nem a cobertura de jogo.

## OCR das páginas de diálogo da missão PG-26 — 2026-12-13

Como evidência complementar, os frames `before.png` e `action-01.png` da missão real `run-pg26-live-title-menu-dialogue-auth-e2e-20261213` foram processados localmente pelo comando `python scripts/pg.py vision ocr-png`, Tesseract CLI `5.5.3.20260724`, idioma `por`, PSM 6 e upscale 3. O run privado `.local/runs/run-pg10-dialogue-pages-ocr-20261213/ocr-run.json` registra cada comando, exit code 0, duração (530,354 ms e 591,505 ms), frame index (211374 e 211442), hash da imagem e texto bruto. `simulated=false`, `VISION_ONLY`.

O primeiro output contém `No mundo que voc� est� prestes a...` e `Fala com os pessoas...`; o segundo contém `aquadando`, `Az vezes` e o token final espúrio `=w`. A leitura visual das imagens confirma erros de acentuação e reconhecimento. Não existe transcrição humana independente nem CER/WER, F1 ou matriz real calculados; o resultado demonstra execução e defeitos concretos do OCR em duas páginas correlacionadas da mesma missão, sem promover texto a label, memória ou cobertura estruturada. O relatório visual da missão PG-26 é revisão local do agente, não validação humana independente.

| Gate | Resultado complementar | Limite |
|---|---|---|
| OCR-01/02 | Duas páginas reais processadas; raw text, bboxes e confiança por palavra registrados | Erros visíveis; confiança por caractere null |
| OCR-03 | Idioma `por`, PSM 6 e upscale 3 explícitos | Sem detecção automática nem estabilidade temporal |
| EVA-01 | Nenhuma métrica calculada | Sem referência humana independente |
| GAME-01 | Duas páginas de diálogo observadas | Não demonstra menu/cursor nem gameplay; gate permanece BLOCKED |

## Estudo de sensibilidade a configuração OCR — 2026-12-13

Foi executado um estudo local em dois frames privados já existentes (`pg18-title-capture-0` e `pg18-title-capture-1`), sem descobrir novos arquivos, ler a ROM/memória ou consultar atlas/oráculo. Tesseract CLI `5.5.3.20260724`, upscale 3: `eng`/PSM 6, `por`/PSM 6, `eng+por`/PSM 6 e `eng`/PSM 11. As oito chamadas finalizaram com exit code 0. Em cada frame, as quatro configurações produziram quatro hipóteses textuais normalizadas distintas; somente a hipótese baseline coincide consigo mesma. Isso demonstra sensibilidade à configuração nesta amostra pequena, não qual hipótese está correta nem confiança calibrada.

O estudo está marcado `real_private_frame_robustness_study`, `simulated=false`, `VISION_ONLY`, sem rótulos humanos independentes, sem holdout e sem alegação de acurácia. Não foram calculados CER/WER, precisão, recall, F1 ou matriz de confusão. As médias de confiança por palavra registradas no manifesto de análise são apenas saídas do engine, não estimativas de qualidade validadas. A evidência reproduzível e hashes estão no [run card do estudo](../ocr/PG-10-config-study-run.md); todos os inputs/outputs detalhados continuam privados sob `.local/runs/`.

A primeira tentativa (`run-pg10-ocr-config-study-20261213`) executou as oito chamadas, mas terminou com exit 1 ao serializar o manifesto porque o objeto PowerShell usava tokens `false` em vez de `$false`. Os oito outputs foram preservados. A repetição (`run-pg10-ocr-config-study-retry1-20261213`) corrigiu a serialização e gerou manifesto/análise válidos; a falha original permanece registrada e não foi apagada. Essa falha de registro não altera a validade das chamadas OCR concluídas nem converte seus resultados em benchmark.

| Gate | Efeito do estudo | Estado após estudo |
|---|---|---|
| OCR-01/02 | Oito execuções reais e saída serializada confirmadas | PASS de execução; leitura não validada |
| OCR-03 | Quatro combinações explícitas de idioma/PSM comparadas | PARTIAL; sem detector de idioma/tracker temporal |
| EVA-01 | Divergência entre configurações registrada | PARTIAL; sem referência independente/métricas de acurácia |
| GAME-01 | Nenhuma nova navegação ou classe rotulada | BLOCKED |

Validações desta atualização documental: `python -m unittest tests.test_pg10_ocr_menus -v` exit 0 (7 testes, 0,033 s); `python scripts/pg.py test` exit 0 (336 testes, 2 skips, 17,662 s); `python scripts/pg29_docs_catalog.py --root . --output apps/desktop/public/docs/catalog.json --check` exit 0 (179 documentos); `git diff --check` exit 0, com avisos Git de conversão LF/CRLF sem erro de whitespace. Manifesto/análise e oito JSONs privados foram parseados; contagens/assertions conferem e os hashes dos manifests/análise/falha foram verificados. `.local/` permanece ignorado pelo Git. Nenhum código de OCR mudou nesta retomada, portanto não foi necessário rebuild da UI nem lint de código.
