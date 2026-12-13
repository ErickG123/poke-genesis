# PG-09 data lineage

Este documento define os campos de lineage e registra a execução real adicionada em 2026-12-12. Os bytes de imagem, previews e manifest privado permanecem apenas em `.local`.

| Stage | Required record | Current implementation |
|---|---|---|
| Capture/import | frame_id/index, RGB8 shape, SHA-256, source, simulated flag, run/session/variant group | `FrameObservation`; dataset API requires at least one opaque split group |
| Transform | transform name/version/parameters, ROI and original frame hash | explicit transform list; original RGB bytes remain in content-addressed private blob |
| Label | manual/visual/oracle origin, annotator, confidence, geometry, review state | closed label contract; unknown remains literal `unknown` |
| Dedup | exact hash, dHash64, Hamming threshold and duplicate decision | manifest stores algorithm/threshold/hash and returns exact or near candidate without deleting source |
| Split | session/checkpoint/variant group IDs, stable seed and assigned split | shared groups map to one split; conflicting joins are rejected |
| Export | dataset version, local output, format, license/access and split mapping | local-only COCO/YOLO methods; export refuses existing or external destination |

Synthetic fixtures and metrics from unit tests are not game observations. Oracle labels require an external post-episode authorized workflow; PG-08 currently has no supported production fields.

## Execução real PG-09 — PG-18 title capture

- Dataset: `firered-visual-20261212`, v1, `access=private`, `license_status=unknown`, storage `.local/datasets/firered-visual-20261212`.
- Capturas de origem: `firered-runtime-0.png` SHA-256 `0412fe685b984df9dcd4bb4d1ed0c8812db2197264bb2ae486e70d7114526625`; `firered-runtime-1.png` SHA-256 `25787832dcfc7dcc14da1464ae68321c0539047f33602418f4f21055ce578c86`.
- Run/session de origem `run-pg18-vision-observation-20261212`; variante opaca `firered-local-unknown`; emulador mGBA 0.10.5; modo VISION_ONLY; ROM declarada FireRed local com revisão desconhecida; `simulated=false`. A cadeia PG-18 relata experimento inconclusivo e input sem delivery verificado; nenhuma alegação de gameplay foi importada.
- IDs registrados: `pg18-title-capture-0` e `pg18-title-capture-1`; RGB8 240×160; hashes RGB `8a84f6633b71e949fde84f6f3514ace2e1f812ecf7d4606452518ac254fb9932` e `a38a98f920486c09beef48821ddb794f12bc191bdb572c3cabbb16c3ea5dc410`. Ambos atribuídos a `train` pela sessão/variante compartilhadas. Auditoria informa dois tipos de chave de grupo; não são amostras independentes.
- Labels: zero; sem revisão humana não se atribuiu classe ao frame. Detector não executado.
- `preview` foi executado para ambos; PNG nativo, zoom nearest e overlay estão em subpastas privadas `debug/`. `dataset verify` e `dataset audit` retornaram PASS; nenhum dado foi exportado.
- Evidência privada completa (timestamps, IDs, comandos, versões, hashes e saída): `.local/runs/run-pg09-real-20261212/validation-manifest.json` e `opencv-comparison.json`. O manifesto PG-18 de origem é `.local/runs/run-pg18-vision-observation-20261212/real-observation-manifest.json`.
