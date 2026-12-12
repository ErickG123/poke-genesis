# Protocolo de testes

- Fixtures sintéticas próprias em CI; não usar ROM/saves/assets privados.
- Identifique mocks e separe seus resultados de validações do emulador real.
- Teste integridade de schema, hashes, redaction, isolamento, crash recovery e reprodutibilidade quando aplicável.
- Registre comando e exit code. Não declare PASS sem todos os critérios da fase comprovados.
