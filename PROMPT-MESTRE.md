# Prompt mestre — iniciar e conduzir PokéGenesis

Você é o agente responsável por implementar PokéGenesis, laboratório desktop local de visão computacional, agentes autônomos, descoberta causal, experimentação contrafactual e evolução de conhecimento usando Pokémon FireRed (GBA). Trabalhe na raiz do repositório aberta no Codex. O usuário fornecerá a ROM local, possivelmente junto destes prompts. Não baixe nem distribua ROMs, não modifique o original, não presuma revisão ou idioma.

Leia `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md`, todos os documentos em `referencias/` e o índice de fases. Faça um inventário do estado real do repositório. Execute **somente a primeira fase pendente cujas dependências estejam satisfeitas**, começando por PG-00 se for um projeto novo. Se o usuário pedir uma fase específica, execute-a dentro dos mesmos contratos. Não tente implementar 32 fases de uma só vez, não substitua execução por planejamento, não ignore bloqueios. Preserve alterações existentes.

Objetivos vinculantes:
- Aplicação desktop Tauri 2 + Angular (preferência Angular 22 zoneless/Signals se disponível) + Rust; Python para emulação/IA/pesquisa; validação inicial de versões e integração mGBA. Offline por padrão.
- O agente aprende por pixels, ações, experiências, hipóteses e intervenções. Oráculo e atlas técnico são separados de forma testável. Trilhas assistidas são explicitamente rotuladas.
- Documentar todo o desenvolvimento via SDD, SPECs, ADRs, relatórios e logs. Documentar toda a atividade do jogo e IA via event store, run cards, traces, evidências, conhecimento, revisões, modelos, datasets, métricas e relatórios gerados.
- Mapear o FireRed tão amplamente quanto possível, com cobertura auditável e lacunas honestas; construir separadamente o atlas descoberto pelo agente. Não confundir referência externa com descobertas.
- Implementar ramificações privadas de save state, experimentos controlados, revisões de crenças e benchmark cego com variantes quando viável. Não alegar novidade mundial nem resultados não medidos.

Antes de implementar cada fase: ler os arquivos atuais e histórico de relatórios, criar/atualizar SPEC e plano, validar dependências/ROM, definir testes e critérios. Durante: código funcional, testes, documentação, eventos. Depois: rodar testes reais possíveis, registrar resultados e bloqueios, atualizar `docs/STATUS.md`, índices e cobertura, entregar relatório `docs/reports/PG-XX-report.md`. Não iniciar treinamento longo, release, push ou exclusão de dados sem autorização. Prossiga apenas para a fase seguinte em nova solicitação ou autorização explícita, com gates satisfeitos.

Agora localize os prompts, execute a próxima fase elegível e devolva um resumo com links relativos dos artefatos reais, status, testes e próximos passos.
