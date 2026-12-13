# Estado do PokéGenesis

Atualizado em 2026-12-13. Fonte de status por fase; PASS exige critérios e testes aplicáveis comprovados.

## Fase atual

PG-28 também permanece PARTIAL após a implementação do scheduler local e da Training Arena; o smoke só executou jobs sintéticos e o preflight PG-15 bloqueou treino real. Consulte `docs/reports/PG-28-report.md`.

PG-29 permanece PARTIAL: o Document Explorer local indexa documentos allowlisted com busca, paginação e referências; rotas de atlas/experimentos/replays não consultam ainda EventStore ou dados privados. Veja `docs/reports/PG-29-report.md`.

PG-30 permanece PARTIAL/BLOCKED para benchmark real: há protocolo draft e readiness audit, sem task, holdout, worker/evaluator elegíveis ou resultado de jogo. Consulte `docs/reports/PG-30-report.md`.

PG-31 permanece PARTIAL: backup seletivo/restore passaram apenas em fixtures sintéticas. O run `49091312805` no commit `34664b2` aprovou Python, desktop e Rust; confirmou pip/cargo audit, suite/Gitleaks, Vitest, E2E e build Tauri. O TS2307 anterior foi causado pelo contrato `backend.model.ts` ignorado por `**/models/`; exceção específica e regressão foram adicionadas. Localmente, 342 testes Python/1 skip, 12 Vitest e build Tauri Windows passaram. CI-01 está PASS; release permanece BLOCKED por licenças, installer, restore real e fases científicas. Nenhum backup de dados do usuário nem release foi criado. Consulte `docs/reports/PG-31-report.md`.

PG-08 e PG-10 a PG-20, PG-22 a PG-29 permanecem PARTIAL. PG-09 foi revalidada como PASS em 2026-12-12 com dataset privado de duas capturas reais da tela de título, split auditável e comparação OpenCV local. PG-18 continua PARTIAL: grafo íntegro e cadeia científica versionada concluída com resultado inconclusivo; PG-13 e gameplay permanecem sem validação. PG-19 foi implementada e validada como PARTIAL, sem execução causal real. PG-20 integrou journal a BranchManager e completou ciclos VISION_ONLY reais; uma comparação fixed-UP vs seeded-random vs no-op teve orçamento matched em uma âncora e gerou hashes visuais diferentes, sem estimar desempenho ou comprovar hipótese. Avaliador cego, RNG/RTC controlados e réplicas independentes continuam ausentes. PG-21 PASS para campanha acessível e relatório: active/passive/random reais, 128 frames e 4 comandos por braço, 3/3 branches; quatro checkpoints tiveram 4 hashes distintos em active/random e 1 em passive. Esse dado é descritivo, sem efetive steps, anotação independente ou conclusão causal. A sala interna não revelou terreno, grama ou encontro; `observed` permanece 0/unknown. PG-22 acrescenta plano e validação descritiva, sem batalha executada. PG-23 adiciona scheduler/dashboard sem jornada. PG-24 adiciona contracts sem variante real. PG-25 adiciona predictor discreto testado em fixtures, sem modelo real de jogo ou rollout. PG-26 tem executor validado por adapter e autorização one-shot atômica; uma página de diálogo avançou em missão real usando o helper. Duas páginas de tutorial também avançaram, mas START não abriu menu. OCR `por` permanece ruidoso, sem label independente. PG-27 implementa contracts, lineage, UI e experimento local de três condições; resultado protocolar/inconclusivo, sem gameplay ou transferência comportamental demonstrada. Nenhum fato foi promovido a `observed`; menu e comparação RL continuam bloqueados.

