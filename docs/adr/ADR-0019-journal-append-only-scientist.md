# ADR-0019 — Journal append-only para o agente cientista

- **Status/data:** accepted for PG-20 / 2026-12-12

## Contexto

O ciclo PG-20 atravessa hipóteses, protocolos, execução, análise e revisão. Sobretudo pause/crash/resume não pode apagar decisões, e uma conclusão não deve ser alterada no lugar de sua versão anterior. Integração com o EventStore requer stores/ACLs disponíveis, mas o runtime desktop ainda não expõe interface transacional para o cientista.

## Decisão

Persistir cada transição local como JSONL append-only, com sequência, timestamp UTC, estado origem/destino, provenance, uso acumulado de recursos, previous hash e event hash. A duração ativa usa monotonic clock em memória entre pontos de consumo, mas não há timestamp monotônico persistido. Criar um verificador de cadeia antes do resume. Relatórios/exports são arquivos locais criados sem sobrescrita. O journal não é um event store global nem uma prova externa de autoria.

## Consequências

- A execução synthetic pode ser testada em diretório temporário e permanece `simulated=true` no run card/journal.
- A state machine não executa nem aceita conclusão de experimento: qualquer pedido de execução real é bloqueado enquanto não há worker PG-17 registrado.
- Runner mGBA, serviço de baixa latência, descoberta real e comparação de benchmark ficam em fase posterior quando adapters/runtime forem verificáveis.
- Caminhos default ficam sob `.local/`; ROM, save, screenshots e atlas não são carregados pelo módulo.

## Rollback

Reverter consumidor PG-20 sem apagar journals privados, mantendo evidências existentes para auditoria.
