# Relatório PG-09 — Pipeline visual e dataset studio

- **Status:** PASS para os critérios da fase; nenhum detector/treino ou cobertura de gameplay foi validado.
- **SPEC:** [SPEC-0009](../specifications/SPEC-0009-pipeline-visual-datasets.md)
- **ADR:** [ADR-0008](../adr/ADR-0008-pipeline-visual-local.md)
- **Data da retomada:** 2026-12-12.
- **Dependências de runtime:** PG-02, PG-04, PG-06 PASS. PG-08 permanece PARTIAL; nenhum oracle nem atlas foi consultado.
- **Run anterior preservado:** `run-pg09-validation-60c2b2cb2f75`, com 112 testes/1 skip e VIS-06/07 bloqueados no diagnóstico inicial.
- **Run real desta retomada:** `run-pg09-real-20261212`; manifest e comparação OpenCV privados em `.local/runs/run-pg09-real-20261212/`.

## O que foi concluído

A retomada usou duas capturas já existentes da execução real PG-18 em mGBA 0.10.5. O manifesto de origem identifica o run/session `run-pg18-vision-observation-20261212`, modo `VISION_ONLY`, variante/revisão da ROM como desconhecida, tela de título e input sem delivery independentemente verificado. Não foi aberta nem modificada ROM/save original nesta fase; foi conferido que `firered.gba` na raiz ainda tem o SHA-256 conhecido do arquivo fonte registrado previamente. Capturas e imagens derivadas permaneceram em `.local`.

O dataset privado `firered-visual-20261212` foi criado sem alterar datasets anteriores. Foram importados dois PNGs 240×160 RGB8 com `simulated=false`, origem `imported_image`, IDs opacos de sessão/variante e sem labels. Os SHA-256 dos PNGs importados conferem com o manifesto PG-18; hashes dos buffers RGB registrados também conferem com os manifests de importação. Para cada imagem foi gerado preview nativo e zoom nearest. `dataset verify` e `dataset audit` retornaram PASS. Os dois frames foram alocados em `train`, com grupos sessão e variante compartilhados; são observações correlacionadas e não constituem treino elegível ou avaliação independente.

OpenCV headless `5.1.0.95` e NumPy `2.5.5` foram fixados em `requirements-pg09.lock` e instalados somente no `.venv`. Os metadados instalados indicam Apache 2.0 para o pacote OpenCV. Foi adicionado o script reprodutível [pg09_opencv_compare.py](../../scripts/pg09_opencv_compare.py). Em duas capturas reais, OpenCV e PG-09 tiveram paridade exata em decodificação RGB8, zoom nearest 3× e crop interior. Os tempos medianos medidos em 50 iterações por operação/frame estão no JSON privado; para estes inputs, medianas foram 33,36–33,55 ms no decoder Python e 0,283–0,296 ms em decode OpenCV+BGR→RGB; 83,96–84,60 ms no zoom Python e 0,252–0,253 ms em OpenCV nearest. São medições locais em dois PNGs pequenos, não generalizam throughput e não medem detector.

Nenhuma classe de jogo foi atribuída: dataset possui zero labels, porque não houve revisão humana explícita. A captura é evidência de tela de título; não prova que Return foi entregue nem que houve transição ao gameplay. Sem labels, conjunto independente e ground truth, não há métrica de OCR/detector, treino, acurácia ou cobertura de mapa/mecânica.

## Critérios de aceite

| Critério | Status | Evidência |
|---|---|---|
| VIS-01 Observation RGB8 rastreável | PASS | 14 testes focados; verificações reais de hashes, dimensões e source/provenance |
| VIS-02 debugger visual | PASS | previews locais native/zoom nearest para ambas as capturas; detecções vazias, sem inferência inventada |
| VIS-03 registry, lineage e labels tipados | PASS | dataset card/manifest local v1, provenance, histórico vazio de labels não revisadas |
| VIS-04 dedup e split sem leakage de grupos | PASS | auditoria PASS; sessão/variante comuns atribuídos a train; nenhuma amostra cruzada entre splits |
| VIS-05 exports COCO/YOLO locais | PASS (contrato) | testes sintéticos existentes cobrem formato, path local, overwrite e perda de polígono; export real sem labels não foi necessário |
| VIS-06 captura real com provenance/preview/split | PASS | 2 PNGs reais, hashes conferidos, previews locais, `verify` e `audit` PASS |
| VIS-07 comparação OpenCV antes de treino | PASS | pin headless local; duas entradas reais com igualdade exata RGB/crop/nearest e tempos registrados |

