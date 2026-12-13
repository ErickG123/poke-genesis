# SPEC-0012 — Atlas observado e navegação

- **Fase:** PG-12
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-11 `d6c5ff9`, `main` sincronizada e limpa.
- **Dependências:** PG-11 PARTIAL (grid/tracking apenas sintéticos; GAME-01 bloqueado), PG-06 PASS. Núcleo de eventos/modos VISION_ONLY disponível; nenhuma observação real de mapa existe. Execução limitada a armazenamento/planner de observações futuras + fixtures sintéticas, sem fingir Pallet Town ou exploração.

## Diagnóstico

PG-11 expõe objetos/appearance unknown, translação, occupancy e avaliador mas nenhum dataset real ou poses validadas. PG-06 mantém isolamento de modo e namespaces. PG-07 tem somente atlas de referência source-only; PG-08 é PARTIAL, sem oráculo real. Nenhum frame, screenshot, save, ROM, atlas técnico ou mapa pronto é consultado. Cobertura `observed=0/unknown` permanece.

## Plano

1. Criar observed atlas JSON versionado por `run_id` e `variant_id`, caminho sob `.local/atlas/observed` (ou raiz local explícita); validar IDs, modo, provenance e evidências; não aceitar namespace de referência/oráculo.
2. Armazenar submapas relativos, pose incerta, landmarks de appearance, células desconhecidas, edges/tentativas, transições e hypotheses com IDs de evento/evidence; snapshots imutáveis e diffs append-only.
3. Implementar loop-closure como proposta de merge revisável; similaridade de appearance não aprova merge. Requer evidência cruzada independente e revisão manual explicitamente registrada.
4. Detectar fronteira entre célula conhecida/desconhecida e sugerir frontier; Dijkstra/A* por edges observados com custo de caminho/risco; não pressupor que célula semelhante seja caminhável ou atravesse desconhecidos.
5. Contar ações repetidas sem progresso e emitir stuck/recovery `manual_required`; não enviar controle ao emulador.
6. Registrar eventos EventEnvelope VISION_ONLY, métricas de cobertura com denominator caller-supplied/unknown, diffs e export privado. Isolar variante e episódios.
7. Testar cenários sintéticos com submapas, alias/merge rejeitado, frontier, rota observada, desconhecidos, stuck, warps observados e isolamento; sem alegação de mapa/retorno FireRed.
8. Atualizar cartões/docs/status/cobertura/relatório; seguir os gates reais BLOCKED até sessão mGBA e observações humanas independentes.

## Critérios

| ID | Critério | Evidência requerida |
|---|---|---|
| MAP-01 | Atlas por run/variant com pose incerta e provenance/refs | schema e API/event tests; variações não misturam |
| MAP-02 | Snapshot/diff revisável e armazenamento privado append-only | teste integridade/versionamento e path safety |
| LOOP-01 | Loop closure apenas proposta até evidência cruzada e revisão | testes de alias e aprovação manual, refs preservadas |
| NAV-01 | Frontier sobre limite conhecido/unknown; Dijkstra usa somente edges observadas e custo/risco | grafo sintético, caminho verificado e unknown não transitado |
| NAV-02 | Replanning após falha/stuck e recovery manual | sequência sintética de ações sem progresso |
| WARP-01 | Transição linkada entre submapas somente com evidência ida/volta | testes de estado candidate/in/out e refs |
| EVD-01 | Eventos snapshot/diff/frontier/path/stuck VISION_ONLY e replayáveis | EventEnvelope validation |
| GAME-01 | Explorar área real, retornar por caminho observado e medir cobertura comparada pós-run | BLOCKED sem session, poses/mapas/edges humanos reais; PG-08 também não tem avaliação |

## Execução e aceite PG-12

Implementação concluída em 2026-12-12 como **PARTIAL**. O atlas em memória mantém submapas/células/landmarks/eventos por `run_id` e `variant_id`, sempre `VISION_ONLY`; exporta snapshots hash-linked para a raiz privada explicitamente fornecida; registra histórico de células, poses incertas, propostas de loop closure com revisão humana independente, conexões warp direcionais, edges direcionadas só após evidência dos dois extremos, rotas Dijkstra sobre edges observadas, frontier adjacente a unknown e stuck com recuperação manual. Testes exercitam estes contratos apenas com fixtures sintéticas. Não há controlador conectado ao planner nem observação de ROM.

Evidência: `.local/runs/run-pg12-validation-20261212/validation-run.json`, saída completa da suíte em `unittest-discover.log`. `python -m unittest discover -s tests` com `PYTHONPATH=scripts;python` passou com 134 testes e 1 skip; 7 testes específicos PG-12 passaram; Ruff focado, `compileall`, parse JSON e `git diff --check` passaram. A tentativa de descoberta sem `PYTHONPATH` falhou ao importar `test_pg`; `unittest discover` sem `-s tests` encontrou 0 testes. O lint amplo revelou 29 apontamentos preexistentes fora dos dois arquivos PG-12; lint focado não encontrou problemas. Os erros de comando inicial foram preservados no registro privado.

Antes/depois: `observed=0/unknown`, `agent_knowledge=0/unknown`, `oracle_eval=0/unknown`; sem captura/mapa real nem denominador para comparar cobertura. A suíte sintética não altera esses valores. `MAP-01`, `MAP-02`, `LOOP-01`, `NAV-01`, `NAV-02`, `WARP-01` e `EVD-01` têm suporte de código e testes sintéticos. `GAME-01` permanece BLOCKED; os critérios de retorno por caminho de FireRed, mapa de Pallet Town e comparação de cobertura pós-run não foram executados. Não houve treino ou consulta ao atlas/oráculo.

## Limites e riscos

Armazenar eventos observados não equivale à descoberta correta. IDs temporários, pose em tiles e edges variam com camera/track PG-11 parcial. Mergear por visual similarity pode conectar mapas similares de locais distintos. Planos só recomendam edges observados; controller real/manual permanece fora deste módulo. Nenhum atlas de referência/arquivo privado pode alimentar o agente VISION_ONLY.

## Histórico

- 2026-12-12: diagnóstico antes da implementação; PG-11 parcial documentado; gate real e escopo sintético explicitados.
- 2026-12-12: implementação e validação de contratos finalizadas como PARTIAL; evidência de jogo real continua bloqueada.
- 2026-12-12: revalidação no Python 3.12.3 do `.venv`; 7 testes PG-12 e suíte com 190 testes (1 skip) passaram. Revisão da UI encontrou sessão mGBA aberta com script antigo sem host conectado; ROM/save carregados não foram identificados, então a sessão não foi usada como evidência de navegação.
- 2026-12-13: após PG-11 diagnosticar somente dois frames da tela de título (grid unknown; translation zero candidate), PG-12 permanece sem entrada espacial de gameplay. Revalidação: 7 testes PG-12 e suíte workspace 336/2 skips passaram. Nenhuma exploração foi iniciada; GAME-01 continua BLOCKED. Run privado `run-pg12-followup-20261213`.
