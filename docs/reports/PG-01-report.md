# Relatório PG-01 — Registro e identidade da ROM

- **SPEC:** [SPEC-0001](../specifications/SPEC-0001-identidade-rom.md)
- **Data:** 2026-12-12
- **Status:** PASS
- **Dependência:** PG-00 PASS.
- **Commit base:** `f1a384b7f08ca0459b912fd719b04899c75a2331`; alterações PG-01 ainda não commitadas.
- **Dirty hash:** `b11595701447b33d9558425acd4106f073630c24283d50b0825fe00ae581f4f7`
- **Config hash:** `e30739e8935a7026b88404c77d5f48281bbb7a08afe260fc5b9bbb76fb54c433`
- **Run ID:** `run-pg01-rom-identity-20261212`
- **Evidências privadas:** `.local/runs/run-pg01-rom-identity-20261212/` (run card, JSONL de eventos, logs, hashes e resumo).

## Diagnóstico e decisão

Havia uma ROM na raiz e o registro PG-00 conhecia apenas tamanho/hash/header básico. O prompt PG-01 exigiu inspeção explícita, perfis conhecidos por fingerprints e registro privado. Assinaturas foram comparadas localmente; nenhum arquivo/hash da ROM foi enviado a serviços externos.

Referência comunitária: HexManiacAdvance-CE `docs/SUPPORTED-ROMS.md`, commit `54b2a2cd4f6a6820bffb9be4048ae5add1eb6453`, licença MIT. A tabela declara hashes de dumps limpos No-Intro. Os valores foram fixados em `configs/rom-signatures/firered.json`; nenhum código, binário ou asset protegido foi copiado.

## Identidade medida

| Campo | Resultado |
|---|---|
| `rom_id` | `rom-575ba876bc795f23` |
| `variant_id` | `variant-unverified-575ba876bc795f23` |
| Tamanho | 16.777.216 bytes |
| SHA-256 | `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d` |
| SHA-1 | `23ef7b828ac850c248d35bedda3904c65b7bb6e2` |
| CRC-32 | `fff9f5ee` |
| Header | `POKEMON FIRE`, `BPRE`, maker `3031`, software version `0` |
| Checksum complementar | armazenado/calculado `0x68`; válido |
| Candidato de header | `BPRE0` — não é confirmação de revisão |
| Classificação | `unknown`, `unmatched_reference_signature` |
| Revisão/região/idioma | unknown |

A referência lista Rev 0 (`BPRE0`, SHA-1 `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc`, CRC-32 `dd88761c`) e Rev 1 (`BPRE1`, SHA-1 `dd5945db9b930750cb39d00c84da8571feebf417`, CRC-32 `84ee4776`), ambos 16 MiB. Os valores locais não coincidem com nenhum dos dois. Isso não prova corrupção, patch ou origem específica.

## Implementação

- `rom inspect/register/list/verify` em `scripts/pg.py`, encaminhados pelo wrapper PowerShell `scripts/pg.ps1`.
- Fingerprint em uma leitura passante: SHA-256, SHA-1, CRC-32 e header GBA com verificação do complement.
- Manifestos versionados em `.local/rom-registry/registry.json`; guarda paths privados e origem declarada pelo usuário, sem inferir situação legal. A CLI redige paths/origem no stdout.
- Hash não reconhecido fica sem `known_profile`, com `oracle_enabled=false`, `offset_profile=null` e compatibilidade `not_tested`.
- Valida tamanho defensivo, arquivo `.gba`, arquivo regular e redirecionamentos symlink/junction; não extrai archives e não escreve no arquivo de origem. A registry deriva o destino do hash e não aceita path de saída informado pelo usuário.
- Documentos de operação, matriz de fingerprints e identidade medida foram atualizados.

## Execução e validações

Comandos finais registrados em logs privados. Ambiente: Windows 11 Pro, Python 3.12.3, PowerShell 7; nenhum emulador foi executado.

