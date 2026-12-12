# Relatório PG-09 — Pipeline visual e dataset studio

- **SPEC:** [SPEC-0009](../specifications/SPEC-0009-pipeline-visual-datasets.md)
- **ADR:** [ADR-0008](../adr/ADR-0008-pipeline-visual-local.md)
- **Status:** PARTIAL — infraestrutura de pipeline/dataset pronta para uso local; captura real e OpenCV bloqueados.
- **Data:** 2026-12-12.
- **Dependências:** PG-02, PG-04, PG-06 PASS. PG-08 segue PARTIAL e nenhum dado oracle foi usado.
- **Base:** `292c27f` (correção documental PG-08; `main` estava sincronizada e limpa no início).
- **Run de validação:** `run-pg09-validation-60c2b2cb2f75` (software_validation, `simulated=true`, nenhum frame de jogo capturado).

## Diagnóstico e decisão

`RGBFrame` PG-02 entrega RGB8 240×160; havia decoder PNG stdlib, sem encoder ou registry de datasets, e a UI PG-05 não persiste screenshot. Diagnóstico local: Python 3.12.3, NumPy e Pillow presentes, `cv2`/OpenCV e `jsonschema` ausentes; nenhum processo mGBA estava ativo. Não instalei dependências globais nem abri ROM/saves/screenshots existentes. Foram criados debugger e registry em Python stdlib. Imagens, previews e exports ficam em `.local/datasets`; nenhum frame foi adicionado ao Git.

Sem processo de captura mGBA ativo ou PNG real de sessão disponível, a integração de captura real permanece BLOCKED. O uso de PNG importado localmente está implementado, mas nenhuma imagem de jogo foi importada ou anotada nesta fase. Sem `cv2`, não foi possível comparar o baseline OpenCV requerido; o microbenchmark abaixo mede somente o pipeline próprio sobre fixture sintética.

## Implementação

- `FrameObservation` v1: ID/index, SHA-256, shape, RGB8, source, `simulated`, transforms, ROIs e versão do pipeline.
- Encoder RGB8 PNG stdlib e decoder com limite de 16 megapixels; crop e zoom nearest-neighbor inteiro, máscaras, diferenças, ROI/detection overlays e confidence no manifesto de preview.
- Hash perceptual dHash64; SHA-256 para duplicata exata. Threshold Hamming configurável e registrado; near match é apenas candidato, a origem não é removida.
- `DatasetRegistry` em raiz privada: blobs raw RGB e PNG lossless por hash, dataset card, lineage, label history manual/visual/oracle, confidence, geometry, reviewer e estado `unknown`. Oracle label exige `ClosedEpisode` e referência de capture.
- Split determinístico por grupos opacos session/checkpoint/variant; conexão que une grupos de splits diferentes é rejeitada. `verify` confere SHA, PNG/RGB, dHash e splits.
- Export local COCO com bbox/polígono e YOLO bbox. Export rejeita caminho fora do dataset, diretório existente e polígonos YOLO para evitar perda silenciosa.
- CLI: `dataset create`, `import-png`, `preview`, `annotate`, `audit`, `verify`, `export`; documentação de uso em `docs/datasets/README.md`.

## Aceite

| Critério | Status | Evidência |
|---|---|---|
| VIS-01 Observation RGB8 rastreável | PASS | hash/shape/source/transforms/ROI e round-trip PNG nos testes |
| VIS-02 debugger visual | PASS (fixture sintética) | native/zoom nearest/overlay/mask/difference, confidence e classe default unknown |
| VIS-03 dataset registry/labels/lineage | PASS (API) | manifesto privado, histórico de labels, IDs/evidence; oracle capability-gated |
| VIS-04 dedup e split sem leakage de grupos | PASS | SHA/dHash threshold, candidato não destrutivo, grupo conflitante rejeitado |
| VIS-05 COCO/YOLO local | PASS (fixture sintética) | bbox/polygon COCO, YOLO bbox, path privado e recusa de overwrite/perda polygon |
| VIS-06 captura real com preview/split | BLOCKED | nenhum mGBA em execução nem arquivo de captura real selecionado/importado; 0 observações reais nesta fase |
| VIS-07 OpenCV baseline antes de treino | BLOCKED | `cv2` ausente; nenhuma instalação feita e nenhum treinamento realizado |

