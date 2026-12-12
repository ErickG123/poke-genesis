# SPEC-0009 — Pipeline visual e dataset studio

- **Fase:** PG-09
- **Status:** PARTIAL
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
