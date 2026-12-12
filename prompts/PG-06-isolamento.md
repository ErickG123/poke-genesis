# PG-06 — Isolamento científico e modos de acesso

## Missão
Separar trilhas de observação e avaliação de forma verificável.

**Dependências:** PG-02,04.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-06-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Implementar modos VISION_ONLY (pixels e histórico de ações; recompensa visual/intrínseca), VISION_ORACLE_REWARD (pixels + sinal de recompensa privilegiado explicitamente), HYBRID (campos autorizados de oráculo) e ORACLE_ANALYSIS (não é agente competidor). Metadados comuns podem conter apenas o necessário; nome da ROM/variante/seed opaca se relevante ao teste cego.
- Criar boundary de processos, allowlists, schemas separados, storage namespaces/ACL de aplicação e ferramentas próprias. O agente não recebe caminho de catálogo, offsets, docs de referência, map labels, saves serializados, scores privilegiados, info debug ou prompt com respostas. Snapshot opaco controlado pelo laboratório.
- Separar `reference_atlas`, `observed_atlas`, `agent_knowledge`, `oracle_eval`. Sem joins acessíveis ao agente. Avaliador pós-episódio lê output e oráculo. Se executar LLM pré-treinado, marcar prior knowledge e não alegar aprendizagem do zero.
- Criar testes adversariais de leakage (canários, fixtures, arquivos, logs, API info, reward channels, prompt, caches, nomes, embeddings). Auditoria de proveniência e lista de campos por modo. Invalidar runs contaminadas.
- Documentar limitações do isolamento em máquina compartilhada: não alegar sandbox de segurança forte sem prova; processo restrito e controle de permissões conforme possível.

## Critérios de aceite específicos
Testes de vazamento passam; agente vision não consulta oráculo; run card identifica modo e reward provenance; benchmark contaminado fica inválido.

## Documentação e evidências obrigatórias
SPEC-0006, threat model, matriz de campos permitidos, relatório leakage.
