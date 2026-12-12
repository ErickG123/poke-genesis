# SPEC-0008 — Oráculo técnico de avaliação

- **Fase:** PG-08
- **Status:** PARTIAL
- **Data:** 2026-12-12
- **Base:** PG-07 PASS, commit `cf08aa9`; branch `main` sincronizada, workspace limpo.
- **Dependências:** PG-01, PG-06 e PG-07 PASS.

## Diagnóstico anterior à implementação

- Registro técnico público de PG-01: ROM `rom-575ba876bc795f23`, hash SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`, header `BPRE`, version `0`, classificada `unknown/unmatched_reference_signature`; `oracle_enabled=false` e `offset_profile=null`. O hash não coincide com Rev 0/1 listadas no registro. Não consultar nem abrir `.local/oracle` nesta fase.
- PG-06 já implementa `ClosedEpisode`, namespace físico `oracle_eval`, schema de mensagem pós-episódio e processo receptor de protocolo; esse processo **não** calcula score e não lê memória. A API de sessão PG-02/03 expõe pixels/controles, sem API de memória.
- mGBA instalado é referido nos relatórios anteriores como 0.10.5; sua documentação oficial de scripting é gerada para 0.10.2 e descreve `read8/read16/read32/readRange` e também `write8/write16/write32`. Essa API prova disponibilidade documentada, não prova símbolos/endereço válidos para a ROM local. Fonte: https://mgba.io/docs/scripting.html, consultada em 2026-12-12; licença do emulador MPL-2.0. Não incluir chamadas de escrita no adaptador.
- Não há ROM alvo com identidade exata aprovada, tabela de offsets validada contra hash, backend mGBA read-only dedicado, capturas/OCR alinhados ou evidência real de validação cruzada. Portanto avaliação real e campos privilegiados suportados estão **BLOCKED**; não converter BPRE/header ou source profile upstream em revisão confirmada.
- Ambiente de testes do projeto permanece Python 3.12.3, `unittest`, SQLite stdlib. PG-06 usa fixtures sintéticas e EventStore privado. O conteúdo do namespace oracle não foi consultado.

## Escopo e plano

1. Definir contrato fechado de perfil técnico ligado a SHA-256/revisão exatos, espaços de memória, endianness, bounds, campo, proveniência e evidências de validação; sem perfil de produção enquanto não houver revisão exata confirmada.
2. Implementar `OracleAdapter` separado, read-only por protocolo mínimo de leitura, deny-by-default e desativado se identidade/perfil/evidência não corresponderem. Revalidar limites antes de cada leitura, rejeitar valores instáveis e não utilizar no caminho normal de jogo/agente.
3. Classificar campos privilegiados requeridos como `unsupported` até haver fontes/símbolos e validação por ROM (mapa/posição, batalha, party/HP/nível, itens, flags, badges, eventos e passos).
4. Permitir persistência somente no namespace `oracle_eval` e somente com `ClosedEpisode` verificado; nenhum projector/UI do agente recebe o resultado. Não implementar feedback de reward nem escrita de memória.
5. Exercitar contrato/adversários com memória e perfis **sintéticos**, nomeados como tais; comprovar mismatch, bounds, endianness e variância/read inconsistente, read-only, gate pós-episódio e negação de vazamento.
6. Atualizar threat model/matriz/ADR, cobertura, SPEC, status, relatório e validar. Avaliação real permanece BLOCKED com passos objetivos para desbloquear.

## Aceite

| ID | Critério | Evidência prevista |
|---|---|---|
| ORA-01 | Perfil só habilita com ROM SHA/revisão exatos e evidência correspondente | schema, resolver fail-closed e testes de mismatches |
| ORA-02 | Adapter lê campos com bounds/endian, consistência e sem métodos de escrita | protocolo Python mínimo, leitor fake sintético e testes adversariais |
| ORA-03 | Campos não mapeados explicitamente ficam `unsupported/unknown`; não inferir offset | catálogo privilegiado e referência a fontes/limites |
| ORA-04 | Captura/oracle persistida pós-run no namespace próprio; bloqueada ao agente e ausente da projeção/UI | gate `ClosedEpisode`, EventStore isolado e testes ACL/leakage |
| ORA-05 | Validação cruzada real contra tela/OCR/evento humano por revisão, ou estado BLOCKED demonstrado | evidência real; nesta base não é possível até identidade e perfil exato existirem |
| ORA-06 | Nada escreve na ROM ou no core; fonte, limites, estado da fase e relatório completos | revisão do diff/testes/docs/relatório |

## Segurança, riscos e rollback

- Leitura bruta de memória só pode acontecer em sidecar evaluator separado e pós-episódio; gameplay normal e processo do agente não ganham essa capacidade.
- Perfil incorreto ou incompatível pode produzir rótulo privilegiado falso; cada endereço/decoder exige prova exata, limites, fonte e validação independente.
- Testes com buffers/funções sintéticas validam contratos, não offsets nem jogo real. Não são evidência de ROM ou emulador real.
- Não listar, ler, escrever, importar ou excluir conteúdo em `.local/oracle`; qualquer artefato de teste fica em diretório temporário. ROM original é preservada.
- Rollback reverte somente artefatos PG-08 versionados e deixa dados privados intactos.

## Histórico

- 2026-12-12: diagnóstico de dependências, ROM unknown, ausência de perfil de offset validado e limite da API de memória mGBA registrados antes da implementação. Fonte oficial da API consultada; leitura não significa suporte real à ROM.
- 2026-12-12: contrato read-only pós-episódio, validador/resolvedor por hash, schemas, CLI de status, persistência no namespace privado e testes sintéticos adicionados. ORA-01..04/06 passam; ORA-05 fica BLOCKED porque a identidade da ROM não corresponde a uma revisão aprovada e não há backend/perfil cross-validado.

## Aceite observado

| ID | Status | Evidência |
|---|---|---|
| ORA-01 | PASS (fail-closed) | resolver exige `identity_status=known`, SHA-256, game code e revisão; índice de produção vazio; testes de mismatch |
| ORA-02 | PASS (contrato sintético) | protocolo só expõe `read`; bounds, endianness, dupla leitura idêntica e valores limitados testados com buffers sintéticos |
| ORA-03 | PASS | catálogo mantém mapa/posição, batalha, party, inventário, flags/eventos/badges e passos como `unsupported` |
| ORA-04 | PASS (contrato sintético) | capability fechada verificada antes/depois; EventStore oracle isolado; acesso agent negado e capture rejeitada em payload agent |
| ORA-05 | BLOCKED | sem perfil exato validado, processo de memória mGBA evaluator, OCR/captura alinhados ou evento humano de validação real |
| ORA-06 | PASS | ausência de API de escrita, diff e suíte integral; nenhum acesso à ROM/oracle privado |
