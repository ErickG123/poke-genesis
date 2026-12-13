# SPEC-0011 — Percepção espacial de mapa e objetos

- **Fase:** PG-11
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-10 `154b0bb`; `main` sincronizada e limpa antes desta atualização documental.
- **Dependências:** PG-09 PASS (pipeline validado em duas capturas privadas de tela de título) e PG-10 PARTIAL (OCR ruidoso; transição de menu não verificada). APIs RGB8 e screen-state existem; dataset de jogo/template OCR real e anotações espaciais independentes não existem. Escopo aceito nesta execução é infraestrutura geométrica e contratos sintéticos; gates de FireRed permanecem fechados.

## Diagnóstico anterior à implementação

- Python 3.12.3; pipeline PG-09 fornece `RGBFrame`, ROI/crop/nearest, hashes e overlays; PG-10 `ScreenClassification` fail-closed reconhece classe somente quando há template calibrado. Não há screenshot real, anotação de objeto, lista de tiles, jogo ativo ou captura em `.local` selecionada. ROM/save não serão lidos/copied/alterados nesta fase.
- Ambiente não tem OpenCV Python (`cv2`), confirmado no PG-09; sem necessidade de instalar lib para baseline CPU/Python stdlib. A saída Tesseract sintética de PG-10 não tem conteúdo espacial FireRed.
- Sem frames consecutivos observados não é possível estimar tamanho/alinhamento do tile map FireRed, scroll, avatar, warps, colisões, interiores/iluminação ou distribuição de erro. Não consultar atlas/oráculo; VISION_ONLY.
- Inspecionados PG-11 prompt, gates, SPEC/relatório PG-10, SPEC/relatório PG-09, contratos RGB8/EventEnvelope e APIs locais antes da implementação. Workspace estava limpo.

## Escopo e plano

1. Implementar estimador de tile-grid somente como hipótese: comparar repetição RGB em candidatos de tamanho/alinhamento observados em contexto local; devolver desconhecido se score insuficiente ou empate; nunca escolher um tile-size por conhecimento de FireRed.
2. Implementar alinhamento temporal de pixels para scroll de câmera com tradução inteira limitada, score de erro e ambiguidade; não chamar o delta de deslocamento do avatar.
3. Separar deteções espaciais (appearance hash/box, origem, frame refs e confidence) de semântica: entidades e terreno começam unknown; bloqueio/colisão só em hipótese/experimento com evidência, não truth.
4. Implementar tracking temporal de bbox por IoU/distância com atribuição apenas sob limite inequívoco; relatar deslocamento aparente ajustado pelo scroll apenas quando ambas estimativas válidas. Occlusão/warp/animação não recebem IDs factuais.
5. Implementar occupancy grid probabilístico por assinatura visual sem classe semântica, histórico de observações com confidence/frames, export privado local e overlay/relatório de erro.
6. Implementar métricas reproduzíveis com anotações humanas separadas: erro de posição, track accuracy, classes unknown e coverage; exigir split validation/test e proteger holdout contra IDs de treino fornecidos.
7. Testar somente fixtures sintéticas próprias para offset/grid, pixel translation, ambiguity, tracks e confirmação de colisão; identificar como synthetic. Nenhuma métrica de jogo ou treino.
8. Atualizar schema, ADR, índice SPEC/status/cobertura, relatório; validar suite/lint/build e artefatos privados com comando/versão/exit/duração.

## Critérios

| ID | Critério | Verificação |
|---|---|---|
| GRID-01 | Tamanho e fase de grid explícitos e unknown sob evidência insuficiente | fixtures com bloco repetido/aleatório, desempate e limiar |
| CAM-01 | Scroll candidato separado de deslocamento do avatar e score/ambiguidade explícitos | duas imagens sintéticas com translação e plano uniforme ambíguo |
| TRK-01 | Associação temporal não ambígua por evidência bbox/appearance; unknown em oclusão | testes sintéticos com matching/limiar e múltiplos candidatos |
| OCC-01 | Grid local guarda probability/count e IDs de appearance, sem impor walkability | teste de update e serialização |
| SEM-01 | Obstáculo/colisão fica hipótese até experimento causal/observação anotada | tipo separado e lifecycle unknown→hypothesis; não fornece confirmed por mera aparência |
| EVA-01 | Posição/track accuracy/coverage só contra label holdout indicado | teste de split/loss e métricas sintéticas |
| EVD-01 | Eventos/dataset têm IDs, frame refs, source/confidence e VISION_ONLY | EventEnvelope/schema/teste |
| GAME-01 | Tracking demonstrado na área inicial com erro/tiles/scroll em cenas FireRed reais variadas | BLOCKED: sem frame real/anotação humana; exigir mGBA session/capturas e labels independentes |

## Riscos e rollback

Frames RGB precisam ficar privados. MAE/patch hash varia com câmera, animação, paleta, fades e sprites sobrepostos; toda associação é hipótese. Tile grid automático pode confundir borda de sprite/UI com blocos de terreno. Rollback somente remove módulos/documentos PG-11 versionados; `.local`, imagens e ROM ficam intactos.

## Histórico

- 2026-12-12: dependências parciais e ausência de frames reais anotados registrados antes de implementar; baseline stdlib local selecionado sem instalar OpenCV.
- 2026-12-12: estimador de grid, camera shift, tracking, occupancy unknown, hipóteses, eventos, avaliador, schema e CLI implementados. Smoke é sintético; as ambiguidades permaneceram unknown e foram preservadas.
- 2026-12-12: revisão de status alinhou as dependências a PG-09 PASS e PG-10 PARTIAL; suíte validada novamente com `PYTHONPATH=scripts`.
- 2026-12-13: dois frames reais privados PG-09, ambos tela de título e split train da mesma sessão, foram usados apenas para diagnóstico da CLI. Grid retornou `unknown/ambiguous_grid_alignment`; translation `dx=0,dy=0` permaneceu candidato de imagem, não movimento. Sem labels/gameplay/holdout; GAME-01 permanece BLOCKED. Run card `../spatial/PG-11-title-frame-diagnostic-run.md`.

## Aceite observado

| ID | Status | Evidência |
|---|---|---|
| GRID-01 | PASS (synthetic fixture) | repeated RGB patches testam candidate size/fase restritos e cena ambígua retorna unknown; default margin 0.05 recusou padrão periódico. |
| CAM-01 | PASS (synthetic fixture) | translation 2,-1 separada do avatar; MAE 0; imagem uniforme retorna unknown. |
| TRK-01 | PASS (synthetic fixture) | matching mútuo, corrected delta e competidores retornam unknown. |
| OCC-01 | PASS (synthetic fixture) | occupancy conta appearance, preserva provenance e rejeita mistura simulated/real. |
| SEM-01 | PASS (contrato) | hypothesis exige experimento/refs e permanece não confirmada/semantic unknown. |
| EVA-01 | PASS (synthetic evaluator) | erro px/track accuracy/unknown/coverage; split e frame overlap validados. |
| EVD-01 | PASS (contract) | EventEnvelope VISION_ONLY e overlay PG-09 exercitados em fixture. |
| GAME-01 | BLOCKED | sem observação FireRed consecutiva/anotação humana; métricas de tracking não medidas no jogo. |
