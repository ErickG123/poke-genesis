# Run card — diagnóstico espacial em frames title PG-11

- **Run ID:** `run-pg11-real-title-diagnostic-20261213`.
- **Data UTC:** 2026-12-13; **Python:** 3.12.3; **modo:** `VISION_ONLY`.
- **Tipo:** execução em PNGs reais privados (`simulated=false`), diagnóstico do baseline, sem benchmark/claim.
- **Entradas:** `pg18-title-capture-0` e `pg18-title-capture-1`, dataset privado `firered-visual-20261212`, mesmo `session_id`/variant e split `train`; ambos são screenshots da tela de título.
- **Integridade:** hashes PNG registrados no manifesto privado. Manifest SHA-256 `7e62ef25cfa7039de0433124db23e03bcbb8ab39491d01f9c8dfdf10165d6b78`; saída grid `b917120ad883ca1b7134f6119df2940d72f9aee906da2b4a39e867ee6ce4ba31`; saída camera `d8b8372adac29bf33d7db00a7de01ad41dc58aae201d608f8d3224643b7b374b`.
- **Localização:** manifesto e stdout completos, com paths privados, em `.local/runs/run-pg11-real-title-diagnostic-20261213/`; diretório é privado e ignorado pelo Git.

## Comandos e observações

| Comando | Exit | Duração | Resultado observado |
|---|---:|---:|---|
| `python scripts/pg.py spatial estimate-grid <frame0> <frame1> --candidates 8 16 32` | 0 | 1.127 s | `status=unknown`, `reason=ambiguous_grid_alignment`, `tile_size/offset=null`; score 0.5891667, runner-up 0.5887931. |
| `python scripts/pg.py spatial estimate-camera <frame0> <frame1>` | 0 | 12.671 s | `dx=0, dy=0`, MAE 0.0166724, margin 0.0490376, `status=candidate`; razão explícita `image_translation_candidate_not_avatar_motion`. |

A estimativa de grid não selecionou tile/alinhamento, conforme o contrato fail-closed. O candidato de translação zero é compatível com imagens quase iguais e não demonstra scroll/câmera nem movimento do avatar; animação temporal também não foi isolada. A execução exercitou parsing/CLI de duas imagens reais, mas não valida a representação espacial em jogo.

## Limites científicos

Não há área jogável, movimento de controle, câmera em scroll, transição/warp, interior, personagem rastreado, objeto anotado, bbox/track humano, ground truth espacial ou holdout independente. Nenhuma colisão, walkability, tile semântico, NPC ou interação foi afirmada. Não foram consultados atlas/oráculo nem lidos ROM/save/memória. `observed=0/unknown`; GAME-01 permanece BLOCKED e PG-11 PARTIAL.
