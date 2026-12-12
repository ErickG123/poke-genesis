# PG-13 dataset card — battle observation

- **Status:** nenhum dataset ou modelo de batalha foi criado; treinamento não ocorreu.
- **Run de software:** `run-pg13-validation-20261212`, artefatos em `.local/runs/` (privado/ignorado).
- **Dados:** testes usam objetos Python, OCRResult artificial, pixels RGB artificiais e labels criados nos próprios testes. `simulated=true`; não contêm capturas ou conteúdo extraído de ROM.
- **Labels reais:** zero; nenhuma espécie, golpe, barra de HP, status ou resultado FireRed foi anotado.
- **Splits/holdout de jogo:** inexistentes; o avaliador exige label humana pós-run e split explicitamente declarado antes de medir dados futuros.
- **Licença/privacidade:** nenhum dado de jogo adicionado. Capturas futuras devem permanecer privadas e ter origem/licença/consentimento registrados no manifesto do dataset.
- **Limitações:** testes de contratos e segmentação genérica de cores não medem acurácia de batalha. Não há modelo, dicionário FireRed ou template validado.
- **Próximo gate:** importar capturas privadas de batalha com frame/run IDs, anotar múltiplas mensagens/eventos independentemente, fixar split por sessão, calibrar barra a partir de frames revisados e executar trace VISION_ONLY.
