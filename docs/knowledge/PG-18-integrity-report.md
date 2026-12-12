# Relatório de integridade do conhecimento PG-18

Execução final da cadeia de título em `agent_knowledge`, 2026-12-12:

| Verificação | Resultado |
|---|---:|
| SQLite `integrity_check` | `ok` |
| Erros EventStore / KnowledgeGraph | 0 |
| Eventos verificados | 12 |
| Record versions verificadas | 12 |
| Nodes indexados | 7 |
| Edges indexadas | 7 |
| `PRAGMA foreign_key_check` | sem violações |
| Status | PASS |

Capturado pelo comando `python scripts/pg18_knowledge.py integrity`; log estruturado em `.local/runs/run-pg18-validation-final-20261212/knowledge-integrity-cli.log`. O DB e o log permanecem privados em `.local/`. A integridade valida o armazenamento/índices, não a verdade da hipótese nem o conteúdo integral do jogo.
