# Relatório PG-19 — Hipóteses e descoberta causal

- **SPEC:** [SPEC-0019](../specifications/SPEC-0019-descoberta-causal.md)
- **ADR:** [ADR-0018](../adr/ADR-0018-causal-claims-require-intervention.md)
- **Status:** PARTIAL. Engine de propostas associativas, protocolo e análise estatística implementados e testados; hipótese/experimento real de jogo não executados.
- **Base:** PG-18 `4fb01b0`, `main` limpa antes da implementação.
- **Run:** `.local/runs/run-pg19-complete-20261212/validation-run.json`.

## Diagnóstico e execução permitida

No diagnóstico inicial, PG-17 ainda não fornecia worker isolado. Em 2026-12-13, além do probe neutro, BranchManager executou UP/no-op/DOWN reais e um replay exato no mesmo snapshot, com um run de settle. Há uma observação exploratória visual, mas só uma âncora; ela não é um conjunto independente de eventos action/outcome revisados para causalidade. PG-18 guarda uma observação real da tela de título, sem eventos de gameplay. Portanto, PG-19 não gerou hipótese FireRed nem experimento causal e não atualizou `observed`/`agent_knowledge`. Nenhum atlas ou oracle foi consultado.

## Implementação

- `python/pokegenesis/causal.py`: DSL imutável de hipótese (`proposed`, association-only, `causal_claim=false`); IDs determinísticos; referências/event IDs obrigatórios; eventos privilegiados, fora de VISION_ONLY, synthetic ou sem proveniência observada são recusados no caminho de gameplay.
- Candidatos são derivados de pares action/outcome explicitamente tipados por episódio e contexto em eventos PG-19, exigindo recorrência em episódios distintos e `evidence_status=observed`. Coocorrência não é causalidade. Teste sintético só é aceito com `synthetic_test_mode=true`, `provenance.kind=test_fixture`, `evidence_status=synthetic` e `simulated=true`; a flag passa ao resultado.
- Ranking lexicográfico por expected information gain fornecido (null permanece desconhecido), viabilidade, incerteza, novidade e custo. Métricas são caller heuristics, sem score probabilístico fabricado.
- Planejador cria alocação tratamento/controle equilibrada e randomizada por réplica independente; exige orçamento finito e protocolo hash-bound, com alpha, tamanho de efeito, missingness, confounders e regra de parada. Ele não inicia ações de emulador.
- Avaliador calcula taxa por braço e intervalos Wilson/Newcombe, missingness e alpha Bonferroni para família declarada. Status supported/refuted exige design pré-registrado íntegro, aderência, sessão/replicação/evidência e amostra suficientes; caso contrário, inconclusive. Nenhum p-value/posterior é inferido.
- CLI `scripts/pg19_causal.py` cria candidatos de um JSON de eventos elegíveis, gera protocolo hash-bound ou avalia resultados fornecidos; não executa experimento nem grava dado por conta própria. Schemas, hipótese card, protocolo, análise e ADR acompanham a fase.

## Evidência e aceite

Resultados sintéticos ficam marcados no teste/artifact e não são dados de Pokémon. Não existem experimentos executados nem dados que permitam métricas false-positive/negative no domínio FireRed. Validação final: `.venv` Python 3.12.3, Ruff 0.16.0; 16 testes focados e suíte workspace 206 testes/1 skip passaram; compileall e parse JSON dos três schemas passaram. Validação metaschema JSON Schema não foi executada. CLI plan criou um protocolo sintético `planned`, `simulated=true` e budget finito; CLI evaluate no fixture retornou `supported`, `simulated=true`, diferença de proporções 0.60 e intervalo Newcombe-Wilson [0.3979, 0.7337]. CLI candidates recusou fixture synthetic com exit 2 esperado. Esses resultados validam somente o software, não o jogo. Comandos, versões, durações, exit codes e tentativas estão no manifesto privado do run.

| Critério | Estado |
|---|---|
| HYP-01 | PASS de contrato sintético; sem hipótese real gerada |
| CAND-01 | PASS em fixtures marcadas; caminho normal recusa synthetic/privileged; sem eventos reais elegíveis |
| RANK-01 | PASS determinístico; heurísticas explícitas e não calibradas |
| EXP-01 | PASS de plano balanceado/hash-bound e orçamento finito em fixture; runner emulador inexistente |
| STAT-01 | PASS de intervalos/limiares/direção/Bonferroni/missingness em fixtures; sem validade empírica FireRed |
| GAME-01 | BLOCKED: branches A/B PG-17 existem, mas faltam eventos de jogo revisados, âncoras independentes e execução causal preregistrada |

## Cobertura, falhas e limites

Antes/depois: `observed=0/unknown`, `agent_knowledge` não recebeu novos nós, `oracle_eval` não alterado. As tentativas iniciais de teste revelaram expectativa errada do denominador de missingness, falha de lint por import order/style e fixture que alterava provenance oracle; todos foram corrigidos e preservados em `.local/runs/run-pg19-complete-20261212/development-attempts.md`. Nenhum resultado desses erros foi ocultado.

O candidate generator requer `payload.pg19_role`, `value`, `context_id`, `simulated`, `evidence_status`, `evidence_ref` e proveniência definida; ele não infere esses papéis de OCR. Intervalos de proporção pressupõem braços independentes e medida binária. Dependência entre trials, seleção/adaptação do protocolo, confounders omitidos, desvio de assignment e endpoint mal rotulado podem invalidar conclusões; a função só verifica campos declarados. Um hash detecta mudança posterior do protocolo, mas não prova autoria ou timestamp confiável.

Para desbloquear GAME-01: ligar runtime/save privados a um worker PG-17 atestado; obter observações humanas/visuais independentes de ação e outcome em `VISION_ONLY`; definir outcome verificável, controles e confounders; pré-registrar e executar randomização/replicações em sessões distintas sob budget; revisar labels após run; guardar refs/artefatos privados e rodar análise sem consultar atlas/oracle durante a execução. Não reportar descoberta até essa execução real.

## Revalidação — 2026-12-13

Revalidei o software sem consultar ROM, save, atlas ou oracle e sem criar dados de gameplay. No Python 3.12.3: testes focados 16/16 (0,241 s), suíte do workspace 343 passados/1 skip (11,316 s), Ruff 0.16.0 passou, compileall (0,097 s), `pip check` passou e os três schemas PG-19 foram parseados (0,126 s). Evidência completa e versões em `.local/runs/run-pg19-followup-20261213/validation-summary.json`; saídas detalhadas na mesma pasta.

O primeiro comando teve invocação PowerShell inválida; a segunda tentativa não definiu `PYTHONPATH` e falhou no import `pokegenesis`. Ambas foram preservadas (`failed-harness-attempt.json` e `validation-retry1.json`); o retry com `PYTHONPATH=python;scripts` passou. Nenhuma hipótese causal real foi produzida e nenhum experimento foi executado. GAME-01 continua BLOCKED pelas dependências PG-17/18 e falta de trials observados, independentes e revisados; cobertura `observed=0/unknown` não mudou. PG-19 permanece PARTIAL.
