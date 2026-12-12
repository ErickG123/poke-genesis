# Relatório PG-08 — Oráculo técnico de avaliação

- **SPEC:** [SPEC-0008](../specifications/SPEC-0008-oraculo-tecnico.md)
- **Status:** PARTIAL — contratos/readiness implementados; captura real bloqueada.
- **Data:** 2026-12-12.
- **Dependências:** PG-01, PG-06 e PG-07 PASS.
- **Base:** `cf08aa9` (PG-07).
- **Run de jogo:** nenhum. Testes criaram manifests e buffers sintéticos efêmeros; não são episódios reais nem leituras de Pokémon FireRed.

## Diagnóstico e decisão

A identidade técnica documentada da ROM fornecida continua `unknown/unmatched_reference_signature`: seu SHA-256 não corresponde às referências Rev 0/1 e o header `BPRE`/version `0` é somente candidato, não confirmação. `oracle_enabled=false`, `offset_profile=null`. PG-06 já oferece capacidade `ClosedEpisode`, namespace físico `oracle_eval` e receptor de protocolo pós-episódio, sem ler memória ou calcular scores. Não houve acesso ao conteúdo de `.local/oracle`, à ROM, saves, imagens ou dumps nesta fase.

A documentação oficial de scripting mGBA descreve leitura de memória via `read8`, `read16`, `read32` e `readRange`, mas também expõe métodos `write*`; os documentos são gerados para mGBA 0.10.2 e não documentam endereços do jogo. O executável local tem versão de arquivo 0.10.5.0; a API de memória não foi invocada nem validada no runtime instalado. Isso não demonstra endereços válidos para a ROM do projeto. Foi decidido não conectar a API ampla de scripting ao jogo: o PG-08 fornece apenas um port `read(address, length)`, sem escrita, e não configura backend de produção enquanto identidade/perfil exato não estiverem aprovados. Fonte e rationale em [ADR-0007](../adr/ADR-0007-oraculo-pos-episodio.md).

## Implementação

- Schema de perfil fechado, com hash SHA-256/revisão/game code exatos, domínio, width, endianness, limites numéricos e evidência por campo.
- `OracleAdapter` exige `ClosedEpisode`, rejeita ROM desconhecida, verifica a capability antes/depois, limita endereços ao domínio, exige duas leituras iguais e retorna provenance privilegiada. Nenhum método de escrita ou interface de sessão/agente foi adicionado.
- Índice de perfis de produção permanece intencionalmente vazio. Todos os campos no [catálogo privilegiado](../oracle/privileged-fields.md) seguem `unsupported`.
- Persistência cria receipt mínimo de run/episode e captura no EventStore `oracle_eval`, aceitando apenas pós-episódio verificado. Papel agent não lê esse namespace; a captura é rejeitada por schema no payload do agente.
- `pg oracle status` mostra readiness sem consultar `.local/oracle`; resultado local atual: `BLOCKED`, 0 perfis, backend não configurado, writes unsupported.

## Aceite por requisito

| Critério | Status | Evidência |
|---|---|---|
| ORA-01 Perfil exato por ROM/revisão | PASS (fail-closed) | testes de SHA/game code/revisão divergentes; resolver ignora identity `unknown`; índice 0 perfis |
| ORA-02 Read-only, bounds, endian, consistência | PASS (sintético) | port contém somente `read`; testes com buffers artificiais de little-endian, bounds, valor, leitura instável e tamanho incorreto |
| ORA-03 Campos sem prova desconhecidos | PASS | sete grupos exigidos listados como `unsupported`; nenhum offset é fornecido |
| ORA-04 Pós-run e isolamento | PASS (sintético) | capability verificada antes/depois; persistência temporária em namespace oracle; papel agent negado; mudança do manifesto revoga acesso; payload agent rejeita captura |
| ORA-05 Validação cruzada com jogo real ou BLOCKED | BLOCKED | sem perfil exato, backend mGBA evaluator, estado OCR/tela sincronizado ou confirmação de evento humano |
| ORA-06 Sem escrita e documentação | PASS | nenhuma operação de write no módulo; schema, ADR, threat model, matriz, cobertura, status e relatório versionados |

## Execução e evidências

Ambiente: Windows PowerShell, Python 3.12.3 conforme diagnóstico PG-07, SQLite stdlib. Testes do adapter usam exclusivamente manifests e bytes sintéticos dentro de `TemporaryDirectory`; não há `simulated=false` nem métrica de jogo.

| Comando | Exit code | Duração/resultado |
|---|---:|---|
| `python -m unittest tests.test_oracle_adapter -v` | 0 | 8 testes focados passaram em 157 ms |
| `pwsh -NoProfile -File scripts/pg.ps1 test` | 0 | 98 testes passaram, 1 skip; suíte levou 4,793 s (comando 5,46 s) |
| `pwsh -NoProfile -File scripts/pg.ps1 oracle status` | 0 | JSON `BLOCKED`, `production_profiles: 0`, `oracle_backend: not_configured` |
| `ruff check --output-format concise python/pokegenesis/oracle_adapter.py tests/test_oracle_adapter.py scripts/pg.py` | 0 | `All checks passed!` |
| `python -m py_compile python/pokegenesis/oracle_adapter.py tests/test_oracle_adapter.py scripts/pg.py` | 0 | compilação sintática concluída |
| Parse PowerShell do índice e schemas profile/capture | 0 | os três JSONs bem-formados; `jsonschema` não está disponível para validar externamente o draft |

Falhas preservadas durante a implementação: o primeiro teste de persistência falhou porque o EventStore requer records referenciados de run antes de episódio/captura; a implementação passou a gravar receipts mínimos no namespace oracle. A primeira checagem de Ruff reportou ordem de imports, corrigida. A primeira validação JSON encontrou uma chave de fechamento ausente em `oracle-capture.schema.json`; o schema foi reformatado e o parse de todos os três JSONs foi repetido com sucesso. Nenhuma dessas falhas envolveu dados de jogo.

## Cobertura, isolamento e riscos

PG-07 mantém 7 fatos de referência source-only. PG-08 não adiciona mapa observado, conhecimento do agente, avaliação real, reward, regra ou métrica. Campos privilegiados: zero suportados; denominadores permanecem unknown. Não houve treino.

Limites: o processo/backend que implementaria `ReadOnlyMemory` não existe ainda; o protocolo Python e fixtures sintéticas não provam uma bridge mGBA read-only. A capability/ACL é boundary de aplicação e não sandbox contra processo da mesma conta Windows. Nenhum resultado oracle aparece no HUD/desktop ou no schema do agente; isso é demonstrado por contratos/testes, não por UI real de avaliação.

## Condições objetivas para desbloquear a leitura real

1. Identificar por fingerprint local uma revisão exata aprovada ou documentar uma variante modificada com hashes próprios; não basta o header `BPRE`.
2. Obter fonte/símbolos/endereço para essa revisão, licenças e bounds do domínio; manter perfil vazio se não houver fonte confiável.
3. Implementar backend evaluator sem métodos de escrita, executar apenas depois de `ClosedEpisode` e comprovar read semantics/versão da API instalada.
4. Validar cada campo por leitura repetida e confronto temporal com screenshot/OCR e evento humano independente; documentar falsos positivos, transições e divergências.
5. Só então adicionar perfil ao índice e habilitar captura; preservar valores/logs em `.local/oracle`, nunca no agente ou Git.

PG-09 não depende de PG-08 e permanece elegível após registrar este gate; manter PG-08 PARTIAL e não usar oracle/reward privilegiado em fases subsequentes sem completar estas condições.
