# Cobertura do jogo e do agente

Este é o índice inicial de cobertura, não um mapa do jogo. O catálogo completo de eixos e regras está em `referencias/MAPA-DE-COBERTURA-FIRERED.md`.

| Namespace | Itens mapeados | Denominador | Status |
|---|---:|---|---|
| reference_atlas | 7 (3 mapas, 4 conexões) | unknown | PARTIAL; source profile only |
| observed | 0 | unknown | NOT_MAPPED |
| agent_knowledge | 7 nós PG-18 (10 versões) | unknown | PARTIAL; apenas observação de tela título e cadeia de revisão inconclusiva |
| oracle_eval | 0 | unknown | NOT_MAPPED |

PG-20 executou sessões VISION_ONLY privadas por BranchManager. Além do ciclo UP/DOWN/no-op, uma comparação real fixed-UP vs seeded-random vs no-op usou três branches e 16 frames por braço a partir de uma única âncora. O braço random produziu hash de pixels distinto do braço UP e do controle; isso não é métrica de desempenho, evento rotulado ou descoberta causal. Não houve avaliação cega, réplica independente ou anotação visual independente; denominadores continuam `unknown` e nenhuma regra foi promovida a `observed`. Uma tentativa intermediária cujo validador rejeitou a agregação do no-op foi preservada como falha de integração. Consulte o [relatório PG-20](../reports/PG-20-report.md), [benchmark inicial](../scientist/PG-20-initial-benchmark.md) e [run card](../scientist/PG-20-run-card.md).

PG-21 concluiu o critério de campanha acessível com comparação VISION_ONLY real active/passive/random (128 frames e 4 comandos por braço). O experimento só alcançou uma sala interna: sem anotação espacial independente, detector validado de passos, contexto de grama ou outcome de encontro. Nenhuma claim foi promovida; `observed` continua 0/unknown. O PASS da fase representa entrega de protocolo/campanha/relatório, não descoberta de mecânicas. Veja [mapa PG-21](../campaigns/PG-21-map-observations.md), [manifest](../campaigns/PG-21-campaign-manifest.md) e [relatório](../reports/PG-21-report.md).

PG-22 não adicionou entidades/claims de batalha. Plano e testes são fixtures de software; battle real continua bloqueada. Veja [relatório ciência de batalha](../battles/PG-22-battle-science-report.md), [experiment cards](../battles/PG-22-experiment-cards.md) e [revisões de regras](../battles/PG-22-rule-revisions.md).

PG-23 não realizou jornada ou validou acesso de regiões. Planner usa IDs opacos e observed records revisados; denominator permanece unknown sem scope independente. Consulte o [dashboard PG-23](../progression/PG-23-coverage-dashboard.md) e o [relatório](../reports/PG-23-report.md).

PG-24 não criou variant, não alterou a ROM e não mediu adaptação. Contratos de split/blind view e fixture software não contam como conteúdo de jogo. Veja o [relatório PG-24](../reports/PG-24-report.md).

PG-25 não adicionou predições ou estados ao namespace observed; não existem transições de gameplay nem holdout. As fixtures não são métrica FireRed. Consulte [model card](../world-model/PG-25-model-card.md) e [relatório](../reports/PG-25-report.md).

PG-26 enviou START por 15 frames + 60 neutral; as capturas permaneceram na tela de título. Uma missão tutorial separada avançou da página CONTROLE à página explicativa A/B com A (1 frame) + 60 neutral, e foi revisada como uma transição real. Esse resultado não foi promovido para `observed` nem altera cobertura de gameplay. O menu do título não foi verificado, nenhuma skill generalizada foi promovida e denominadores continuam `unknown`. Consulte [planner card](../skills/PG-26-planner-card.md), [mission run report](../skills/PG-26-mission-run-report.md) e [relatório](../reports/PG-26-report.md).

PG-07 adicionou sete fatos estruturais curados do perfil-fonte inglês `pret/pokefirered`, commit `ce6406d8c2eaf46d543c8a2606de0c3cb1951982`: três IDs/tipos de mapa e quatro conexões dirigidas. Eles são `VERIFIED` somente nas linhas citadas da fonte upstream; compatibilidade com a ROM local permanece não verificada. O catálogo não cobre o jogo completo e não é memória do agente. Consulte o [atlas de referência](reference-atlas.md) e o [relatório PG-07](../reports/PG-07-report.md).

