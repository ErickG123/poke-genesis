# Pacote Python

O pacote implementa interfaces locais para emulação, visão, OCR, percepção espacial, batalha, atlas observado, ambientes, registry de treino, demonstrações, multiverso, memória científica e hipóteses causais. Consulte os respectivos módulos e `docs/STATUS.md` para saber quais contratos têm evidência real, sintética ou permanecem bloqueados. O diagnóstico/bootstrap PG-00 usa somente Python stdlib em `scripts/pg.py`.

PG-20 (`scientist.py`) implementa state machine, seleção determinística de perguntas com heurísticas explícitas, budget finito e journal JSONL hash-linked com retomada. É um orquestrador documental, sem controlador mGBA, modelo de política ou treinamento; execução real é bloqueada enquanto não houver executor PG-17 isolado. Veja `docs/scientist/PG-20-run-card.md`.
