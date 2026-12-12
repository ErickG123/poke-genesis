# ADR-0014 — Registro de treino e gate fail-closed

- **Status:** Aceita para implementação PG-15.
- **Data:** 2026-12-12.

## Contexto

PG-14 tem um Env API válido, mas sem tarefa FireRed, dataset real ou reward de progresso validada. PyTorch e Stable-Baselines3 não estão instalados. Iniciar treino agora produziria um modelo sem objetivo empírico aprovado.

## Decisão

1. Implementar schemas/registry de run e model card independente do framework de treino.
2. Registrar modelos por `model_id`/version/sha256, em armazenamento privado e append-only. Paths só entram em `.local`/raiz privada. Não sobrescrever.
3. Não deserializar checkpoints não confiáveis. Registry calcula hash e registra formato/framework; qualquer loader futuro deve ser explícito e isolado.
4. Preflight de train exige dataset, task, reward, modo, orçamento e dependências versionadas que satisfaçam gates definidos. Falta/unknown significa `BLOCKED`, nunca assume zero/sucesso.
5. Nenhuma dependência pesada será instalada nem treino longo iniciado antes de os gates de dados/reward/task serem aprovados. A validação desta fase pode produzir apenas software/schema evidence.
6. Métricas precisam apontar para episódio real/simulado e run; sintético permanece marcado e não conta como desempenho de jogo.

## Consequências

Registry auditável pode preceder o treinamento, mas TRAIN-REAL fica BLOCKED. Quando dados e tarefa forem aprovados, a escolha PPO/DQN e compatibilidade de serialização serão reavaliadas contra versões oficiais instaladas e lockfile local. Rollback remove apenas código/docs PG-15; modelos e checkpoints privados permanecem intocados.