Os denominadores permanecem `unknown`; portanto não há fração de cobertura. Os zeros dos demais namespaces indicam estado dos respectivos catálogos e não provam ausência de conteúdo no jogo.

## Identidade técnica da ROM

PG-01 inspecionou e registrou uma ROM local (`rom-575ba876bc795f23`), mas sua assinatura não corresponde aos perfis FireRed Rev 0/1 consultados; status `unknown/unmatched`. Esse registro técnico não conta como entidade/mapa observado nem altera os contadores acima. Ver [rom-identity.md](rom-identity.md).

PG-27 executou três chamadas locais de protocolo com herança ausente, textual e estruturada. Elas mantiveram o status `unknown` e as referências fornecidas, sem captura ou ação de jogo. A execução não constitui observação, transmissão comportamental ou descoberta: `observed=0/unknown` e as claims PG-18 permanecem inalteradas. Veja [generation cards](../generations/PG-27-generation-cards.md), [relatório de transferência](../generations/PG-27-cultural-transfer-report.md) e [relatório PG-27](../reports/PG-27-report.md).

## PG-08 — campos privilegiados do oráculo

O índice oracle de produção possui zero perfis e todos os campos privilegiados seguem `unsupported`; a ROM `unknown/unmatched` não habilita offsets. Não houve coleta de estado real. A infraestrutura de contrato está pronta, mas a validação real permanece bloqueada. Veja o [catálogo de campos](../oracle/privileged-fields.md), o [status técnico](../STATUS.md) e o [relatório PG-08](../reports/PG-08-report.md).

## PG-09 — pipeline visual e datasets

Em 2026-12-12 duas capturas reais da tela de título mGBA foram adicionadas a dataset privado PG-09 com provenance e preview (`simulated=false`; detalhes e hashes no [lineage](../datasets/PG-09-data-lineage.md)). Elas não contêm mapa, mecânica ou label revisado; os namespaces `observed` e `agent_knowledge` de fatos estruturados continuam 0/unknown nesta fase. Não se infere transição para gameplay. Testes e demais fixtures continuam sintéticos. Consulte também [dataset card template](../datasets/PG-09-dataset-card-template.md) e [relatório PG-09](../reports/PG-09-report.md).

## Infraestrutura PG-02 — cobertura do contrato de emulador

Esta seção mede apenas validação de infraestrutura do agente; não altera namespaces de conhecimento do jogo.

| Capacidade | Estado observado |
|---|---|
| Boot de ROM privada e handshake | Observado em mGBA 0.10.5 |
| Captura do core e normalização 240×160 RGB8 | Observado em execução real |
| Input START e alteração visual | Observado; índices externos incluem atraso de entrega |
| Avanço exato N frames | Aceito pelo callback no smoke real (60→60); tempo de parede/contador externo são medidas distintas |
| Snapshot/restore reproduzível | Aceito no smoke real com captura de pixels alinhada |
| Handshake de protocolo v1 | Validado em smoke real; tentativa tardia sem host aberto falhou e foi preservada |
| Pause/resume, close/detach, recuperação e processo órfão | Aceitos no lifecycle real; pausa reteve capture, retomada liberou, close deixou zero processos e novo frontend reconectou |
| Contrato sem acesso à memória | Implementado |
| Adaptador fake isolado | Testes sintéticos identificados `simulated` |

Status desta matriz: PASS para infraestrutura PG-02. A cobertura de mapa/mecânicas permanece nos zeros/unknown acima.

## Infraestrutura PG-03 — sessões e replay

`SessionManager` e CLI de gravação/replay foram adicionados em PG-03. Os testes automatizados nesta fase usam exclusivamente adaptador sintético e não adicionam observações de jogo à cobertura. Uma gravação e um replay real final foram executados (`simulated=false`) com os hashes inicial e pós-ação coincidentes (2/2); tentativas divergentes anteriores foram preservadas. Isso é evidência de controle/replay, não observação de mapa ou mecânica. Consulte [relatório PG-03](../reports/PG-03-report.md). Nenhuma contagem dos namespaces de conhecimento muda com os testes sintéticos ou essa validação de infraestrutura.

## Infraestrutura PG-04 — event store e evidências

