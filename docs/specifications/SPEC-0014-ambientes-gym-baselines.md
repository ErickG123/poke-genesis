# SPEC-0014 — Ambientes Gymnasium e agentes baseline

- **Fase:** PG-14
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-13 `06ebbea`, branch `main` sincronizada e limpa.
- **Dependências:** PG-02/04/06 PASS; PG-10 PARTIAL. Não há template visual de produção, objetivo FireRed ou checkpoint real de tarefa.

## Diagnóstico

`EmulatorAdapter` suporta RGBFrame, reset, frames exatos e botões; `SyntheticEmulatorAdapter` é determinístico apenas como fixture e não é jogo. Session/isolamento PG-06 já guardam mode/reward provenance, mas não existe Env Gymnasium. Python 3.12.3 não possui `gymnasium` ou `gym` instalado; não há `pyproject.toml` ou requirements Python. O conteúdo de `.local/oracle` não foi consultado. ROM/save não serão abertos para testes sintéticos.

A API oficial consultada usa `reset(seed, options)` e `step -> observation, reward, terminated, truncated, info`; terminated é finalização da tarefa e truncated é limite externo. O source `Farama-Foundation/Gymnasium` tag `v1.4.0`, commit `8ba8c3a`, foi publicado como release em 2026-10-05 segundo a página oficial. Documentação API/checker e licença MIT são registradas em `docs/reports/PG-14-report.md`. Instalação para validação será somente em `.venv/` local, com versão travada em lockfile do projeto.

## Escopo de implementação

API, reset/step, ações discretas, frame skip, RGB8, modo/proveniência e rewards neutros/visuais integram software. Um `VisualTask` só encerra com template screen validada. Não existe ainda tarefa de jogo registrada; checkpoints, terminal detector de Pallet Town, saída de quarto, navegação, interações e batalha ficam BLOCKED. Baselines random/scripted são testes/rollouts bounded, não treinamento.

## Plano

1. Implementar Env Gymnasium para `EmulatorAdapter` com ação discreta/máscara e `action_frames` fixos; separar reset/start, step e close; não permitir acesso a memória ou metadata privilegiada.
2. Observation `uint8` RGB8 e `info` com IDs opacos, modo/proveniência permitidos e reward decomposition sem ROM path/title/game code/hash/atlas/oracle/debug.
3. Seed de política amostral local para random baseline; em backend real documentar seed como controle do agente apenas, não semente determinística da ROM.
4. Rewards com versão, componentes, cap, origem e limites; sem objetivo de progresso real calibrado usar somente reward neutro e componente visual explicitamente definido, nunca reward por vitória/captura inventada.
5. Adicionar tarefas com limite de frames/steps e distinguir `terminated` por critério visual/revisão da tarefa e `truncated` por orçamento; sem checkpoint real, tarefas FireRed permanecem indisponíveis.
6. Implementar política random reprodutível e protocolo scripted que consume somente observation visual allowlisted; não alegar sucesso por saída sintética nem iniciar treino.
7. Testar contrato e determinismo usando adapter simulado, instalar Gymnasium apenas em `.venv`, executar env checker da versão fixada e registrar resultados. Smoke mGBA real fica BLOCKED sem tarefa/checkpoint revisado e sessão autorizada.
8. Atualizar cartões, reward spec, baseline runs, cobertura, status, SPEC e relatório. Armazenar logs localmente; parar após PG-14.

## Critérios de aceite

| ID | Critério | Evidência |
|---|---|---|
| ENV-01 | API Gymnasium, spaces, reset/step/close e env checker | checker da versão instalada e testes |
| ENV-02 | entrada discreta/máscara validada e frame skip fixo | testes e log por action/frame |
| ISO-01 | observation/info sem metadata privilegiada, VISION_ONLY | testes adversariais de campos e provenance |
| SEED-01 | random baseline reproduzível para mesma seed | teste synthetic; backend determinístico separado |
| RWD-01 | reward versionado, decomposição e origem/cap explícitos | spec e testes; sem recompensa fictícia de gameplay |
| TASK-01 | terminated vs truncated e orçamento separados | testes sintéticos; tarefas reais dependem de checkpoint/revisão |
| GAME-01 | smoke/baseline real em tarefa curta, múltiplas seeds | BLOCKED se sem tarefa visual real ou sessão aprovada |

## Limites

Env checker prova compatibilidade de API, não qualidade da observação/reward, corretude no jogo, determinismo do emulador nem sucesso da tarefa. Seed do Gymnasium afeta a política/actions, não implica seed controlável da ROM. As tarefas e métricas reais dependem de tela, checkpoint e eventos PG-10/13 anotados.

## Histórico

- 2026-12-12: diagnóstico antes da edição; Gymnasium ausente no Python global e sem lockfile; escopo privado local especificado.
- 2026-12-12: Gymnasium 1.4.0 instalado no `.venv`, env/checker, reward spec e baselines sintéticos implementados; sem checkpoint/reward real.
- 2026-12-12: revalidação Python 3.12.3/Gymnasium 1.4.0: 7 testes PG-14, 190 testes workspace (1 skip), pip check, Ruff/compileall e baseline sintético passaram; tarefa FireRed e gate real continuam bloqueados.
- 2026-12-13: diagnóstico de repetição identificou run_id fixo no CLI sintético. Adicionado `--run-id`, geração UTC por microssegundo, path padrão privado por run e teste de unicidade/path-safe. Tentativa duplicada preservada e excluída como run independente; retry usou ID único. 8 testes PG-14, suíte 343/1 skip, Ruff, compileall, pip check e baseline sintético passaram. GAME-01 continua BLOCKED; evidência em `run-pg14-followup-retry1-20261213`.

## Execução e aceite

| Critério | Estado |
|---|---|
| ENV-01 | PASS em Gymnasium 1.4.0 local e `env_checker.check_env` sobre SyntheticEmulatorAdapter |
| ENV-02 | PASS de máscara discreta, duração fixa e contadores de frame nos testes |
| ISO-01 | PASS de contratos/info allowlisted nos testes; permanece confiança no adapter e sem sandbox OS |
| SEED-01 | PASS de RNG RandomPolicy e reset determinístico no adapter sintético; nenhuma alegação sobre RNG interno do jogo |
| RWD-01 | PARTIAL: reward neutro e heuristic visual versionada/decomposta; sem calibração ou uso de treino |
| TASK-01 | PARTIAL: template visual sintética termina; tarefas FireRed/checkpoints reais não registrados |
| GAME-01 | BLOCKED: não houve smoke mGBA nem baseline de tarefa FireRed |

Validações: 7 testes PG-14 focados, 148 testes no workspace (1 skip), checker oficial, Ruff/compileall/pip check/schemas JSON parse/git diff-check aprovados. O rollout private `run-pg14-synthetic-random-20261212` tem três seeds, cinco passos cada e três truncamentos de orçamento, explicitamente `simulated=true`; não é benchmark de jogo. Ver relatório para logs e falhas de desenvolvimento preservadas.

## Referências oficiais consultadas

- Gymnasium API `Env` (reset/step/render): https://gymnasium.farama.org/api/env/ — consultada em 2026-12-12.
- Gymnasium utility/env checker: https://gymnasium.farama.org/api/utils/ — consultada em 2026-12-12; módulo validado na instalação local.
- Release tag `v1.4.0`, commit `8ba8c3a`, 2026-10-05: https://github.com/Farama-Foundation/Gymnasium/releases/tag/v1.4.0.
- Licença oficial MIT da tag v1.4.0: https://github.com/Farama-Foundation/Gymnasium/blob/v1.4.0/LICENSE.
