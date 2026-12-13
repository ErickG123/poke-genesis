# Relatório PG-21 — Mecânicas de terreno e encontros

- **Status:** PARTIAL; protocolo e campanha real exploratória concluídos; avaliação de terreno/encontros BLOCKED.
- **SPEC/ADR:** [SPEC-0021](../specifications/SPEC-0021-campanha-terrenos.md), [ADR-0020](../adr/ADR-0020-pg21-blind-campaign.md).
- **Manifesto/cobertura/experimentos/diário:** [manifesto](../campaigns/PG-21-campaign-manifest.md), [observações de mapa](../campaigns/PG-21-map-observations.md), [relatórios de experimento](../campaigns/PG-21-experiment-reports.md), [diário](../campaigns/PG-21-campaign-diary.md).
- **Evidência privada:** `.local/runs/run-pg21-interior-pilot-20261213/` e `.local/campaigns/PG-21/campaign-pg21-interior-pilot-20261213/`. ROM e resultados não foram versionados.

## Execução real

Foi executada a campanha `campaign-pg21-interior-pilot-20261213`, run `run-pg21-interior-pilot-20261213`, em mGBA 0.10.5 (`26b7884bc25a5933960f3cdcd98bac1ae14d42e2`). Identidade de cabeçalho BPRE; SHA-256 da ROM `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; revisão permanece desconhecida. O mesmo snapshot privado `snapshot-54118643f3254797b9a8760625639b32` (frame 30763; SHA-256 da imagem `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`) iniciou os três branches. A run card contém o HEAD base `641c6c96a4db189c23f5b1c4025f08755b9115e4`, mas os arquivos PG-21 estavam modificados/não commitados durante a execução. A cópia privada do runner executado e do módulo `campaign.py`, com SHA-256, está em `.local/runs/run-pg21-interior-pilot-20261213/source/source-manifest.json`; o único ajuste posterior no runner foi o nome do arquivo de saída de execuções futuras.

| Condição | Branch | Ações/frame | PNGs de passo | Hash do frame final |
|---|---|---:|---:|---|
| active — varredura fixa UP/RIGHT/DOWN/LEFT repetida | `br-23b79e95e469fbf8` | 16 | 16 | `70f90788185a5035ae8618a1b3bb2a2e256d3ebc842c7e0575547da13064f9d7` |
| random — direção uniforme seeded (`20261214`) | `br-d5b67793deaba963` | 16 | 16 | `2e91965c429c28c27204eff5208d7748c7696d6f3a2e23297268e038acd34dc8` |
| passive — nenhum botão | `br-1fab2861587ce57d` | 16 | 16 | `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c` |

Semente de alocação `20261213`; 3/3 alocações aceitas estruturalmente; início `2026-12-13T12:36:34.634886Z`, fim `2026-12-13T12:41:24.259982Z`, duração reportada `289.625 s`. Cada branch tem 59 eventos JSONL, 19 versões de manifesto, trace de ações, 16 imagens de passo e cópia privada de ROM/save/config. Todos os três workers encerraram e registraram `process_running=false`. A ROM original depois da execução conservou o hash registrado.

## Resultado e limites

O status técnico é `manifest_complete_review_required`; `scientific_result` é null. A auditoria local conferiu que os 16 hashes PNG referenciados em cada branch correspondem aos arquivos privados. Inspecionei visualmente alguns PNGs: os frames finais active e random exibem o personagem em posições diferentes no cômodo; o frame final passive tem o mesmo hash RGB da imagem-base. Em algumas condições, o primeiro frame de passo aparece preto antes de a sala ser renderizada. É uma inspeção qualitativa de uma única revisora, sem anotação independente, detector validado ou controle da variação de inicialização. Por isso `effective_steps=null`/unknown e nenhuma métrica de desempenho ou conclusão causal é declarada.

O piloto mostra que a ponte enviou sequências limitadas a workers mGBA isolados e produziu evidência visual real para este contexto interno. Não observou grama, encontro, regra de terreno, colisão, warp ou interação, não usou avaliador oracle ou atlas, e não alterou `observed` (continua 0/unknown). Os três braços usam um snapshot-base e são dependentes; RNG/RTC não foram controlados. A política active é script direcional fixo, não um agente adaptativo ou treinado. A campanha não satisfaz a conclusão científica da PG-21.

## Implementação

`python/pokegenesis/campaign.py` gera plano balanceado, tarefa agent-facing sem perguntas privadas e valida completude/consistência de manifests reais. `scripts/pg21_live_campaign.py` agora integra o contrato com BranchManager e workers privados mGBA para o piloto preregistrado. Resultados bem-sucedidos futuros são gravados como `campaign-results-execution.json`; falhas preservam `campaign-results-partial.json`. A run atual manteve o nome legado `campaign-results-partial.json`, cujo campo interno é `branches_complete`; o artefato não foi renomeado nem alterado.

## Validação

Antes da execução, 10 testes focados de campanha passaram; Ruff nos módulos alterados, `--help` e compileall passaram. A validação final reexecutou testes focados e a suíte Python completa (352 passaram, 1 skip), Ruff, compileall, `pip check`, parse de 10 schemas, geração e check do catálogo de 180 documentos, integridade das evidências da run e `git diff --check`. Duas chamadas iniciais do Ruff falharam por caminho de executável/diretório incorretos; a chamada corrigida da raiz passou. Dois rascunhos de auditoria também falharam por suposições erradas no próprio script de auditoria (campo ausente e hashes PNG repetidos); a auditoria por multiset corrigida confirmou os três braços. Comandos, versões, durações, exit codes, saídas e essas falhas corrigidas estão em `.local/runs/run-pg21-validation-20261213/validation-run.json`.

| Critério | Resultado |
|---|---|
| CAMP-01 | PASS para protocolo e execução técnica: três estratégias, orçamento de 16 frames por branch, 3/3 branches fechados |
| BLIND-01 | PARTIAL: a agent view omite perguntas; processo oracle/ACL independente não foi exercitado |
| MATCH-01 | PARTIAL: mesmo frame-base e mesmo orçamento, mas uma única âncora dependente; sem controle RNG/RTC |
| EVID-01 | PARTIAL: referências resolvem para hashes de PNGs reais; conteúdo sem revisão independente |
| GAME-01 | PARTIAL para captura exploratória de movimento indoor; BLOCKED para mecânicas de terreno e encontros |

## Próximo gate

Capturar uma âncora de gameplay pertinente a terreno/encontro com ROM/revisão elegível; estabilizar pre-roll/renderização; validar observador de estado/steps com anotações independentes; obter réplicas de snapshots independentes e controlar/se registrar RNG/RTC; implementar avaliador separado com ACL; repetir active/passive/random em orçamento preregistrado e revisão cega. Só então atualizar tabelas observadas. Um evento não observado na amostra permanece censurado, nunca uma regra negativa.
