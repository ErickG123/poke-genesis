# PokéGenesis — pacote de implementação agent-driven
**FireRed primeiro | pesquisa local | descoberta autônoma | SDD | Windows inicialmente**

Este pacote contém 32 prompts de implementação (PG-00 a PG-31), um prompt mestre, protocolo vinculante e contratos de documentação. Não contém ROM, código de emulador, modelos treinados nem resultados de experimentos. Os arquivos são instruções para o agente construir e verificar o projeto real.

## Como usar
1. Extraia esta pasta na raiz do futuro repositório, ou copie seu conteúdo para `implementation-prompts/`. Pode colocar seu arquivo `.gba` na raiz do repositório junto dos prompts; não faça commit. O agente identificará o arquivo pelo hash e header, sem alterar o original. Se houver mais de um, configure explicitamente qual usar.
2. Abra a raiz no Codex. Envie o conteúdo de `PROMPT-MESTRE.md` primeiro (ou peça que leia esse arquivo e execute PG-00). Não é necessário colar os 32 prompts em uma única mensagem.
3. Execute um prompt por fase em ordem. Após cada fase, examine `docs/STATUS.md` e `docs/reports/PG-XX-report.md`. O agente deve usar os arquivos e evidências anteriores, sem recomeçar. Fases com bloqueios não podem ser tratadas como aprovadas; fases independentes podem avançar com justificativa.
4. Não habilite treinamento longo até validar o emulador, o registro de eventos, o isolamento e os baselines. O primeiro treino deve ser curto e limitado por orçamento. Não há exigência de GPU na fundação; suporte real depende do hardware e backend.
5. Reexecute fases de mapeamento e campanhas quando houver novos dados. Cobertura total não é prometida; cada lacuna permanece no catálogo.

## Marcos
| Marco | Fases | Resultado esperado |
|---|---|---|
| M1 — Infraestrutura verificável | 00–08 | ROM registrada, emulador, replays, logs, UI inicial, isolamento, referência/oráculo |
| M2 — Percepção e aprendizagem | 09–16 | Visão, OCR, mapas observados, batalhas, Gymnasium e primeiros treinos |
| M3 — Descoberta científica | 17–22 | Ramificações, hipóteses, memória, agente cientista e campanhas |
| M4 — Generalização | 23–28 | Progressão, variantes, world model, planejamento, gerações e paralelismo |
| M5 — Pesquisa reproduzível | 29–31 | Laboratório UI, benchmark e auditoria/release candidate |

O diferencial não é simplesmente zerar FireRed: é descobrir regras a partir de observações, testá-las, revisar crenças e aplicar conhecimento em condições inéditas. O atlas técnico não é a memória do agente. A documentação deve ser alimentada automaticamente por eventos reais, além dos relatórios técnicos escritos pelo Codex.

## Índice de prompts
- [PG-00 — Fundação e governança](prompts/PG-00-fundacao.md)
- [PG-01 — Registro e identidade da ROM](prompts/PG-01-rom.md)
- [PG-02 — Spike e adaptador do emulador](prompts/PG-02-emulador.md)
- [PG-03 — Sessões, controle e replay](prompts/PG-03-sessoes-replay.md)
- [PG-04 — Event store, evidências e observabilidade](prompts/PG-04-event-store.md)
- [PG-05 — Fundação desktop e IPC](prompts/PG-05-desktop-ipc.md)
- [PG-06 — Isolamento científico e modos de acesso](prompts/PG-06-isolamento.md)
- [PG-07 — Atlas de referência de FireRed](prompts/PG-07-atlas-referencia.md)
- [PG-08 — Oráculo técnico de avaliação](prompts/PG-08-oraculo.md)
- [PG-09 — Pipeline visual e dataset studio](prompts/PG-09-visao-datasets.md)
- [PG-10 — Reconhecimento de telas, OCR e menus](prompts/PG-10-ocr-menus.md)
- [PG-11 — Percepção de mapa e objetos](prompts/PG-11-percepcao-espacial.md)
- [PG-12 — Atlas observado e navegação](prompts/PG-12-atlas-observado.md)
- [PG-13 — Percepção de batalhas e enciclopédia observada](prompts/PG-13-batalhas.md)
- [PG-14 — Ambientes Gymnasium e agentes baseline](prompts/PG-14-gym-baselines.md)
- [PG-15 — Treinamento RL e registro de modelos](prompts/PG-15-treinamento-rl.md)
- [PG-16 — Demonstração humana e curriculum](prompts/PG-16-demonstracoes-curriculum.md)
- [PG-17 — Multiverso e experimentação contrafactual](prompts/PG-17-multiverso.md)
- [PG-18 — Memória científica e grafo de conhecimento](prompts/PG-18-memoria-cientifica.md)
- [PG-19 — Hipóteses e descoberta causal](prompts/PG-19-hipoteses-causalidade.md)
- [PG-20 — Agente cientista autônomo](prompts/PG-20-agente-cientista.md)
- [PG-21 — Mecânicas de terreno e encontros](prompts/PG-21-campanha-terrenos.md)
- [PG-22 — Descoberta de mecânicas de batalha](prompts/PG-22-campanha-batalhas.md)
- [PG-23 — Campanhas de mapeamento e progressão](prompts/PG-23-mapeamento-progressao.md)
- [PG-24 — Mundos modificados e avaliação cega](prompts/PG-24-mundos-modificados.md)
- [PG-25 — World model e previsão de consequências](prompts/PG-25-world-model.md)
- [PG-26 — Planejamento local e agentes híbridos](prompts/PG-26-planejamento-hibrido.md)
- [PG-27 — Cooperação, crítica e gerações](prompts/PG-27-geracoes.md)
- [PG-28 — Treinamento paralelo e gerenciamento de recursos](prompts/PG-28-paralelismo.md)
- [PG-29 — Laboratório desktop e documentação navegável](prompts/PG-29-laboratorio-ui.md)
- [PG-30 — Benchmark científico e ablações](prompts/PG-30-benchmark.md)
- [PG-31 — Auditoria, segurança, backup e release](prompts/PG-31-auditoria-release.md)
