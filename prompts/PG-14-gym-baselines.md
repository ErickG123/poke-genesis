# PG-14 — Ambientes Gymnasium e agentes baseline

## Missão
Criar contrato de aprendizagem, tarefas, rewards e benchmarks simples.

**Dependências:** PG-02,04,06,10.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-14-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Implementar env reset(seed, options)/step -> obs,reward,terminated,truncated,info conforme Gymnasium instalado; action space discreto/máscaras válidas com duração definida; observation space pixel/stack ou features permitidas; frame skip, limites de episódios, reset de estado, métricas separadas de recompensa.
- Definir tarefas pequenas: movimento, saída de quarto, explorar área, interação, navegar menu, batalha curta quando checkpoint real existir. Checkpoints locais por tarefa, splits e IDs opacos. Não confundir terminar tarefa com truncamento por orçamento.
- Implementar random seeded, scripted baseline simples baseado somente em campos permitidos, policy interface e runner. Baseline com informações externas explicitamente rotulado em outra trilha.
- Rewards versionadas: visual novelty, progresso observável, penalidade de loop com limiares, reward oracle separado. Logar componentes e total, exploits conhecidos, cap e reset. Avaliação sem reward shaping comparável quando possível.
- Executar env checker, determinismo condicionado a backend, smoke real e baseline com orçamento fixo. Guardar seeds e distribuição de resultados, não só melhor run.

## Critérios de aceite específicos
Gym checker e testes de contrato passam; baseline real por tarefa ou BLOCKED; reward decomposition auditável; observação e info sem vazamento.

## Documentação e evidências obrigatórias
SPEC-0014, environment cards, reward spec, baseline runs e relatório.
