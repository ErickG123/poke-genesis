# SPEC-0023 — Campanhas de mapeamento e progressão

- **Status/data:** PARTIAL / 2026-12-12.
- **Dependências:** PG-07/12/13/20/22 PARTIAL. Observed atlas tem denominador unknown; battle/terrain campaigns não foram executadas; PG-17 executou branches de movimento via BranchManager em uma âncora, sem campanha ou journey real.
- **Diagnóstico:** não há cobertura validada de regiões/rotas/quest, progresso observável, captura/inventário/cura/gym, nem checklist local independente de referência. Não declarar áreas acessíveis a partir de fonte técnica ou nome de região.
- **Escopo:** criar scheduler de campanhas usando somente IDs de alvos fornecidos e estado observado, gates de precondição unknown, budgets e cobertura sem inventar denominadores; comparar reports existentes sem importar atlas de referência.

## Plano e critérios

1. Modelar tasks de exploração e progressão por categorias e IDs opacos, sem conteúdo de resposta/mapa pronto para o agente.
2. Bloquear tarefa com precondições desconhecidas ou não satisfeitas; suportar opção de recuperação explícita.
3. Planejar por orçamento e prioridade operacional fornecida, não por valor de verdade inferido.
4. Calcular cobertura somente para denominator explícito independente; caso contrário retornar unknown.
5. Comparar dois snapshots de catálogo observado por IDs e versão; sem fundir namespace reference.
6. Testar com fixtures synthetic e relatar gameplay/mapeamento real como BLOCKED.

| Critério | Estado |
|---|---|
| PLAN-01 | PASS de contrato — seleção determinística por budget/prioridade caller-supplied |
| BLOCK-01 | PASS — precondition unknown/unsatisfied e status sem evidência não são elegíveis |
| COVER-01 | PASS — denominador e fração ficam unknown/null sem scope explícito |
| COMPARE-01 | PASS — diff de snapshots observed, sem merge/reference |
| JOURNEY-REAL | BLOCKED — sem gameplay e branch worker |

## Histórico

- 2026-12-12: diagnóstico registrado antes da implementação; sem ROM, save, atlas de referência ou UI consultados.
- 2026-12-12: scheduler, cobertura e diff implementados; testes usam somente fixtures sintéticas.
- 2026-12-12: pesquisa/jornada real segue BLOCKED por dependências PG-12/13/17/20/22 incompletas.
