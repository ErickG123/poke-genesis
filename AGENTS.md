# Instruções do repositório PokéGenesis

- Siga `PROMPT-MESTRE.md`, `01-PROTOCOLO-GERAL.md`, os contratos em `referencias/` e o prompt da fase solicitada. Execute uma fase elegível por vez; atualize SPEC, plano, `docs/STATUS.md`, cobertura e relatório.
- Antes de editar, confira arquivos existentes e `git status`; preserve alterações e dados do usuário. Não sobrescreva nem mova ROMs, saves, BIOS, dumps, datasets ou modelos.
- Não baixe ROMs nem envie arquivos ou dados do jogo a serviços externos. Nunca versione a ROM. Conteúdo privado fica em `.local/` ou path configurado.
- Diferencie fatos de referência, observações, inferências, hipóteses e resultados experimentais. Marque dados sintéticos/mocks. Não alegue API, métrica, treino ou resultado sem evidência executada.
- Não inicie treinamento longo, release, push ou exclusão de dados sem autorização explícita. Não instale ferramentas globalmente; prefira versões locais e lockfiles.
- Use PowerShell em Windows. Registre comandos, versões, exit code, duração e artefatos. Atualize relatórios com falhas, limitações e próximo gate.
- O agente cego não pode consultar atlas de referência nem oráculo. Declarações VISION_ONLY/HYBRID e semelhantes devem ser aplicadas nos contratos e testadas antes de qualquer benchmark.