Fase PASS. Event store e adaptadores de log Python/Rust/TypeScript validados; nenhum conhecimento novo do jogo. Contratos e infraestrutura não preenchem namespaces `reference`, `observed`, `agent_knowledge` ou `oracle_eval`. O adaptador TypeScript framework-free foi preservado e integrado ao workspace Angular em PG-05. Ver [relatório PG-04](../reports/PG-04-report.md).

## Infraestrutura PG-05 — desktop e IPC

Fase PASS. Tauri/Angular inicializados; handshake real da ponte mGBA e sessão manual com captura RGB8 confirmados em `.local/runs/run-pg05-desktop-20261212T183844Z-0670bed9`. Nenhum botão direcional/A/B foi enviado. O game code do cabeçalho foi observado como `AGB-BPRE`; hash/revisão da ROM permanecem unknown e identidade/compatibilidade não foram reavaliadas. Os namespaces de conhecimento permanecem 0/unknown; smoke de UI/protocolo não mapeia jogo nem treina agente. Ver [relatório PG-05](../reports/PG-05-report.md).

## Infraestrutura PG-06 — isolamento científico

Fase PASS para contratos e boundaries locais: projectors por modo, provenance de recompensa, schemas disjuntos, subprocessos de protocolo, namespace stores separados, ACL da aplicação e invalidação de runs contaminadas foram exercitados com frames/IDs/canários sintéticos. Os workers retornam apenas `INPUT_ACCEPTED`; não executam política, OCR, inferência, scoring, avaliação do jogo ou treinamento. Nenhum item foi adicionado aos namespaces de jogo, que permanecem 0/unknown. Ver [relatório PG-06](../reports/PG-06-report.md) e os limites do [threat model](../security/PG-06-threat-model.md).

## PG-10 — telas, OCR e menus

Dois frames reais da tela de título e quatro frames de diálogo introdutório, em duas sessões, foram processados pelo Tesseract como smoke, sem transcrição humana independente; a saída foi ruidosa/divergente e não constitui label nem métrica. Tesseract `por`/PSM 6/upscale 3 errou palavras e acentos no diálogo. A exploração complementar enviou START/A/neutral pela ponte real e capturou logos, título, páginas de tutorial e diálogo; o cue instrucional de START não abriu menu na captura verificada. Não há template calibrado. `observed` e `agent_knowledge` continuam sem entidades estruturadas de estado/texto do jogo (denominador unknown); screenshot não promove por si só fatos de mapa/mecânica. Consulte [SPEC-0010](../specifications/SPEC-0010-ocr-menus.md), [benchmark](../ocr/PG-10-benchmark.md) e [relatório](../reports/PG-10-report.md).

O estudo de configuração OCR PG-10 processou os mesmos dois frames de título em oito chamadas; quatro configurações geraram quatro hipóteses por frame. Sem transcrição independente, isso é evidência de sensibilidade e não métrica de acurácia. Run card: [PG-10-config-study-run](../ocr/PG-10-config-study-run.md).

## PG-11 — mapas, tiles e tracking observado

Dois frames privados reais da tela de título foram executados como diagnóstico do baseline; não representam área jogável nem foram importados como rótulos espaciais. O grid retornou unknown por ambiguidade e a translação zero não demonstra câmera/avatar. Nenhuma bbox/track humana ou sequência de gameplay; ``observed=0/unknown``. Occupancy guarda appearance desconhecida; não há terreno walkable/blocked, NPC, porta, item, warp ou colisão confirmada. Consulte [SPEC-0011](../specifications/SPEC-0011-percepcao-espacial.md), [tiles](../spatial/PG-11-tiles-observed.md), [run card](../spatial/PG-11-title-frame-diagnostic-run.md) e [relatório](../reports/PG-11-report.md).

## PG-12 — atlas observado e navegação

O atlas observado, grafo direcional e frontier foram testados somente com fixtures sintéticas. O diagnóstico PG-11 posterior usou somente frames title ambíguos, sem área real jogável; nenhuma área foi explorada e nenhum retorno por edge observado em FireRed foi verificado. Portanto ``observed=0/unknown``, sem denominador. A implementação mantém propostas e rotas separadas da verdade de referência. Consulte [SPEC-0012](../specifications/SPEC-0012-atlas-observado.md), [dataset card](../datasets/PG-12-dataset-card.md), [relatório de exploração](../spatial/PG-12-exploration-report.md) e [relatório PG-12](../reports/PG-12-report.md).