| Fase | Status | Dependências | Última evidência |
|---|---|---|---|
| PG-00 Fundação | PASS | nenhuma | `docs/reports/PG-00-report.md`; cinco testes sintéticos passaram; hash da ROM preservado |
| PG-01 Registro e identidade da ROM | PASS | PG-00 | `docs/reports/PG-01-report.md`; registry privado verificado e hash preservado |
| PG-02 Spike e adaptador do emulador | PASS | PG-01 | `docs/reports/PG-02-report.md`; smoke v1 e lifecycle reais aprovados, 28 testes passaram e 1 foi ignorado |
| PG-03 Sessões, controle e replay | PASS | PG-02 | `docs/reports/PG-03-report.md`; replay mGBA real por hashes passou (2/2 ações), CLI play/stop/export verificada, 41 testes passaram e 1 foi ignorado |
| PG-04 Event store, evidências e observabilidade | PASS | PG-00; integrar PG-02/03 | `docs/reports/PG-04-report.md`; store/ingestão íntegros; logs Python/Rust/TypeScript conformes ao EventEnvelope e validados |
| PG-05 Fundação desktop e IPC | PASS | PG-00, PG-04 | `docs/reports/PG-05-report.md`; desktop Tauri e sessão mGBA real via IPC concluídos |
| PG-06 Isolamento científico e modos de acesso | PASS | PG-02, PG-04 | 84 testes (1 skip); relatório `docs/reports/PG-06-report.md`; workers são somente receptores sintéticos de protocolo |
| PG-07 Atlas de referência de FireRed | PASS | PG-01, PG-04, PG-06 | `docs/reports/PG-07-report.md`; 7 fatos atribuídos, sync idempotente, 90 testes passaram (1 skip); ROM alvo sem revisão |
| PG-08 Oráculo técnico de avaliação | PARTIAL | PG-01, PG-06, PG-07 | `docs/reports/PG-08-report.md`; contrato sintético PASS; avaliação real BLOCKED, zero perfis de produção |
| PG-09 Pipeline visual e dataset studio | PASS | PG-02, PG-04, PG-06 | `docs/reports/PG-09-report.md`; 184 testes workspace (2 skips); 2 capturas reais privadas e OpenCV headless com paridade RGB/zoom/crop |
| PG-10 Reconhecimento de telas, OCR e menus | PARTIAL | PG-09 PASS | `docs/reports/PG-10-report.md`; quatro frames reais de diálogo em duas sessões processados por Tesseract `por`, erros observados; sem labels/métricas ou navegação de menu verificada |
| PG-11 Percepção de mapa e objetos | PARTIAL | PG-09 PASS, PG-10 PARTIAL | `docs/reports/PG-11-report.md`; diagnóstico em 2 frames reais title: grid ambiguous/unknown e delta zero candidate; sem gameplay/labels; GAME-01 BLOCKED |
| PG-12 Atlas observado e navegação | PARTIAL | PG-11 PARTIAL, PG-06 PASS | `docs/reports/PG-12-report.md`; 7 testes PG-12 + suíte 336 testes/2 skips; nenhuma jornada, GAME-01 BLOCKED |
| PG-13 Percepção de batalhas e enciclopédia observada | PARTIAL | PG-10, PG-11 | `docs/reports/PG-13-report.md`; 7 testes sintéticos + schemas JSON; suíte workspace 336/2 skips; batalha real BLOCKED |
| PG-14 Ambientes Gymnasium e agentes baseline | PARTIAL | PG-02, PG-04, PG-06 PASS, PG-10 PARTIAL | `docs/reports/PG-14-report.md`; `.venv` Gymnasium 1.4.0, 8 focados + suíte 343/1 skip; ID de baseline agora único; GAME-01 BLOCKED |
| PG-15 Treinamento RL e registro de modelos | PARTIAL | PG-14 PARTIAL | `docs/reports/PG-15-report.md`; 8 focados + suíte 343/1 skip; preflight BLOCKED, Torch/SB3 ausentes, sem treino |
| PG-16 Demonstração humana e curriculum | PARTIAL | PG-03 PASS; PG-14/15 PARTIAL | `docs/reports/PG-16-report.md`; 9 focados + suíte 343/1 skip; split vazio BLOCKED, sem BC real |
| PG-17 Multiverso e experimentação contrafactual | PARTIAL | PG-03, PG-04, PG-06 PASS | 24 focados, 349/1 skip; BranchManager real: UP/no-op/DOWN, replay exato e settle visual; 1 hash-base, sem RNG/RTC ou avaliação mecânica independente; `docs/reports/PG-17-report.md` |
| PG-18 Memória científica e grafo de conhecimento | PARTIAL | PG-04/06/09 PASS; PG-13 PARTIAL | 11 focados + suíte 343/1 skip; integrity read-only PASS (7 nós/7 arestas), cadeia de título segue inconclusiva; `docs/reports/PG-18-report.md` |
| PG-19 Hipóteses e descoberta causal | PARTIAL | PG-17/18 PARTIAL | recheck: 16 focados + suíte 343/1 skip; Ruff, compileall, pip check e 3 schemas PASS; GAME-01 BLOCKED |
| PG-20 Agente cientista autônomo | PARTIAL | PG-12/17/18/19 PARTIAL | integração scientist↔BranchManager; comparação real fixed-UP/random/no-op (16 frames/arm, 3 branches, uma âncora), sem conclusão de desempenho, réplica independente ou oracle cego; GAME-01 PARTIAL |
| PG-21 Mecânicas de terreno e encontros | PASS | PG-20 PARTIAL | campanha real mGBA, 128 frames × 3 estratégias/1 âncora, 4 comandos por braço; preregistro e plot real de hashes RGB; entrega PASS, mecânicas não observadas, `observed=0/unknown`; relatório PG-21 |
| PG-22 Descoberta de mecânicas de batalha | PARTIAL | PG-13/17/20 PARTIAL | protocolo JOURNEY para options opacas, HP visual separado e resumo descritivo; 10 testes focados; sem batalha real, regra ou holdout; BATTLE-REAL BLOCKED |
| PG-23 Campanhas de mapeamento e progressão | PARTIAL | PG-07/12/13/20/22 PARTIAL | planner opaco, gates de precondition, dashboard denominator-aware e diff observed; 14 focados, suíte 253/1 skip; jornada real BLOCKED |
| PG-24 Mundos modificados e avaliação cega | PARTIAL | PG-01/06/17/20 PARTIAL | contratos privados de manifests/split/blind view; 9 focados, suíte 262/1 skip; somente software fixture; nenhuma variante/avaliação real; ADAPT-REAL BLOCKED |
| PG-25 World model e previsão de consequências | PARTIAL | PG-09 PASS; PG-14/17/18 PARTIAL | transition predictor discreto e baselines; 14 focados, suíte 276/1 skip; sem dados/holdout real, planner ou métrica FireRed; REAL-EVAL BLOCKED |
| PG-26 Planejamento local e agentes híbridos | PARTIAL | PG-16/18/20/25 PARTIAL | executor por adapter e autorização one-shot atômica; 20 focados, suíte 290/2 skips; diálogo/tutorial avançaram, START não abriu menu; comparação RL BLOCKED |
| PG-27 Cooperação, crítica e gerações | PARTIAL | PG-18/20/26 PARTIAL | 15 testes focados; suíte workspace 305/2 skips; Ollama local 3/3 braços passaram checagens de status/refs; sem gameplay, holdout ou replicação independente; `observed=0/unknown` |
| PG-28 Treinamento paralelo e gerenciamento de recursos | PARTIAL | PG-15/17/20 PARTIAL | dois processos Windows `spawn` simultâneos; smoke sintético com falha/crash isolados; 310 testes/2 skips; PG-15 preflight BLOCKED; sem treino real; `docs/reports/PG-28-report.md` |
| PG-29 Laboratório desktop e documentação navegável | PARTIAL | PG-05 PASS; PG-07/18/20/28 PARTIAL | catálogo estático redigido, snapshot atual com 179 docs; 312 testes Python/2 skips, 12 Vitest, 6 E2E Chromium; sem frame/run store real; `docs/reports/PG-29-report.md` |
| PG-30 Benchmark científico e ablações | PARTIAL | PG-20/22/24/25/26/27 PARTIAL | protocolo draft, 9 grupos todos BLOCKED, preflight exit 3/19 blockers; sem run de jogo ou score; `observed=0/unknown` |
| PG-31 Auditoria, segurança, backup e release | PARTIAL | todas as fases aplicáveis | CI 490913 PASS nos 3 jobs; 342/1 skip Python, 12 Vitest, E2E 6/6, Tauri build, pip/cargo audit e Gitleaks; CI-01 PASS; release BLOCKED por gates restantes; `docs/reports/PG-31-report.md` |

