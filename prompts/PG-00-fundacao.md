# PG-00 — Fundação e governança

## Missão
Estabelecer monorepo local auditável, sem assumir que já existe código.

**Dependências:** Nenhuma.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-00-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Inspecionar raiz e localizar ROM(s) `.gba` sem ler conteúdo para logs nem mover o original; detectar repositório, SO, ferramentas, espaço e hardware. Se múltiplas ROMs, exigir seleção explícita de configuração, não escolher silenciosamente.
- Criar estrutura apps/desktop, crates, packages/contracts, python/pokegenesis, experiments, configs, scripts, tests, docs e diretório local ignorado `.local/`. Não criar subprojetos vazios sem propósito. Usar paths configuráveis e scripts PowerShell para Windows; WSL opcional só com ADR.
- Implantar SDD: AGENTS.md, `.agents/rules/` e skills locais de emulação, ciência, logs, UI, testes; templates SPEC, ADR, relatório, run card, hypothesis card, model card, dataset card, game mapping entry. Criar README PT-BR, arquitetura, visão, roadmap e matriz de dependências.
- Gitignore para ROMs em qualquer pasta (incluindo `.gba`, `.sav`, `.srm`, `.state*`, BIOS, dumps, arquivos compactados privados, `.local/`, runs e pesos); validar arquivos já rastreados sem remover histórico automaticamente. CI deve usar fixtures sintéticas, nunca ROM do usuário. Definir política de release, SBOM/licenças, secrets e retenção.
- Documentar instalação local, comandos bootstrap/check/test, lockfiles e versões comprovadas. Criar manifesto de configuração versionado sem paths pessoais. Sem dependências cloud obrigatórias.

## Critérios de aceite específicos
Existe bootstrap reproduzível ou bloqueio explícito; `docs/STATUS.md` lista todas as fases, riscos e dependências; teste de gitignore e verificação de pré-requisitos; nenhum binário privado rastreado.

## Documentação e evidências obrigatórias
SPEC-0000, ADR de arquitetura, inventário de ambiente, relatório PG-00.
