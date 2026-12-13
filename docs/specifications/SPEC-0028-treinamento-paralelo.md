# SPEC-0028 — Treinamento paralelo e gerenciamento de recursos

- **Status/data:** PARTIAL / 2026-12-13.
- **Dependências:** PG-15, PG-17 e PG-20 seguem PARTIAL. Não há treino elegível: Torch/SB3 e psutil ausentes, task/dataset/reward/worker de jogo não aprovados.
- **Diagnóstico local:** Windows 11, Python 3.12.3; `.venv` tem Gymnasium 1.4.0 e NumPy 2.5.5, sem Torch, Stable-Baselines3, psutil ou Ruff. O Python global tem NumPy 2.3.2 e Ruff 0.16.0. CPU Intel i5-12400, 6 cores/12 processadores lógicos; RAM instalada 16.908.730.368 bytes, snapshot de 7.770.152.960 bytes livres; volume C: com 36.808.007.680 bytes livres. GPU enumerada como AMD Radeon RX 6600; `nvidia-smi` não está no PATH e não há leitor de utilização/memória GPU configurado. Valores de RAM/disco são snapshots, não garantias.
- **Inspeção:** não havia SPEC/ADR PG-28 nem módulo de scheduler. `docs/reports/PG-15-report.md`, PG-17 e PG-20 confirmam zero treino/checkpoints e bloqueios científicos. A primeira busca desta fase usou dois nomes de arquivo inexistentes para o prompt/SPEC/ADR; os nomes corretos são `prompts/PG-28-paralelismo.md` e esta SPEC. Nenhum dado privado foi lido ou alterado.
- **Cobertura inicial:** `observed=0/unknown`; zero episódios de treino/eval; zero modelos treinados e checkpoints; nenhuma geração PG-28.

## Plano de implementação

1. Criar scheduler local de processo Windows usando explicitamente o contexto `multiprocessing` `spawn`; fila com prioridade determinística, slots limitados e reservas CPU/RAM/disco por worker.
2. Isolar cada worker em pasta privada exclusiva e namespace/variant identificados; manifests e eventos append-only/hash-linked; preservar seed e tentativa, sem sobrescrever output.
3. Aplicar budgets de tempo/passos/storage, heartbeat, pause/resume/cancel e política de restart limitada. Falha de um worker não deve apagar nem invalidar resultados dos demais.
4. Monitorar inventário/capacidade de CPU, RAM, disco e dispositivos GPU detectáveis. Marcar métricas de utilização indisponíveis quando não houver API instalada; não inferir aceleração.
5. Adicionar projeção local da Training Arena para importar run manifest sem executar treino; testes de software sintéticos com dois processos reais, falha isolada, cancelamento, limites e recuperação.
6. Executar apenas um microensaio de scheduler sintético, bounded, sem ROM, save, modelo ou treino. Rodar preflight PG-15 para registrar o gate de treino real.
7. Atualizar status, cobertura, índice, resource report, manifests privados e este relatório.

## Critérios de aceite

| Gate | Critério |
|---|---|
| SCHED-01 | Fila/prioridade determinísticas, slots e reservations finitos |
| ISO-01 | Workers `spawn` com diretórios e namespaces exclusivos; nenhuma ROM/save/oracle acessível |
| BUDGET-01 | Limites de processos, CPU reservada, RAM, disco, wall time e passos falham fechados |
| LIFE-01 | Heartbeat, pausa/retomada/cancelamento e restart cap registrados sem sobrescrita |
| RESOURCE-01 | CPU/RAM/disco/GPU inventariados; campos não suportados ficam `null` com razão |
| PAR-REAL-01 | Dois processos locais simultâneos e isolamento de falha observados; trabalho marcado synthetic |
| TRAIN-REAL-01 | Treino real/eval só passa com preflight PG-15 elegível, frameworks travados, task/dados/reward aprovados e execução autorizada |
| UI-01 | Training Arena local mostra manifests, estado/budget/resource availability e não inicia trabalho implicitamente |

## Validação de risco e limites

- A validação de processos usa tarefa sintética, não treino nem benchmark de throughput de RL. Não relatar speedup como desempenho de treinamento.
- Sem psutil, alocação de CPU é um teto contábil do scheduler, não afinidade/preempção do Windows. Sem API Radeon verificada, uso e VRAM GPU permanecem desconhecidos.
- Cada worker tem um namespace privado. Integração futura de ROM/save deve exigir provider que copie/isole runtime e save e declare hashes; não reutilizar um save entre processos.
- Não baixar nem instalar frameworks pesados para contornar o preflight; escolher fornecedor/versões apenas após task e dependências científicas ficarem elegíveis.

## Estado dos gates

| Gate | Estado | Evidência |
|---|---|---|
| SCHED-01 | PASS (software) | fila por prioridade/ID, limite de workers e reservas; testes PG-28 e smoke Windows `spawn` |
| ISO-01 | PARTIAL | cada processo escreve em `workers/<id>/attempt-NNN`; os workers disponíveis são synthetic e não recebem ROM/save; isolamento de runtime de jogo não existe |
| BUDGET-01 | PARTIAL | limites de steps/wall-time, slots, RAM/disco admission e teto de arquivo por worker; CPU/RAM não são caps duros do SO |
| LIFE-01 | PARTIAL | heartbeat, pause/resume/cancel cooperativos e restart cap exercitados; resume após encerramento do supervisor e restart de checkpoint não implementados |
| RESOURCE-01 | PARTIAL | CPU lógica, RAM e disco capturados; AMD Radeon RX 6600 enumerada; utilização CPU/GPU e VRAM ficam `null` sem provider local verificado |
| PAR-REAL-01 | PASS (processos do scheduler) | dois processos Windows `spawn` executaram em paralelo; falha/crash e tentativa de restart ficaram isolados; todas as métricas de trabalho são synthetic |
| TRAIN-REAL-01 | BLOCKED | PG-15 preflight exit 3, `eligible=false`, `training_started=false`; nove requisitos de task/data/reward/env/framework/hashes/hardware/seeds/budgets ausentes |
| UI-01 | PASS (software) | Training Arena importa apenas resumo local marcado `simulated`, mostra recursos/reservas/estados e alerta de treino bloqueado; 2 testes da página |

O run `run-pg28-parallel-final2-20261213` terminou `completed_with_failures` porque um worker de falha intencional permaneceu `failed` após um restart permitido; outro completou cinco passos sintéticos, e o worker que simulou crash completou após restart em attempt separado. O encerramento foi esperado pelo smoke e não invalida o isolamento testado. Ver [resource report](../training/PG-28-resource-report.md), [parallel run card](../training/PG-28-parallel-run-card.md) e [relatório PG-28](../reports/PG-28-report.md).

**Status final: PARTIAL.** Não houve treinamento, avaliação de modelo, ganho de throughput RL, coleta de episódio ou mudança de cobertura do jogo. A conclusão de TRAIN-REAL depende de tornar PG-15/17/20 elegíveis e adicionar providers de treinamento/recursos com APIs/versionamento validados.