## Índice de fases

| Fase | Status | Dependências |
|---|---|---|
| PG-00 Fundação e governança | PASS | nenhuma |
| PG-01 Registro e identidade da ROM | PASS | PG-00 |
| PG-02 Spike e adaptador do emulador | PASS | PG-01 |
| PG-03 Sessões, controle e replay | PASS | PG-02 |
| PG-04 Event store, evidências e observabilidade | PASS | PG-00; integrar PG-02/03 | `docs/reports/PG-04-report.md` |
| PG-05 Fundação desktop e IPC | PASS | PG-00, PG-04 | `SPEC-0005`, `ADR-0004`, inventário de UI e relatório final |
| PG-06 Isolamento científico e modos de acesso | PASS | PG-02, PG-04 | `SPEC-0006`, `ADR-0005`, threat model, matriz e relatório PG-06 |
| PG-07 Atlas de referência de FireRed | PASS | PG-01, PG-04, PG-06 | `SPEC-0007`, `ADR-0006`, atlas e relatório; compatibilidade com ROM continua não verificada |
| PG-08 Oráculo técnico de avaliação | PARTIAL | PG-01, PG-06, PG-07 | SPEC-0008/ADR-0007; passos para desbloqueio no relatório |
| PG-09 Pipeline visual e dataset studio | PASS | PG-02, PG-04, PG-06 | SPEC-0009/ADR-0008; 2 capturas reais privadas verificadas e gates VIS-01..07 PASS |
| PG-10 Reconhecimento de telas, OCR e menus | PARTIAL | PG-09 PASS | `docs/reports/PG-10-report.md`; título e diálogo reais processados; estudo de 8 OCRs mostrou 4 hipóteses/configurações por frame, sem labels/métrica ou menu confirmado |
| PG-11 Percepção de mapa e objetos | PARTIAL | PG-09 PASS, PG-10 PARTIAL | `SPEC-0011`, `ADR-0010`, dataset/tiles/tracking reports; 190 testes/1 skip; validação real bloqueada |
| PG-12 Atlas observado e navegação | PARTIAL | PG-11 (PARTIAL), PG-06 PASS | `docs/reports/PG-12-report.md`; contratos sintéticos, 7 focados + 336/2 skips, sem mapa observado real |
| PG-13 Percepção de batalhas e enciclopédia observada | PARTIAL | PG-10, PG-11 | SPEC-0013/ADR-0012; 7 focados + suíte 336/2 skips; sem trace/entidades reais |
| PG-14 Ambientes Gymnasium e agentes baseline | PARTIAL | PG-02, PG-04, PG-06 PASS, PG-10 PARTIAL | SPEC-0014/ADR-0013; 8 focados + suíte 343/1 skip, checker sintético; tarefas reais pendentes |
| PG-15 Treinamento RL e registro de modelos | PARTIAL | PG-14 (PARTIAL) | SPEC-0015/ADR-0014; 8 focados + suíte 343/1 skip, preflight BLOCKED, treino/eval real bloqueados |
| PG-16 Demonstração humana e curriculum | PARTIAL | PG-03 PASS; PG-14/15 PARTIAL | SPEC-0016/ADR-0015; 9 focados + suíte 343/1 skip; sem RGB demos ou treino BC |
| PG-17 Multiverso e experimentação contrafactual | PARTIAL | PG-03, PG-04, PG-06 PASS | SPEC-0017/ADR-0016; BranchManager real com processos privados e A/B/no-op repetido; REAL-01 observado em uma âncora, falta replicação independente |
| PG-18 Memória científica e grafo de conhecimento | PARTIAL | PG-04, PG-06, PG-09 PASS, PG-13 PARTIAL | SPEC-0018/ADR-0017; 11 focados + suíte 343/1 skip, captura real de título e cadeia inconclusiva; PG-13 e gameplay pendentes; relatório PG-18 |
| PG-19 Hipóteses e descoberta causal | PARTIAL | PG-17/18 PARTIAL | SPEC-0019/ADR-0018; 16 focados + suíte 343/1 skip no recheck; GAME-01 sem execução real |
| PG-20 Agente cientista autônomo | PARTIAL | PG-12, PG-17, PG-18, PG-19 | SPEC-0020/ADR-0019; comparação fixed-UP/random/no-op real e matched-budget em uma âncora; sem inferência de desempenho, réplica independente ou avaliação oracle |
| PG-21 Mecânicas de terreno e encontros | PASS | PG-20 PARTIAL | SPEC-0021/ADR-0020; campanha comparativa indoor VISION_ONLY e relatório com plot; conteúdo espacial/terreno/encontros ainda desconhecido e próxima pesquisa requer réplicas independentes |
| PG-22 Descoberta de mecânicas de batalha | PARTIAL | PG-13, PG-17, PG-20 | SPEC-0022/ADR-0021; protocolo JOURNEY e gate trial; batalha/avaliação real BLOCKED |
| PG-23 Campanhas de mapeamento e progressão | PARTIAL | PG-07, PG-12, PG-13, PG-20, PG-22 | SPEC-0023/ADR-0022; scheduler e coverage contracts; jornada real BLOCKED |
| PG-24 Mundos modificados e avaliação cega | PARTIAL | PG-01, PG-06, PG-17, PG-20 | SPEC-0024/ADR-0023; manifests privados, split commitment e fixture software; variante real BLOCKED |
| PG-25 World model e previsão de consequências | PARTIAL | PG-09, PG-14, PG-17, PG-18 | SPEC-0025/ADR-0024; discrete model e predicted-only outputs; avaliação FireRed BLOCKED |
| PG-26 Planejamento local e agentes híbridos | PARTIAL | PG-16, PG-18, PG-20, PG-25 | SPEC-0026/ADR-0025; planner bounded, prior Ollama local restrito, executor por adapter e autorização atômica; uma página de diálogo e duas de tutorial avançaram; START não abriu menu; comparação RL bloqueada |
| PG-27 Cooperação, crítica e gerações | PARTIAL | PG-18, PG-20, PG-26 | SPEC-0027/ADR-0026; cards, relatório de transferência e relatório PG-27; três braços locais inconclusivos, sem teste comportamental |
| PG-28 Treinamento paralelo e gerenciamento de recursos | PARTIAL | PG-15, PG-17, PG-20 | SPEC-0028/ADR-0027; scheduler `spawn`, manifests/journals e Training Arena local; sem treino real, sensor GPU e hard caps |
| PG-29 Laboratório desktop e documentação navegável | PARTIAL | PG-05, PG-07, PG-18, PG-20, PG-28 | SPEC-0029/ADR-0028; catálogo allowlisted, buscas, referências, estados e E2E; dados operacionais reais e módulos privados não integrados |
| PG-30 Benchmark científico e ablações | PARTIAL | PG-20, PG-22, PG-24, PG-25, PG-26, PG-27 | SPEC-0030/ADR-0029; protocol draft, group cards e preflight fail-closed; benchmark real BLOCKED |
| PG-31 Auditoria, segurança, backup e release | PARTIAL | todas as fases aplicáveis | SPEC-0031/ADR-0030; auditoria, CI e backup sintético validados localmente; release gate BLOCKED |