## PG-13 — batalha e enciclopédia observadas

PG-13 está PARTIAL. Não há traces, captures ou labels reais de batalha; nenhuma espécie/golpe/status/resultado foi adicionado a `observed`. Fixtures sintéticas de teste não contam como cobertura. Consulte [SPEC-0013](../specifications/SPEC-0013-batalhas-observadas.md), [trace](../battles/PG-13-battle-trace.md), [enciclopédia](../battles/PG-13-observed-encyclopedia.md) e [ADR-0012](../adr/ADR-0012-batalha-observada-evidence-first.md).

## PG-14 — tarefas e baselines

PG-14 foi finalizada como PARTIAL: o checker e o rollout random usam apenas `SyntheticEmulatorAdapter`; não houve episódio real. Revalidação registrou 3 episódios sintéticos de 5 passos, todos truncados pelo orçamento, sem sucesso alegado. Sem tarefa/checkpoint ou critério visual FireRed revisado, nenhum passo/episódio entra em cobertura. Nenhum valor de suíte/baseline sintético aumenta coverage. Não foi iniciado treino. Consulte [SPEC-0014](../specifications/SPEC-0014-ambientes-gym-baselines.md), [environment card](../environments/PG-14-environment-card.md), [reward spec](../rewards/PG-14-reward-spec.md), [baselines](../baselines/PG-14-baseline-runs.md) e [relatório PG-14](../reports/PG-14-report.md).

## PG-15 — treinamento e modelos

PG-15 está PARTIAL. Não existem datasets/episódios reais aprovados, modelos ou checkpoints. O preflight revalidado em 2026-12-13 retornou BLOCKED; Torch/SB3 continuam ausentes, nenhum treino foi iniciado e não há métricas de modelo. Fixtures de registro não aumentam cobertura de jogo. Consulte [SPEC-0015](../specifications/SPEC-0015-registro-modelos-treinamento.md), [ADR-0014](../adr/ADR-0014-registro-treino-fail-closed.md), [model card template](../models/PG-15-model-card-template.md), [manifest/metrics](../training/PG-15-manifest-and-metrics.md) e [relatório](../reports/PG-15-report.md).

## PG-16 — demonstrações e curriculum

Nenhuma demonstração real foi importada/revisada; o split revalidado em 2026-12-13 retornou BLOCKED com zero grupos. Nenhum treino BC, promoção ou skill FireRed foi executado. As sessões de teste são sintéticas e mantêm training_eligible=false; PG-03 contém hashes de frames, sem dataset de observações RGB emparelhadas. Estágios de curriculum são propostas, sem tarefa verificada, budget ou resultados. Fixtures não alteram coverage. Consulte [SPEC-0016](../specifications/SPEC-0016-demonstracoes-curriculum.md), [demonstrações](../training/PG-16-demonstrations.md), [curriculum](../curriculum/PG-16-curriculum.md), [skills](../skills/PG-16-skill-card.md), [comparação](../training/PG-16-comparison.md) e [relatório PG-16](../reports/PG-16-report.md).

## PG-17 — multiverso e contrafactuais

Em 2026-12-13, BranchManager executou em mGBA real três branches privadas a partir do mesmo snapshot: UP, no-op e DOWN. A repetição no mesmo snapshot reproduziu exatamente os hashes; após 60 frames neutros, UP retornou à imagem-base e DOWN mostrou deslocamento visual aparente do personagem. Isso é evidência de um experimento privado de uma âncora, não regra mecânica nem réplica independente. `observed=0/unknown`, `agent_knowledge=0/unknown` e `oracle_eval=0/unknown` permanecem sem alteração. Consulte [SPEC-0017](../specifications/SPEC-0017-multiverso-contrafactual.md), [protocolo operacional](../multiverse/PG-17-operator-protocol.md) e [relatório PG-17](../reports/PG-17-report.md).

## PG-18 — memória científica e experimento de tela título

