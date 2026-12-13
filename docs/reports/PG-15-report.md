# Relatório PG-15 — Treinamento RL e registro de modelos

- **SPEC:** [SPEC-0015](../specifications/SPEC-0015-registro-modelos-treinamento.md)
- **ADR:** [ADR-0014](../adr/ADR-0014-registro-treino-fail-closed.md)
- **Status:** **PARTIAL**. Preflight e registry em software local estão implementados; treino real, modelo e avaliação permanecem BLOCKED.
- **Data:** 2026-12-12.
- **Base da implementação:** `3b8fdc7` PG-14. **Base da revalidação:** `fe1d972` PG-14, branch `main` sincronizada.
- **Run:** `run-pg15-validation-final-20261212`; artefatos privados sob `.local/runs/run-pg15-validation-final-20261212/`.

## Diagnóstico

`.venv` tem Python 3.12.3, Gymnasium 1.4.0 e NumPy 2.5.5. PyTorch e Stable-Baselines3 não estão instalados. PG-14 é PARTIAL sem terminal detector, tarefa FireRed, dataset real ou reward de progresso aprovada. Nenhum modelo/checkpoint/dataset foi localizado ou lido, não houve consulta ao oracle e nenhum pacote pesado foi instalado.

## Entregue

- `python/pokegenesis/model_registry.py`: treino preflight fail-closed, métricas agregadas por episódio sem preencher success unknown, registry append-only privado para run/model cards, hash SHA-256 e verificação sem deserializar artefato.
- Preflight exige tarefa visual aprovada com evidência, dataset real/privado/licenciado com split manifest verificado, reward/provenance aprovadas, Env real validado, framework versionado/lockfile, hashes commit/config/dirty tree, hardware, ao menos três seeds distintas, budgets finitos e `VISION_ONLY`.
- Run registry só aceita `PLANNED` e `BLOCKED` nesta versão e recalcula preflight; não aceita marcar treino RUNNING/COMPLETED. Model cards só admitem status untrained/blocked e metrics null. CLI tem `preflight`, `append-run`, `verify-model`; não fornece execução de train/evaluate/resume/stop.
- Registros de modelo aceitam apenas `.safetensors` e `.onnx` sob raiz privada, calculam hash e não carregam bytes. `.pt`/pickle e caminhos fora da raiz são rejeitados.
- Schemas de training run/model card, template e documentação de lineage/metrics. `torch`/`stable_baselines3` continuam ausentes até dados/reward/task serem aprovados.

## Evidência e validação

O run final foi software validation `VISION_ONLY`, sem ROM/save/modelo, sem training ou evaluation. Python 3.12.3/Gymnasium 1.4.0 do `.venv`; 8 testes focados PG-15 e 156 no workspace (1 skip) passaram; Ruff focado, compileall, parse dos schemas, CLI preflight/append e `git diff --check` passaram. Detalhes, comandos, exit codes/durações e logs por comando estão no JSON do run privado.

CLI preflight executada em manifest minimal privado retornou `BLOCKED`, `eligible=false`, `training_started=false`; blockers: task, dataset, reward, Env real, framework, três seeds, budgets, hardware e hashes ausentes. `append-run` gravou apenas um registro BLOCKED em raiz temporária privada dentro do run. Nenhum modelo real foi registrado.

Revalidação em 2026-12-12: 8 testes focados passaram; suíte `.venv` Python 3.12.3 teve 190 testes e 1 skip; Ruff 0.16.0 e `compileall` passaram. Uma segunda chamada do CLI preflight em manifest incompleto retornou `BLOCKED`, `eligible=false`, `training_started=false`, exit code 3, citando nove requisitos ausentes. Manifest sintético, saída e logs estão em `.local/runs/run-pg15-revalidation-20261212/validation-run.json`; nenhum treinamento foi iniciado.

Todos os testes de métricas/registro usam manifest/eventos/artefato bytes artificiais explicitamente sintéticos em diretórios temporários; não são treino, losses, score ou checkpoint real. Um teste positivo do algoritmo de preflight usa estrutura hipotética em memória somente para cobrir o branch elegível; nenhum run foi iniciado a partir dela.

## Critérios

| Critério | Estado |
|---|---|
| MAN-01 | PASS de schema/validador; manifestação real de treino não existe |
| MOD-01 | PASS de registry hash/private append-only sintético; nenhum modelo real registrado |
| SAFE-01 | PASS de fail-closed, IDs/path/formato e checksum sem loader |
| MET-01 | PASS agregador em episode fixtures synthetic; zero métricas de modelo |
| RES-01 | PARTIAL; resume/warm-start não foram implementados ou testados |
| TRAIN-REAL | BLOCKED; Torch/SB3 ausentes e tarefa/dataset/reward não aprovados |

Antes/depois: zero episódios de treino/eval, zero modelos/checkpoints e `agent_knowledge=0/unknown`; cobertura de jogo não mudou. Nenhum número de fixture é reportado como resultado de política.

## Retomada

Validar um checkpoint/tarefa visual FireRed e dados licenciados/privados; aprovar reward protocol; fixar versões/lock de Torch e SB3 em `.venv`; decidir modelo compatível com RGB8/ação discreta; executar orçamento pequeno explicitamente limitado com ≥3 seeds e log por passo; salvar optimizer/RNG/buffer quando biblioteca permitir; testar avaliação independente e resume com hash. Antes disso, treino não tem base científica e permanece bloqueado.

## Revalidação de elegibilidade — 2026-12-13

Após PG-14, o `.venv` local confirmou Gymnasium 1.4.0, mas PyTorch e Stable-Baselines3 continuam ausentes. Os schemas `training-run-manifest` e `model-card` foram parseados como JSON. O CLI `preflight` recebeu manifesto mínimo privado `run-pg15-followup-20261213` e retornou `BLOCKED`, `eligible=false`, `training_started=false`, exit 3 esperado. Blockers observados: modo/campo VISION_ONLY de treino não declarado, reward aprovada, hashes de código/config, orçamento finito, framework travado/verificado, inventário de hardware, dataset real aprovado, ambiente real validado, tarefa visual verificada e três seeds distintas. Não instalei framework de treino, não iniciei treino e não produzi modelo.

No `.venv` Python 3.12.3: `python -m unittest tests.test_pg15_model_registry -v` passou 8/8 (0,029 s); `python scripts/pg.py test` passou 343 testes, 1 skip (10,912 s); Ruff focado e `compileall` passaram. O preflight levou 0,120 s e schemas/dependências 0,098 s. Todos os logs/metadados estão em `.local/runs/run-pg15-followup-20261213/validation.json` e `environment-schema-check.json`. São validações de contratos; não representam treino. PG-15 continua PARTIAL, `TRAIN-REAL` BLOCKED.
