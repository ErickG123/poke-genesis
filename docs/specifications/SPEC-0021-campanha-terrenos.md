# SPEC-0021 — Campanha de terreno e encontros

- **Status/data:** IN_PROGRESS / reavaliada em 2026-12-13.
- **Dependência:** PG-20 PARTIAL. A integração Scientist↔BranchManager e comparação VISION_ONLY existem; ainda não há avaliador oracle independente, réplica de âncora ou política adaptativa. Isso limita a interpretação, sem impedir um piloto de captura sob branches isolados.
- **Diagnóstico inicial (2026-12-12):** faltavam worker isolado e evidências reais de movimento, colisão, warp, interação, terreno ou encontro. A ROM não tinha perfil de revisão compatível verificado; não presumir offsets ou compatibilidade do atlas.
- **Diagnóstico atualizado (2026-12-13):** o worker mGBA 0.10.5 do PG-17 está instalado e foi executado em branches isolados. ROM registrada BPRE tem SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; revisão/perfil continuam desconhecidos. Snapshot privado elegível `snapshot-54118643f3254797b9a8760625639b32` (frame 30763; imagem RGB SHA-256 `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`) foi inspecionado somente como frame VISION_ONLY e mostra um cômodo interior com personagem. O processo mGBA PID 25408 pertence à sessão do usuário e não será controlado; todos os workers precisam usar cópias privadas.
- **Escopo desta retomada:** integrar campanha real de piloto em um único contexto opaco da cena interna, comparando varredura direcional fixa (active script), observação sem input (passive) e direções pseudoaleatórias seeded. Parear frames/branches e registrar imagens/hashes/action traces privados; `effective_steps` ficará unknown sem detector/revisão independente validada. Não alegar observação de grama, encontros, regra de terreno, colisão ou política autônoma.

## Plano e critérios

1. Definir perguntas de avaliação neutras em arquivo privado de campanha; tarefa do agente não revela categorias nem respostas.
2. Gerar desenho balanceado por contexto com orçamento idêntico por estratégia e branches/snapshots independentes.
3. Separar material agent-facing da chave de avaliação; a implementação versionada não guarda resposta/oráculo de terreno.
4. Exigir evidência revisada, contexto, run/branch, contagens de frames/comandos/steps efetivos para análise real. Nenhum evento com amostra insuficiente produz regra negativa.
5. Validar contratos com fixtures sintéticas marcadas e não elevar cobertura de jogo.
6. Executar piloto real somente a partir do snapshot validado em workers privados. GAME-01 fica PARTIAL para evidência exploratória de movimento em interior e BLOCKED para terreno/encontros até haver contexto pertinente, outcomes revisados, observador de passos validado e avaliação independente.

| Critério | Estado |
|---|---|
| CAMP-01 | PASS: campanha real VISION_ONLY executou active/passive/random em branches privados; 3/3 alocações e 16 frames por braço |
| BLIND-01 | PARTIAL: agent view omite perguntas privadas; processo oracle independente e ACL separada ainda não existem |
| MATCH-01 | PARTIAL: budgets iguais e mesma âncora; apenas um snapshot-base, logo sem réplica independente e sem controle de RNG/RTC |
| EVID-01 | PARTIAL: 16 PNGs de passo e journal por braço; auditoria local confirmou hashes dos PNGs referenciados. Ainda falta revisão independente; validator não interpreta conteúdo visual |
| GAME-01 | PARTIAL para piloto visual de movimento em interior; BLOCKED para mapas, colisão, warps, interação, grama e encontros |

## Histórico

- 2026-12-12: diagnóstico pré-implementação; sem ROM/save/UI, atlas, oráculo ou comandos de jogo consultados.
- 2026-12-12: `campaign.py`, CLI, schema e documentação implementados; 9 testes sintéticos de contrato passaram. O plano não executa gameplay nem conclui mecânicas.
- 2026-12-12: status PARTIAL; campanha real, revisão humana das evidências, avaliador cego com ACL separada, tabelas/plots com dados reais permanecem BLOCKED.
- 2026-12-13: reavaliação confirma worker mGBA isolado, identidade BPRE registrada e snapshot privado de ambiente interno; substitui o diagnóstico obsoleto de “sem worker/ROM incerta”, sem declarar revisão compatível ou campo alcançado. Plano atualizado para piloto real de 3 estratégias/1 contexto/1 âncora; condições, frames, contagens e limites ficarão pré-registrados. Encontros e propriedades de terreno seguem fora do escopo observável desta âncora.
- 2026-12-13: piloto executado em mGBA real, 3/3 branches privados completados (active, random, passive), 16 frames e 16 PNGs por braço; duração de parede 289,625 s. Branches partem do mesmo snapshot e não são réplicas independentes; effective_steps permanece null/unknown. Relatório de validação aponta frames de inicialização pretos em algumas capturas e comparação visual exploratória, sem métrica, conclusão causal, observação de terreno/encontro ou promoção a `observed`.
