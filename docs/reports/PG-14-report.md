# Relatório PG-14 — Ambientes Gymnasium e agentes baseline

- **SPEC:** [SPEC-0014](../specifications/SPEC-0014-ambientes-gym-baselines.md)
- **ADR:** [ADR-0013](../adr/ADR-0013-gym-env-e-reward-observavel.md)
- **Status:** **PARTIAL**. API/env checker e baseline sintético passaram; tarefa FireRed/reward de progresso e baseline real permanecem BLOCKED.
- **Data:** 2026-12-12.
- **Base da implementação:** `06ebbea` PG-13. **Base da revalidação:** `e77d08f` PG-13, `main` sincronizada.
- **Run final:** `run-pg14-final-validation-20261212`; manifest/logs em `.local/runs/run-pg14-final-validation-20261212/validation-run.json`.
- **Baseline:** `run-pg14-synthetic-random-final-20261212`; ação por ação em `.local/runs/run-pg14-final-validation-20261212/synthetic-random-baseline.json`.

## Diagnóstico e dependências

Python global 3.12.3 não tinha Gymnasium; o repositório não tinha manifest Python. Não há checkpoint de jogo, estado terminal FireRed revisado ou reward validado. PG-02 oferece RGB8/button stepping; PG-06 exige VISION_ONLY allowlist; PG-10 não tem screen templates FireRed. Nenhuma ROM, save, imagem real, atlas ou oráculo foi lido.

