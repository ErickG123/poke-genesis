# Relatório PG-20 — Agente cientista autônomo

- **Status:** PARTIAL. O ciclo científico integrou-se ao executor PG-17 e completou sessões VISION_ONLY reais, limitadas e auditáveis. Foi executada uma comparação de políticas com orçamento pareado em uma âncora; replicação independente, avaliação cega pós-run e validação das hipóteses continuam pendentes.
- **SPEC/ADR:** [SPEC-0020](../specifications/SPEC-0020-agente-cientista.md), [ADR-0019](../adr/ADR-0019-journal-append-only-scientist.md).
- **Run card, diário e benchmark:** [run card](../scientist/PG-20-run-card.md), [diário científico](../scientist/PG-20-scientist-diary.md), [benchmark inicial](../scientist/PG-20-initial-benchmark.md).
- **Execuções privadas reais:** `.local/scientist/runs/run-pg20-live-cycle-20261213/`, `run-pg20-policy-comparison-20261213/` e `run-pg20-policy-walk-retry-20261213/`; workers, cópias da ROM, saves, manifests e imagens ficam sob `.local/`.
- **Execuções interrompidas/inconclusivas preservadas:** comparação inicial `run-pg20-policy-comparison-20261213` teve colisão de ação UP entre políticas; a primeira caminhada pseudoaleatória `run-pg20-policy-walk-20261213` executou os três braços, mas o validador da fase rejeitou o formato de 1 step/16 frames do controle no-op. Esses dados não foram apagados nem tratados como ciclo PG-20 concluído.
- **Execução privada de validação:** `.local/runs/run-pg20-validation-completion-20261213/validation-run.json` contém comandos, versões, durações, falhas preservadas e referências/hash da evidência.

## Implementação

`ScientistRun.execute_paired_investigation` agora integra o journal ao callback PG-17. O caminho real exige run não simulado, snapshot identificado, observação real, candidato de pergunta limitado e callback. O resultado precisa conter hash de manifest verificável, o mesmo `run_id` e snapshot-base, três branches distintos, status `simulated=false` e o mesmo orçamento de frames nos braços A/B/no-op. O budget de passos, frames e branches é reservado no journal antes de abrir workers. A pergunta usa heurísticas explícitas; a policy de ação continua separada. O resumo de análise usa somente hashes de frames; nenhuma regra do jogo ou resultado causal é inferido.

O novo `scripts/pg20_live_investigation.py` valida o hash da ROM contra registry local sem alterá-la, exige snapshot real `VISION_ONLY`/`LAB` da ROM registrada, abre workers com runtime/save isolados, chama BranchManager e produz journal e relatório locais. A bridge precisa ser carregada manualmente em cada janela mGBA pelo comando Lua exibido. Não há consulta ao atlas nem ao oráculo. O braço `scientist_policy` desta comparação foi uma sequência fixa de UP fornecida como heurística explícita; não é um modelo treinado nem evidência de autonomia estratégica.

## Experimento real

- **Run:** `run-pg20-live-cycle-20261213`; modo `VISION_ONLY`; `simulated=false`; estado final `complete`; 15 eventos no journal.
- **Base:** `snapshot-54118643f3254797b9a8760625639b32`, blob SHA-256 `437d8e2c3d0c26714e983d1a8c865229501fb1dd140b0afe8543adddf96b1362`, frame 30763, RGB SHA-256 `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`.
- **Experimento:** `experiment-5ea848c1e80d4f818842118c5449ba73`; manifest SHA-256 `be0b423c03ea550f0adb08bb147eb9a22bb76562ab7718f123f878f3cf05dc16`; protocolo hash `2eb8afaf6914104fb467a80a70eb080beef3e14c57ae0d3f54c69826abe7c687`.
- **Orçamento:** 3 branches / 3 steps / 48 frames consumidos; 16 frames em cada braço; três processos em sequência para `action_a=UP`, `action_b=DOWN` e `noop_control`, com ordem de execução randomizada pelo seed declarado no manifesto. Todos restauraram o mesmo snapshot e terminaram no frame 30779.
- **Observação executada:** pixels finais UP SHA `496431306a72686b427e78da58496513a11f2b6ffecfc64115505c0a29fd14f4`; DOWN SHA `1db1a448c0ba29be9c4347e13506a56aadb0255a6a1e02f3ed8bfc0aeccf31d3`; no-op SHA idêntico à âncora `8c0c50...b94c`. PNGs privados selecionados mostram deslocamento aparente do avatar nas direções testadas e posição inalterada no controle. Isso não demonstra semântica, causalidade geral nem localização em coordenadas.
- **Hipótese do agente:** “The tested input may produce a rendered frame different from the neutral control.” Status unconfirmed; alternativas registradas incluem animação/timing, input ignorado e transição de cena. `scientific_result=null`.
- **Integridade:** journal termina em hash `74e6a31bcb8dc6357fee221e7838c0fb44c285b2e64f3f5b735d13ec694eb0ef`; o relatório publicado durante estado `publish` lista 12 eventos anteriores à publicação, que está ligada no journal final. Os três workers encerraram; permaneceu somente o processo mGBA do usuário (PID 25408). Hash da ROM original pós-run `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`, igual ao registry. Nenhum save original foi usado.

### Comparação de políticas em uma âncora

