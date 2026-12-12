# PG-09 — Pipeline visual e dataset studio

## Missão
Gerar observações visuais reproduzíveis e datasets rastreáveis.

**Dependências:** PG-02,04,06.

## Contrato obrigatório de execução (aplicável a esta fase)
Você é o agente de engenharia do repositório PokéGenesis. Trabalhe no código real, não apenas proponha soluções. Leia `AGENTS.md`, `.agents/`, `docs/STATUS.md`, ADRs, SPECs e o relatório da fase anterior, quando existirem. Identifique alterações não relacionadas e preserve-as. Se este pacote estiver na raiz ou em subpasta, localize `00-LEIA-ME.md`, `01-PROTOCOLO-GERAL.md` e os contratos de `referencias/`. Não trate os prompts como resultados. Aplique o protocolo geral integralmente.

- Antes de editar: inspecione o repositório, confirme dependências/versões e registre diagnóstico, plano, escopo e critérios de aceite na SPEC desta fase. Não invente APIs, offsets, métricas, compatibilidade, treinamento nem execução. Use fontes oficiais e registre URL, versão/commit, data e licença; valide a API instalada.
- Implemente incrementalmente com testes unitários, integração e regressão pertinentes, documentação junto do código e logs estruturados. Testes mockados devem ser identificados como tal; jamais substituem evidência de execução real. Execute os comandos possíveis e guarde comando, ambiente, exit code, duração e artefatos. Preserve resultados negativos e erros.
- ROM local do usuário é imutável. Nunca baixe, redistribua, commite ou sobrescreva ROM, BIOS, save, screenshot, asset extraído, checkpoint ou dataset proprietário. Trabalhe com cópias privadas quando necessário. Não envie dados de jogo a serviços externos. Dados e segredos não entram no Git. Não apague experimentos sem autorização. Se a ROM ou dependência estiver ausente, implemente o restante e marque a verificação real BLOCKED, com passos exatos.
- Separe verdade de referência/oráculo, observações do agente, inferências, hipóteses, experimentos e regras aceitas. No modo VISION_ONLY nenhuma informação privilegiada deve chegar por observação, recompensa (salvo trilha explicitamente assistida), `info`, nome de arquivo, logs, prompt, memória, seed, checkpoint, embeddings, ferramentas ou interface consultável pelo agente. Registre o modo de cada execução; contaminação invalida o benchmark. Oráculo apenas em processo/armazenamento separado e autorizado. Use dados de avaliação após a execução.
- Documente tudo conforme `referencias/CONTRATOS-E-REGISTROS.md`: IDs estáveis, timestamps UTC, run/episode/step/frame, ROM hash, versão de código/modelo, configuração, seeds, origem, confiança, evidências e limitações. Faça logs por ação/evento e arquivos de evidências com política de volume, sem prometer guardar todos os frames por padrão. Registre também ações manuais, falhas, decisões, mudanças de hipótese e retomadas.
- Não declare fase concluída sem verificar seus critérios. Status permitido: NOT_STARTED, IN_PROGRESS, PASS, PARTIAL, BLOCKED, FAIL. Atualize `docs/STATUS.md`, índice de SPECs, mapa de cobertura e `docs/reports/PG-09-report.md`. Se incompleta, liste lacunas e condições de retomada; não avance automaticamente por dependências quebradas. Commits convencionais apenas se autorizado pelo usuário/AGENTS; não faça push/release automaticamente.

## Entrega final da fase
Resuma arquivos criados/alterados, funcionalidades reais, comandos e testes com resultados, evidências e IDs de execução, cobertura antes/depois, riscos, ADRs e documentação, limitações e próximo passo. Não use números simulados como resultados reais.

## Implementação específica
- Implementar FrameObservation com frame_id, hash, shape, pixel format, source, transforms, ROI e versão do pipeline. Normalização sem distorcer pixel art; preserve bruto local; frame stacking opcional, dedup por hash/perceptual hash com limiar registrado.
- Criar Vision Debugger: frame nativo, zoom nearest-neighbor, overlays de ROI, máscaras, diferenças, detecções e confiança. Classificar pipeline real vs ground truth anotado.
- Dataset registry: labels com origem manual/visual/oracle, anotador, confiança, revisão, bbox/polígono, classe unknown; splits por sessão/checkpoint/variant e não por frames vizinhos; prevenir leakage. Export COCO/YOLO somente local quando adequado; fixtures próprias em CI.
- Criar ferramenta de captura, anotação, revisão, deduplicação e métricas de dataset; synthetic augmentations versionadas e justificadas (não descaracterizar pixels). Sem distribuição de sprites/frames do jogo.
- Testar RGB, coordenadas, recortes, duplicatas, splits, corrupt files e throughput. Comparar baseline OpenCV antes de treinar redes.

## Critérios de aceite específicos
Captura real entra no dataset com proveniência, preview e split auditável; métricas reais de pipeline; detector desconhecido não inventa classe.

## Documentação e evidências obrigatórias
SPEC-0009, dataset card, data lineage, screenshots locais, relatório de latência.
