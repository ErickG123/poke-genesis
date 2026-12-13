# Guia de pesquisa local

## Antes de uma execução

1. Verifique `docs/STATUS.md` e os gates da SPEC da fase.
2. Declare a pergunta refutável, alternativas, resultado primário, unidade/denominador, controles, orçamento, seeds e stopping rule.
3. Separe train/dev/holdout por episódio/variante e mantenha avaliação privilegiada em processo e armazenamento próprios.
4. Registre modo (`VISION_ONLY`, `VISION_ORACLE_REWARD`, `HYBRID` ou `ORACLE_ANALYSIS`), versão de código/configuração, origem do estado e limites.
5. Use dados sintéticos apenas para testar contratos e identifique-os como `synthetic`/`test_fixture`.

## Durante e depois

Preserve manifests, eventos, falhas, interrupções, intervenções manuais e artefatos privados sob `.local/`. Use schemas versionados e hashes; valores desconhecidos ficam `unknown`, não zero. Não considere frames determinísticos do mesmo snapshot como amostras independentes.

O avaliador não entrega dados de holdout ao agente durante a execução. Proveniência ausente, estado incompatível ou vazamento deve invalidar a run. Atualize cobertura observada somente com evidência visual atribuída; referências e inferências não são observações.

## Estado científico atual

As fases PG-15 a PG-30 ainda não demonstram treinamento RL, agente autônomo, benchmark científico comparativo ou conclusão de jogo. Consulte [protocolos e resultados](README.md), a cobertura e os relatórios de cada fase. Os dados reais existentes são limitados e não constituem holdout independente para PG-30.
