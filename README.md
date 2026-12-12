# PokéGenesis

Laboratório local de visão computacional e descoberta científica em Pokémon FireRed. O projeto está na fundação (PG-00); ainda não implementa emulação, UI, treinamento ou descoberta autônoma.

## Início

Requisitos atuais e comandos estão em [docs/operations/instalacao-e-comandos.md](docs/operations/instalacao-e-comandos.md). Diagnóstico: `pwsh -File scripts/pg.ps1 doctor`. Bootstrap: `pwsh -File scripts/pg.ps1 bootstrap`. Testes da fundação: `pwsh -File scripts/pg.ps1 test`.

A ROM fornecida pelo usuário permanece na raiz e é excluída do Git. O bootstrap grava seu manifesto apenas em `.local/rom-registry/`. Consulte [docs/STATUS.md](docs/STATUS.md) e os relatórios por fase antes de usar funcionalidades futuras.

## Governança

Leia [AGENTS.md](AGENTS.md), [01-PROTOCOLO-GERAL.md](01-PROTOCOLO-GERAL.md) e [docs/architecture/visao-e-limites.md](docs/architecture/visao-e-limites.md). Cada fase exige sua SPEC, validações reais e relatório antes de outra fase começar. Dados privados permanecem locais.
