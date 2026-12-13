# Relatório PG-11 — Percepção espacial de mapa e objetos

- **SPEC:** [SPEC-0011](../specifications/SPEC-0011-percepcao-espacial.md)
- **ADR:** [ADR-0010](../adr/ADR-0010-espacial-unknown.md)
- **Status:** PARTIAL. Baselines geométricos, mapa visual de semântica unknown, eventos, avaliação e CLI local foram implementados; aceite em área FireRed real permanece BLOCKED.
- **Data:** 2026-12-12.
- **Base da implementação:** `54ba5fb` PG-10. **Base da revisão documental:** `154b0bb` PG-10, branch `main` sincronizada e limpa no início da revisão.
- **Run:** `run-pg11-validation-20261212`, execução sintética privada, ROM/save não acessados ou alterados.

## Dependências e diagnóstico

PG-09 PASS fornece RGB8/crop/nearest/overlays, com evidência privada de duas capturas da tela de título. PG-10 PARTIAL tem `ScreenClassification`, mas não possui template FireRed calibrado; `spatial_context_allowed` continua fail-closed sem classe overworld validada. Nenhum frame consecutivo de área jogável ou anotação humana foi fornecido/selecionado para PG-11. `cv2` segue ausente conforme diagnóstico PG-09. Implementação usou Python stdlib sem downloads, dependências novas, atlas ou oráculo. Nenhuma verdade de referência foi consultada.

## Implementação

- `python/pokegenesis/spatial.py`: estimativa de tile-size/fase via repetição de patch RGB SHA; score e margem explicitados; ambiguidades/ausência de padrões retornam unknown.
- Busca limitada de translação RGB inteira entre PNGs, registrada como `CameraShift`, nunca como movimento do avatar.
- Aparência de deteção por hash/bbox, matching mútuo por distância/appearance, rejeição de competidores, delta de tela e delta corrigido por camera separados.
- `OccupancyGrid` guarda assinaturas visuais, contagens, confidence acumulada, refs de frame e proveniência simulated. Células não recebem semântica; hipótese de obstáculo guarda experimento/evidence e nunca muda para confirmed. Mistura de synthetic/real bloqueada.
- `evaluate_spatial`: track accuracy, MAE de posição em pixels, unknown e coverage com denominador explicitamente declarado; split validation/test e interseção de training IDs são verificados.
- Eventos EventEnvelope com `VISION_ONLY`; overlays usam o debugger visual PG-09; CLI explícita `spatial estimate-grid`, `estimate-camera`, `evaluate`; schema de observação e card/relatório de tiles.

## Evidência sintética

O run criou PNGs sintéticos 32×32 e 16×12, não provenientes do jogo. Um repetidor 8×8 em grade 32×32 com candidato especial retornou size 8 somente ao restringir a busca aos candidatos `8,16` e margin 0.01. Na configuração default (margin 0.05), retornou unknown (`ambiguous_grid_alignment`) — essa saída foi preservada, mostrando sensibilidade. A translação artificial alinhada retornou dx=2, dy=-1, MAE=0, margin≈0.092. Cena uniforme permaneceu unknown. São resultados de teste de software, não métricas de FireRed.

Artefatos/logs e run card ficam em `.local/runs/run-pg11-validation-20261212/`. Comandos, versões, exit codes e tempos estão em `validation-run.json`.

## Aceite e validações

| Critério | Status |
|---|---|
| GRID-01 — grid candidate/unknown/ambiguity | PASS em fixtures sintéticas; dimensões reais ausentes |
| CAM-01 — câmera separada de avatar | PASS de contrato/smoke sintético; scroll real indisponível |
| TRK-01 — tracking e ambiguidade | PASS de contratos sintéticos; nenhum NPC/character real |
| OCC-01 — occupancy visual probabilístico sem walkability | PASS em fixture; zero mapa de jogo |
| SEM-01 — colisão separada como hipótese | PASS: só hypothesis, ligada a experimento e refs; sem confirmação em jogo |
| EVA-01 — erro/track/coverage holdout | PASS avaliador sintético, ids de treino e split protegidos quando fornecidos; métricas reais indisponíveis |
| EVD-01 — provenance/eventos | PASS de EventEnvelope e modos em testes |
| GAME-01 — tracking em área inicial FireRed e erro real | BLOCKED: nenhum frame real, anotação humana, scroll, warp ou input bloqueado validado |

