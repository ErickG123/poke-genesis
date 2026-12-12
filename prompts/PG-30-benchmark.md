# PG-30 — Benchmark científico e ablações

## Missão
Demonstrar o diferencial de descoberta, adaptação e transferência com metodologia reproduzível.

**Dependências:** PG-20,22,24,25,26,27.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-30-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Pré-registrar perguntas, hipóteses, métricas primárias, grupos, seeds, variantes, orçamento e critérios de exclusão antes de avaliar. Separar benchmark cego de treino/dev; evaluator isolado; registrar versão dos casos e gabaritos privados.
- Grupos: random, rule baseline com conhecimento permitido, RL, scientist, scientist sem branches, sem memória, sem curiosity, sem world model quando disponíveis. Comparar mesmo orçamento de frames/ações e custo de forks, tempo e computação; LLM com priors separado.
- Métricas: rule precision/recall sobre conjunto verificável, false discoveries, calibration/Brier quando probabilidades calibradas, steps/cost per verified rule, prediction accuracy, adaptação após mudança, retention, transfer, journey progress, intervention count, leakage. Definir unidade e denominador; unknown não vira falso automaticamente.
- Executar conjunto mínimo real com múltiplas seeds quando possível; reportar média/dispersão/intervalos, todos os runs, falhas, censura e limites de poder estatístico. Não selecionar só sucessos. Se orçamento insuficiente, marcar exploratory e não conclusivo.
- Gerar scripts de reprodução, benchmark cards, tabelas e plots reais; publicar somente schemas/configs/código e resultados permitidos, nunca ROM/dumps/assets. Descrever trabalhos relacionados e não alegar ineditismo mundial.

## Critérios de aceite específicos
Benchmark real versionado e reexecutável; ablações comparáveis, auditoria de vazamento e limitações; conclusões proporcionais aos dados.

## Documentação e evidências obrigatórias
SPEC-0030, protocol, benchmark manifest, results report, reprodução.
