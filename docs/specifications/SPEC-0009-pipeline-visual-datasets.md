# SPEC-0009 — Pipeline visual e dataset studio

- **Fase:** PG-09
- **Status:** PASS
- **Data:** 2026-12-12
- **Base:** `main` sincronizada após PG-08 `292c27f`; workspace limpo.
- **Dependências:** PG-02, PG-04 e PG-06 PASS.

## Diagnóstico anterior à implementação

- `RGBFrame` entrega RGB8 nativo 240×160; `png.py` decodifica PNG RGB/RGBA 8-bit, mas não codifica PNG. A interface desktop não persiste screenshots nesta revisão PG-05.
- Ambiente: Windows PowerShell, Python 3.12.3; NumPy e Pillow estão disponíveis, OpenCV (`cv2`) e `jsonschema` indisponíveis. A fase evitará dependências novas e implementará baseline visual simples em Python stdlib; comparação OpenCV ficará BLOCKED até instalação local controlada.
- Nenhum processo mGBA estava ativo no diagnóstico. Não existe captura local enumerada para esta fase; nenhuma screenshot, ROM, save ou artefato de jogo será lido em segredo ou enviado externamente. Suíte usa fixtures próprios `synthetic`.
- PG-08 permanece PARTIAL, mas PG-09 não depende do oráculo. Campos privileged/oracle não entram nos manifests, labels, previews ou outputs desta fase.

## Escopo e plano

1. Criar contrato `FrameObservation` com ID/frame, hash, shape, pixel format, source/provenance, transforms, ROI e versão do pipeline.
2. Implementar hashing exato e difference hash perceptual configurável com threshold explícito; transformação só em RGB8; nearest-neighbor inteiro para pixel art, crop e diferenças sem interpolação.
3. Implementar Vision Debugger local com PNG nativo/zoom, overlay ROI/caixas e confidence, máscara, mapa de diferenças e classe `unknown` para detecção não confirmada.
4. Criar registry de dataset exclusivamente local/privado: blobs por SHA-256, labels origem/anotador/review/confiança/geometry, split agrupado por sessão/checkpoint/variante e dedup; export COCO/YOLO apenas a diretório local solicitado.
5. Criar dataset card e lineage com licença/acesso, método, versões, contagem, erros e gaps; não incluir imagem do jogo em Git.
6. Testar RGB/coordenadas/crop/nearest, PNG corrupto, dedup, split group leakage, schema e export em diretório temporário sintético. Medir baseline CPU sintético; registrar que não substitui throughput de captura real.
7. Tentar validação de captura real e baseline OpenCV somente se dispositivo/binding estiver disponível sem alterar ambiente global; se ausente, deixar gate BLOCKED e passos exatos.

## Aceite

| ID | Critério | Evidência |
|---|---|---|
| VIS-01 | FrameObservation versionada e atribuída sem distorção RGB/pixel art | contrato e testes de hash/shape/source/transforms |
| VIS-02 | Debug visual local com native/zoom/ROI/mask/diff/confidence e classe unknown | PNGs em temp ou `.local`, pixel assertions |
| VIS-03 | Registry de dataset com lineage e labels manuais/visuais/oráculo tipados | esquema/API, sem dado oracle no payload agent |
| VIS-04 | Dedup exato/perceptual com threshold registrado e split agrupado sem leakage de frames vizinhos | testes sintéticos e auditoria de grupos |
| VIS-05 | Export COCO/YOLO somente local com license/access/split explícitos | JSON/text export temporário e testes de path |
| VIS-06 | Captura real integrada com provenance/preview/split, métricas reais ou BLOCKED documentado | captura local real e artefato de preview, ou gate BLOCKED com causa |
| VIS-07 | Baseline OpenCV comparado antes de qualquer treino | `cv2` e benchmark local ou BLOCKED; esta fase não treina |

## Limites e riscos

- Frames de jogo podem ter copyright; raw bytes, previews e annotations ficam privados em `.local/datasets` e nunca são versionados.
- Similaridade perceptual pode deduplicar dois estados visualmente próximos mas semanticamente diferentes; threshold é explícito e padrão zero para Hamming, retenção do original não destrutiva.
- Split por grupo depende de IDs confiáveis de sessão/checkpoint/variant; ausência de grupo bloqueia cadastro em dataset científico.
- Transformação de zoom/crop não deve substituir o frame RGB original. Nenhum crop/augmentation gera evidência sem provenance.
- Sem captura real e cv2, aceite da infraestrutura poderá ser parcial, não afirmar modelo treinado ou classificação real.

## Histórico

- 2026-12-12: dependências, contratos de frame, estado desktop, ausência de processo mGBA, disponibilidade de libs e critérios registrados antes da implementação.
- 2026-12-12: encoder/decoder PNG, observation RGB8, debugger, registry privado, labels versionados, hashes/dedup, splits agrupados, verificação e exports locais implementados. 112 testes passam (1 skip), saída em `.local/runs/run-pg09-validation-6d0e2585852a`. Sem captura real e sem OpenCV; VIS-06/07 BLOCKED.
- 2026-12-12: retomada com duas capturas reais importadas, provenance cruzada ao manifesto PG-18, previews privados, auditoria/integridade PASS e comparação OpenCV 5.1.0/NumPy 2.5.5 com paridade exata em RGB8/zoom/crop. VIS-06/07 PASS; nenhum treino ou label de gameplay.

