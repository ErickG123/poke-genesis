# Relatório PG-27 — Cooperação, crítica e gerações

- **Status:** PARTIAL.
- **SPEC/ADR:** [SPEC-0027](../specifications/SPEC-0027-cooperacao-geracoes.md), [ADR-0026](../adr/ADR-0026-generation-lineage-and-knowledge-transfer.md).
- **Geração:** [generation cards](../generations/PG-27-generation-cards.md), [cultural-transfer report](../generations/PG-27-cultural-transfer-report.md).
- **Dependências:** PG-18, PG-20 e PG-26 continuam PARTIAL; agentes de jogo executáveis, tarefa/holdout elegíveis e pesos herdáveis não estão disponíveis.

## Implementação

- Contratos Python e JSON para cinco papéis com direitos allowlisted, mensagens estruturadas, manifests, herança e source refs, budgets, isolamento, replicação, rejeição e conflitos. A ledger privada é append-only, fsync e hash-linked. Referências privilegiadas são rejeitadas em `VISION_ONLY`; mensagens só podem citar registros do próprio manifesto; replicação não altera a claim original.
- A página local `/knowledge` importa export JSON privado com limite de 5 MiB, mostra lineage, claims/fontes, mensagens, revisão e outcomes. A página não envia arquivos. PT/EN e testes Angular foram atualizados.
- O suporte a herança de pesos/skills/episódios exige artefatos locais resolvíveis e SHA-256 compatível. PG-27 não tinha checkpoint elegível; nenhum peso foi herdado nem treinado.

## Evidência real

O run `run-pg27-transfer-qwen-final-20261213` realizou três chamadas no Ollama local 0.34.2 / `qwen2.5:3b` com digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`, seed 27013, temperatura 0, teto de saída 256 por braço e 90 s por chamada. O run terminou `completed_inconclusive`, exit 0, em 18.342,336 ms: 1.163 tokens de prompt e 580 tokens de saída segundo a API local.

Nos três braços (`no_inheritance`, `text`, `structured`), respostas reais preservaram `unknown`, não elevaram a claim PG-18 `inconclusive` e passaram as verificações mecânicas implementadas. As duas condições com herança citaram claim v3 e ambos os IDs de evidência; a condição sem herança não citou fontes. O braço estruturado sugeriu controle semanticamente confuso (neutral ou qualquer outra tecla), uma falha não detectada pelo validator estrutural. O modelo pré-treinado pode conter conhecimento anterior de Pokémon; “sem herança” significa sem a entrada PG-18 no prompt. Não houve gameplay, treino, avaliação cega, holdout ou replicação independente. Portanto nenhum ganho de transmissão cultural/comportamental foi demonstrado.

## Validação de software

Comandos e resultados em 2026-12-13, no Windows workspace:

| Comando | Resultado |
|---|---|
| `$env:PYTHONPATH='python'; python -m unittest discover -s tests -p 'test_pg27_generations.py' -v` | 15 testes, exit 0 |
| `python scripts/pg.py test` | 305 testes, 2 skips, exit 0; 7,077 ms |
| `ruff check python/pokegenesis/generations.py python/pokegenesis/generation_experiment.py scripts/pg27_generations.py scripts/pg27_run_transfer.py tests/test_pg27_generations.py` | exit 0 |
| `python -m py_compile python/pokegenesis/generations.py python/pokegenesis/generation_experiment.py scripts/pg27_generations.py scripts/pg27_run_transfer.py` | exit 0 |
| `npm test -- --watch=false` (`apps/desktop/`) | 3 arquivos, 8 testes, exit 0 |
| `npm run build` (`apps/desktop/`) | exit 0; Angular bundle gerado |
| `npm run lint` (`apps/desktop/`) | exit 0; todos os arquivos passam |
| `python scripts/pg27_run_transfer.py --run-id run-pg27-transfer-qwen-final-20261213` | 3/3 chamadas locais, exit 0; 18,342 ms arredondado |

Uma invocação inicial de `unittest` sem `PYTHONPATH=python` falhou com `ModuleNotFoundError`; foi repetida com o caminho correto e passou. `npm run format:check` permanece exit 1: Prettier aponta `generations.page.html` e três arquivos da tela de visão que não foram alterados nesta fase; o lint Angular passa. O template foi escrito e compilado pelo build. Uma primeira rodada de Ruff encontrou imports fora de ordem, corrigidos antes das validações finais. Falhas e respostas das execuções exploratórias anteriores estão preservadas sob seus IDs, sem serem usadas como o resultado final.

## Cobertura e decisão

Antes e depois desta fase, `observed=0/unknown`; nenhum conhecimento do jogo foi acrescentado ou promovido. `agent_knowledge` permanece com a cadeia PG-18 original e seu status inconclusivo. Os novos manifests e mensagens são registros de protocolo, não facts nem evidência de mecânica. GEN/MSG/CRIT/ISO e UI passaram no escopo de contrato/software; REP e EXP permanecem parciais.

PG-27 fica **PARTIAL**. Para retomar o gate comportamental: policies PG-20 executáveis e tarefa PG-26 elegível, tarefas/holdout independentes, várias seeds/sessões por condição, orçamento agregado pareado, teste de controle sem confusão, avaliação cega e artefatos herdáveis registrados quando pesos forem testados.
