# Relatório PG-16 — Demonstração humana e curriculum

- **SPEC:** [SPEC-0016](../specifications/SPEC-0016-demonstracoes-curriculum.md)
- **ADR:** [ADR-0015](../adr/ADR-0015-demonstracoes-separadas-e-gates.md)
- **Status:** **PARTIAL**. Registry, contracts, grouped split, curriculum gate, skill contract e baseline BC in-memory implementados. Demonstração real, pixels emparelhados, treino BC e avaliação em estado novo permanecem BLOCKED.
- **Data:** 2026-12-12.
- **Base da implementação:** PG-15 `1f3f2da`. **Base da revalidação:** commit PG-15 `96733dd`, `main` sincronizada.
- **Run final:** run-pg16-validation-final-20261212; evidências privadas em .local/runs/run-pg16-validation-final-20261212/.

## Diagnóstico e dependências

PG-03 PASS tem sessões manual/agent/replay, eventos de ação, duração, frame indices e frame hashes. Não armazena RGB pré/pós-ação e não prova a identidade de quem controlou o modo manual. PG-14 PARTIAL não tem tarefa/detector terminal FireRed revisado; PG-15 PARTIAL não tem executor RL, dataset real ou modelo. Ambiente local existente usa Python 3.12.3, NumPy 2.5.5 e Gymnasium 1.4.0; não há PyTorch nem Stable-Baselines3. Nenhuma demonstração/dataset foi encontrada ou utilizada. ROM e save originais não foram lidos ou alterados.

## Entregue

- python/pokegenesis/demonstrations.py: importer privado append-only de sessões PG-03; declara human, agent ou intervention separado, valida modo/authority/ação/hashes e preserva IDs, duração, timestamps, run/session, versão de tarefa/review, hashes dos logs e referências. Não copia frames nem serializa caminho pessoal; oracle privilegiado não é importável a partir de sessão comum.
- Cada card importado fica training_eligible=false porque o contrato PG-03 não contém as observações RGB pareadas e não existe split real revisado. Testes sintéticos permanecem inelegíveis.
- Splits determinísticos agrupam por sessão+tarefa. Menos de três grupos fica BLOCKED. A utilidade não afirma suficiência nem qualidade dos dados.
- Baseline NearestNeighborBehaviorCloning: extrai amostras RGB8 em grade 16×24 e prediz o índice da ação discreta PG-14 por vizinho mais próximo. fit exige split train, fonte humana, flag real, IDs distintos e hash do split; só mantém estado em memória. Não inclui duração no output da política nem salva checkpoint. Não foi invocado com dados de jogo.
- Promoção de curriculum exige avaliação real/independente, success booleans explícitos, budget respeitado, evidências e checks não baseados apenas em reward/return/score. A função computa campos fornecidos e não autentica avaliadores.
- configs/curriculum/pg16-v1.json lista estágios propostos conforme o prompt; nenhuma tarefa, threshold, budget ou stage ativo foi alegado. Skill card diferencia scripted/learned/human e exige provenance/fallback/falhas.
- CLI local tem import-session, split, promotion e validate-skill; não tem comando de treino. Schemas versionados e docs de cartões/comparação acompanham o código.

## Execução e validação

**Ambiente:** Windows 11; Python 3.12.3; NumPy 2.5.5; Gymnasium 1.4.0; dependências existentes em requirements-pg14.lock. Nenhuma dependência foi instalada.

| Validação | Resultado |
|---|---|
| Testes focados PG-16 | 9 testes, exit 0; exclusivamente fixtures sintéticas, sem treino |
| Testes Python do workspace | 165 testes, 164 passaram, 1 skip; exit 0 (4,099 s no unittest) |
| Ruff PG-16 | Ruff 0.16.0; exit 0 |
| compileall | exit 0 |
| Parse/checagem estrutural dos schemas/config | 4 schemas JSON parseados; config com 11 estágios propostos e inativos; exit 0. Validador jsonschema não está instalado |
| CLI split sem cards reais | status BLOCKED, grupo=0, exit 3 esperado; nenhum split criado |
| pip check | exit 0 |
| git diff --cached --check | exit 0 na revisão staged; repetido após este relatório e restage |

