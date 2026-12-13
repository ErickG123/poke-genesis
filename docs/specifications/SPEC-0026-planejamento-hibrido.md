# SPEC-0026 — Planejamento local e agentes híbridos

- **Status/data:** PARTIAL / 2026-12-12.
- **Dependências:** PG-16/18/20/25 PARTIAL. Não há skill demonstrada, memória de gameplay suficiente, transições reais de PG-25 ou policy hybrid allowlisted.
- **Diagnóstico:** config hybrid atual tem allowlist vazia, default deny; não há runtime LLM local verificado ou missão FireRed reproduzível. Nenhum executor real ou skill FireRed será acionado nesta fase.
- **Escopo:** planner simbólico local de skill cards opacas, checagem de preconditions, replan após falha, limites, action requests GBA allowlisted, boundary estruturado para proposta de LLM opcional. Nenhum modelo de linguagem é chamado e nenhum request de ação executa.

## Plano e critérios

1. Implementar skill registry factual proveniente do chamador, estado facts `observed` e efeito futuro marcado `predicted`.
2. Selecionar plano de custo baixo por busca determinística em grafo de skills; bloquear se facts/prerequisites estão unknown.
3. Validar cada ação contra GBA button mask, frames e budget; executor produz request auditável, não chama adapter.
4. Replanejar após failure removendo a skill tentada; reconhecer effects só por evidence refs VISION_ONLY revisadas.
5. Validar proposta JSON estruturada de modelo local em allowlist de skills; LLM nunca injeta fatos/ações, não chamado enquanto runtime ausente.
6. Testar falhas, OCR injection como dado não executável, budgets e prov provenance com fixtures sintéticas.

| Critério | Estado |
|---|---|
| PLAN-01 | PASS de software — busca hierárquica limitada, deterministic tie-break e replan testados |
| SAFE-01 | PASS de contrato — masks/frame/budget e GBA direcional oposto rejeitados; executor pending-only |
| LLM-01 | PASS de integração local sintética — Ollama 0.34.2 / qwen2.5:3b, JSON validado, IDs sintéticos, timeout fallback unit-tested |
| PROV-01 | PASS de contrato — predicted effects não entram em observed; LLM não pode criar facts/actions |
| OCR-INJECTION | PASS de contrato/integration smoke — OCR classificado como dado não confiável, sem tools; sem garantia contra ataques semânticos em missões reais |
| COMPARE-RL | BLOCKED — não há política RL elegível ou missão comum com critérios pareados |
| MISSION-REAL | BLOCKED — sem skills FireRed revisadas, worker isolado elegível, preconditions verificadas e critério de sucesso |

## Validação executada

Artefatos e comandos, versões, durações, códigos de saída e falhas preservadas em `.local/runs/run-pg26-validation-20261212/validation-run.json` e `development-attempts.md`. O smoke real local de modelo foi software-only/sintético; não é a missão do jogo exigida pelo prompt.

## Histórico

- 2026-12-12: diagnóstico pré-edits; ROM, save, mGBA, OCR atlas e oracle não acessados.
- 2026-12-12: planner, políticas e boundary pending-only implementados; 13 testes focados e suíte final 289 testes (1 skip); Ruff/py_compile OK; inferência local estruturada com Qwen concluída em fixture, sem dados externos. Missão FireRed e comparação RL continuam BLOCKED.
