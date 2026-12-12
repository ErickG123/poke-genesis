# PG-31 — Auditoria, segurança, backup e release

## Missão
Consolidar produto e evidências sem perder história nem distribuir dados privados.

**Dependências:** Todas as fases aplicáveis.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-31-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Auditar arquitetura, contratos, code organization, dependências, versões, licenças, SBOM, logs, testes, IPC, storage, migrations, isolamento, leakage, controles, performance, dados privados e git history. Buscar placeholders, mocks em produção e dados fictícios indevidamente exibidos.
- Verificar Angular feature-based, TS/HTML/SCSS separados, interfaces `.model.ts`, Signals/zoneless, ESLint/Prettier/Husky, Rust módulos e Python packages/types/lint; CI build/test com fixtures sintéticas e gating de release. Não exigir ROM no CI público.
- Backup local com manifest e checksum, restauração testada em workspace novo, export seletivo e redaction; não incluir ROM salvo por padrão; não apagar runs sem consentimento; retention/disk cap configurável.
- Revisar installer Windows, dependências nativas, permissões, offline, desinstalação sem apagar dados, migrações e rollback. Versionamento semântico, changelog, tags/release só com aprovação explícita. Nome e assets originais; sem afiliação oficial à franquia.
- Consolidar documentação: README, guia usuário, guia pesquisa, instalação, troubleshooting, API, ADR, SPECs, matriz de cobertura, diário científico, relatórios, catálogo, models/datasets/benchmarks, próximos gaps. Executar suite e smoke real. Relatório final inclui todos os BLOCKED/FAIL.
- Gerar roadmap de manutenção e extensão a outros GBA somente depois de estabilizar FireRed; não declarar mapeamento total ou IA zerando sem evidência.

## Critérios de aceite específicos
Auditoria final com evidências, backup/restore testado, build e suite; ausência de arquivos privados no pacote; release candidate apenas se critérios reais forem atendidos.

## Documentação e evidências obrigatórias
SPEC-0031, release checklist, auditoria, matriz final e manual de reprodução.
