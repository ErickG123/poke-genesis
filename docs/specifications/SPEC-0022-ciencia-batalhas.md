# SPEC-0022 — Descoberta de mecânicas de batalha

- **Status/data:** PARTIAL / 2026-12-12.
- **Dependências:** PG-13, PG-17 e PG-20 estão PARTIAL. PG-13 possui contratos de trace, mas sem batalha real; PG-17 executou branches A/B/no-op para movimento em uma âncora, sem branches de batalha; PG-20 sem integração de execução real.
- **Diagnóstico:** nenhuma batalha, label, movimento, status, hp bar ou resultado real foi registrado. O estimador PG-13 reporta apenas razão visual, não HP numérico; OCR ruidoso da tela título não confirma combate. Sem prova de battle UI ou controles observáveis, não tocar no save/ROM.
- **Escopo implementável:** plano preregistrado de intervenções por IDs opacos de opções observadas; verificador de manifests battle-vision com eventos/observações parciais; separar estimativas visuais de outcome oracle; nunca adjudicar tipo/efetividade sem evidência independente.

## Plano e aceite

1. Planejar trials/arms randomizados e em JOURNEY, sem rewind; exigir contexto e snapshots/branches independentes quando suportados.
2. Manter o espaço de ações só com IDs visíveis fornecidos pelo executor; nenhuma tabela de tipo/move é fonte do agente.
3. Preservar HP como razão/intervalo visual ou unknown; não converter pixels a unidades exatas.
4. Summarize evidência descritiva de acordo com runs, refs e evento observável; relação de efetividade/claim causal permanece null.
5. Testar por fixtures sintéticas marcadas sem elevar cobertura.
6. BATTLE-REAL fica BLOCKED sem batalha real revisada, executor isolado e avaliador pós-run separado.

| Critério | Estado |
|---|---|
| PLAN-01 | PASS de contrato para options opacas, randomização, JOURNEY e budget fixo |
| SEP-01 | PARTIAL: agent view omite evaluator contract; oracle pós-run com ACL separada ausente |
| CLAIM-01 | PASS: summarize mantém efetividade, causal claim e HP exato como null |
| GEN-01 | BLOCKED — nenhuma generalização independente |
| BATTLE-REAL | BLOCKED — nenhuma batalha real |

## Histórico

- 2026-12-12: diagnóstico e escopo registrados antes do código; sem acesso à ROM, save, atlas ou oracle.
- 2026-12-12: protocolo e summary descritivo adicionados; unit tests usam fixture `simulated=true`, `provenance=test_fixture` explicitamente.
- 2026-12-12: fase fecha PARTIAL; PG-13 sem batalha real, PG-17 sem worker, sem holdout executado e sem oracle isolado.