Gymnasium 1.4.0 foi instalado localmente em `.venv/`, não global. `requirements-pg14.lock` fixa Gymnasium e dependências resolvidas. `pip check` passou. Referências oficiais consultadas em 2026-12-12: [API Env](https://gymnasium.farama.org/api/env/) define `reset(seed, options)` e retorno `terminated`/`truncated`; [API utilities/env checker](https://gymnasium.farama.org/api/utils/) documenta validação do contrato; [release tag v1.4.0 / commit 8ba8c3a](https://github.com/Farama-Foundation/Gymnasium/releases/tag/v1.4.0) publicado em 2026-10-05; [licença MIT da tag](https://github.com/Farama-Foundation/Gymnasium/blob/v1.4.0/LICENSE). Caminho `gymnasium.utils.env_checker.check_env` foi exercitado contra a instalação real.

## Implementação

- `python/pokegenesis/gym_env.py`: Env Gymnasium com Box RGB8 `160×240×3`, ação `Discrete(11)` para no-op e botão único GBA, frame skip fixo, reset seeded e saída `terminated/truncated` distinta. `info` restringe campos a modo, provenance, contadores, ação/frames e decomposição do reward; não retorna ROM ID/code/path/hash, atlas, memória, oracle, seeds ou IDs de action/episode.
- `VisualTask` termina somente quando template screen revisada com threshold validado coincide. No template ausente/não correspondente, não afirma sucesso; sem task, `terminated=false`, limite de episódio produz truncation.
- Rewards: neutral (default zero) ou versão `pg14-reward-v1` com pixel-delta visual capped e penalidade opcional de frame idêntico. Componentes/proveniência são expostos separadamente. Reward visual é heurística vulnerável a animação/scroll e não foi aprovada como alvo de aprendizado.
- `RandomPolicy` reinicializa o RNG NumPy por seed; `ScriptedPolicy` segue uma sequência fixa sem campos externos. `run_baseline` registra sementes/ações/reward/frames/timestamps e orçamento; nenhum componente treina ou aprende.
- Testes de contrato e checker usam `SyntheticEmulatorAdapter`. Tarefas reais (saída de quarto, exploração, interação, menu, batalha) não foram registradas; checkpoints e terminal rules de jogo ainda não existem.

## Evidência e validações

Ambiente: Windows 11, Python 3.12.3, Gymnasium 1.4.0, NumPy 2.5.5, Ruff 0.16.0, dependências em `.venv`.

| Validação | Resultado |
|---|---|
| Testes focados `tests.test_pg14_gym_env` | exit 0; 7 testes, incluindo Gymnasium `check_env` |
| `python -m unittest discover -s tests -v` no `.venv`, `PYTHONPATH=scripts;python` | exit 0; 148 testes passaram, 1 skip (5,384 s de execução unittest) |
| Ruff nos arquivos PG-14 | exit 0 |
| `compileall` (python/tests/script) | exit 0 |
| `pip check` local | exit 0 |
| Parse do lock package/version e `git diff --check` | exit 0 |

O comando `python scripts/pg14_synthetic_baseline.py --seeds 11 22 33 --steps 5 --action-frames 4` registrou três episódios (seeds 11, 22, 33), cinco passos, quatro frames/ação, reward neutro zero, três encerramentos externos por orçamento e zero sucesso de tarefa alegado. O JSON completo inclui action trace, action masks, frames, reward components, timestamps e provenance `simulated=true`. Não é score, navegação nem desempenho FireRed.

Resultados negativos preservados em `.local/runs/run-pg14-validation-20261212/development-notes.json`: checker import inicial incorreto; checker encontrou nondeterminism no `action_id`; descoberta/full baseline sem `PYTHONPATH`; e primeira tentativa de tee antes da criação do diretório privado. Correções aplicadas e comandos finais reproduzidos com sucesso. Esses erros intermediários não foram classificados como validação aprovada.

Revalidação em 2026-12-12, Python 3.12.3/Gymnasium 1.4.0/Ruff 0.16.0: 7 testes focados passaram; suíte workspace 190 testes, 1 skip; `pip check`, Ruff e `compileall` passaram. O baseline foi repetido com sementes 11/22/33 e registrou 3 episódios sintéticos de 5 passos, 3 truncamentos e nenhum sucesso alegado. Logs/manifest: `.local/runs/run-pg14-revalidation-20261212/validation-run.json`; dados do baseline e logs permanecem privados e `simulated=true`.

## Critérios e cobertura

| Critério | Estado |
|---|---|
| ENV-01 | PASS de API Gymnasium/checker sobre adapter sintético |
| ENV-02 | PASS de máscara, frame skip, logs de ação e orçamento nos testes |
| ISO-01 | PASS de allowlist observação/info sintética; não prova sandbox OS nem confiança em adapters arbitrários |
| SEED-01 | PASS em RNG da RandomPolicy e reset determinístico synthetic; RNG do jogo não controlado |
| RWD-01 | PARTIAL: componentes neutros/visuais separados; heurística não avaliada em tarefa real |
| TASK-01 | PARTIAL: terminal por visual template exercitado synthetic; nenhum objetivo/checkpoint FireRed |
| GAME-01 | BLOCKED: nenhum smoke mGBA ou baseline de tarefa real executado |

Antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`; coverage de tarefas real permanece zero/denominador unknown. Não houve treinamento, modelo, reward privilegiado ou benchmark de jogo.

## Limites e retomada

Gymnasium checker valida somente a forma da API. Emulador real precisa de conexão mGBA e é mais lento; `reset` abre/aguarda adapter e afeta somente estado em execução. Seed do agente não fixa RNG interno do jogo. Reward novelty pode otimizar animação em vez de progresso. A camada de template só é tão confiável quanto as revisões/thresholds fornecidos; caller com código no mesmo processo ainda pode quebrar isolamento de API.

Para desbloquear GAME-01: revisar captura/checkpoint privado e condição terminal por tarefa; validar templates de estado independentes; escolher orçamento e reward protocol prospectivo; executar random e scripted em VISION_ONLY para múltiplas seeds na cópia privada da ROM; registrar cada ação/frame/reward; avaliar success/steps/truncations após run; realizar mGBA smoke sem salvar/alterar ROM ou save original. Não iniciar RL até reward/tarefa aprovados e PG-15.

## Revalidação e correção de run identity — 2026-12-13

O `.venv` existente foi validado sem instalação nova: Python 3.12.3, Gymnasium 1.4.0 e NumPy 2.5.5. A repetição inicial revelou que `scripts/pg14_synthetic_baseline.py` reutilizava `run-pg14-synthetic-random-final-20261212` em todo arquivo, criando identidade duplicada mesmo com path de saída novo. Essa tentativa foi preservada em `.local/runs/run-pg14-followup-20261213/` e explicitamente não é tratada como run independente. O CLI agora aceita `--run-id` e gera timestamp UTC único com microssegundos por padrão; o destino padrão usa esse ID e continua privado sob `.local/`. Teste unitário cobre unicidade, formato seguro de path e rejeição de timestamp sem fuso.

Run corrigido `run-pg14-followup-retry1-20261213` gerou baseline único `run-pg14-synthetic-random-retry1-20261213T1007Z`, três episódios (seeds 11/22/33), cinco passos cada, quatro frames/ação, reward neutro 0, três truncamentos por orçamento e nenhum sucesso alegado. Artefato completo está em `.local/runs/run-pg14-followup-retry1-20261213/synthetic-random-baseline.json`, `simulated=true`; não é episódio de jogo nem evidência de comportamento útil.

Validações finais no `.venv`: `python -m unittest tests.test_pg14_gym_env -v` 8/8 (0,377 s); `python scripts/pg.py test` 343 testes, 1 skip (10,943 s); `ruff check python/pokegenesis/gym_env.py scripts/pg14_synthetic_baseline.py tests/test_pg14_gym_env.py`, `compileall` focado e `pip check` exit 0. Logs, tempos e resultados estão em `.local/runs/run-pg14-followup-retry1-20261213/validation.json`. Falhas intermediárias preservadas: lint identificou import order/naive timestamp antes da correção; tentativa anterior de schema glob vazia não se aplica a PG-14; primeiro baseline duplicou ID. Nenhuma foi contada como resultado final.

O ajuste melhora rastreabilidade do baseline sintético, mas não resolve GAME-01: não há checkpoint/tarefa FireRed, condição terminal real, reward validado ou smoke de agente no mGBA. PG-14 continua PARTIAL.