Os artefatos completos, comandos, timestamps/duração, exit codes e logs por comando ficam no validation-run.json privado do run final. A primeira invocação de Ruff por caminho local incorreto falhou no PowerShell; foi corrigida usando Ruff 0.16.0 via PATH. A primeira consolidação do run também falhou depois dos comandos por import incorreto de importlib.util; o script e logs dessa tentativa foram preservados em attempt-1/, e o runner corrigido repetiu todas as validações com sucesso.

Revalidação em 2026-12-12: `.venv` Python 3.12.3/Ruff 0.16.0; 9 testes focados e 190 testes workspace (1 skip) passaram; Ruff e `compileall` passaram. A CLI `split` executada em registry privado vazio retornou `BLOCKED`, zero grupos e exit 3 como esperado. Manifest e logs em `.local/runs/run-pg16-revalidation-20261212/validation-run.json`.

## Critérios

| Critério | Estado |
|---|---|
| DEMO-01 | PARTIAL: importer e cards passam em sessão sintética; nenhuma demonstração real revisada |
| SPLIT-01 | PASS de algoritmo/contrato sintético; nenhum split/dataset real |
| BC-01 | PARTIAL: baseline in-memory implementado; train/test em RGB real e estados novos BLOCKED |
| CUR-01 | PARTIAL: schema/ordem de curriculum e promoção fail-closed; avaliação FireRed não executada |
| SKILL-01 | PASS de contrato sintético; nenhuma skill de jogo validada |
| COMP-01 | BLOCKED: BC não treinado, RL sem executor e sem tarefa/orçamento comum |

## Cobertura, segurança e limites

Antes/depois: coverage do jogo observed=0/unknown, agent_knowledge=0/unknown, oracle_eval=0/unknown; zero demonstrações, episódios de treino/eval e skills de jogo reais. Somente testes sintéticos. O importer não captura teclado fora do jogo e não extrai estado da ROM. Teste unitário verifica que dados simulated=true são recusados pela BC. O baseline nearest-neighbor pode ser fraco sob mudança de câmera/estado; covariate shift, correções humanas e desempenho não foram medidos. Split hashes e status são metadados, não prova criptográfica da origem da imagem.

## Retomada

Gravar via PG-03/desktop uma sessão manual real em cópia privada, obter revisão do operador/tarefa, vincular cada ação a RGB pré/pós correspondente em dataset PG-09, formar pelo menos três grupos sessão+tarefa sem leakage e validar success detector e checks independentes. Só então rodar pequeno fit/holdout BC com orçamento explícito e reportar acurácia de imitação, covariate shift, falhas e correções; comparar com random/RL na mesma tarefa. Até esses gates, sem métrica ou checkpoint de política. Conforme o gate de fase, não iniciou PG-17.

## Revalidação do registry vazio — 2026-12-13

Nenhuma demonstração humana elegível foi encontrada; o gate ainda requer RGB pré/pós vinculado à ação, revisão independente, tarefa aprovada e grupos independentes. O CLI `split` foi executado contra um registry vazio e retornou `BLOCKED`, `group_count=0`, train/validation/test vazios, `split_manifest_sha256=null`, exit 3 esperado. Não houve criação de split nem treino BC.

Validações no `.venv` Python 3.12.3: `python -m unittest tests.test_pg16_demonstrations -v` passou 9/9 (0,103 s); `python scripts/pg.py test` passou 343 testes, 1 skip (10,536 s); Ruff focado, `compileall` e parse dos quatro schemas JSON saíram 0. O split negativo durou 0,229 s. O primeiro harness de validação falhou por esperar o campo não definido `eligible=false`; a saída correta da CLI foi preservada e o retry passou usando `status=BLOCKED`/`group_count=0`. Detalhes em `.local/runs/run-pg16-followup-retry1-20261213/validation.json`; a tentativa do harness está em `.local/runs/run-pg16-followup-20261213/failed-attempt.json`. PG-16 continua PARTIAL, sem demonstração real ou comportamento BC mensurado.