| Comando | Exit | Duração |
|---|---:|---:|
| `python -m py_compile scripts/pg.py tests/test_pg.py` | 0 | 151 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 test` | 0 | 2.795 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 rom inspect firered.gba` | 0 | 555 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 rom register firered.gba --origin-declared "fornecida pelo usuário na raiz do projeto; origem anterior não declarada"` | 0 | 557 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 rom list` | 0 | 533 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 rom verify` | 0 | 568 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 rom verify rom-575ba876bc795f23` | 0 | 558 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 rom inspect missing-rom-fixture.gba` | 2 esperado | 533 ms |
| `git check-ignore --no-index -v firered.gba .local/rom-registry/registry.json .local/runs/synthetic/events.jsonl` | 0 | 31 ms |
| `git diff --check` | 0 | 42 ms |

Suíte sintética: 16 casos; 15 passaram e 1 (criação de symlink direto) foi pulado porque Windows retornou error 1314, privilégio não habilitado. O teste de junction real passou, assim como teste mocked do guard de symlink. Testes cobrem cabeçalho válido/truncado/inválido, assinaturas sintéticas, limite de tamanho, archive recusado, paths Unicode/espaços, arquivo/pasta read-only, duplicatas, registry isolado, redação de paths e Gitignore.

Smoke test real: `inspect`, `register`, `list` e `verify` da ROM local terminaram com exit 0. `verify` confirmou hash e header iguais ao registro; o item permaneceu unknown e sem oráculo. SHA-256, tamanho e mtime antes/depois foram idênticos. `git ls-files` confirmou que `firered.gba` não está versionada.

Tentativas anteriores preservadas: o primeiro teste da classificação sintética falhou porque a fixture não fornecia title/maker; a fixture foi completada e a suíte passou. Uma primeira auditoria do índice teve parser de dependências que não entendeu abreviações como `PG-02,04`; a validação foi corrigida e o índice voltou a ser conferido. Uma linha PowerShell de leitura final teve erro de sintaxe no próprio comando; a chamada foi corrigida e o hash/status passaram. Nenhuma dessas falhas alterou a ROM ou os resultados finais.

## Aceite por requisito

| Requisito | Status | Evidência |
|---|---|---|
| ROM-01 CLI | PASS | quatro subcomandos reais, help e erro útil testados |
| ROM-02 Perfil seguro | PASS | fingerprints e header validados; tamanho limitado |
| ROM-03 Identidade | PASS | só correspondência completa gera perfil conhecido; filename não participa |
| ROM-04 Unknown sem oráculo | PASS | ROM local unknown, oráculo false, offsets null |
| ROM-05 Imutabilidade | PASS | hash/tamanho/mtime iguais antes/depois |
| ROM-06 Segurança | PASS | junction real recusada; archive recusado; registro privado; symlink mocked; sem overwrite de origem |
| ROM-07 Seleção/duplicata | PASS | path explícito, Unicode/espaços/read-only e deduplicação testados |
| ROM-08 Evidência | PASS | testes sintéticos + smoke ROM real + run card/eventos/logs |

## Cobertura, riscos e próximos passos

Cobertura de mapas e mecânicas permanece zero com denominador unknown; registro de identidade ROM não conta como descoberta do agente. O arquivo original continua na raiz, não modificado, ignorado pelo Git. O manifesto com caminho privado está somente em `.local/rom-registry/registry.json`.

Lacunas: a identidade comercial exata permanece unknown; mGBA não foi localizado e a compatibilidade não foi testada. Estas lacunas não ativam oráculo nem offsets. Nenhum treinamento ou sessão de jogo ocorreu.

PG-01 termina aqui. A próxima fase elegível é PG-02, mediante nova solicitação; não foi iniciada automaticamente. Rollback pode remover código versionado, mas não deve apagar `.local/` ou ROM privada.
