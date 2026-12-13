# SPEC-0021 — Campanha de terreno e encontros

- **Status/data:** IN_PROGRESS / 2026-12-12.
- **Dependência:** PG-20 PARTIAL. Seu journal/scheduler existem, mas não há executor PG-17 isolado nem pipeline integrado de evidências.
- **Diagnóstico:** não existem observações reais elegíveis de movimento, colisão, warp, interação, terreno ou encontro para montar campanha ou benchmark. ROM hash local permanece unmatched; não presumir offsets ou compatibilidade de atlas. mGBA não será aberto com estado ROM/save incerto.
- **Escopo executável:** construir protocolo de campanha comparável para estratégias active/passive/random, tarefa genérica agent-facing, orçamento pareado e análise fail-closed dos dados registrados; documentar a ausência de campanha de jogo real.

## Plano e critérios

1. Definir perguntas de avaliação neutras em arquivo privado de campanha; tarefa do agente não revela categorias nem respostas.
2. Gerar desenho balanceado por contexto com orçamento idêntico por estratégia e branches/snapshots independentes.
3. Separar material agent-facing da chave de avaliação; a implementação versionada não guarda resposta/oráculo de terreno.
4. Exigir evidência revisada, contexto, run/branch, contagens de frames/comandos/steps efetivos para análise real. Nenhum evento com amostra insuficiente produz regra negativa.
5. Validar contratos com fixtures sintéticas marcadas e não elevar cobertura de jogo.
6. GAME-01 permanece BLOCKED enquanto não houver execução observada real em gameplay.

| Critério | Estado |
|---|---|
| CAMP-01 | PASS de contrato: plano preregistrado por context/replicate/strategy |
| BLIND-01 | PASS estrutural: agent view omite perguntas privadas; processo oracle isolado ainda não existe |
| MATCH-01 | PASS de protocolo: frames e branches pareados no plano |
| EVID-01 | PARTIAL: validator rejeita manifests incompletos/sintéticos; referências não são resolvidas contra artefatos e não há revisão independente automática |
| GAME-01 | BLOCKED — no worker, labels, or real accessible gameplay evidence |

## Histórico

- 2026-12-12: diagnóstico pré-implementação; sem ROM/save/UI, atlas, oráculo ou comandos de jogo consultados.
- 2026-12-12: `campaign.py`, CLI, schema e documentação implementados; 9 testes sintéticos de contrato passaram. O plano não executa gameplay nem conclui mecânicas.
- 2026-12-12: status PARTIAL; campanha real, revisão humana das evidências, avaliador cego com ACL separada, tabelas/plots com dados reais permanecem BLOCKED.