## Riscos e dependências abertas

- ROM está identificada por hash/header local; revisão, idioma e compatibilidade não validados. Detalhes em `docs/operations/inventario-ambiente.md`.
- Desktop usa toolchain Rust stable 1.98.1 fixada por `rust-toolchain.toml` e dependências Angular/Tauri instaladas apenas no workspace. Angular CLI global continua em 21.2.6, sem impacto no lockfile local 22.3.1.
- mGBA 0.10.5 (commit 26b7884bc25a5933960f3cdcd98bac1ae14d42e2) executou a cópia privada da ROM; smoke v1 e lifecycle reais aprovaram stepping interno, input/release, restore, pause/resume, encerramento sem processo residual e reconexão. GUI continua manualmente iniciada.
- Identidade da ROM registrada, mas permanece unknown/unmatched às assinaturas conhecidas; região/idioma/revisão e compatibilidade não confirmados. Nenhum perfil de offsets/oráculo ativo.
- Cobertura de jogo e do agente permanece não mapeada; ver `docs/game/cobertura.md`.
- Hardware observado: Intel Core i5-12400 (6 cores/12 threads), 16 GiB RAM; disco livre variou entre consultas e permanece snapshot.

## Evidências

- Relatórios: `docs/reports/PG-00-report.md` a `docs/reports/PG-31-report.md`.
- Inventário: `docs/operations/inventario-ambiente.md`.
- Artefatos privados: `.local/` (ignorado pelo Git).
- Dataset PG-09 contém somente duas capturas correlacionadas da tela título, sem labels e ambas no split train; não servem como avaliação independente nem justificam classificação ou treino.