## Retomada de validação — 2026-12-12

- Estado Git inicial: branch `main`, workspace sem alterações rastreadas ou não rastreadas. `.local/datasets/firered-visual-20261212` não existe; portanto a execução criará apenas um novo dataset privado e não altera datasets existentes.
- Duas capturas PNG locais já produzidas em PG-18 pelo mGBA real 0.10.5 foram enumeradas em `.local/runs/run-pg18-vision-observation-20261212/`: `firered-runtime-0.png` (15.838 bytes) e `firered-runtime-1.png` (15.911 bytes). O manifesto de PG-18 registra origem real, hashes e contexto da sessão; usar apenas essas capturas, sem ROM/save, e preservar hashes de entrada/saída. O frame é evidência da tela de título; a ação de input não comprovou transição e não será rotulada como gameplay.
- Ambiente revalidado: Windows PowerShell, Python 3.12.3, NumPy 2.5.5 no `.venv`; `cv2` ausente. Fonte PNGs será importada com IDs opacos da sessão PG-18, sem label sem revisão humana, split agrupado e preview exclusivamente em `.local/datasets`.
- Plano de retomada: (1) importar e verificar as duas capturas locais reais; (2) registrar lineage/card/previews e auditar split; (3) instalar OpenCV headless apenas no `.venv`, com dependência exata em `requirements-pg09.lock`, após ajuste do ADR; (4) comparar leitura RGB8 e operações sobre os mesmos PNGs com o baseline PG-09, em protocolo local reproduzível; (5) executar testes focados e suíte pertinente, atualizar gates, cobertura e relatório. Não haverá treinamento.
- Critérios de encerramento: VIS-06 PASS somente se hashes e proveniência de captura real forem verificados, previews locais existirem e grupos/splits forem auditáveis; VIS-07 PASS somente com OpenCV local versionado e comparação executada sobre as capturas, distinguindo equivalência funcional de qualquer inferência de throughput geral. Qualquer falha será registrada e mantém PG-09 PARTIAL.

## Aceite observado

| ID | Status | Evidência |
|---|---|---|
| VIS-01 | PASS | `FrameObservation` versionada, hash, RGB8, source, ROI/transforms; teste preserva pixels |
| VIS-02 | PASS (fixtures sintéticas) | PNG nativo, nearest zoom, ROI/bbox, mask/diff e confidence no preview; classe não revisada fica `unknown` |
| VIS-03 | PASS (API de registry) | labels manual/visual e oracle capability-gated, lineage/label history, dataset card, acesso privado |
| VIS-04 | PASS | SHA-256 e dHash64 com threshold, sem apagar fonte; split hash por grupos session/checkpoint/variant e rejeição de grupo conflitante |
| VIS-05 | PASS (fixtures locais) | COCO bbox/polygon e YOLO bbox; exports recusam caminho fora do dataset, diretório existente e polígonos YOLO lossivos |
| VIS-06 | BLOCKED | nenhum mGBA ativo nem PNG de captura disponível; nenhum frame real/preview foi criado nesta fase |
| VIS-07 | BLOCKED | pacote OpenCV (`cv2`) ausente; não instalado. Microbenchmark próprio é somente sintético e não é comparação OpenCV |

## Aceite após retomada — 2026-12-12

| ID | Status | Evidência |
|---|---|---|
| VIS-01 | PASS | 14 testes de imagem/dataset e verificação real do registry; RGB8, hash e provenance preservados |
| VIS-02 | PASS | previews reais `native`/`zoom_nearest` locais para 2 frames; nenhuma detecção inventada |
| VIS-03 | PASS | dataset privado v1/card/lineage; 2 frames, zero labels por ausência de revisão humana |
| VIS-04 | PASS | auditoria PASS, 2 frames no mesmo split train; sessão e variante compartilhadas, sem vazamento entre splits |
| VIS-05 | PASS (contrato) | exports COCO/YOLO continuam cobertos por 14 testes sintéticos; exports reais não foram solicitados nem necessários |
| VIS-06 | PASS | 2 PNGs reais, hashes conferidos contra manifesto PG-18, `simulated=false`, dimensões 240×160 RGB8, previews e `verify`/`audit` PASS; artefatos em `.local/datasets/firered-visual-20261212` |
| VIS-07 | PASS | OpenCV headless 5.1.0 e NumPy 2.5.5 só no `.venv`; dois PNGs reais comparados, decoder RGB, zoom nearest 3× e crop apresentaram igualdade exata; comparação e tempos em `.local/runs/run-pg09-real-20261212/opencv-comparison.json` |

O split train contém somente dois frames correlacionados da mesma sessão e variante; validação/teste estão vazios, portanto estes frames não formam amostra de avaliação independente nem conjunto de treino elegível. O PASS fecha a infraestrutura e os critérios PG-09, sem validar OCR/detector, sem confirmar transição para gameplay e sem alegar treino ou acurácia.
