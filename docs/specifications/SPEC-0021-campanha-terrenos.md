# SPEC-0021 — Campanha de terreno e encontros

- **Status/data:** PASS para a entrega da campanha e relatório comparativo exigidos pelo prompt; atualizada em 2026-12-13. Nenhuma regra de terreno/encontro foi descoberta ou promovida.
- **Dependência:** PG-20 PARTIAL. A integração Scientist↔BranchManager e comparação VISION_ONLY existem; ainda não há avaliador oracle independente, réplica de âncora ou política adaptativa. Isso limita a interpretação, sem impedir um piloto de captura sob branches isolados.
- **Diagnóstico inicial (2026-12-12):** faltavam worker isolado e evidências reais de movimento, colisão, warp, interação, terreno ou encontro. A ROM não tinha perfil de revisão compatível verificado; não presumir offsets ou compatibilidade do atlas.
- **Diagnóstico atualizado (2026-12-13):** o worker mGBA 0.10.5 do PG-17 está instalado e foi executado em branches isolados. ROM registrada BPRE tem SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; revisão/perfil continuam desconhecidos. Snapshot privado elegível `snapshot-54118643f3254797b9a8760625639b32` (frame 30763; imagem RGB SHA-256 `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`) foi inspecionado somente como frame VISION_ONLY e mostra um cômodo interior com personagem. O processo mGBA PID 25408 pertence à sessão do usuário e não será controlado; todos os workers precisam usar cópias privadas.
- **Escopo desta retomada:** integrar campanha real em um único contexto opaco da cena interna, comparando varredura direcional fixa (active script), observação sem input (passive) e direções pseudoaleatórias seeded. A execução final usou 128 frames e quatro comandos de 32 frames por braço, com imagens, hashes e traces privados; `effective_steps` segue unknown. Foram feitos probes adicionais para alcançar a escada/saída, sem transição estável confirmada. Não alegar observação de grama, encontros, regra de terreno, colisão ou política autônoma.

## Plano e critérios

1. Definir perguntas de avaliação neutras em arquivo privado de campanha; tarefa do agente não revela categorias nem respostas.
2. Gerar desenho balanceado por contexto com orçamento idêntico por estratégia e branches/snapshots independentes.
3. Separar material agent-facing da chave de avaliação; a implementação versionada não guarda resposta/oráculo de terreno.
4. Exigir evidência revisada, contexto, run/branch, contagens de frames/comandos/steps efetivos para análise real. Nenhum evento com amostra insuficiente produz regra negativa.
5. Validar contratos com fixtures sintéticas marcadas e não elevar cobertura de jogo.
6. Executar piloto real somente a partir do snapshot validado em workers privados. GAME-01 fica PARTIAL para evidência exploratória de movimento em interior e BLOCKED para terreno/encontros até haver contexto pertinente, outcomes revisados, observador de passos validado e avaliação independente.

| Critério | Estado |
|---|---|
| CAMP-01 | PASS: campanha real VISION_ONLY comparou active/passive/random em 3 branches privados, 128 frames e 4 comandos por braço |
| BLIND-01 | PASS no limite do critério de tarefa: agent view genérica omite perguntas privadas; sem alegar avaliador oracle independente ou ACL organizacional |
| MATCH-01 | PASS para orçamento/âncora do comparativo descritivo; PARTIAL para independência: 3 branches compartilham um snapshot e RNG/RTC não controlados |
| EVID-01 | PASS para integridade e entrega: 12 PNGs de checkpoint (4 por braço), traces e manifests foram produzidos; figura reproduzível contém hashes RGB de checkpoints. Conteúdo segue sem anotação independente |
| GAME-01 | PASS para a campanha acessível e documentação de lacunas conforme carve-out do prompt; BLOCKED para regras de mapa, colisão, warps, interação, grama e encontros. `observed` continua 0/unknown |

## Histórico

- 2026-12-12: diagnóstico pré-implementação; sem ROM/save/UI, atlas, oráculo ou comandos de jogo consultados.
- 2026-12-12: `campaign.py`, CLI, schema e documentação implementados; 9 testes sintéticos de contrato passaram. O plano não executa gameplay nem conclui mecânicas.
- 2026-12-12: status PARTIAL; campanha real, revisão humana das evidências, avaliador cego com ACL separada, tabelas/plots com dados reais permanecem BLOCKED.
- 2026-12-13: reavaliação confirma worker mGBA isolado, identidade BPRE registrada e snapshot privado de ambiente interno; substitui o diagnóstico obsoleto de “sem worker/ROM incerta”, sem declarar revisão compatível ou campo alcançado. Plano atualizado para piloto real de 3 estratégias/1 contexto/1 âncora; condições, frames, contagens e limites ficarão pré-registrados. Encontros e propriedades de terreno seguem fora do escopo observável desta âncora.
- 2026-12-13: piloto executado em mGBA real, 3/3 branches privados completados (active, random, passive), 16 frames e 16 PNGs por braço; duração de parede 289,625 s. Branches partem do mesmo snapshot e não são réplicas independentes; effective_steps permanece null/unknown. Relatório de validação aponta frames de inicialização pretos em algumas capturas e comparação visual exploratória, sem métrica, conclusão causal, observação de terreno/encontro ou promoção a `observed`.
- 2026-12-13: campanha de conclusão real preregistrada executada em mGBA 0.10.5, 3/3 branches, 128 frames e quatro comandos de 32 frames por braço; 114,718 s; `simulated=false`. As quatro imagens RGB checkpoint tiveram 4 hashes distintos em active, 4 em random e 1 em passive. Esse gráfico é descritivo de saída visual, não passos efetivos, acurácia ou descoberta. Os braços compartilham uma âncora e não atendem réplica independente; RNG/RTC seguem não controlados.
- 2026-12-13: route probes reais (stairs/settle/left/down/right/up e variações) ficaram privados sob `.local/runs/run-pg21-route-*`; transição preta não estabilizou em nova cena e não foi tratada como warp confirmado. Falhas e capturas foram preservadas. Não houve acesso a grama/encontro nesta fase.
- 2026-12-13: critérios de entrega CAMP-01/BLIND-01/EVID-01 e comparação de orçamento foram satisfeitos em escopo acessível, então a fase fica PASS como protocolo/campanha/report; claims científicas de mecânica permanecem não observadas e futuras avaliações de gameplay exigem nova campanha com âncoras independentes, observador validado e RNG/RTC controlados.
