# PG-01 — Registro e identidade da ROM

## Missão
Identificar precisamente o FireRed fornecido sem modificar ou redistribuir o arquivo.

**Dependências:** PG-00.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-01-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Implementar CLI `rom inspect/register/list/verify` com path local, tamanho, SHA-256 e opcional SHA-1 para comparação, header GBA (título, game code, maker, versão, checksum do header), classificação conhecida/desconhecida e validação defensiva de tamanho/header. Não assumir região/idioma/revisão pelo nome do arquivo.
- Registrar `rom_id` derivado de hash, `variant_id`, estado de validação, origem declarada pelo usuário (sem inferir legalidade), idioma identificado ou unknown. Referências de hashes somente com fonte verificável. Suportar paths com espaços e Unicode, diretórios somente leitura, corrupção e duplicatas.
- Manter original read-only lógico; usar workspaces privados por sessão e save original separado. Impedir path traversal, symlink inesperado e overwrite. Arquivos compactados não são autoextraídos sem inspeção e limite de tamanho.
- Criar matriz compatibilidade por hash/revisão; qualquer offset futuro exige perfil específico, testes e desativação para revisão desconhecida. Registrar diferenças FireRed vs LeafGreen sem declarar suporte ainda.
- Criar smoke test real se ROM presente, fixtures de header sintético sem conteúdo protegido para CI. Não copiar ROM para pacote ou logs.

## Critérios de aceite específicos
Hash original antes/depois idêntico; seleção inequívoca; perfil desconhecido não habilita oráculo; CLI retorna erros úteis; evidência real ou BLOCKED.

## Documentação e evidências obrigatórias
Registro local ROM, relatório de identidade e compatibilidade, SPEC-0001.
