# ADR-0027 — Scheduler isolado por processo no Windows

- **Status:** Aceita; scheduler PG-28 implementado, execução de treino real continua bloqueada.
- **Data:** 2026-12-13.

## Contexto

O projeto roda no Windows e não tem Torch/SB3, psutil, ambiente FireRed validado ou worker de jogo com save isolado. `fork` não pode ser presumido e os módulos PG-15/17/20 explicitamente não iniciam treino real. PG-28 precisa poder validar a infraestrutura de recursos sem converter uma tarefa de software em resultado de RL.

## Decisão

Usar processos iniciados por `multiprocessing.get_context("spawn")`, com manifest JSON allowlisted, diretório/namespace e event journal privados por worker, budgets finitos e início conservador. A admissão reserva CPU lógica, RAM e espaço em disco; limites não suportados pela plataforma permanecem declarados como não monitorados. GPU só é alocada após inventário e provider de métricas verificado. A fila ordena prioridade e ID, com seeds derivadas e registradas.

Falhas são isoladas por attempt directory. Restart é explícito, limitado e cria novo diretório, nunca reutiliza output ou save. Pause/cancel e heartbeat são sinais cooperativos; timeout duro encerra o processo e registra resultado. Treino continua separado: o scheduler só pode executar tipos de worker registrados, e os workers de smoke são sintéticos. Integrar treino real exigirá novo gate PG-15 e runner/framework fixado.

## Alternativas rejeitadas

- `fork`: incompatível com o modelo seguro de início de processos no Windows.
- Múltiplos jobs compartilhando a mesma ROM/save/runtime: sem isolamento real de branch, poderia misturar estados e invalidar evidências.
- Reportar CPU/GPU utilization sem sensor/API: criaria métricas inventadas.
- Instalar Torch/SB3 como parte desta fase: não resolve task/dataset/reward ausentes e aumentaria custo sem elegibilidade científica.

## Consequências

- O scheduler e a recuperação podem ser testados com subprocessos reais e jobs sintéticos locais.
- CPU reservation não limita automaticamente threads de bibliotecas nativas sem suporte dessas bibliotecas; a configuração do processo deve pedir limites e registrar o valor efetivamente disponível.
- Sem provider AMD verificado, só se registra modelo detectado e métricas GPU como `null`.
- A Training Arena desta fase importa/exporta status local; comandos de treino reais continuam indisponíveis enquanto o preflight falhar.
