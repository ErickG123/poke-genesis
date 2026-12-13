# ADR-0020 — Separação entre plano privado e tarefa do agente

- **Status/data:** accepted for PG-21 / 2026-12-12.

## Contexto

A campanha de terreno deve comparar estratégias sem entregar os critérios de avaliação ou respostas ao agente. Ainda não existe execução real aprovada nem avaliador oracle com ACL separada.

## Decisão

Versionar apenas um schema/contrato sem conteúdo de jogo. No uso local, gerar um plano privado com perguntas de avaliação e um `agent-task.json` separado que não inclui essa lista. IDs de contexto são opacos. A análise disponível valida hash, budgets e completude de manifests; não avalia verdade de mecânica, cegamento efetivo ou qualidade de observações.

## Consequências

- O protocolo pode ser testado sem consultar ROM/atlas/oracle e sem produzir resultados de gameplay.
- O arquivo privado requer controle operacional; o separador de arquivos não substitui ACL de processos durante uma campanha real.
- Resultado sem evento numa amostra limitada permanece ausência de observação, nunca regra negativa.

## Rollback

Remover o planejador sem apagar campanhas privadas e seus manifests.
