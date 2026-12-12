# Identidade da ROM — PG-01

## Resultado local

O arquivo local tem 16.777.216 bytes, SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`, SHA-1 `23ef7b828ac850c248d35bedda3904c65b7bb6e2`, CRC-32 `fff9f5ee`. Header observado: título `POKEMON FIRE`, game code `BPRE`, maker bytes `3031`, software version `0`; o checksum complementar do header confere (`0x68`).

**Classificação:** `unknown` / `unmatched_reference_signature`. O header sugere o candidato `BPRE0`, mas os fingerprints locais não correspondem a FireRed Rev 0 ou Rev 1 na base comunitária consultada. Não se infere que a ROM seja corrompida, modificada, de região específica ou legalmente obtida. Região, idioma e revisão final permanecem unknown. Compatibilidade mGBA não testada.

| Perfil de referência | Header | SHA-1 | CRC-32 | Tamanho |
|---|---|---|---|---:|
| FireRed Rev 0 (v1.0), USA | BPRE0 | `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc` | `dd88761c` | 16.777.216 |
| FireRed Rev 1 (v1.1), USA/Europe | BPRE1 | `dd5945db9b930750cb39d00c84da8571feebf417` | `84ee4776` | 16.777.216 |

Perfis mantidos em `configs/rom-signatures/firered.json`. Fonte: HexManiacAdvance-CE `SUPPORTED-ROMS.md`, commit `54b2a2cd4f6a6820bffb9be4048ae5add1eb6453`, licença MIT. A própria tabela atribui os hashes a dumps limpos No-Intro e mostra os identificadores BPRE0/BPRE1; é referência comunitária, não autoridade do fabricante. Ver [fonte pinada](https://github.com/jmynes/HexManiacAdvance-CE/blob/54b2a2cd4f6a6820bffb9be4048ae5add1eb6453/docs/SUPPORTED-ROMS.md) e [licença](https://github.com/jmynes/HexManiacAdvance-CE/blob/54b2a2cd4f6a6820bffb9be4048ae5add1eb6453/LICENSE).

Até teste explícito do emulador, `compatibility.status` é `not_tested`. Identidade unknown mantém `oracle_enabled=false` e `offset_profile=null`; nenhuma leitura privilegiada pode ser habilitada para este registro.

## Registro privado

O manifest completo e os paths locais ficam em `.local/rom-registry/registry.json`, excluídos do Git. `rom list`, inspeção, eventos e relatórios públicos omitem paths. O arquivo original continua na localização fornecida e nunca é escrito ou copiado.
