# PG-10 — OCR, telas e revisão

O módulo [ocr.py](../../python/pokegenesis/ocr.py) usa o Tesseract CLI instalado localmente. Uma imagem precisa ser selecionada explicitamente; a CLI não vasculha a raiz em busca de screenshots.

```powershell
python scripts/pg.py vision ocr-png "C:\caminho\captura.png" --language por --frame-id frame-private-001 --frame-index 1
python scripts/pg.py vision ocr-png "C:\caminho\captura.png" --language eng --psm 6 --upscale 3 --simulated
python scripts/pg.py vision evaluate references.json predictions.json --annotations-source human --split-name test
python scripts/pg.py vision review-import .local/runs/review-queue.json .local/runs/pg10-human-reviews.json
```

O primeiro comando processa o arquivo selecionado localmente; o texto reconhecido é emitido no terminal. Imagens e saídas devem ser mantidas em `.local/` ou outro diretório privado. `--simulated` identifica uma fixture; ele não identifica nem valida o jogo.

Idiomas são escolhas explícitas, nunca inferidas pelo conteúdo. Consulte `tesseract --list-langs` no mesmo ambiente. Confiança e bbox vêm de linhas palavra-a-palavra TSV; `character_confidences` permanece `null`. `language_detection` permanece `not_detected`. Upscale é nearest-neighbor inteiro e as caixas são convertidas de volta à coordenada original.

Classificação exige um `ScreenTemplate` rotulado por humano/visual, revisado e com threshold validado em dados de calibração separados. Não há catálogo de produção fornecido. Sem perfil válido, score acima do threshold ou com empate, a saída é `unknown`. O valor de similaridade MAE é um score heurístico, não uma probabilidade.

`vision_events` cria envelopes compatíveis com PG-04. Um texto só gera `dialogue_observed` se a classe estiver como diálogo e a confiança média das palavras passar o threshold declarado. Texto vazio/incerto gera `text_uncertain`. Movimento do cursor exige dois registros observados, com origem manual/visual e referências; OCR de opções não basta.

`evaluate` aceita somente rótulos `human` ou `synthetic_fixture` e splits `validation`/`test`, rejeitando interseção explícita com IDs de templates de treino/calibração fornecidos à API. `export_review_queue` grava somente abaixo da raiz privada solicitada. A página Visão importa a fila, pode anexar um PNG local por item para inspeção, e exporta as correções revisadas. `vision review-import` acrescenta correções com `origin=human_intervention` em JSONL ao lado da fila; correções não modificam OCR original nem se tornam conhecimento automaticamente.

Para reproduzir o OCR sintético desta fase, veja o script/log e os artefatos privados listados em [PG-10 report](../reports/PG-10-report.md). Os cards e benchmark público desta implementação estão em [dataset card](../datasets/PG-10-dataset-card.md), [engine card](PG-10-engine-card.md), [benchmark](PG-10-benchmark.md) e [matriz de confusão](PG-10-confusion-matrix.md).
