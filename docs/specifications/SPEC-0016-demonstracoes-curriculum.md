# SPEC-0016 — Demonstrações humanas e curriculum

- **Fase/status/data:** PG-16 / PARTIAL / 2026-12-12
- **Base:** PG-15 `1f3f2da` em `main`; workspace limpo no início.
- **Dependências:** PG-03 PASS; PG-14 e PG-15 PARTIAL.

## Diagnóstico

PG-03 grava sessões `manual`, `agent` e `replay` com ações, frame hashes, run/session IDs e provenance; seu adapter sintético é marcado. Não há extensão de tela/teclado que capture automaticamente input externo do usuário. PG-14 fornece observações RGB e ações de ambiente, mas nenhum detector/tarefa FireRed aprovado. PG-15 fornece registry fail-closed, sem executor/modelo. Não foram localizadas demonstrações reais aprovadas, splits de sessão/tarefa, curriculum avaliado nem skills verificadas. `.venv` tem Python 3.12.3, Gymnasium 1.4.0 e NumPy 2.5.5; não há PyTorch nem Stable-Baselines3. ROM e save serão preservados e não serão lidos.

## Requisitos e plano

1. Definir contratos versionados para demonstração, origem humana/agente/intervenção/oráculo, revisão, tarefas/splits, curriculum e skills.
2. Importar sessões humanas já gravadas por PG-03 para storage local privado; validar sequência, ações, hashes dos frames, modos, simulação e provenance. Não inferir que uma sessão `manual` prova autoria humana sem declaração/revisão explícita.
3. Manter agent/oracle/intervention separados; excluir intervenção e dados privilegiados do conjunto humano de treino por padrão.
4. Criar splits determinísticos agrupados por sessão e tarefa, com hash do protocolo; impedir qualquer grupo em mais de um split.
5. Registrar promotion gates de curriculum apenas por avaliações independentes, com orçamento e evidências; recompensa isolada nunca promove tarefa.
6. Registrar skill cards com origem, pre/postconditions, timeout, fallback e falhas; distinguir scripted de learned.
7. Não produzir política/treino BC nem alegar qualidade sem demonstração real e backend/reward/tarefa validados. Comparação BC/random/RL e avaliação em estado novo permanecem BLOCKED.
8. Testar schemas, path safety, provenance, splits, gates e skills com fixtures sintéticas rotuladas; emitir logs e relatório verificáveis.

## Aceite

| ID | Critério | Estado esperado dado o diagnóstico |
|---|---|---|
| DEMO-01 | importação e card humano rastreável | PARTIAL; importer validado em sessão sintética, sem sessão humana real |
| SPLIT-01 | agrupamento sessão/tarefa sem leakage | PASS de contrato sintético; sem dataset real |
| BC-01 | baseline behavior cloning treinado e avaliado em estado novo | PARTIAL; nearest-neighbor RGB baseline implementado; treino real/test holdout BLOCKED sem observações RGB e demos revisadas |
| CUR-01 | curriculum versionado e promoção por gate independente | PASS de contrato; avaliações FireRed BLOCKED |
| SKILL-01 | cards com provenance, pre/post, timeout/fallback/falhas | PASS de contrato; nenhuma skill aprendida real |
| COMP-01 | BC vs random vs RL com tarefa/orçamento igual | BLOCKED sem BC/RL treinados e tarefa aprovada |

## Limites e retomada

Contrato e fixture não equivalem a demonstração ou treinamento real. Uma sessão manual existente só se torna candidata após declaração do operador e revisão com contexto/tarefa; a captura do teclado fora do jogo não é coletada. Para concluir o aceite científico: gravar pelo desktop PG-05/PG-03 uma sessão manual real em cópia privada, revisar e associar tarefa/checkpoint visual; preparar sessões distintas para split; aprovar avaliação e promotion gates; instalar dependências locais versionadas somente após escolha do backend; executar treino/avaliação com orçamento e registrar erros.

## Histórico

- 2026-12-12: diagnóstico de PG-03/14/15, ambientes e dados. Plano de implementação contract-first aprovado antes de editar código; sem leitura da ROM/save.
- 2026-12-12: importer privado de sessões, splits agrupados, evaluator de promoção, skill validator, schemas, CLI e baseline nearest-neighbor BC implementados; execução BC inelegível sem pixels RGB vinculados e dados reais aprovados; nenhum dado real usado.
- 2026-12-12: revalidação `.venv` Python 3.12.3: 9 testes PG-16 e suíte de 190 testes (1 skip) passaram; split sem demonstrações elegíveis retornou BLOCKED/exit 3.
- 2026-12-13: registry vazio revalidado; split retornou BLOCKED, zero grupos e listas vazias, sem criar manifest ou treino. 9 testes PG-16 e suíte 343/1 skip passaram. Um harness inicial esperou campo ausente e foi corrigido sem alterar o contrato da CLI; falha preservada. Run privado `run-pg16-followup-retry1-20261213`.