PG-18 adicionou sete nós versionados a `agent_knowledge` (`observation`, `claim`, `hypothesis`, `experiment`, dois `evidence_link` e `rule_revision`). A captura real privada do mGBA observa somente a tela título e o prompt PRESS START. A tentativa única com Return não comprovou entrada no menu/gameplay; a variação visual do prompt e ausência de telemetry deixam a hipótese inconclusiva. O integrity check de 2026-12-13 confirmou os mesmos sete nós/sete arestas, sem escrita nova. Os dados estão no namespace privado, `simulated=false`, com PNGs, hashes e cadeia de 7 arestas em `.local/runs/run-pg18-vision-observation-20261212/real-observation-manifest.json`. Nenhum fato de mapa/mecânica foi promovido ao namespace `observed`, que permanece 0/unknown. Testes e fixtures continuam synthetic. Veja [SPEC-0018](../specifications/SPEC-0018-memoria-cientifica.md), [timeline PG-18](../knowledge/PG-18-timeline.md), [rule card](../knowledge/PG-18-rule-card-title-start.md) e [relatório](../reports/PG-18-report.md).

## PG-19 — hipóteses causais

Nenhum candidato/experimento causal FireRed foi gerado ou executado. O motor sintético exige VISION_ONLY/proveniência explícita e marca fixtures; associação não é causalidade. Recheck de 2026-12-13 confirmou testes e schemas, sem nova evidência do jogo. `observed=0/unknown`, sem mudança de cobertura. Veja [SPEC-0019](../specifications/SPEC-0019-descoberta-causal.md), [protocolo](../causal/PG-19-experiment-protocol.md), [análise](../causal/PG-19-statistical-analysis.md) e [relatório](../reports/PG-19-report.md).

## PG-26 — planejamento híbrido e missão de tutorial

Na sessão real de 2026-12-13, dois comandos A ×1 + neutral ×60 avançaram duas páginas do tutorial. START ×1 + neutral ×60 foi aceito com cue de abertura do menu visível, mas a imagem final repetiu o hash da preflight; não houve menu observado. Em missão separada, A ×1 + neutral ×60 avançou uma página de diálogo introdutório e verificou o helper de autorização atômica em mGBA real; a primeira tentativa de integração, que não carregou o Lua, expirou antes do handshake e não enviou comandos. A revisão visual do diálogo não é anotação humana nem avaliação OCR. Nenhuma dessas transições cria fato de mapa/mecânica, cobertura `observed` ou dado de treino; as contagens ``observed=0/unknown`` permanecem iguais. `.local/runs/` contém traces e imagens privados. Consulte [relatório PG-26](../reports/PG-26-report.md) e [relatório PG-10](../reports/PG-10-report.md).

## PG-28 — infraestrutura de treinamento paralelo

O smoke PG-28 executou workers locais sintéticos em processos Windows `spawn`, com falha e crash injetados, tentativas isoladas e journals verificáveis. Não acessou ROM, save ou jogo, e não treinou modelo. O preflight PG-15 retornou BLOCKED; nenhuma experiência ou episódio de jogo foi adicionado. A cobertura observada permanece `0/unknown`. Consulte [run card](../training/PG-28-parallel-run-card.md), [resource report](../training/PG-28-resource-report.md) e [relatório PG-28](../reports/PG-28-report.md).

## PG-29 — laboratório desktop e documentação

Document Explorer apresenta documentos de protocolo e relatórios versionados a partir de um bundle allowlisted. E2E de browser testou busca documental, não sessão FireRed ou EventStore. O atlas de referência e os documentos de cobertura observada permanecem em grupos distintos. Nenhuma observação foi acrescentada; `observed=0/unknown`. Veja [auditoria UX](../desktop/PG-29-ux-audit.md) e [relatório PG-29](../reports/PG-29-report.md).

## PG-30 — benchmark e ablações

PG-30 executou somente um preflight documental do protocolo. Nenhum agente, grupo, jogo, evaluator, holdout ou treinamento foi iniciado; não há resultado, métrica nem episódio para somar. `observed=0/unknown` permanece. Consulte [protocolo](../benchmarks/PG-30-protocol.md), [resultados NOT RUN](../benchmarks/PG-30-results.md) e [relatório PG-30](../reports/PG-30-report.md).

## PG-31 — auditoria e backup

A fase não altera cobertura de jogo: nenhuma ROM/save foi lida e nenhum episódio/frame foi produzido. Restore foi exercitado somente em fixture `synthetic` temporária. `observed=0/unknown` permanece.