## Execução, ambiente e evidências

Ambiente: Windows PowerShell, Python 3.12.3, NumPy 2.5.5, OpenCV 5.1.0 (distribuição `opencv-python-headless==5.1.0.95`), Ruff local disponível. Detalhes dos comandos, hashes, versões, resultados e durações estão no manifesto privado `.local/runs/run-pg09-real-20261212/validation-manifest.json`; comparação detalhada em `opencv-comparison.json`. Dataset card, manifesto, blobs e previews ficam sob `.local/datasets/firered-visual-20261212/`. Nenhum deles entra no Git.

| Comando/validação | Exit code | Resultado/duração |
|---|---:|---|
| `python scripts/pg.py dataset create firered-visual-20261212 --license-status unknown` | 0 | dataset privado v1 criado |
| Dois comandos `dataset import-png` com IDs da sessão/variante | 0 | 2 PNGs registrados; cada um 240×160 RGB8, `simulated=false` |
| Dois comandos `dataset preview` | 0 | native/zoom/overlay privados gerados |
| `dataset audit`, `verify`, `inspect` | 0 | split PASS, integridade PASS, 2 frames; execução agrupada ~2,1 s |
| `.venv\Scripts\python.exe -m pip install --dry-run -r requirements-pg09.lock` | 0 | compatibilidade Win amd64 confirmada; NumPy já satisfaz requisito; 3,2 s |
| `.venv\Scripts\python.exe -m pip install -r requirements-pg09.lock` | 0 | somente `.venv`, pacote headless 47,8 MB, ~2,4 s; NumPy permaneceu 2.5.5 |
| `.venv\Scripts\python.exe scripts\pg09_opencv_compare.py ... --iterations 50` | 0 | igualdade exata; ~13,83 s total; relatório JSON privado |
| `python -m unittest tests.test_pg09_vision_datasets -v` | 0 | 14/14 passaram em 0,235 s de suíte (0,394 s wall) |
| `pwsh -NoProfile -File scripts/pg.ps1 test` | 0 | 184 passaram, 2 ignorados; suíte 6,419 s (7,618 s wall) |
| `ruff check --output-format concise ... scripts/pg09_opencv_compare.py` | 0 | `All checks passed!` |
| `python -m py_compile ... scripts/pg09_opencv_compare.py` | 0 | compilação sintática PASS |
| `.venv\Scripts\python.exe -m pip check` | 0 | `No broken requirements found` |
| `git diff --check` | 0 | sem erros; avisos normais LF/CRLF |

Falhas preservadas: o primeiro harness apontou Ruff para um caminho inexistente dentro de `.venv`; corrigido para o executável disponível no PATH. Ruff então identificou quatro problemas no script de comparação (import, `noqa` e símbolo não usado), corrigidos antes da execução final. Uma execução Ruff subsequente identificou ordem de imports, corrigida automaticamente; a verificação final passou. Nenhuma dessas falhas alterou capturas ou arquivos do jogo.

## Limitações e próximo gate

PG-09 agora fecha os requisitos de infraestrutura visual/dataset. As duas imagens são da mesma sessão e variante; ambos os frames caíram no split `train`, e `validation`/`test` ficaram vazios. Não usar estes dois frames para alegar capacidade de generalização, treino ou benchmark de visão. Não existe annotation humana nem detector. O resultado de paridade OpenCV só se aplica aos dois PNGs e às operações descritas.

PG-10 pode prosseguir como fase dependente, começando por documentação de escopo e avaliação fail-closed. Para reconhecer texto/telas reais, será necessário coletar e revisar exemplos de cada estado e rótulos independentes. A captura de título não deve ser usada como truth de gameplay nem como evidência de OCR sem teste.
