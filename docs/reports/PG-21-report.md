# Relatório PG-21 — Mecânicas de terreno e encontros

- **Status:** PASS para os critérios de entrega da fase (campanha real acessível, protocolo prévio, evidências e comparação sem resultados inventados). A descoberta de regras de terreno/encontro não ocorreu; esses resultados permanecem desconhecidos.
- **SPEC/ADR:** [SPEC-0021](../specifications/SPEC-0021-campanha-terrenos.md), [ADR-0020](../adr/ADR-0020-pg21-blind-campaign.md).
- **Manifesto/cobertura/experimentos/diário:** [manifesto](../campaigns/PG-21-campaign-manifest.md), [observações de mapa](../campaigns/PG-21-map-observations.md), [relatórios de experimento](../campaigns/PG-21-experiment-reports.md), [diário](../campaigns/PG-21-campaign-diary.md).
- **Evidência privada:** `.local/runs/run-pg21-interior-128f-20261213/` e `.local/campaigns/PG-21/campaign-pg21-interior-128f-20261213/`; probes negativos em `.local/runs/run-pg21-route-*`. ROM e resultados brutos não foram versionados.

## Execução real

A campanha final `campaign-pg21-interior-128f-20261213` / `run-pg21-interior-128f-20261213` executou no mGBA 0.10.5 (`26b7884bc25a5933960f3cdcd98bac1ae14d42e2`), ROM BPRE SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` (revisão desconhecida), modo VISION_ONLY/LAB. O ponto inicial foi o snapshot privado `snapshot-54118643f3254797b9a8760625639b32`, frame 30763, imagem SHA-256 `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`. O processo mGBA do usuário não foi controlado; workers usaram cópias privadas.

| Condição | Branch | Ações | Frames | Hashes distintos / 4 checkpoints | Hash RGB final |
|---|---|---|---:|---:|---|
| active — varredura fixa UP/RIGHT/DOWN/LEFT | `br-004796333565971c` | 4 × 32 | 128 | 4 | `8a862b2c4a3e2567613714e14992811109833c8061f43c28c6eb9fd08723f8ab` |
| random — seeded `20261214` | `br-328bba798aab6eb2` | 4 × 32 | 128 | 4 | `a5a3d4883227cce98fca72f2d8a60f45f348116ecb530a20367c4e432f38f64e` |
| passive — sem input | `br-2b81a973120b9a3c` | 4 × 32 | 128 | 1 | `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c` |

Atribuição seed `20261213`; início `2026-12-13T14:43:59.584945Z`, fim `2026-12-13T14:45:54.310683Z`, duração de execução reportada 114.718 s. As imagens de checkpoint, traces de ação, eventos e manifests foram salvos privadamente. O plot [hashes de frame](../campaigns/PG-21-frame-hash-diversity.svg) pode ser reproduzido com `scripts/pg21_make_plot.py`. Ele mostra somente quantos hashes RGB distintos aparecem entre frame inicial e três checkpoints após comandos; não é métrica de passos, descoberta ou desempenho.

A tarefa entregue ao agente era genérica e não continha o banco privado de perguntas; o hash do protocolo foi `8cff08028eef6bfb26f99c9df26dcb7809401f94896d67ce99d481fc3c0f9e0f`. Nenhum atlas de referência ou oráculo foi consultado. A campanha terminou 3/3 branches, `simulated=false`, sem rejeições; `scientific_result=null` e `effective_steps=null/unknown`.

## Resultado, cobertura e limites

Inspeção visual qualitativa dos checkpoints mostra posição aparente distinta do personagem em imagens active/random e imagem estável no braço passive. São imagens reais de uma cena interna, sob revisão de uma pessoa; não houve anotação espacial independente nem observador validado de passos. Os braços partem da mesma âncora, então não constituem réplicas independentes; RNG/RTC não foram controlados. A comparação cumpre o orçamento preregistrado (128 frames e 4 comandos por estratégia), mas é descritiva e não sustenta conclusão causal.

Probes reais de aproximação da escada/bordas e períodos de settle foram registrados em `.local/runs/run-pg21-route-*`. Alguns geraram frame preto transitório, porém o jogo retornou ao mesmo cômodo; nenhum warp/destino foi confirmado. Não se alcançou grama nem encontro. Não há observação confirmada de terreno, colisão, warp, interação ou encontro; esses estados permanecem desconhecidos, não ausentes. Cobertura antes/depois continua `observed=0/unknown`; nenhuma regra foi promovida.

A fase fica PASS porque o aceite específico exige campanha real pré-protocolada, tarefa sem fornecer regras e relatório comparativo honesto; o prompt permite executar apenas o cenário acessível quando grama/batalha está bloqueada. O relatório documenta que a pergunta científica de terreno/encontro ficou aberta. PASS não representa descoberta de mecânicas.

## Implementação e validação

`python/pokegenesis/campaign.py` fornece preregistro/task genérica e validação estrutural. `scripts/pg21_live_campaign.py` dirige branches privados com orçamento igual. O novo `scripts/pg21_route_probe.py` preserva rotas exploratórias e falhas; `scripts/pg21_make_plot.py` deriva o SVG apenas dos hashes reais do relatório privado e recusa campanha sintética. Nenhum resultado de treino foi alegado ou executado.

Validações desta finalização: 27 testes focados passaram; suíte Python passou com 369 testes e 1 skip na repetição. Uma primeira execução da suíte teve erro de limpeza intermitente no teste de worker PG-17 (WinError 32 em diretório temporário); os 4 testes PG-17 passaram isoladamente e a repetição integral passou. Ruff 0.16.0 passou após organizar imports; compileall, `pip check` do `.venv`, auditoria SHA-256 das 12 imagens e hash da ROM original passaram. `git diff --check` passou; Git emitiu avisos de conversão LF/CRLF. O `pip check` do Python global falhou por três dependências globais não relacionadas ao `.venv` (httpx2/idna, huggingface-hub/click e commitizen/packaging). Comandos, ambiente, durações, exit codes e falhas corrigidas estão em `.local/runs/run-pg21-validation-resume-20261213/validation-run.json`. As tentativas falhas de rota permanecem preservadas em seus próprios diretórios privados.

| Critério | Resultado |
|---|---|
| CAMP-01 | PASS: campanha VISION_ONLY real; 3 estratégias, 128 frames/4 comandos por braço, 3/3 branches concluídos |
| BLIND-01 | PASS: tarefa agent-facing genérica separada do banco privado; não houve consulta a atlas/oráculo. Avaliador organizacional separado não foi executado |
| MATCH-01 | PASS para orçamento e contexto comparáveis; PARTIAL para independência estatística (âncora única, RNG/RTC sem controle) |
| EVID-01 | PASS: hashes de imagens/traces auditáveis, agregação e plot reproduzíveis; revisão visual independente ausente |
| GAME-01 | PASS para cenário acessível e documentação da lacuna; regras de terreno/encontro seguem BLOCKED/desconhecidas |

## Próximo gate de pesquisa

Retomar mecânicas de terreno/encontro em contexto pertinente e acessível, com âncoras independentes, observador visual validado por anotação independente, registro/controle de RNG/RTC e revisão cega após fechamento do agente. Um evento não observado na amostra permanece censurado; não estabelece ausência.
