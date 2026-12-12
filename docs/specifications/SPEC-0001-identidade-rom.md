# SPEC-0001 — Registro e identidade da ROM

- **Fase:** PG-01
- **Status:** PASS
- **Data:** 2026-12-12
- **Dependências:** PG-00 (PASS).
- **Escopo:** CLI local `rom inspect/register/list/verify`, fingerprint e inspeção defensiva de ROM GBA, assinatura de referência versionada, registro privado, testes e relatório da identidade real.

## Diagnóstico antes da implementação

O registro privado atual é schema 1.0.0 e tem um único candidato na raiz. O hash confirmado localmente em duas implementações de digest é SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`, SHA-1 `23ef7b828ac850c248d35bedda3904c65b7bb6e2`, tamanho 16.777.216 bytes e CRC-32 `fff9f5ee`. O header contém game code `BPRE`, software version 0 e complement `0x68`; o checksum complementar GBA calculado confere.

Referência comunitária versionada consultada: HexManiacAdvance-CE `docs/SUPPORTED-ROMS.md`, commit `54b2a2cd4f6a6820bffb9be4048ae5add1eb6453`, licença MIT; a tabela se identifica como checksums de dumps No-Intro. Ela lista FireRed Rev 0 (`BPRE0`, SHA-1 `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc`, CRC-32 `dd88761c`) e Rev 1 (`BPRE1`, SHA-1 `dd5945db9b930750cb39d00c84da8571feebf417`, CRC-32 `84ee4776`), ambos com 16 MiB. O hash local não corresponde a nenhuma dessas assinaturas. O código BPRE/version 0 é apenas candidato de header; idioma, região, revisão e integridade de conteúdo permanecem unknown. Isso não prova corrupção ou modificação específica.

Ambiente: Windows 11 Pro, Python 3.12.3, Git disponível; ROM lê localmente. mGBA não está no PATH e não será executado nesta fase.

## Plano

1. Implementar fingerprint em uma única leitura passante (SHA-256, SHA-1 e CRC-32), header e validações de tamanho/checksum, rejeitando arquivos curtos/grandes e caminhos linkados inesperados.
2. Adicionar assinatura de referência FireRed Rev 0/1 com proveniência e comparar localmente; não enviar ROM nem hash privado a serviço algum.
3. Implementar `rom inspect/register/list/verify`; registrar apenas em `.local/rom-registry/`, sem caminhos pessoais no stdout. Nunca gravar no arquivo de origem.
4. Testar fixtures sintéticas: caminho com espaço/Unicode, header truncado/corrompido, checksum, duplicate/hash determinístico, arquivo somente leitura, symlink quando suportado, archives recusados, registro e verificação isolados em tempdir.
5. Fazer smoke test real somente de leitura na ROM já fornecida; hash antes/depois; confirmar `.gitignore`; gerar evidência local, relatório e atualizar status/índice/cobertura.

## Requisitos e aceite

| ID | Requisito | Critério |
|---|---|---|
| ROM-01 | CLI | `rom inspect/register/list/verify` disponíveis com help e erros úteis |
| ROM-02 | Perfil seguro | SHA-256 obrigatório, SHA-1/CRC-32 para comparação, header/checksum e validação defensiva |
| ROM-03 | Identidade | Só classificar known quando fingerprints e cabeçalho confirmam assinatura versionada; nome de arquivo nunca decide identidade |
| ROM-04 | Desconhecida | Hash sem correspondência permanece unknown/unmatched; `oracle_enabled=false`, sem perfil de offsets |
| ROM-05 | Imutabilidade | Nenhuma escrita no arquivo de origem; tamanho/mtime e SHA-256 preservados antes/depois |
| ROM-06 | Segurança | Sem symlink/junction inesperado, traversal em destino de registro, overwrite de origem ou extração de archive |
| ROM-07 | Seleção/duplicata | Path explícito e inequívoco; paths com Unicode/espaços e origem read-only; duplicatas por hash não criam identidades conflitantes |
| ROM-08 | Evidência | Testes sintéticos e smoke real se ROM presente, report, run card/eventos e manifest privado |

## Limites e rollback

Não verificar jogabilidade/emulador, legalidade/proveniência da ROM, nem mapear mecânicas. As assinaturas são uma referência comunitária e não uma declaração de origem. Reverter código/documentos normalmente; nunca apagar `.local/` ou a ROM.

## Fonte de referência consultada

- HexManiacAdvance-CE, `docs/SUPPORTED-ROMS.md`, commit `54b2a2cd4f6a6820bffb9be4048ae5add1eb6453`, consultado 2026-12-12; dados de checksums para dumps No-Intro, projeto sob MIT: https://github.com/jmynes/HexManiacAdvance-CE/tree/54b2a2cd4f6a6820bffb9be4048ae5add1eb6453
- Licença no mesmo commit: https://github.com/jmynes/HexManiacAdvance-CE/blob/54b2a2cd4f6a6820bffb9be4048ae5add1eb6453/LICENSE

## Resultado e histórico

- **Aceite:** PASS em ROM-01..ROM-08. CLI, registro local, comparação versionada e smoke real concluídos.
- **Testes:** `python -m py_compile scripts/pg.py tests/test_pg.py` exit 0; `pwsh -NoProfile -File scripts/pg.ps1 test` exit 0 (15 passaram, 1 symlink direto pulado por privilégio indisponível; junction real passou); smoke ROM `inspect/register/list/verify` exit 0; hash, tamanho, mtime e ausência de ROM no Git confirmados.
- **Resultado de identidade:** `unknown/unmatched_reference_signature`; header candidato BPRE0; não corresponde a Rev 0/Rev 1 da referência. Oracle e offsets desabilitados.
- **Run ID/evidência privada:** `run-pg01-rom-identity-20261212` em `.local/runs/`.
- **Riscos/gaps:** região/idioma/revisão e compatibilidade com emulador não confirmados. Symlink direto falhou com Windows error 1314 (privilégio ausente); junction real e guard mocked passaram. Nenhuma configuração do Windows foi alterada.
- 2026-12-12: implementação, smoke real, validação, SPEC e relatório concluídos.
