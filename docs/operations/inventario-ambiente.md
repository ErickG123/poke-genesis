# Inventário de ambiente — PG-00/PG-01

- **Capturado:** 2026-12-12 (horário UTC será registrado no evento privado).
- **SO:** Microsoft Windows 11 Pro.
- **Git:** 2.40.0.windows.1; branch `main`; origem remota reportada pelo Git como gone; nenhum commit local, nenhum arquivo rastreado.
- **Python:** 3.12.3; `uv` ausente.
- **Node/npm:** 24.18.0 / 11.5.2.
- **Angular CLI:** 21.2.6 (o alvo arquitetural preferido é Angular 22; não há aplicação criada).
- **Rust/Cargo:** 1.101.0-nightly; CLI Tauri não localizada.
- **Espaço livre reportado:** 34.268.966.912 bytes na unidade de trabalho na leitura pelo CLI; uma leitura inicial via PowerShell retornou 28.044.869.632 bytes. A divergência não foi reconciliada e esses valores são apenas snapshots.
- **CPU:** Intel Core i5-12400, 6 núcleos, 12 processadores lógicos.
- **RAM:** 16 GiB instalada (duas unidades de 8 GiB); consulta WMI reportou cerca de 4,9 GiB livres naquele instante.
- **Dependências Python/JS/Rust do projeto:** nenhuma instalada ou lockfile existente antes da fase.
- **mGBA:** `mgba`, `mgba-qt` e `mgba-sdl` não localizados no PATH; versão/API não testadas.

## ROM local

Um `.gba` na raiz: `firered.gba`, 16.777.216 bytes.

| Campo | Valor |
|---|---|
| SHA-256 | `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` |
| SHA-1 | `23ef7b828ac850c248d35bedda3904c65b7bb6e2` |
| CRC-32 | `fff9f5ee` |
| Título do header | `POKEMON FIRE` |
| Game code | `BPRE` |
| Maker bytes (hex) | `3031` |
| Software version do header | `0` |
| Complement do header | `0x68`, confere com o checksum calculado |
| Idioma/região/revisão | desconhecidos; fingerprint não coincide com os perfis de referência consultados |
| Compatibilidade com emulador | não testada |

O manifesto completo, incluindo caminho local e origem declarada, está somente em `.local/rom-registry/registry.json`; o inventário PG-00 anterior permanece como registro legado privado. Não mover, modificar ou commitar o arquivo original.
