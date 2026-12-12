# Matriz de dependências do ambiente

| Área | Escolha pretendida | Observado em 2026-12-12 | Ação/gate |
|---|---|---|---|
| SO | Windows inicialmente | Windows 11 Pro | alvo inicial confirmado |
| Controle de versão | Git | 2.40.0.windows.1 | disponível |
| Python | 3.12+, lockfile quando deps chegarem | 3.12.3 | stdlib disponível; sem dependências instaladas |
| Node | versão suportada por Angular 22 | 24.18.0 | satisfaz faixa oficial `^24.15.0` |
| npm | gerenciador local | 11.5.2 | disponível; sem instalação de pacotes |
| Angular | 22 | CLI 21.2.6 instalada | selecionar/validar CLI 22 e lockfile na PG-05; nenhum app foi gerado |
| Rust/Cargo | toolchain estável | 1.101.0-nightly | disponível em nightly; stable necessário antes de build reproduzível |
| Tauri | 2 | CLI não localizada; 2.13.0 é release consultada | validar dependências Windows e licença na PG-05 |
| mGBA | candidato, não aprovado | executável `mgba` não localizado no PATH | spike real, instalação local e licença na PG-02 |
| OpenCV/PyTorch/Gymnasium/SB3 | candidatos por fase | não instalados | selecionar versões suportadas e lockfile no escopo |
| `uv` | opcional para Python | não localizado | avaliar sem instalação global |
| Disco | orçamento por artefato | leituras divergentes; última ~37.248.671.744 bytes livres | apenas snapshots; medir por execução |
| CPU/RAM | inventariar para budgets | Intel Core i5-12400, 6 cores/12 threads, 16 GiB | reinspecionar antes de treino |

Fontes oficiais consultadas em 2026-12-12: Angular [releases](https://angular.dev/reference/releases), [compatibilidade](https://angular.dev/reference/versions), [licença MIT](https://github.com/angular/angular/blob/main/LICENSE); Tauri [releases](https://github.com/tauri-apps/tauri/releases), [licença MIT OR Apache-2.0](https://github.com/tauri-apps/tauri/blob/dev/Cargo.toml). Versões e licenças devem ser revalidadas antes do uso.
