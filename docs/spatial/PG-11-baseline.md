# Baselines espaciais PG-11

## Tile grid

`estimate_tile_grid` busca repetição SHA exata de patches RGB8 por tamanho/fase configurados. `repeat_score` não é probabilidade nem valida que a imagem seja terreno. Pode ser ambíguo entre tile e sub-tile; score baixo/empate resulta em `unknown`. A saída `candidate` sempre exige contexto visual e validação em cenas independentes antes de qualquer representação de mapa.

## Câmera e avatar

`estimate_camera_shift` minimiza MAE de RGB sobre traduções inteiras dentro de limites configurados. Identidade/planos uniformes, erro acima do threshold ou baixo margin retornam `unknown`. Mesmo um translation candidate não prova que a câmera se moveu: um objeto pode ter se movido ou uma animação pode mudar os pixels. `associate_tracks` exige mesma assinatura visual, correspondência mútua e margem sem concorrente. O delta corrigido pelo scroll é um candidato relativo, não trilha validada.

Somente contexto reconhecido como overworld por template calibrado passa `spatial_context_allowed`. Como PG-10 não possui template real, nenhum frame FireRed passa atualmente nesse gate.

## Ocupação e semântica

`OccupancyGrid` registra contagens/confidence de aparência por célula. Não declara colisão, walkability, NPC ou objeto. `add_obstacle_hypothesis` guarda ID do experimento e refs; status fica `hypothesis_not_confirmed`. Misturar evidência sintética e real na mesma célula é rejeitado.

## Avaliação e uso

`evaluate_spatial` mede acurácia de IDs de track, erro Euclidiano médio em pixels, taxa unknown e coverage apenas se denominador de cells for fornecido. Anotações e split são inputs do caller; função não comprova independência. A CLI aceita PNGs selecionados explicitamente:

```powershell
python scripts/pg.py spatial estimate-grid "C:\capturas\f1.png" "C:\capturas\f2.png" --candidates 8 16 --minimum-margin 0.01
python scripts/pg.py spatial estimate-camera "C:\capturas\f1.png" "C:\capturas\f2.png" --max-dx 16 --max-dy 12
python scripts/pg.py spatial evaluate refs.json predictions.json --annotations-source human --split-name test --training-frame-ids train-frame-ids.json
```

Fixtures sintéticas apenas demonstram a API e não mensuram FireRed.