Validações finais da implementação (run original): suíte Python completa, 127 testes (1 skip); 8 testes PG-11; Ruff focado e `py_compile`; CLI grid/camera e parse do schema; `git diff --check` passaram. Revisão em 2026-12-12, após evolução das fases posteriores: `python -m pytest tests/test_pg11_spatial.py -q` passou com 8 testes; `python -m pytest -q` falhou na coleta do teste legado `tests/test_pg.py` porque o comando não define `PYTHONPATH=scripts`; repetido pelo procedimento do repositório, `$env:PYTHONPATH='scripts'; .venv\Scripts\python.exe -m unittest discover -s tests`, passou com 190 testes, 1 skip, exit 0. Ruff focado passou; `compileall` focado e `git diff --check` passaram. Versões, durações, exit codes e logs da revalidação estão no run privado `run-pg11-revalidation-20261212/validation-run.json`; as tentativas com ambiente incorreto estão preservadas em `development-attempts.md`. Nenhum treinamento ocorreu.

Durante desenvolvimento, a fixture periódica empatou candidatos subtiles, corretamente gerando unknown; o teste positivo foi limitado a faixa de tamanho explicitamente fornecida e continua reportando candidate. Nenhuma hipótese foi ajustada a partir de dado real.

## Cobertura, risco e retomada

Antes/depois: `reference_atlas=7` (source-only), `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0`; cobertura de tiles FireRed = 0, denominador unknown. Frames sintéticos não foram adicionados à cobertura.

Limitações: repetição de patches confunde subtiles/tile e depende de paleta/contexto; tradução de pixels confunde câmera, objeto móvel, shake, fade e animação; hash appearance quebra com frames animados/oclusão; não existe detector de objetos/NPC ou semântica; occupancy denominator vem de caller; avaliação só é tão independente quanto as labels/splits informados.

Retomada real exige capturar frames consecutivos privados com IDs/run/frame em área inicial/interior/scroll/fade e movimentos de controle, obter bbox/centers/cell labels humanos separados, fixar split por sessão/checkpoint e validar câmera x avatar contra vídeo/captura manual. Testar colisão com tentativa bloqueada e controle de caminho livre; guardar como hipótese até repetição/controles. Rever tile tamanho/alinhamento em múltiplos contextos e publicar métricas/unknowns. Não usar mapa de atlas na sessão VISION_ONLY.

## Retomada real em frames de tela de título — 2026-12-13

Como diagnóstico do caminho existente, foram selecionados explicitamente os dois frames privados PG-09 `pg18-title-capture-0` e `pg18-title-capture-1` (mesma sessão/variant, split `train`; ambos tela de título). Não houve busca automática de outros arquivos, acesso a ROM/save/memória, nem consulta a atlas/oráculo. O run `run-pg11-real-title-diagnostic-20261213` (`simulated=false`, `VISION_ONLY`) executou a CLI real em Python 3.12.3; comandos, stdout, hashes e limites estão no [run card](../spatial/PG-11-title-frame-diagnostic-run.md) e outputs completos privados em `.local/runs/run-pg11-real-title-diagnostic-20261213/`.

`spatial estimate-grid` com candidatos 8/16/32 saiu 0 em 1,127 s e retornou `unknown/ambiguous_grid_alignment`, sem tile-size ou offset. `spatial estimate-camera` saiu 0 em 12,671 s e retornou somente candidato de tradução `dx=0, dy=0`, MAE 0,0166724 e margem 0,0490376, com razão `image_translation_candidate_not_avatar_motion`. Os frames quase iguais não permitem identificar câmera, animação ou avatar; não há conteúdo espacial de área jogável. O resultado confirma comportamento fail-closed para grade ambígua e que tradução zero não vira movimento sem evidência, mas não mede precisão.

O dataset privado continua sem rótulos espaciais; capturas title não foram adicionadas como mapa nem entidades. `observed=0/unknown`, zero frames de gameplay e zero bboxes/tracks independentes. GAME-01 segue BLOCKED. Para desbloquear: executar uma sessão em área inicial jogável, obter sequências reais com movimento/scroll e labels independentes de posição/objeto, avaliar cenário agrupado por sessão e exercitar colisões com controls sem afirmar semântica por aparência.

Validação desta retomada: as duas chamadas reais acima saíram com exit 0 e tempos registrados; `python -m unittest tests.test_pg11_spatial -v` passou 8/8 (0,015 s). A suíte geral `python scripts/pg.py test` passou 336 testes com 2 skips (17,662 s) durante a mesma sessão de trabalho, sem alteração de código entre aquela execução e esta retomada. Manifesto/stdout privados foram parseados e hashes conferidos; catálogo de documentos e `git diff --check` foram validados após sincronização. Nenhum módulo de produção mudou; não foi necessário rebuild ou lint de código.
