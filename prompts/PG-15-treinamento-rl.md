# PG-15 — Treinamento RL e registro de modelos

## Missão
Treinar políticas reais e reproduzir, pausar e retomar.

**Dependências:** PG-14.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-15-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Integrar PyTorch/Stable-Baselines3 versões verificadas, começar PPO e DQN quando adequados à action space; CNN para pixels, configuração CPU/GPU detectada; não implementar algoritmos do zero sem justificativa. Recurrent PPO só via suporte compatível e fase própria se necessário.
- Criar CLI train/evaluate/resume/stop, configs YAML/JSON validadas; seeds Python/NumPy/Torch/env, versão commit/dirty diff hash, hardware/driver, lockfile, hashes ROM/checkpoint/dataset/reward/perception. Orçamento por passos, wall time, disco e GPU, valores configuráveis.
- Registrar loss, entropy, KL (quando aplicável), reward por componente, episode length, success, fps, recursos, warnings, checkpoints; TensorBoard opcional + eventos próprios. Salvar modelo, optimizer e estado de treinamento quando algoritmo suportar; diferenciar warm-start de resume exato, registrar limitações RNG/replay buffer.
- Avaliação em cenários/seeds separados, múltiplas seeds (meta >=3 quando viável), métricas média/dispersão/intervalos e comparação random; testes de regressão e não vazamento. Não exigir superar baseline em smoke; registrar resultado negativo.
- Evitar pickle não confiável; carregar apenas artefato próprio validado. Rodar treino real pequeno com orçamento padrão explícito e relatório. Não iniciar treino ilimitado automaticamente.

## Critérios de aceite específicos
Treino pequeno real produz modelo/checkpoint e run card; avaliação independente; resume validado ou limitação registrada; curvas e resultados reais, sem prometer aprender todo jogo.

## Documentação e evidências obrigatórias
SPEC-0015, model cards, training manifests, métricas, relatório de treinamento e avaliação.
