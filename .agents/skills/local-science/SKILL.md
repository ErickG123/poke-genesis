# Protocolo de trabalho científico local

- Cada execução usa um run card com configuração, versão, orçamento, origem do estado, modo de acesso e limitações.
- Grave eventos append-only com ID, schema version, UTC, fonte e provenance; nunca complete valores desconhecidos com zero.
- Separe atlas `reference`, atlas `observed`, conhecimento do agente e namespace privado do oráculo.
- Toda hipótese deve ser refutável e ter alternativas, controle, intervenção, critérios de parada e evidências.
- Não chame execuções de snapshots determinísticos de amostras independentes. Preserve falhas e resultados negativos.
- Dados sintéticos servem apenas para testes/demos e devem ser marcados como sintéticos.