- **Colisão preservada:** em `run-pg20-policy-comparison-20261213`, as 16 escolhas do braço aleatório coincidiram com UP; scientist e aleatório terminaram com o mesmo hash visual `496431...14f4`. A comparação era real e matched-budget, mas não contrastou as políticas.
- **Repetição concluída:** `run-pg20-policy-walk-retry-20261213`, experimento `experiment-7621c25ac82545cc8bc0676525560fff`, protocolo SHA-256 `42d7389a056bb389232efaecdf245a69f17c5df324c6d9ec83189e06e7246e8c`, manifest SHA-256 validado `db8b30654d1460c03d950da6cbc3e3cb80691e182268b8512b039863f4f44abd`. Modo `LAB`/`VISION_ONLY`, `simulated=false`, uma âncora (`snapshot-54118643f3254797b9a8760625639b32`), três branches isolados e 16 frames por braço.
- **Ações/resultados registrados:** scientist fixo enviou UP (mask 64) em 16 passos e terminou no frame 30779 com pixel SHA `496431306a72686b427e78da58496513a11f2b6ffecfc64115505c0a29fd14f4`; no-op enviou mask 0 por 16 frames em uma chamada e preservou `8c0c50...b94c`; aleatório seeded usou 16 ações direcionais com masks `[64,32,32,64,64,128,128,64,32,64,64,64,64,64,16,128]` e terminou com SHA `2e91965c429c28c27204eff5208d7748c7696d6f3a2e23297268e038acd34dc8`. Os 3 braços terminaram no frame 30779; traços e capturas estão nos artefatos privados.
- **Interpretação limitada:** um par em uma âncora não estima desempenho, eficiência, descoberta ou causalidade. As políticas não tiveram múltiplas âncoras independentes nem RNG/RTC controlados. O hash final diferente só atesta diferença de pixels; a fase não atribui semântica ao estado nem declara vencedor. `scientific_result=null`.
- **Ciclo e journal:** 15 eventos, estado `complete`, cadeia append-only íntegra; hash final `ee1e2e6ecec65500cb04c34a55db0e35f58ab178bbc2350876b250662abbff68`. Os três workers reais encerraram ao final.
- **Falha preservada da primeira caminhada:** `run-pg20-policy-walk-20261213` concluiu os três braços reais com 16 steps/16 frames para cada policy e 1 step/16 frames no no-op, mas o validador inicialmente esperava 16 steps também no controle. O executor marcou o ciclo PG-20 como bloqueado após execução. Corrigimos o contrato para validar um no-op agregado e repetimos; a primeira evidência permanece privada.

## Validação de software

- `PYTHONPATH=python; .venv\Scripts\python.exe -m unittest tests.test_pg20_scientist -q`: 16 testes focados passaram.
- `PYTHONPATH=scripts; .venv\Scripts\python.exe -m unittest discover -s tests -q`: 351 testes passaram, 1 skip.
- `ruff check python scripts tests`, `compileall python scripts tests`, `pip check`, catalog `--check` (180 docs) e `git diff --check`: exit 0; hashes e durações no manifesto privado de validação.
- Runner real executado em `run-pg20-live-cycle-20261213`, `run-pg20-policy-comparison-20261213` e `run-pg20-policy-walk-retry-20261213`; a repetição terminou `complete`, `simulated=false`, após três bridges Lua.
- ROM pós-run verificada por `Get-FileHash`; somente PID original permaneceu em `Get-Process mGBA`.

## Critérios e limites

| Critério | Resultado |
|---|---|
| LOOP-01 | PASS software e uma sessão real percorreu todos os estados até `complete`; report exportado durante `publish` e journal final preserva publicação/terminal |
| MEM-01 | PASS para cadeia append-only, verificação de integridade e resume em testes locais; hash não é assinatura/autoria externa |
| CUR-01 | PARTIAL: scheduler determinístico com heurísticas caller-supplied e dedupe; a pergunta não é gerada a partir de modelo aprendido nem política calibrada |
| BUD-01 | PARTIAL: consumo de branches/steps/frames pré-reservado e validado; wall-time não interrompe worker de forma assíncrona |
| ISO-01 | PASS para gates do módulo e workers VISION_ONLY testados; relatório real sem consulta privilegiada |
| PUB-01 | PASS para export privado derivado do journal; status do relatório representa o instante de publicação |
| GAME-01 | PARTIAL: ciclos reais observáveis e uma comparação scientist-vs-random executada com 3 branches e 16 frames/arm em uma âncora; sem replicação independente, variáveis controladas ou avaliação de resultado |
| Benchmark equal-budget scientist vs random | PARTIAL/BLOCKED para conclusão: uma comparação pareada executada; amostra insuficiente para inferência de desempenho |
| Blind oracle post-run | BLOCKED: nenhum avaliador isolado elegível foi executado |

Cobertura estruturada permanece `observed=0/unknown`, `agent_knowledge=0/unknown` para fatos de mapa/mecânica e `oracle_eval=0/unknown`. A observação visual privada não foi promovida a catálogo. Nenhum treinamento ou modelo foi produzido.

## Retomada

Executar múltiplas comparações scientist/random com mais de uma âncora realmente independente; definir holdout e avaliador oracle separado por processo/store; revisar labels visuais de forma independente; ligar hipóteses e planos elegíveis PG-19; controlar RNG/RTC quando disponíveis. Até isso ocorrer, PG-20 permanece PARTIAL e a próxima fase não deve ser declarada cientificamente PASS.