## Execução e evidências

Ambiente: Windows PowerShell, Python 3.12.3. Todos os testes de imagem/dataset criam buffers 2×2 e PNGs sintéticos em diretórios temporários; a suíte não lê dados do jogo.

| Comando | Exit code | Duração/resultado |
|---|---:|---|
| `python -m unittest tests.test_pg09_vision_datasets -v` | 0 | 14 testes passaram em 0,405 s |
| `pwsh -NoProfile -File scripts/pg.ps1 test` | 0 | 112 passaram, 1 skip; 4,964 s na suíte; log completo em `.local/runs/run-pg09-validation-60c2b2cb2f75/test-output.log` e metadata em `validation-run.json` (5,534 s wall time) |
| `ruff check --output-format concise python/pokegenesis/vision.py python/pokegenesis/datasets.py python/pokegenesis/png.py tests/test_pg09_vision_datasets.py scripts/pg.py` | 0 | `All checks passed!` |
| `python -m py_compile python/pokegenesis/vision.py python/pokegenesis/datasets.py python/pokegenesis/png.py tests/test_pg09_vision_datasets.py scripts/pg.py` | 0 | compilação sintática local |
| Parse PowerShell dos schemas FrameObservation/label/manifest | 0 | JSON válido; `jsonschema` indisponível, então não houve validação externa Draft 2020-12 |
| `python scripts/pg.py dataset --help` e `... dataset create --help` | 0 | parser CLI e opções exibidos |
| `python -c "import sys,json; sys.path.insert(0,'python'); from pokegenesis.vision import benchmark_synthetic_pipeline; p=bytes((i*17+3)%256 for i in range(240*160*3)); print(json.dumps(benchmark_synthetic_pipeline(240,160,p,iterations=25),sort_keys=True))"` | 0 | 19,3146 ms; 1294,36 frames/s; `simulated=true`, operações SHA-256/dHash64/PNG encode |
| `git diff --check` | 0 | sem erros de whitespace; Git emitiu avisos normais LF/CRLF |

O primeiro teste do debugger comparou `bytes` diretamente com tupla; a asserção foi corrigida e a suíte focada passou. Ruff sinalizou ordenação de imports e tipo de exceção, corrigidos. A primeira execução `python -c "import json; from pokegenesis.vision import benchmark_synthetic_pipeline; ..."` terminou `ModuleNotFoundError` porque o comando omitiu `python/` do path; repetido com `sys.path.insert(0, 'python')`, produziu o número sintético acima. Nenhuma imagem/dataset foi criada no diretório de produção durante os testes; não houve resultado perdido de jogo nem treino.

## Cobertura e limites

Contagem de conhecimento anterior e posterior: `reference_atlas` 7 source-only, `observed` 0, `agent_knowledge` 0 e `oracle_eval` 0; todos os denominadores permanecem unknown. Test fixtures e o microbenchmark não incrementam cobertura. Nenhum dataset real, screenshot, modelo ou métrica de jogo foi criado.

Os valores de throughput são apenas deste computador e fixture gerada; não são comparação com OpenCV, medição de mGBA, throughput de captura, nem benchmark de detector. O debugger gera overlays geométricos e registra confidence fornecida; não executa OCR/detector nem infere classe. Preview/export são derivados e locais; o raw RGB fica preservado.

## Próximo gate e desbloqueio

- Para VIS-06: iniciar sessão/captura local mGBA autorizada em PG-03/05, guardar PNG em local privado, importar com IDs opaque de session/variant, gerar preview, label e split; verificar hash e não versionar a imagem.
- Para VIS-07: adicionar OpenCV Python em ambiente local/lockfile aprovado, registrar versão/licença, então comparar os mesmos bytes RGB8/operations/time e registrar protocolo/resultado; isso deve anteceder qualquer treinamento.
- Próxima fase dependente: PG-10 (OCR/menus) usa pipeline visual sintético disponível; nenhuma inferência real deve ser alegada enquanto não houver uma captura privada utilizável.
