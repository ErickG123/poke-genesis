# PG-05 — Fundação desktop e IPC

## Missão
Construir UI modular local sem acoplar frontend ao treinamento.

**Dependências:** PG-00; PG-04.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-05-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Tauri 2 + Angular 22 se suportado pela versão estável instalada, zoneless/Signals, feature-based, TS/HTML/SCSS separados, interfaces de domínio em `.model.ts`, i18n PT/EN, Prime Icons ou equivalentes sem emojis na UI. Validar versões reais e registrar desvio se necessário.
- Rust organizado por módulos, structs compartilhados em módulos de domínio; gerenciamento de processos Python com IPC versionado (JSON-RPC NDJSON ou equivalente após ADR), backpressure, cancelamento, timeout, heartbeat, graceful shutdown e logs.
- Rotas iniciais: overview, gameplay, vision, atlas, knowledge, experiments, training, replays, logs, settings. Exibir estados vazios e falhas reais; não povoar dashboard com números fictícios fora de demo explícita.
- Frame streaming eficiente separado de mensagens JSON de controle; UI não bloqueia durante OCR/treino; downsample apenas preview, não observação. Permissões Tauri e caminhos allowlisted; sem shell arbitrário ou portas abertas externamente.
- Implementar navegação responsiva, tema escuro/claro persistente, acessibilidade, shortcuts documentados. Vitest, ESLint, Prettier, Cargo fmt/clippy/test, Playwright para fluxos suportados; smoke desktop real quando possível.

## Critérios de aceite específicos
App abre, mostra estado do backend, inicia/para sessão real via contrato ou reporta bloqueio; logs visíveis; build e testes; separação de arquivos validada.

## Documentação e evidências obrigatórias
SPEC-0005, ADR IPC, UI inventory, relatórios de build e acessibilidade.
