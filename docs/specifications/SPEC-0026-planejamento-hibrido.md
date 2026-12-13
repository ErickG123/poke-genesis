# SPEC-0026 — Planejamento local e agentes híbridos

- **Status/data:** PARTIAL / 2026-12-13.
- **Dependências:** PG-16/18/20/25 PARTIAL. Não há skill de gameplay aceita, transições reais de PG-25 nem policy RL elegível para comparação.
- **Diagnóstico:** configuração HYBRID de produção permanece default deny. Runtime Ollama foi verificado apenas com fixture sintética. Executor local encaminha pedidos validados por adapter. Tentativas reais de título/tutorial estão registradas; nenhuma delas autoriza promover a skill do menu.
- **Escopo:** planner simbólico local, checagem de preconditions, replan após falha, limites de ação, executor com provenance/artefatos e boundary estruturado opcional para proposta LLM. Nenhum modelo pode gerar ações ou gravar observed.

## Plano e critérios

1. Implementar skill registry factual proveniente do chamador, estado facts `observed` e efeito futuro marcado `predicted`.
2. Selecionar plano de custo baixo por busca determinística em grafo de skills; bloquear se facts/prerequisites estão unknown.
3. Validar cada ação contra GBA button mask, frames e budget; executor chama capacidades compatíveis do adapter e registra frames/hash sem alterar observed.
4. Replanejar após failure removendo a skill tentada; reconhecer effects só por evidence refs VISION_ONLY revisadas.
5. Validar proposta JSON estruturada de modelo local em allowlist de skills; LLM nunca injeta fatos/ações; smoke executado só com IDs sintéticos.
6. Testar falhas, OCR injection como dado não executável, budgets e provenance com fixtures sintéticas.

| Critério | Estado |
|---|---|
| PLAN-01 | PASS de software — busca hierárquica limitada, deterministic tie-break e replan testados |
| SAFE-01 | PASS de contrato e execução — masks/frame/budget validados; adapter registrou ação real e evidência sem escrita em observed |
| LLM-01 | PASS de integração local sintética — Ollama 0.34.2 / qwen2.5:3b, JSON validado, IDs sintéticos, timeout fallback unit-tested |
| PROV-01 | PASS de contrato — predicted effects não entram em observed; LLM não pode criar facts/actions |
| OCR-INJECTION | PASS de contrato/integration smoke — OCR classificado como dado não confiável, sem tools; sem garantia contra ataques semânticos em missões reais |
| COMPARE-RL | BLOCKED — não há política RL elegível ou missão comum com critérios pareados |
| MISSION-REAL | PASS para a missão pequena de avançar uma página tutorial: A por 1 frame + 60 neutral mudou a página CONTROLE para a página de controles; evidência revisada. Abrir menu do título continua inconclusivo; skill de menu não promovida |

## Validação executada

Artefatos e comandos, versões, durações, códigos de saída e falhas de software estão em `.local/runs/run-pg26-validation-20261212/validation-run.json` e `development-attempts.md`. A tentativa START de 15 frames e capturas revisadas estão em `.local/runs/run-pg26-live-title-menu-retry6-20261213/mission-report-reconciled.json` e `mission-visual-review.json`; a missão tutorial real aprovada está em `.local/runs/run-pg26-live-title-menu-tutorial-final-20261213/mission-report-reconciled.json` e `mission-visual-review.json`. As tentativas retry4/retry5 e tap1/tap2 preservam seus relatórios brutos; retry4 capturou a animação de batalha da demonstração, retry5 foi cancelada antes da ação por limitação operacional do painel, e tap1/tap2 foram canceladas no preflight ao capturar páginas de tutorial em vez da tela de título. O carregamento foi realizado pelo seletor do mGBA com o path absoluto do run conferido no diálogo; a avaliação anterior de que o seletor estava indisponível foi corrigida.

## Histórico

- 2026-12-12: planner, políticas e boundary pending-only implementados; 13 testes focados e suíte final 289 testes (1 skip); inferência local estruturada com Qwen concluída em fixture, sem dados externos.
- 2026-12-13: executor auditado via adapter adicionado; teste de execução sintética e tentativa mGBA real registrados. START foi aceito em 15 frames, seguido de 60 frames neutral; menu não observado. O runner agora oferece modos com preflight hash-gated para título/tutorial e configura toque START de 1 frame; duas tentativas de toque foram abortadas sem input porque a captura já estava em tutorial. Validação focada atual: 14 testes e 6 subtests passaram; suíte workspace 282/2 skips/39 subtests; Ruff focado e py_compile passaram. MISSION-REAL passa para essa missão pequena; COMPARE-RL permanece BLOCKED e PG-26 continua PARTIAL.
