# PG-07 — Atlas de referência de FireRed

## Missão
Mapear tudo que for possível no jogo, independentemente do conhecimento da IA.

**Dependências:** PG-01,04,06.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-07-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Usar checklist `referencias/MAPA-DE-COBERTURA-FIRERED.md` como backlog. Criar registros por entidade/categoria e versão, estados NOT_MAPPED/PARTIAL/VERIFIED/CONFLICT/NOT_APPLICABLE, fonte e escopo; quantidade desconhecida é unknown, não inventada.
- Mapear referência técnica via fontes públicas verificadas (ex.: pret/pokefirered para revisão compatível), inspeção local e observações reais; registrar URL/commit/linha/licença, não importar conteúdo protegido em massa. Não confundir mapa de referência com mapa observado.
- Definir schemas de maps, tiles/behaviors, connections/warps, NPCs/scripts, encounters, species/moves/types, items, trainers, quests/flags, UI states, mechanics e limites. IDs namespaced por ROM/variant. Registrar dependências, condições, exceções e evidência de validação.
- Implementar importers idempotentes opcionais para dados permitidos, perfis de revisão, hash, validação, cobertura, diffs e inconsistências. Dados locais privados, sem pré-carregar no agente. Nunca hardcode offsets não verificados.
- Iniciar mapeamento real com áreas iniciais e ampliar por categorias; gerar atlas Markdown navegável, JSON/SQLite local, índices e tabela de cobertura. Documentar o que falta, inclusive pós-game e mecânicas raras.

## Critérios de aceite específicos
Catálogo funciona com busca e cobertura por categoria; evidências reais no escopo acessível; lacunas explícitas; teste prova isolamento e não distribuição.

## Documentação e evidências obrigatórias
SPEC-0007, atlas de referência, matriz de cobertura, fonte/versão, relatório de mapeamento.
